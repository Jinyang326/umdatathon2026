"""Standalone synthetic payment reconstruction, calibrated only before July.

The frozen model stores aggregate parameters and a relabelled bank graph. It does
not store source transaction rows, source account IDs, names or addresses. New
identities and text are synthetic approximations, not an identified Swift renderer.
"""
from __future__ import annotations

import hashlib
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from notebook_support import fingerprint, generate_amounts

CUT = 1688169600
VERSION = 3
LABELS = ["", "ROMANCE_SCAM", "CEO_SCAM", "ACCOUNT_REPLACEMENT_SCAM",
          "DUPLICATE_PAYMENT", "FAT_FINGER_MISTAKE", "CUSTOMER_RECALL"]
COLUMNS = ["DISCLAIMER", "EPOCH_SECONDS", "CURRENCY_CODE", "USD_AMOUNT",
           "ORDERING_BIC8", "BENEFICIARY_BIC8", "BIC8_PATH", "TOTAL_DURATION",
           "CONTINUITY_QFLAG", "CURRENCY_CONVERSION_COUNT", "PARTICIPANT_COUNT",
           "TRANSACTION_TYPE_CODE", "ORDERING_ACCOUNT", "BENEFICIARY_ACCOUNT",
           "ORDERING_DETAILS", "ORDERING_TOKENS", "BENEFICIARY_DETAILS",
           "BENEFICIARY_TOKENS", "ORDERING_TYPE", "BENEFICIARY_TYPE", "ANOMALY_TYPE"]


def sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def probabilities(weights):
    w = np.asarray(weights, dtype=float)
    if not len(w) or not np.isfinite(w).all() or (w < 0).any() or w.sum() <= 0:
        raise ValueError("A probability table needs finite, nonnegative positive mass")
    return w / w.sum()


def _ndtr_approx(x):
    """Pure-NumPy normal CDF approximation (Abramowitz & Stegun 7.1.26, max error < 1.5e-7)."""
    z = np.abs(x) * 0.7071067811865475
    t = 1.0 / (1.0 + 0.3275911 * z)
    poly = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))))
    erfc_z = poly * np.exp(-z * z)
    return np.where(x >= 0.0, 1.0 - 0.5 * erfc_z, 0.5 * erfc_z)


class RaggedAlias:
    """Vectorised categorical draws with a different sparse table for each key."""
    def __init__(self, tables, fallback):
        n = max(tables, default=0) + 1
        self.offset = np.zeros(n, dtype=np.int64)
        self.size = np.zeros(n, dtype=np.int64)
        values, threshold, alias = [], [], []
        for key in range(n):
            v, w = tables.get(key, fallback)
            p = probabilities(w) * len(v)
            a = np.arange(len(v), dtype=np.int64)
            small, large = list(np.flatnonzero(p < 1)), list(np.flatnonzero(p >= 1))
            while small and large:
                s, l = small.pop(), large.pop()
                a[s] = l
                p[l] -= 1 - p[s]
                (small if p[l] < 1 else large).append(l)
            p[small + large] = 1
            self.offset[key], self.size[key] = len(values), len(v)
            values.extend(v); threshold.extend(p); alias.extend(a + self.offset[key])
        self.values = np.asarray(values)
        self.threshold = np.asarray(threshold)
        self.alias = np.asarray(alias, dtype=np.int64)

    def draw(self, keys, rng):
        return self.draw_uniform(keys,rng.random(len(keys)),rng.random(len(keys)))

    def draw_uniform(self, keys, u, v):
        keys = np.asarray(keys, dtype=np.int64)
        at = self.offset[keys] + (np.asarray(u) * self.size[keys]).astype(np.int64)
        at = np.where(np.asarray(v) < self.threshold[at], at, self.alias[at])
        return self.values[at]


class ConditionalAlias:
    """Sparse multi-feature keys, with an explicit fallback distribution."""
    def __init__(self,keys,tables,fallback):
        self.keys=np.asarray(sorted(keys),dtype=np.int64)
        dense={i:tables[int(k)] for i,k in enumerate(self.keys)}
        dense[len(self.keys)]=fallback
        self.sampler=RaggedAlias(dense,fallback)

    def draw(self,keys,rng):
        return self.draw_uniform(keys,rng.random(len(keys)),rng.random(len(keys)))

    def draw_uniform(self,keys,u,v):
        keys=np.asarray(keys,dtype=np.int64);at=np.searchsorted(self.keys,keys)
        safe=np.minimum(at,len(self.keys)-1)
        dense=np.where((at<len(self.keys))&(self.keys[safe]==keys),at,len(self.keys))
        return self.sampler.draw_uniform(dense,u,v)


def grouped_alias(frame, key, value, count, nkeys, fallback):
    tables = {int(k): (g[value].to_numpy(), g[count].to_numpy()) for k, g in frame.groupby(key)}
    tables[nkeys - 1] = tables.get(nkeys - 1, fallback)
    return RaggedAlias(tables, fallback)


def mix64(x):
    """Stable integer mixing, independent of Python hash randomisation."""
    x = np.asarray(x, dtype=np.uint64).copy()
    with np.errstate(over="ignore"):
        x ^= x >> np.uint64(30); x *= np.uint64(0xbf58476d1ce4e5b9)
        x ^= x >> np.uint64(27); x *= np.uint64(0x94d049bb133111eb)
        x ^= x >> np.uint64(31)
    return x


def _frame(con, sql):
    return con.execute(sql).df()


def prepare_source(source: Path, work: Path):
    """Persist compact observations locally; July is isolated from model fitting."""
    work.mkdir(parents=True, exist_ok=True)
    identity = fingerprint(source)
    db = work / "source_profiles.duckdb"
    identity_file = work / "source_identity.json"
    import duckdb
    con = duckdb.connect(str(db))
    con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
    con.execute(f"SET temp_directory={sql_literal(work / 'spill')}")
    if identity_file.exists():
        if json.loads(identity_file.read_text()) != identity:
            raise ValueError("The calibration cache belongs to a different source")
        return con, identity
    link = work / "official_source.csv"
    if link.is_symlink(): link.unlink()
    link.symlink_to(source.resolve())
    print("Reading the official source into a local calibration/validation cache", flush=True)
    csv = f"read_csv({sql_literal(link)}, types={{'EPOCH_SECONDS':'BIGINT','TOTAL_DURATION':'DOUBLE'}})"
    con.execute(f"""CREATE OR REPLACE TABLE pay AS SELECT
        EPOCH_SECONDS AS es, floor(EPOCH_SECONDS/86400)::INTEGER AS dy,
        (floor(EPOCH_SECONDS/86400)::INTEGER+3)%7 AS wd,
        floor(EPOCH_SECONDS/3600)::INTEGER%24 AS hr,
        coalesce(ANOMALY_TYPE,'') AS label, CURRENCY_CODE AS cur,
        USD_AMOUNT AS amt, log10(USD_AMOUNT) AS la,
        ORDERING_BIC8 AS ob, BENEFICIARY_BIC8 AS bb,
        replace(BIC8_PATH,';...','') AS route,
        PARTICIPANT_COUNT::INTEGER AS pc, TOTAL_DURATION AS dur,
        CONTINUITY_QFLAG AS flag, CURRENCY_CONVERSION_COUNT::INTEGER AS conv,
        TRANSACTION_TYPE_CODE AS ttype,
        ORDERING_TYPE='B' AS sb, BENEFICIARY_TYPE='B' AS rb,
        substr(ORDERING_BIC8,5,2) AS sc, substr(BENEFICIARY_BIC8,5,2) AS bc,
        coalesce(nullif(regexp_extract(BENEFICIARY_TOKENS,'<country_code:([A-Z]{{2}})>',1),''),
                 nullif(regexp_extract(BENEFICIARY_TOKENS,'<city:([A-Z]{{2}}):',1),''),
                 substr(BENEFICIARY_BIC8,5,2)) AS rc,
        md5_number_lower(ORDERING_ACCOUNT) AS sacct,
        md5_number_lower(BENEFICIARY_ACCOUNT) AS racct,
        contains(ORDERING_DETAILS,chr(10)||'1/') AS sfmt,
        contains(BENEFICIARY_DETAILS,chr(10)||'1/') AS rfmt,
        length(ORDERING_DETAILS) AS sdlen, length(BENEFICIARY_DETAILS) AS rdlen
        FROM {csv}""")
    con.execute(f"CREATE OR REPLACE VIEW train AS SELECT * FROM pay WHERE es<{CUT}")
    con.execute(f"CREATE OR REPLACE VIEW july AS SELECT * FROM pay WHERE es>={CUT}")
    con.execute("CHECKPOINT")
    identity_file.write_text(json.dumps(identity, indent=2)+"\n")
    return con, identity


def fit_model(con, identity):
    """Fit aggregate mechanisms. Every query below uses the training view only."""
    print("Fitting pre-July bank universe, flows and timing", flush=True)
    con.execute("""CREATE OR REPLACE TABLE banks AS SELECT code,
        (row_number() OVER(ORDER BY code)-1)::INTEGER AS id FROM
        (SELECT unnest(string_split(route,';')) AS code FROM train UNION SELECT ob FROM train UNION SELECT bb FROM train)""")
    banks = _frame(con, "SELECT * FROM banks ORDER BY id")
    nb = len(banks)
    countries = sorted(set(banks.code.str[4:6])); ci = {x:i for i,x in enumerate(countries)}
    bank_country = banks.code.str[4:6].map(ci).to_numpy(dtype=np.int32)
    con.execute("""CREATE OR REPLACE TABLE routes_pre AS SELECT *,string_split(route,';') AS nodes,
        split_part(route,';',1) AS fb,right(route,8) AS lb FROM train WHERE label=''""")
    first = _frame(con, "SELECT b.id,count(*) AS n FROM routes_pre p JOIN banks b ON p.fb=b.code GROUP BY b.id ORDER BY b.id")
    endpoints=_frame(con,"SELECT a.id AS a,b.id AS b,pc,count(*) AS n FROM routes_pre p JOIN banks a ON fb=a.code JOIN banks b ON lb=b.code GROUP BY a.id,b.id,pc")
    edges = _frame(con, """SELECT a.id AS a,b.id AS b,count(*) AS n FROM routes_pre p,
        UNNEST(range(1,len(p.nodes))) i(pos),banks a,banks b
        WHERE a.code=p.nodes[i.pos] AND b.code=p.nodes[i.pos+1] GROUP BY a.id,b.id""")
    transitions = grouped_alias(edges,"a","b","n",nb,(first.id.to_numpy(),first.n.to_numpy()))
    lengths = _frame(con, "SELECT b.id,pc,count(*) AS n FROM routes_pre p JOIN banks b ON p.fb=b.code GROUP BY b.id,pc")
    overall_lengths = lengths.groupby('pc').n.sum()
    length_alias = grouped_alias(lengths,"id","pc","n",nb,(overall_lengths.index.to_numpy(),overall_lengths.to_numpy()))
    cur = _frame(con, "SELECT substr(fb,5,2) AS c,cur,count(*) AS n FROM routes_pre GROUP BY ALL")
    currency_names = sorted(cur.cur.unique()); cui = {x:i for i,x in enumerate(currency_names)}
    cur=cur.assign(key=cur.c.map(ci),value=cur.cur.map(cui))
    cur_total = cur.groupby('value').n.sum()
    currency_alias = grouped_alias(cur,"key","value","n",len(ci),(cur_total.index.to_numpy(),cur_total.to_numpy()))
    # Types and receiver residence are empirical conditionals; identities are new.
    roles = _frame(con, "SELECT substr(fb,5,2) AS c,sb,rb,count(*) AS n FROM routes_pre GROUP BY ALL")
    roles=roles.assign(key=roles.c.map(ci),value=roles.sb.astype(int)*2+roles.rb.astype(int))
    role_total=roles.groupby('value').n.sum()
    role_alias=grouped_alias(roles,"key","value","n",len(ci),(role_total.index.to_numpy(),role_total.to_numpy()))
    residence=_frame(con,"SELECT bc,rc,count(*) AS n FROM train WHERE label='' GROUP BY ALL")
    # Residence codes outside bank countries are included as separate categories.
    residence_names=sorted(set(residence.rc));rci={x:i for i,x in enumerate(residence_names)}
    residence=residence.assign(key=residence.bc.map(ci),value=residence.rc.map(rci))
    rt=residence.groupby('value').n.sum()
    residence_alias=grouped_alias(residence,"key","value","n",len(ci),(rt.index.to_numpy(),rt.to_numpy()))
    joint_residence=_frame(con,"SELECT sc,bc,rc,count(*) AS n FROM train WHERE label='' GROUP BY ALL")
    joint_residence=joint_residence.assign(key=joint_residence.sc.map(ci)*len(ci)+joint_residence.bc.map(ci),value=joint_residence.rc.map(rci))
    tables={int(k):(g.value.to_numpy(),g.n.to_numpy()) for k,g in joint_residence.groupby('key')}
    joint_residence_alias=ConditionalAlias(tables,tables,(rt.index.to_numpy(),rt.to_numpy()))
    clock=_frame(con,"SELECT sc,hr,count(*) AS n FROM train WHERE label='' GROUP BY ALL")
    clock=clock.assign(key=clock.sc.map(ci))
    ht=clock.groupby('hr').n.sum()
    hour_alias=grouped_alias(clock,"key","hr","n",len(ci),(ht.index.to_numpy(),ht.to_numpy()))
    daily=_frame(con,"SELECT dy,wd,count(*) AS n FROM train GROUP BY ALL ORDER BY dy")
    # Complete weeks avoid calibrating a weekday on partial boundary weeks.
    daily=daily.assign(week=(daily.dy+3)//7)
    complete=daily[daily.groupby('week').dy.transform('size')==7]
    weekday=complete.groupby('wd').n.mean().reindex(range(7)).to_numpy()
    omissions=con.execute("SELECT avg((NOT contains(route,ob))::INT),avg((NOT contains(route,bb))::INT) FROM routes_pre").fetchone()
    # Original flag supplies the probability that any gap was hidden; fit Bernoulli
    # per-gap probability by maximum likelihood across lengths.
    flags=_frame(con,"SELECT pc,count(*) AS n,sum((flag='N')::INT) AS hidden FROM routes_pre GROUP BY pc")
    from scipy.optimize import minimize_scalar
    def hidden_nll(p):
        q=np.clip(1-(1-p)**(flags.pc.to_numpy()-1),1e-12,1-1e-12)
        return -float((flags.hidden*np.log(q)+(flags.n-flags.hidden)*np.log1p(-q)).sum())
    gap_prob=float(minimize_scalar(hidden_nll,bounds=(1e-8,.5),method='bounded').x)
    pairtypes=_frame(con,"SELECT a.id AS a,b.id AS b,min(ttype)='Covered' AS covered FROM routes_pre p JOIN banks a ON fb=a.code JOIN banks b ON lb=b.code WHERE pc>=3 GROUP BY a.id,b.id")
    pcovered=float(con.execute("SELECT avg((ttype='Covered')::INT) FROM routes_pre WHERE pc>=3").fetchone()[0])
    zero=_frame(con,"SELECT substr(fb,5,2) AS a,substr(lb,5,2) AS b,max(conv) AS hi FROM routes_pre WHERE pc=2 AND flag<>'N' GROUP BY ALL")
    parent=list(range(len(ci)))
    def find(k):
        while parent[k]!=k: parent[k]=parent[parent[k]];k=parent[k]
        return k
    for a,b in zero.loc[zero.hi==0,['a','b']].itertuples(index=False): parent[find(ci[a])]=find(ci[b])
    zones=np.array([find(k) for k in range(len(ci))])

    print("Fitting recovered duration and amount mechanisms",flush=True)
    two=_frame(con,"SELECT a.id AS a,b.id AS b,dur FROM routes_pre p JOIN banks a ON fb=a.code JOIN banks b ON lb=b.code WHERE pc=2")
    a,b,d=two.a.to_numpy(),two.b.to_numpy(),two.dur.to_numpy();who=np.r_[a,b]
    t=np.zeros(nb);st=pd.Series(np.r_[d,d]/2).groupby(who).median();t[st.index]=st
    for _ in range(40):
        v=pd.Series(np.r_[d-t[b],d-t[a]]).groupby(who).median();nxt=t.copy();nxt[v.index]=np.maximum(v,0);t=(t+nxt)/2
    counts=np.bincount(who,minlength=nb);known=counts>=20
    global_time=float(np.median(t[known]))
    t[~known]=[np.median(t[known & (bank_country==c)]) if np.any(known & (bank_country==c)) else global_time for c in bank_country[~known]]
    pair=pd.DataFrame({'key':a.astype(np.int64)*nb+b,'res':d-t[a]-t[b]})
    pr=pair.groupby('key').res.agg(['median','count']);pr=pr[pr['count']>=5]
    delays=np.maximum(pr['median'].to_numpy(),0);delays[delays<30]=0
    delayed=delays[delays>0]
    noise=d-t[a]-t[b]-pair.key.map(pd.Series(delays,index=pr.index)).fillna(0).to_numpy()
    noise=np.quantile(noise,np.linspace(.001,.999,999))
    correction=5.15968  # R015 fitted correction; recalculated below on training triples.
    triples=_frame(con,"SELECT a.id AS a,m.id AS m,b.id AS b,dur FROM routes_pre p JOIN banks a ON fb=a.code JOIN banks m ON p.nodes[2]=m.code JOIN banks b ON lb=b.code WHERE pc=3")
    if len(triples):
        mid=pd.DataFrame({'id':triples.m,'v':triples.dur.to_numpy()-t[triples.a]-t[triples.b]}).groupby('id').v.agg(['median','count'])
        mid=mid[(mid['count']>=20)&known[mid.index]]
        correction=float(np.median(t[mid.index]-mid['median']))
    cells=_frame(con,"SELECT sc,sb,rb,count(*) AS n,median(la) AS m FROM train WHERE label='' GROUP BY ALL HAVING count(*)>=300")
    fitted=sorted(cells.sc.unique());pos={x:i for i,x in enumerate(fitted)}
    x=np.zeros((len(cells),2+len(fitted)));x[:,0]=cells.sb;x[:,1]=cells.rb;x[np.arange(len(cells)),2+cells.sc.map(pos)]=1
    weight=np.sqrt(cells.n.to_numpy());beta=np.linalg.lstsq(x*weight[:,None],cells.m.to_numpy()*weight,rcond=None)[0]
    levels={c:float(v) for c,v in zip(fitted,beta[2:])};fallback_level=float(np.average(cells.m,weights=cells.n))
    lv=pd.DataFrame({'sc':fitted,'lv':beta[2:]});con.register('gen_levels',lv)
    con.execute(f"CREATE OR REPLACE TEMP VIEW amount_errors AS SELECT p.*,l.lv+{beta[0]}*sb::INT+{beta[1]}*rb::INT AS expected,la-(l.lv+{beta[0]}*sb::INT+{beta[1]}*rb::INT) AS e FROM train p JOIN gen_levels l USING(sc)")
    mu=_frame(con,"SELECT b.id,avg(e) AS mu FROM amount_errors p JOIN banks b ON p.ob=b.code WHERE label='' GROUP BY b.id HAVING count(*)>=100")
    bank_mu=np.zeros(nb);bank_mu[mu.id]=mu.mu
    con.register('gen_mu',mu)
    spread=float(con.execute("SELECT stddev(e-coalesce(m.mu,0)) FROM amount_errors p JOIN banks b ON p.ob=b.code LEFT JOIN gen_mu m USING(id) WHERE label=''").fetchone()[0])
    usd=_frame(con,"SELECT amt FROM train WHERE label='' AND cur='USD'").amt.to_numpy()
    digits=np.char.rstrip(np.rint(usd*100).astype(np.int64).astype(str),'0')
    nice={'1':1.,'2':2.,'25':2.5,'3':3.,'4':4.,'5':5.,'6':6.,'7':7.,'75':7.5,'8':8.,'9':9.}
    shares={k:float(np.mean(digits==k)) for k in nice};rest=[k for k in nice if k not in ('1','5')]
    p15=shares['1']+shares['5'];prest=sum(shares[k] for k in rest)
    amount={'sender_factor_log10':float(beta[0]),'receiver_factor_log10':float(beta[1]),'spread_log10':spread,
            'p15':p15,'prest':prest,'pwhole':max(0,float(np.mean(np.rint(usd*100)%100==0))-p15-prest),
            'other_digits':np.array([nice[k] for k in rest]),'other_weights':probabilities([shares[k] for k in rest])}
    # Estimate mantissas from training amounts only, then use currency-level
    # medians for new dates. Daily FX dynamics are an explicit approximation.
    from notebook_support import infer_rates
    # infer_rates expects a table named pay and a hashed account parity column;
    # use a separate in-memory connection containing only training observations.
    import duckdb
    ratecon=duckdb.connect();ratecon.execute("SET threads=4")
    rinput=_frame(con,"SELECT cur,dy,amt,la,label,sacct FROM train")
    ratecon.register('rate_training',rinput);ratecon.execute('CREATE VIEW pay AS SELECT * FROM rate_training')
    rates=infer_rates(ratecon);ratecon.close();del rinput
    ratemed=rates.groupby('cur').rate.median().to_dict();ratemed['USD']=1.
    rate_array=np.array([ratemed.get(c,1.) for c in currency_names])
    print("Fitting account reuse and anomaly injection parameters",flush=True)
    slot_frames=[]
    for role,acc,bank,typ in [('sender','sacct','ob','sb'),('receiver','racct','bb','rb')]:
        accs=_frame(con,f"SELECT b.id,{typ} AS business,count(DISTINCT {acc}) AS slots,count(*) AS n FROM train p JOIN banks b ON p.{bank}=b.code WHERE label='' GROUP BY b.id,{typ}")
        slot_frames.append(accs.assign(role=role))
    slots={}
    for f in slot_frames:
        for row in f.itertuples(index=False): slots[(row.role,int(row.id),bool(row.business))]=int(row.slots)
    receiver_slots=_frame(con,"SELECT b.id,rb,rc,count(DISTINCT racct) AS slots FROM train p JOIN banks b ON bb=b.code WHERE label='' GROUP BY b.id,rb,rc")
    receiver_slots=receiver_slots.assign(key=receiver_slots.id.astype(np.int64)*2*len(rci)+receiver_slots.rb.astype(int)*len(rci)+receiver_slots.rc.map(rci))
    receiver_slots=receiver_slots.sort_values('key')
    labels=_frame(con,'SELECT label,count(*) AS n FROM train GROUP BY label')
    label_rates={r.label:int(r.n)/int(labels.n.sum()) for r in labels.itertuples()}
    def sizes(label):
        return _frame(con,f"SELECT n,count(*) AS groups FROM (SELECT sacct,racct,count(*) AS n FROM train WHERE label={sql_literal(label)} GROUP BY sacct,racct) GROUP BY n ORDER BY n")
    dup=sizes('DUPLICATE_PAYMENT');rom=sizes('ROMANCE_SCAM')
    hist_edges=np.linspace(-12,12,2401);ordinary=_frame(con,"SELECT e FROM amount_errors WHERE label=''").e.to_numpy()
    typos=_frame(con,"SELECT e FROM amount_errors WHERE label='FAT_FINGER_MISTAKE'").e.to_numpy()
    density=np.histogram(ordinary,bins=hist_edges,density=True)[0];centers=(hist_edges[:-1]+hist_edges[1:])/2;ks=np.arange(-4,7);w=np.ones(len(ks))/len(ks)
    lik=np.array([np.interp(typos-k,centers,density,left=0,right=0)+1e-12 for k in ks])
    for _ in range(500):
        weighted=lik*w[:,None];w=(weighted/weighted.sum(0)).mean(1)
    kindrate=_frame(con,"SELECT avg(sfmt::INT) AS s,avg(rfmt::INT) AS r FROM train").iloc[0]
    model=dict(version=VERSION,source_sha256=identity['sha256'],train_cut=CUT,train_rows=int(labels.n.sum()),
        nb=nb,countries=countries,bank_country=bank_country,currency_names=currency_names,
        first_values=first.id.to_numpy(),first_p=probabilities(first.n),transitions=transitions,lengths=length_alias,
        endpoint_a=endpoints.a.to_numpy(),endpoint_b=endpoints.b.to_numpy(),endpoint_pc=endpoints.pc.to_numpy(),endpoint_p=probabilities(endpoints.n),
        currency=currency_alias,roles=role_alias,residence=residence_alias,residence_names=residence_names,
        joint_residence=joint_residence_alias,receiver_slot_keys=receiver_slots.key.to_numpy(),receiver_slot_values=receiver_slots.slots.to_numpy(),
        hour=hour_alias,weekday=weekday,omissions=tuple(map(float,omissions)),gap_prob=gap_prob,
        pair_type_keys=(pairtypes.a.to_numpy(dtype=np.int64)*nb+pairtypes.b).to_numpy(),pair_type_values=pairtypes.covered.to_numpy(),pcovered=pcovered,zones=zones,
        bank_time=t,pair_delay_keys=pr.index.to_numpy(dtype=np.int64),pair_delay_values=delays,
        delay_probability=float(np.mean(delays>0)),delay_values=delayed,noise=noise,correction=correction,
        levels=np.array([levels.get(c,fallback_level) for c in countries]),bank_mu=bank_mu,amount=amount,rates=rate_array,
        slots=slots,label_rates=label_rates,duplicate_sizes=dup.n.to_numpy(),duplicate_size_p=probabilities(dup.groups),
        romance_sizes=rom.n.to_numpy(),romance_size_p=probabilities(rom.groups),typo_k=ks,typo_p=probabilities(w),
        structured_probability=(float(kindrate.s),float(kindrate.r)),
        source_start=int(con.execute('SELECT min(es) FROM train').fetchone()[0]),
        source_schema=COLUMNS)
    # Sort sparse lookups so generation uses vectorised search, not source rows.
    order=np.argsort(model['pair_type_keys']);model['pair_type_keys']=model['pair_type_keys'][order];model['pair_type_values']=model['pair_type_values'][order]
    return model


def save_model(model, path):
    path.mkdir(parents=True,exist_ok=True)
    model.setdefault('fit_code_sha256',hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (path/'model.pkl').write_bytes(pickle.dumps(model,protocol=5))
    summary={'version':model['version'],'source_sha256':model['source_sha256'],'train_rows':model['train_rows'],
             'train_end_exclusive_utc':'2023-07-01','banks':model['nb'],
             'countries':len(model['countries']),'schema_columns':len(COLUMNS),
             'fit_code_sha256':model['fit_code_sha256'],
             'currency_zone_by_country':{c:int(z) for c,z in zip(model['countries'],model['zones'])},
             'generation_requires_source_rows':False,
             'limitations':['July was previously explored; this is not a blind discovery test.',
               'Endpoint/length joint frequencies and intermediate Markov walks approximate routing; the routing algorithm is not recovered.',
               'Account reuse, victim selection and recall injection are approximations.',
               'FX uses pre-July currency medians, not observed July rates.',
               'Faker text and its template probabilities are approximations; original dictionaries and renderer remain unknown.',
               'A complete generated schema is not evidence that every business mechanism has been recovered.']}
    if 'activity_moment_fits' in model:
        summary['activity_fit_code_sha256']=model.get('activity_fit_code_sha256')
        summary['format_fit_code_sha256']=model.get('format_fit_code_sha256')
        summary['activity_moment_fits']=model['activity_moment_fits']
        summary['payee_preference_fit']=model['payee_preference_fit']
        summary['scam_activity_fit']=model['scam_activity_fit']
        summary['format_fit_summary']=model['format_fit_summary']
        summary['limitations'][2]='Activity weights, recurring-payee preference and scam-receiver event reuse are fitted approximations; victim selection and recall remain unresolved.'
        summary['limitations'][4]='Masked account templates and record-level IBAN presentation are fitted; Faker dictionaries and the complete text renderer remain unknown.'
    if 'global_sender' in model:
        summary['population_fit_code_sha256']=model['population_fit_code_sha256']
        summary['global_actor_fits']={side:{**model['global_'+side]['fit'],
            'sampling_tail_probability':model['global_'+side].get('sampling_tail_probability',model['global_'+side]['fit']['tail_probability'])} for side in ['sender','receiver']}
        summary['global_preference_fit']=model['global_preference_fit']
        summary['calendar_fit']={k:v for k,v in model['calendar_v3'].items() if k not in ['weekday_shape','weeks','levels','observed_days','predictive_levels']}
        summary['calendar_mode']=model.get('calendar_mode','weekly')
        summary['limitations'][2]='Global actor profiles, affiliations and recurring payees are fitted approximations; first observations are not account births. Recall-request reasons remain unobserved.'
        summary['limitations'].append('Historical weekly activity is fitted; future weekly intensity is simulated with uncertainty, not known future volume.')
    if 'route_v4_components' in model:
        summary['route_v4_components']=model['route_v4_components']
        summary['route_v4_sha256']=model['route_v4_sha256']
        summary['base_model_sha256']=model['base_model_sha256']
        summary['limitations'].append('V4 experiments use visible bank positions and inferred home currencies. Neither bank currency holdings nor banking relationships are observed.')
    if 'three_bank_fit' in model:
        summary['three_bank_fit']=model['three_bank_fit']
        summary['three_bank_joint_currency']=model['three_bank_joint_currency']
        summary['three_bank_parent_sha256']=model['three_bank_parent_sha256']
        summary['three_bank_known_delays_only']=model.get('three_bank_known_delays_only',False)
        summary['limitations'].append('V5 samples three-bank corridor counts; sparse contexts borrow from coarser routes and retain V4 support.')
        if summary['three_bank_known_delays_only']:
            summary['limitations'].append('Three-bank routes retain fitted pair delays and omit V4 inferred delays for unseen pairs. This is a separate duration experiment.')
        else:
            summary['limitations'].append('Duration parameters and rules are inherited unchanged.')
    if 'two_bank_currency_fit' in model:
        summary['two_bank_currency_fit']=model['two_bank_currency_fit']
        summary['two_bank_currency_parent_sha256']=model['two_bank_currency_parent_sha256']
        summary['limitations'].append('V6 changes unlabelled two-bank currency and its associated USD amount. Routes and duration are inherited.')
    if 'city_layout_fit' in model:
        summary['city_layout_fit']=model['city_layout_fit']
    if 'affiliation_fit' in model:
        summary['affiliation_fit']=model['affiliation_fit']
    if 'identity_fit' in model:
        summary['identity_fit']=model['identity_fit']
    if 'bounded_fit' in model:
        summary['bounded_fit']=model['bounded_fit']
    if 'additive_fit' in model:
        summary['additive_fit']=model['additive_fit']
    if 'supported_fit' in model:
        summary['supported_fit']=model['supported_fit']
    if 'v7_fit' in model:
        summary['v7_fit']=model['v7_fit']
        summary['limitations'][3]='V7 unlabelled payments use supported historical daily mantissas, a currency median fallback and simulated future weeks.'
        summary['limitations'].append('V7 uses pre-period distribution calibration. Close marginal timing does not identify bank delays.')
    if 'v10_fit' in model:
        summary['v10_fit'] = model['v10_fit']
    if 'v9_fit' in model:
        summary['v9_fit']=model['v9_fit']
        summary['limitations'].append('V9 approximates prior unlabelled sender activity for CEO and romance scams at cohort level. Individual victim selection is unresolved.')
    if 'v8_fit' in model:
        summary['v8_fit']=model['v8_fit']
        summary['limitations'].append('V8 gives each week a round target (R022). The weeks after the one that crosses 1 July share what the file size leaves in equal round targets; which round total each of them gets is not recovered. Scam payments on routes of three or more banks keep a Covered receiver less often.')
    (path/'model_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def sparse_lookup(keys, values, requested, default):
    """Lookup without assuming every newly generated pair occurred in training."""
    at=np.searchsorted(keys,requested)
    safe=np.minimum(at,len(keys)-1)
    return np.where((at<len(keys)) & (keys[safe]==requested),values[safe],default)


class PaymentGenerator:
    """Generate every output column from a frozen model and a seed, without CSV access."""
    def __init__(self,model,seed,rows,window_total=None,init_text=True):
        from faker import Faker
        import unicodedata
        self.bank_network=None
        if model.get('bank_network_version',0)>=2:
            # Final round: bank pairs are stored packed and expanded here; a rule draws the pairs that are not stored.
            from bank_network import BankNetwork
            self.bank_network=BankNetwork(model,seed);model=self.bank_network.model
        self.m=model;self.seed=seed;self.rows=rows;self.rng=np.random.default_rng(seed);self.sender_rng=np.random.default_rng(seed+88001);self.recv_rng=np.random.default_rng(seed+88002)
        self.row_rid_overrides=None
        self.route_schedule = self.bank_network.draw_route_indices(rows, self.rng) if self.bank_network is not None else None
        self.start=model['source_start'];self.end=int(model.get('source_end',1690848000))  # exact end of calendar window.
        self.days=np.arange(self.start//86400,(self.end-1)//86400+1)
        daymass=model['weekday'][(self.days+3)%7].copy()
        daymass[0]*=(86400-self.start%86400)/86400
        self.day_p=probabilities(daymass)
        if 'v7_rates' in model:
            from payment_fidelity import simulated_rates
            self.daily_fx=simulated_rates(model['v7_rates'],len(self.days),seed)
        self.calendar_levels=None
        if 'calendar_v3' in model and model.get('calendar_mode','weekly')=='weekly':
            from population_refinements import calendar_probabilities
            self.day_p,self.calendar_levels=calendar_probabilities(model['calendar_v3'],self.days,self.start,seed)
        self.v8_calendar=None
        if 'v8_weeks' in model:
            # V8 (R022): observed earlier days, then weekly round targets.
            from weekly_targets_and_scam_routes import week_day_weights
            self.day_p,self.v8_calendar=week_day_weights(model,self.days,model['v7_history'],model['v7_fit']['cutoff']//86400,seed,window_total,rows)
        elif 'v7_history' in model:
            from payment_fidelity import calendar_weights
            self.day_p=calendar_weights(model['v7_history'],self.days,model['v7_fit']['cutoff']//86400,self.day_p,window_total)
        elif window_total is not None:
            raise ValueError('Supplied-window calendar requires a V7 model')
        if 'day_counts' in model:
            # Final round: the file's own daily volumes for all 93 days replace the calendar fitted before July.
            if len(model['day_counts']) != len(self.days): raise ValueError('day_counts must cover every calendar day')
            self.day_p = probabilities(np.asarray(model['day_counts'], dtype=np.float64)); self.v8_calendar = None
        if 'affiliation_fit' in model:
            self.seen_secondary=set()
            self.top_receiver_slots=model['top_receiver_transfer'][1]
            self.affiliations_requested=self.affiliations_placed=0
        self.endpoint_p = probabilities(model['endpoint_p']) if model.get('compact_fit') else model.get('endpoint_p')
        self.day_cdf_by_country = None
        if model.get('country_weekday_calendar') and 'weekday_hours' in model:
            wh = np.asarray(model['weekday_hours'], dtype=np.float64)
            nc = len(model['countries'])
            if self.bank_network is not None and self.bank_network.share > 0.0:
                p_c_listed = np.bincount(model['bank_country'][model['endpoint_a']], weights=self.endpoint_p, minlength=nc).astype(np.float64)
                rule_sent = np.asarray(model['bank_network']['rule']['sent'], dtype=np.float64)
                p_c_unlisted = np.bincount(model['bank_country'], weights=rule_sent / max(rule_sent.sum(), 1.0), minlength=nc).astype(np.float64)
                p_c = (1.0 - self.bank_network.share) * p_c_listed + self.bank_network.share * p_c_unlisted
            elif 'endpoint_p' in model and self.endpoint_p is not None:
                p_c = np.bincount(model['bank_country'][model['endpoint_a']], weights=self.endpoint_p, minlength=nc).astype(np.float64)
            else:
                p_c = np.bincount(model['bank_country'][model['first_values']], weights=model['first_p'], minlength=nc).astype(np.float64)
            p_c = p_c / max(p_c.sum(), 1e-15)
            day_wd = (self.days + 3) % 7
            p_wd = np.bincount(day_wd, weights=self.day_p, minlength=7).astype(np.float64)
            p_wd = p_wd / max(p_wd.sum(), 1e-15)
            M = wh.sum(axis=2) + 4.0 * p_wd[None, :]
            active_c = p_c > 0.0
            M[~active_c] = 0.0
            for _ in range(30):
                row_sum = M.sum(axis=1, keepdims=True)
                M[active_c] *= p_c[active_c, None] / np.maximum(row_sum[active_c], 1e-15)
                col_sum = M.sum(axis=0, keepdims=True)
                active_w = p_wd > 0.0
                M[:, active_w] *= p_wd[None, active_w] / np.maximum(col_sum[:, active_w], 1e-15)
            p_w_given_c = np.tile(p_wd, (nc, 1))
            rs = M.sum(axis=1)
            valid = rs > 0.0
            p_w_given_c[valid] = M[valid] / rs[valid, None]
            day_within_wd = self.day_p / np.maximum(p_wd[day_wd], 1e-15)
            p_day_given_c = p_w_given_c[:, day_wd] * day_within_wd[None, :]
            p_day_given_c /= np.maximum(p_day_given_c.sum(axis=1, keepdims=True), 1e-15)
            self.day_cdf_by_country = np.cumsum(p_day_given_c, axis=1)
            self.day_cdf_by_country[:, -1] = 1.0
        if 'middle_weights' in model:
            self.middle_cdf = np.cumsum(probabilities(np.asarray(model['middle_weights'], dtype=np.float64)))
        self.endpoint_novelty = None
        if 'endpoint_novelty' in model:
            from endpoint_novelty import EndpointNovelty
            self.endpoint_novelty = EndpointNovelty(model, seed)
        self.scam_event_count=0
        self.party_text = None
        if init_text and 'party_text' in model:
            from party_text import PartyText
            self.party_text = PartyText(model['party_text'], seed)
        self.country=np.asarray(model['countries'],dtype=object)[model['bank_country']]
        def letters(i):
            out=''
            for _ in range(4):out=chr(65+i%26)+out;i//=26
            return out
        # A bijection gives fresh, unique eight-character codes, retaining country.
        self.codes=np.array([letters((i+seed*997)%(26**4))+c+'S0' for i,c in enumerate(self.country)],dtype=object)
        if 'bank_codes' in model:
            # Final round: the leaderboard compares bank codes with the Swift file, so the package carries its bank list.
            bc_raw = model['bank_codes']
            if isinstance(bc_raw, (bytes, bytearray)):
                bc_list = [bc_raw[i:i+8].decode('ascii') for i in range(0, len(bc_raw), 8)]
            else:
                bc_list = bc_raw
            if len(bc_list) != model['nb']: raise ValueError('bank_codes must name every bank')
            self.codes = np.asarray(bc_list, dtype=object)
        self.by_country=RaggedAlias({i:(np.flatnonzero(model['bank_country']==i),np.ones(np.sum(model['bank_country']==i))) for i in range(len(model['countries']))},([0],[1]))
        self.by_country_side = None
        if model.get('bank_popularity') and 'endpoint_p' in model and 'missing_customer_bank_weights' not in model:
            # Final package: when the named bank differs from the bank on the route, it is drawn by how busy each
            # bank of that country is on that side, not with equal chance (which named too many small banks).
            from endpoint_novelty import bank_mass
            self.by_country_side = {}
            for side in ('sender', 'receiver'):
                mass = bank_mass(model, side)
                self.by_country_side[side] = RaggedAlias(
                    {i: (np.flatnonzero(model['bank_country'] == i), mass[model['bank_country'] == i])
                     for i in range(len(model['countries'])) if (model['bank_country'] == i).any()}, ([0], [1]))
        self.missing_bank_cdf=None
        if 'missing_customer_bank_weights' in model:
            # Final round: in the Swift file a customer's bank that is missing from the route is drawn on its own, by
            # how often each bank is named so; only 4.8% of them share the first bank's country. The currency and the
            # hour still follow the first bank on the route, the amount and the account follow the customer's bank.
            self.missing_bank_cdf={side:np.cumsum(np.asarray(w,dtype=np.float64)/np.sum(w)) for side,w in model['missing_customer_bank_weights'].items()}
        self.romance_victims=None
        if 'romance_victim_countries' in model:
            # Final round: in the Swift file a romance-scam victim banks where the victims live (India 19% and China 17%
            # of series), not where ordinary senders bank. A victim's country is drawn from those shares, then a bank of
            # that country by how often it is a first bank.
            table=model['romance_victim_countries']
            fv=np.asarray(model['first_values']);fp=np.asarray(model['first_p'],dtype=np.float64)
            banks={}
            for country in np.asarray(table['countries']):
                own=model['bank_country'][fv]==country
                if own.any():banks[int(country)]=(fv[own],np.cumsum(fp[own]/fp[own].sum()))
            keep=[i for i,c in enumerate(table['countries']) if int(c) in banks]
            weights=np.asarray(table['series'],dtype=np.float64)[keep]
            self.romance_victims=(np.asarray(table['countries'])[keep].astype(np.int64),np.cumsum(weights/weights.sum()),banks)
        if 'romance_victim_banks' in model:
            # The same rule kept at the level of the bank: the victim's bank is drawn by how many series it has in the file.
            table=model['romance_victim_banks']
            weights=np.asarray(table['series'],dtype=np.float64)
            self.romance_victims=(None,np.cumsum(weights/weights.sum()),np.asarray(table['banks']).astype(np.int64))
        self.slots=np.ones((2,model['nb'],2),dtype=np.int64)
        for (role,b,business),count in model['slots'].items():self.slots[int(role=='receiver'),b,int(business)]=max(count,1)
        fake=Faker('en_US');fake.seed_instance(seed)
        def ascii_text(x):return unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().replace('\n',' ').strip()
        ntext=4096
        self.people=np.array([ascii_text(fake.name())[:66] for _ in range(ntext)],dtype=object)
        self.companies=np.array([ascii_text(fake.company())[:66] for _ in range(ntext)],dtype=object)
        self.addresses=np.array([ascii_text(fake.street_address())[:66] for _ in range(ntext)],dtype=object)
        self.cities=np.array([ascii_text(fake.city())[:27] for _ in range(ntext)],dtype=object)
        # Account pool identity, growth and recency are declared approximations.
        if 'city_layout_fit' in model:
            from party_city_fidelity import city_strings
            self.format_country_index={c:i for i,c in enumerate(model['format_countries'])}
            self.long_city_strings=city_strings(self.cities,seed)
        if 'v7_text' in model:
            from payment_fidelity import word_pools
            self.word_pools=word_pools(self)
        npool=max(32,round(rows*1200/10_000_000))
        fp64 = np.asarray(model['first_p'], dtype=np.float64); fp64 = fp64 / fp64.sum()
        self.pool_bank=self.rng.choice(model['first_values'],npool,p=fp64)
        self.pool_type=self.rng.random(npool)<.75
        self.pool_birth=np.linspace(self.start,self.end-1,npool).astype(np.int64)
        if 'scam_activity' in model:
            finite=int(np.max(model['scam_activity'].sampler.values))+1
            capacity=finite+max(1000,int(rows*.003))
            meta=model['scam_metadata'];draw=self.rng.choice(len(meta['p']),capacity,p=meta['p'])
            self.pool_bank=meta['bank'][draw]
            p_biz_pool = float(np.sum(meta['p'][meta['business']]))
            srng_t = np.random.default_rng(self.seed + 511223)
            # Keep exact s20 pool_bank / pool_residence while stratifying pool_type across the top active scam pools
            n_strat = min(capacity, 200)
            pt = meta['business'][draw].copy()
            k_biz = int(round(n_strat * p_biz_pool))
            top_t = np.zeros(n_strat, dtype=bool); top_t[:k_biz] = True
            srng_t.shuffle(top_t)
            pt[:n_strat] = top_t
            self.pool_type = pt
            self.pool_residence=meta['residence'][draw];self.pool_tail_next=finite
        self.acct_assigner = ({}, {}, {}, {}, {})
        self.core_rb_top = None
        self.core_rb_rem = None
        self.ro_p_rB = None
        self.ss_p0_mod = None
        self.ss_p0_keep = None
        if 'sender_structure' in model and 'p0' in model['sender_structure']:
            from scipy.special import ndtr, ndtri
            ss = model['sender_structure']
            nb = model['nb']
            k_scale = float(ss.get('K_scale', 1.0))
            K_mat = ss['K'].astype(np.float64) * k_scale
            sig_mat = ss['sigma'].astype(np.float64)
            p0_obs = np.asarray(ss['p0'], dtype=np.float64)
            with np.errstate(divide='ignore', invalid='ignore'):
                inv_k = np.minimum(1.0 / np.maximum(K_mat, 1.0), 1.0 - 1e-12)
                p0_mod = np.where(K_mat > 1.0, ndtr(ndtri(inv_k) + sig_mat), 1.0)
            p0_keep = np.where((p0_mod > 0.0) & (p0_obs < p0_mod), np.clip(p0_obs / np.maximum(p0_mod, 1e-12), 0.0, 1.0), 1.0)
            self.ss_p0_mod = p0_mod
            self.ss_p0_keep = p0_keep
        if 'unified_accounts' in model and 'sender_structure' in model and 'role_probability_by_bank' in model:
            from scipy.special import ndtr, ndtri
            ss = model['sender_structure']
            ua = model['unified_accounts']
            nb = model['nb']
            k_scale = float(ss.get('K_scale', 1.0))
            K_mat = ss['K'].astype(np.float64) * k_scale
            sig_mat = ss['sigma'].astype(np.float64)
            p_sB_arr = np.asarray(model['role_probability_by_bank']['sender'], dtype=np.float64)
            p_rB_arr = np.asarray(model['role_probability_by_bank']['receiver'], dtype=np.float64)
            p_core_arr = np.asarray(ua['p_core'], dtype=np.float64)
            top_k = 32
            core_top = np.zeros((nb, 2, top_k), dtype=bool)
            core_rem = np.empty(nb, dtype=np.float64)
            ro_p_rB = p_rB_arr.copy()
            r_idx = np.arange(top_k, dtype=np.float64)
            for b in range(nb):
                cands = []
                for ti in (0, 1):
                    K_val, sig_val = K_mat[b, ti], sig_mat[b, ti]
                    if K_val <= 0:
                        continue
                    w_type = p_sB_arr[b] if ti == 1 else (1.0 - p_sB_arr[b])
                    if w_type <= 0:
                        continue
                    hi_q = np.minimum((r_idx + 1.0) / K_val, 1.0 - 1e-12)
                    lo_q = np.minimum(r_idx / K_val, 1.0 - 1e-12)
                    c_hi = np.where((r_idx + 1.0) >= K_val, 1.0, ndtr(ndtri(hi_q) + sig_val))
                    c_lo = np.where(r_idx == 0, 0.0, np.where(r_idx >= K_val, 1.0, ndtr(ndtri(lo_q) + sig_val)))
                    probs = np.maximum(c_hi - c_lo, 0.0)
                    if self.ss_p0_keep is not None and K_val > 1.0 and self.ss_p0_keep[b, ti] < 1.0:
                        p0_m = float(self.ss_p0_mod[b, ti])
                        p0_t = p0_m * float(self.ss_p0_keep[b, ti])
                        scale_rest = (1.0 - p0_t) / max(1.0 - p0_m, 1e-12)
                        probs[0] = p0_t
                        probs[1:] *= scale_rest
                    probs *= w_type
                    for r in range(top_k):
                        if probs[r] > 0:
                            cands.append((probs[r], ti, r))
                cands.sort(reverse=True)
                rem_B = float(p_rB_arr[b])
                rem_C = 1.0 - rem_B
                act_B = 0.0
                top_sum = 0.0
                for w, ti, r in cands:
                    top_sum += w
                    if rem_B >= rem_C:
                        core_top[b, ti, r] = True
                        rem_B -= w
                        act_B += w
                    else:
                        core_top[b, ti, r] = False
                        rem_C -= w
                core_rem[b] = float(np.clip(rem_B / max(rem_B + rem_C, 1e-9), 0.0, 1.0))
                rem_w = max(1.0 - top_sum, 0.0)
                act_B += rem_w * core_rem[b]
                pc_b = float(p_core_arr[b])
                if 0.0 < pc_b < 0.999 and (K_mat[b, 0] > 0 or K_mat[b, 1] > 0):
                    ro_p_rB[b] = float(np.clip((p_rB_arr[b] - pc_b * act_B) / max(1.0 - pc_b, 1e-6), 0.0, 1.0))
            self.core_rb_top = core_top
            self.core_rb_rem = core_rem
            self.ro_p_rB = ro_p_rB
        self.rc_key = None
        self.rc_val = None
        self.rc_core_tx_share = None
        if (
            model.get('rank_coupled_accounts')
            and 'sender_structure' in model
            and 'receiver_structure' in model
            and 'role_probability_by_bank' in model
        ):
            from scipy.special import ndtr, ndtri
            ss = model['sender_structure']
            rs = model['receiver_structure']
            nb = model['nb']
            K_mat = np.asarray(ss['K'], dtype=np.int64)
            sig_mat = np.asarray(ss['sigma'], dtype=np.float64)
            p_sB_arr = np.asarray(model['role_probability_by_bank']['sender'], dtype=np.float64)
            p_rB_arr = np.asarray(model['role_probability_by_bank']['receiver'], dtype=np.float64)
            p1_mat = np.asarray(rs['p1'], dtype=np.float64)
            alp_mat = np.asarray(rs['alpha'], dtype=np.float64)
            c1_mat = np.exp(np.asarray(rs['log_c1'], dtype=np.float64)) * float(rs.get('c1_scale', 1.0))
            rc_keys, rc_vals = [], []
            rc_share = np.zeros(nb, dtype=np.float64)
            for b in range(nb):
                k0, k1 = int(K_mat[b, 0]), int(K_mat[b, 1])
                kt = k0 + k1
                if kt <= 0:
                    continue
                s_w, s_id = [], []
                for ti, kv, pt in ((0, k0, 1.0 - p_sB_arr[b]), (1, k1, p_sB_arr[b])):
                    if kv <= 0:
                        continue
                    if pt <= 0.0:
                        s_w.append(np.zeros(kv, dtype=np.float64))
                    else:
                        idx = np.arange(kv, dtype=np.float64)
                        hi = np.minimum((idx + 1.0) / kv, 1.0 - 1e-12)
                        lo = np.minimum(idx / kv, 1.0 - 1e-12)
                        c_hi = np.where(idx + 1 >= kv, 1.0, ndtr(ndtri(hi) + sig_mat[b, ti]))
                        c_lo = np.where(idx == 0, 0.0, ndtr(ndtri(lo) + sig_mat[b, ti]))
                        s_w.append(pt * np.maximum(c_hi - c_lo, 0.0))
                    s_id.append(np.arange(kv, dtype=np.uint64) * np.uint64(2) + np.uint64(ti))
                sw = np.concatenate(s_w)
                sid_b = np.concatenate(s_id)
                s_order = sid_b[np.argsort(-sw, kind='stable')]

                r_w, r_id = [], []
                for ti, pt in ((0, 1.0 - p_rB_arr[b]), (1, p_rB_arr[b])):
                    if pt <= 0.0:
                        continue
                    w = np.empty(kt, dtype=np.float64)
                    p1v = p1_mat[b, ti]
                    av = max(float(alp_mat[b, ti]), 0.01)
                    c1v = max(float(c1_mat[b, ti]), 1e-6)
                    w[0] = pt * p1v
                    if kt > 1:
                        rr = np.arange(1, kt, dtype=np.float64)
                        s_lo = np.power((rr - 1.0 + c1v) / c1v, -av)
                        s_hi = np.power((rr + c1v) / c1v, -av)
                        w[1:] = pt * (1.0 - p1v) * np.maximum(s_lo - s_hi, 0.0)
                    r_w.append(w)
                    r_id.append(np.arange(kt, dtype=np.uint64) * np.uint64(2) + np.uint64(ti))
                if not r_w:
                    continue
                rw = np.concatenate(r_w)
                rid_b = np.concatenate(r_id)
                top_idx = np.argsort(-rw, kind='stable')[:kt]
                r_order = rid_b[top_idx]
                rc_share[b] = float(np.clip(rw[top_idx].sum(), 0.0, 0.999))
                n_map = min(len(r_order), len(s_order))
                b_hi = np.uint64(b) * np.uint64(2**32)
                r_codes = b_hi + (r_order[:n_map] & np.uint64(1)) * np.uint64(2**31) + (r_order[:n_map] >> np.uint64(1))
                s_codes = b_hi + (s_order[:n_map] & np.uint64(1)) * np.uint64(2**31) + (s_order[:n_map] >> np.uint64(1))
                rc_keys.append(r_codes)
                rc_vals.append(s_codes)
            if rc_keys:
                all_k = np.concatenate(rc_keys)
                all_v = np.concatenate(rc_vals)
                ord_k = np.argsort(all_k)
                self.rc_key = all_k[ord_k]
                self.rc_val = all_v[ord_k]
                self.rc_core_tx_share = rc_share

    def account_ids(self,banks,business,role,offset=0,sender_ids=None):
        n=len(banks);capacity=self.slots[role,banks,business.astype(int)]
        if role==0 and 'global_sender' in self.m:
            from population_refinements import sender_ids as global_sender_ids
            return global_sender_ids(self.m,banks,business,np.arange(offset,offset+n,dtype=np.uint64),self.seed)
        if 'sender_activity' in self.m:
            from generation_refinements import NEW_SLOT
            if role==0:
                key=banks.astype(np.int64)*2+business.astype(int)
                slots=self.m['sender_activity'].draw(key,self.rng)
                slots=np.where(slots<0,NEW_SLOT+offset+np.arange(n),slots).astype(np.uint64)
            else:slots=np.uint64(NEW_SLOT)+offset+np.arange(n,dtype=np.uint64)
        elif role==1 and 'receiver_structure' in self.m:
            slots=self.receiver_structure_slots(banks,business,sender_ids,offset=offset)
        elif role==0 and 'sender_structure' in self.m:
            slots=self.sender_structure_slots(banks,business,offset)
        elif role==1 and 'receiver_popularity' in self.m:
            slots=self.popular_slots(banks,business,capacity,self.m['receiver_popularity'])
        elif role==0 and 'sender_popularity' in self.m:
            slots=self.popular_slots(banks,business,capacity,self.m['sender_popularity'])
        else:slots=(self.rng.random(n)*capacity).astype(np.uint64)
        return banks.astype(np.uint64)*np.uint64(2**32)+business.astype(np.uint64)*np.uint64(2**31)+slots

    def _apply_p0_calibration(self, r, bi, ti, K, sigma, rng, strength=1.0):
        """Reduce over-predicted slot-0 mass to exact pre-July p0 and redistribute into slots 1..K-1."""
        if self.ss_p0_keep is None or strength <= 0.0:
            return r
        keep = self.ss_p0_keep[bi, ti]
        if strength < 1.0:
            keep = 1.0 - strength * (1.0 - keep)
        hit0 = np.flatnonzero((r == 0.0) & (keep < 1.0))
        if not len(hit0):
            return r
        rej = hit0[rng.random(len(hit0)) >= keep[hit0]]
        if len(rej):
            from scipy.special import ndtri
            p0_m = self.ss_p0_mod[bi[rej], ti[rej]]
            u_cond = np.clip(p0_m + rng.random(len(rej)) * (1.0 - p0_m), 1e-12, 1.0 - 1e-12)
            z_new = ndtri(u_cond)
            r_new = np.floor(K[rej] * _ndtr_approx(z_new - sigma[rej]))
            r = r.copy()
            r[rej] = np.maximum(1.0, r_new)
        return r

    def sender_structure_slots(self,banks,business,offset=0):
        """Per-(bank, type) finite size-biased LogNormal sender selection with optional singleton tail."""
        ss=self.m['sender_structure']
        bi=banks.astype(np.int64);ti=business.astype(np.int64)
        K=ss['K'][bi,ti].astype(np.float64)*float(ss.get('K_scale',1.0))
        sigma=ss['sigma'][bi,ti].astype(np.float64)
        z=self.sender_rng.standard_normal(len(banks))
        r=np.floor(K*_ndtr_approx(z-sigma))
        r=self._apply_p0_calibration(r,bi,ti,K,sigma,self.sender_rng,float(ss.get('ss_p0_strength',1.0)))
        has_tail='q_tail' in ss and bool(np.any(np.asarray(ss['q_tail'],dtype=np.float64)>0.0))
        max_slot=float((1<<28)-1 if has_tail else (1<<29)-1)
        slots=np.clip(r,0.0,np.minimum(K-1.0,max_slot)).astype(np.uint64)
        if has_tail:
            q_arr=np.asarray(ss['q_tail'],dtype=np.float64)
            q=q_arr[ti] if q_arr.ndim==1 else float(q_arr)
            is_tail=self.sender_rng.random(len(banks))<q
            tail_slots=np.uint64(1<<28)+np.uint64(offset)+np.arange(len(banks),dtype=np.uint64)
            slots=np.where(is_tail,tail_slots,slots)
        return slots

    def receiver_structure_slots(self,banks,business,sender_ids=None,offset=0):
        """Two-layer per-(bank, type) receiver selection: top-1 atom + shifted power-law tail + marginal-preserving repeat anchor."""
        rs=self.m['receiver_structure']
        n=len(banks);bi=banks.astype(np.int64);ti=business.astype(np.int64)
        p1=rs['p1'][bi,ti].astype(np.float64)
        alpha=rs['alpha'][bi,ti].astype(np.float64)
        c1=np.exp(rs['log_c1'][bi,ti].astype(np.float64))*float(rs.get('c1_scale',1.0))
        u,v=self.rng.random(n),self.rng.random(n)
        if sender_ids is not None and ('repeat_prob_whale' in rs or 'repeat_prob_tail' in rs):
            pw_cfg=rs.get('repeat_prob_whale',rs.get('repeat_prob',0.0))
            pt_cfg=rs.get('repeat_prob_tail',rs.get('repeat_prob',0.0))
            pw_arr=np.asarray(pw_cfg,dtype=np.float64);pt_arr=np.asarray(pt_cfg,dtype=np.float64)
            pw=pw_arr[ti] if pw_arr.ndim==1 else float(pw_arr)
            pt=pt_arr[ti] if pt_arr.ndim==1 else float(pt_arr)
            sid_u=np.asarray(sender_ids,dtype=np.uint64)+bi.astype(np.uint64)*np.uint64(1000003)+ti.astype(np.uint64)*np.uint64(7919)
            if np.any(pw_arr>0.0):
                rep_w=self.rng.random(n)<pw
                key_w=mix64(sid_u+np.uint64(self.seed+61001))
                u_rep=(key_w%np.uint64(2**32)).astype(np.float64)/2**32
                u=np.where(rep_w,u_rep,u)
            if np.any(pt_arr>0.0):
                rep_t=self.rng.random(n)<pt
                n_anc_t=int(rs.get('repeat_anchors_tail',rs.get('repeat_anchors',1)))
                anc_t=self.rng.integers(0,n_anc_t,n,dtype=np.uint64) if n_anc_t>1 else np.uint64(0)
                key_t=mix64(sid_u+anc_t*np.uint64(2654435761)+np.uint64(self.seed+61001))
                v_rep=(mix64(key_t+np.uint64(17))%np.uint64(2**32)).astype(np.float64)/2**32
                gamma_t=float(rs.get('repeat_tail_gamma',1.0))
                if gamma_t!=1.0:
                    v_rep=np.power(np.maximum(v_rep,1e-12),gamma_t)
                v=np.where(rep_t,v_rep,v)
        else:
            repeat_prob=float(rs.get('repeat_prob',0.0))
            if sender_ids is not None and repeat_prob>0.0:
                rep=self.rng.random(n)<repeat_prob
                n_anc=int(rs.get('repeat_anchors',1))
                anc=self.rng.integers(0,n_anc,n,dtype=np.uint64) if n_anc>1 else np.uint64(0)
                key=mix64(np.asarray(sender_ids,dtype=np.uint64)+bi.astype(np.uint64)*np.uint64(1000003)+ti.astype(np.uint64)*np.uint64(7919)+anc*np.uint64(2654435761)+np.uint64(self.seed+61001))
                u_rep=(key%np.uint64(2**32)).astype(np.float64)/2**32
                v_rep=(mix64(key+np.uint64(17))%np.uint64(2**32)).astype(np.float64)/2**32
                u=np.where(rep,u_rep,u);v=np.where(rep,v_rep,v)
        r_tail=np.floor(c1*np.power(np.maximum(v,1e-12),-1.0/alpha)-(c1-1.0))
        # Ordinary slots must remain strictly below NEW_SLOT (1 << 29) and POOL_SLOT (1 << 30).
        r_tail=np.clip(r_tail,1.0,float((1<<29)-1))
        return np.where(u<p1,0,r_tail).astype(np.uint64)

    def receiver_unified_slots(self,banks,rb,sender_ids=None,offset=0):
        """Unified bank account graph: dual-role core draws from sender universe + receiver-only shifted power-law tail."""
        ua=self.m['unified_accounts']
        ss=self.m['sender_structure']
        n=len(banks)
        bi=banks.astype(np.int64)
        p_core=np.asarray(ua['p_core'],dtype=np.float64)[bi]
        has_senders=(ss['K'][bi,0]>0)|(ss['K'][bi,1]>0)
        is_core=(self.recv_rng.random(n)<p_core)&has_senders
        rid_out=np.empty(n,dtype=np.uint64)
        rb_out=np.asarray(rb,dtype=bool).copy()
        idx_c=np.flatnonzero(is_core)
        if len(idx_c):
            bb_c=bi[idx_c]
            nc=len(idx_c)
            u_sb=self.recv_rng.random(nc)
            z=self.recv_rng.standard_normal(nc)
            p_rep_c=float(ua.get('repeat_prob_core',0.0))
            if sender_ids is not None and p_rep_c>0.0:
                rep=self.recv_rng.random(nc)<p_rep_c
                n_anc_c=int(ua.get('repeat_anchors_core',2))
                anc=self.recv_rng.integers(0,n_anc_c,nc,dtype=np.uint64) if n_anc_c>1 else np.uint64(0)
                sid_u=np.asarray(sender_ids,dtype=np.uint64)[idx_c]+bb_c.astype(np.uint64)*np.uint64(1000003)
                key_c=mix64(sid_u+anc*np.uint64(2654435761)+np.uint64(self.seed+61001))
                u1=np.clip((key_c%np.uint64(2**32)).astype(np.float64)/2**32,1e-12,1.0-1e-12)
                u2=((mix64(key_c+np.uint64(17))%np.uint64(2**32)).astype(np.float64)/2**32)
                z_rep=np.sqrt(-2.0*np.log(u1))*np.cos(2.0*np.pi*u2)
                u_sb_rep=((mix64(key_c+np.uint64(53))%np.uint64(2**32)).astype(np.float64)/2**32)
                z=np.where(rep,z_rep,z)
                u_sb=np.where(rep,u_sb_rep,u_sb)
            k0=ss['K'][bb_c,0].astype(np.float64)
            k1=ss['K'][bb_c,1].astype(np.float64)
            p_sB=self.m['role_probability_by_bank']['sender'][bb_c]
            sb_core=np.where(k0<=0,True,np.where(k1<=0,False,u_sb<p_sB))
            ti_c=sb_core.astype(np.int64)
            K=ss['K'][bb_c,ti_c].astype(np.float64)*float(ss.get('K_scale',1.0))
            sigma=ss['sigma'][bb_c,ti_c].astype(np.float64)
            r=np.floor(K*_ndtr_approx(z-sigma))
            r=self._apply_p0_calibration(r,bb_c,ti_c,K,sigma,self.recv_rng,float(ua.get('core_p0_strength',1.0)))
            max_slot=float((1<<28)-1)
            slot_core=np.clip(r,0.0,np.minimum(np.maximum(K-1.0,0.0),max_slot)).astype(np.uint64)
            rid_c=bb_c.astype(np.uint64)*np.uint64(2**32)+sb_core.astype(np.uint64)*np.uint64(2**31)+slot_core
            rid_out[idx_c]=rid_c
            # Deterministic receiver type per core account (rtype invariant: zero violations, stratified per bank).
            u_rb=(mix64(rid_c+np.uint64(self.seed+88103))%np.uint64(2**32)).astype(np.float64)/2**32
            if self.core_rb_top is not None:
                is_top=slot_core<np.uint64(32)
                rem_rb=u_rb<self.core_rb_rem[bb_c]
                top_rb=self.core_rb_top[bb_c,ti_c,np.minimum(slot_core,np.uint64(31)).astype(np.int64)]
                rb_out[idx_c]=np.where(is_top,top_rb,rem_rb)
            else:
                rb_out[idx_c]=u_rb<self.m['role_probability_by_bank']['receiver'][bb_c]
        idx_r=np.flatnonzero(~is_core)
        if len(idx_r):
            bb_r=bi[idx_r]
            if self.ro_p_rB is not None:
                rb_out[idx_r]=self.recv_rng.random(len(idx_r))<self.ro_p_rB[bb_r]
            ti_r=rb_out[idx_r].astype(np.int64)
            nr=len(idx_r)
            p1=np.clip(ua['ro_p1'][bb_r,ti_r].astype(np.float64)*float(ua.get('ro_p1_scale',1.0)),0.0,0.99)
            alpha=ua['ro_alpha'][bb_r,ti_r].astype(np.float64)*float(ua.get('ro_alpha_scale',1.0))
            c1=np.exp(ua['ro_log_c1'][bb_r,ti_r].astype(np.float64))*float(ua.get('ro_c1_scale',1.0))
            u,v=self.recv_rng.random(nr),self.recv_rng.random(nr)
            p_rep_r=float(ua.get('repeat_prob_ro',0.0))
            row_keys=mix64(np.uint64(self.seed+99371)+np.uint64(offset)+idx_r.astype(np.uint64))
            if sender_ids is not None and p_rep_r>0.0:
                rep_t=self.recv_rng.random(nr)<p_rep_r
                n_anc_r=int(ua.get('repeat_anchors_ro',2))
                anc_r=self.recv_rng.integers(0,n_anc_r,nr,dtype=np.uint64) if n_anc_r>1 else np.uint64(0)
                sid_u=(np.asarray(sender_ids,dtype=np.uint64)[idx_r]
                       +bb_r.astype(np.uint64)*np.uint64(1000003)
                       +ti_r.astype(np.uint64)*np.uint64(7919))
                key_t=mix64(sid_u+anc_r*np.uint64(2654435761)+np.uint64(self.seed+61001))
                u_rep=(key_t%np.uint64(2**32)).astype(np.float64)/2**32
                v_rep=(mix64(key_t+np.uint64(17))%np.uint64(2**32)).astype(np.float64)/2**32
                gamma_r=float(ua.get('repeat_gamma_ro',1.0))
                if gamma_r!=1.0:
                    v_rep=np.power(np.maximum(v_rep,1e-12),gamma_r)
                u=np.where(rep_t,u_rep,u)
                v=np.where(rep_t,v_rep,v)
                row_keys=np.where(rep_t,key_t,row_keys)
            inv_a=1.0/np.maximum(alpha,0.01)
            log_term=np.log(np.maximum(c1,1e-6))-inv_a*np.log(np.maximum(v,1e-12))
            ro_head=float(1<<27)
            over=log_term>np.log(ro_head)
            r_tail=np.where(over,ro_head,np.floor(np.exp(np.minimum(log_term,30.0))-(c1-1.0)))
            tail_over_slot=np.uint64(1<<27)+(row_keys&np.uint64((1<<27)-1))
            r_slot=np.where(over,tail_over_slot,np.clip(r_tail,1.0,ro_head-1.0).astype(np.uint64))
            ro_slot=np.where(u<p1,np.uint64(0),r_slot)
            rid_out[idx_r]=(bb_r.astype(np.uint64)*np.uint64(2**32)
                            +rb_out[idx_r].astype(np.uint64)*np.uint64(2**31)
                            +np.uint64(1<<28)+ro_slot)
        return rid_out,rb_out

    def popular_slots(self,banks,business,capacity,p):
        """Final package: a bank's receivers are a few regulars, drawn by rank, and many one-off accounts.

        A share q of payments goes to the bank's regulars. Their number grows with the bank's accounts
        (kappa * accounts ** g, varied from bank to bank), and rank r is drawn in proportion to r ** -s, with s
        also varied from bank to bank. The rest are spread evenly over the bank's accounts. In the Swift file 81%
        of receiver accounts in a million payments are paid once, while a bank's busiest receiver takes 18%.
        """
        n=len(banks);c=capacity.astype(np.float64)
        key=banks.astype(np.uint64)*np.uint64(2)+business.astype(np.uint64)
        h1=(mix64(key+np.uint64(self.seed+50021))%np.uint64(2**32)).astype(np.float64)/2**32
        h2=(mix64(key+np.uint64(self.seed+50033))%np.uint64(2**32)).astype(np.float64)/2**32
        h3=(mix64(key+np.uint64(self.seed+50047))%np.uint64(2**32)).astype(np.float64)/2**32
        normal=np.sqrt(-2*np.log(np.maximum(h2,1e-12)))*np.cos(2*np.pi*h3)
        # Final round: the share of regulars (qs) and the steepness of their ranks (ss) can change with the size of the
        # bank, on the logarithm of its accounts; without the two numbers every bank uses the same q and s.
        size=np.log(np.maximum(c,1))-5
        s=np.clip(p['s']+p['d']*(2*h1-1)+p.get('ss',0.0)*size,0.05,None)
        s=np.where(np.abs(s-1)<1e-6,1.000001,s)
        k=np.clip(np.ceil(p['kappa']*np.exp(p['sigma']*normal)*c**p['g']),1,c)
        u,v,w=self.rng.random(n),self.rng.random(n),self.rng.random(n)
        rank=np.clip(np.floor((((k+1)**(1-s)-1)*v+1)**(1/(1-s))),1,k)-1
        q=np.clip(p['q']+p.get('qs',0.0)*size,0.02,0.98)
        return np.where(u<q,rank,k+np.floor(c*w)).astype(np.uint64)

    def duration(self,path,pc):
        m=self.m;n=len(pc)
        dur=np.zeros(n)
        for j in range(path.shape[1]):
            live=j<pc;dur[live]+=m['bank_time'][path[live,j]]
        dur-=(pc-2)*m['correction']
        for j in range(1,path.shape[1]):
            live=j<pc;key=path[live,j-1].astype(np.int64)*m['nb']+path[live,j]
            hashed=mix64(key+self.seed)
            fallback=np.zeros(len(key))
            yes=(hashed%1_000_000)<m['delay_probability']*1_000_000
            if len(m['delay_values']):fallback[yes]=m['delay_values'][(hashed[yes]//1_000_000)%len(m['delay_values'])]
            if m.get('three_bank_known_delays_only'):
                fallback[pc[live]==3]=0
            dur[live]+=sparse_lookup(m['pair_delay_keys'],m['pair_delay_values'],key,fallback)
        dur+=self.rng.choice(m['noise'],n)
        return np.maximum(1,np.rint(dur)).astype(np.int64)

    def chunk(self,n,offset,skip_text=False):
        m,rng=self.m,self.rng
        if 'endpoint_p' in m:
            if self.route_schedule is not None:
                sched=self.route_schedule[offset:offset+n]
                unlisted_pos=np.flatnonzero(sched<0)
                route_draw=np.where(sched>=0,sched,0)
            else:
                route_draw=rng.choice(len(m['endpoint_p']),n,p=self.endpoint_p)
                unlisted_pos=None
            first=m['endpoint_a'][route_draw].astype(np.int32)
            target=m['endpoint_b'][route_draw].astype(np.int32)
            pc=m['endpoint_pc'][route_draw].astype(np.int32)
            catalogue_length=pc
            if 'route_rule' in m:
                # In the Swift file the number of banks does not depend on the end banks: after each bank another
                # one follows with the same probability, so the count is two plus a geometric number of banks.
                rule=m['route_rule']
                pc=np.minimum(1+rng.geometric(1-rule['further_bank_probability'],n),rule['most_banks']).astype(np.int32)
            if self.bank_network is not None:
                first,target=self.bank_network.unlisted_pairs(first,target,chosen=unlisted_pos)
            if self.endpoint_novelty is not None:
                # The new-pair step was fitted on catalogue entries of three or more banks and keeps that eligibility.
                novelty_length = catalogue_length if m.get('route_rule', {}).get('novelty_by_catalogue_length') else pc
                target = self.endpoint_novelty.replace(first, target, novelty_length)
        else:
            first=rng.choice(m['first_values'],n,p=m['first_p']).astype(np.int32)
            pc=m['lengths'].draw(first,rng).astype(np.int32);target=None
        width=int(pc.max())
        path=np.full((n,width),-1,dtype=np.int32);path[:,0]=first
        for j in range(1,width):
            live=j<pc
            if 'middle_weights' in m:
                # Each middle bank is drawn on its own by how busy the bank is as a middle bank in the Swift file,
                # whatever the banks before and after it.
                middle=np.flatnonzero(live&(j<pc-1))
                path[middle,j]=np.minimum(np.searchsorted(self.middle_cdf,rng.random(len(middle)),side='right'),m['nb']-1)
            elif 'middle_v4' in m:
                u,v=rng.random(live.sum()),rng.random(live.sum())
                middle=j<pc[live]-1
                previous=path[live,j-1]
                path[np.flatnonzero(live)[middle],j]=m['middle_v4'].draw_uniform(previous[middle],u[middle],v[middle])
            else:path[live,j]=m['transitions'].draw(path[live,j-1],rng)
        if target is not None:path[np.arange(n),pc-1]=target
        last=path[np.arange(n),pc-1]
        record_tags=np.arange(offset,offset+n,dtype=np.uint64)
        if 'three_bank_tables' in m:
            from three_bank_routes import draw_three_bank_routes
            triples=np.flatnonzero(pc==3)
            if len(triples):
                selected,middles,joint_currency=draw_three_bank_routes(m,first[triples],last[triples],record_tags[triples],self.seed)
                triples=triples[selected]
                path[triples,1]=middles
        ob=first.copy();bb=last.copy()
        for side,own,p in [('sender',ob,m['omissions'][0]),('receiver',bb,m['omissions'][1])]:
            omit=rng.random(n)<p
            if 'omission_'+side in m:own[omit]=m['omission_'+side].draw(own[omit],rng)
            elif self.missing_bank_cdf is not None:
                own[omit]=np.minimum(np.searchsorted(self.missing_bank_cdf[side],rng.random(int(omit.sum())),side='right'),m['nb']-1)
            elif self.by_country_side is not None:own[omit]=self.by_country_side[side].draw(m['bank_country'][own[omit]],rng)
            else:own[omit]=self.by_country.draw(m['bank_country'][own[omit]],rng)
        fc=m['bank_country'][first]
        roles=m['roles'].draw(fc,rng).astype(int);sb=roles//2==1;rb=roles%2==1
        if 'role_probability_by_bank' in m:
            sb=rng.random(n)<m['role_probability_by_bank']['sender'][ob]
            rb=rng.random(n)<m['role_probability_by_bank']['receiver'][bb]
        cur=m['currency'].draw(fc,rng).astype(np.int32)
        if 'currency_v4' in m:
            from route_refinements import draw_route_currency
            cur=draw_route_currency(m,fc,path,cur,record_tags,self.seed)
        if m.get('three_bank_joint_currency') and len(triples):
            cur[triples]=joint_currency
        hour_country=m['bank_country'][first] if self.missing_bank_cdf is not None else m['bank_country'][ob]
        if self.day_cdf_by_country is not None:
            u_day = rng.random(n)
            day_idx = (self.day_cdf_by_country[hour_country] <= u_day[:, None]).sum(axis=1).clip(max=len(self.days) - 1)
            dy = self.days[day_idx]
        else:
            dy=rng.choice(self.days,n,p=self.day_p)
        hour=m['hour'].draw(hour_country,rng)
        if 'weekday_hours' in m:
            from additive_fidelity import clock_hours
            hour=clock_hours(m,dy,hour_country,hour,record_tags,self.seed)
        if 'last_day_hour_p' in m:
            last_mask = (dy == self.days[-1])
            if np.any(last_mask):
                hour = hour.copy()
                ld_rng = np.random.default_rng(self.seed + 551007 + int(offset))
                hour[last_mask] = ld_rng.choice(24, int(last_mask.sum()), p=m['last_day_hour_p'])
        # A compact hour table stores uint16, but 19:00 already exceeds 65,535 seconds.
        es = dy * 86400 + hour.astype(np.int64) * 3600 + rng.integers(0, 3600, n)
        es=np.clip(es,self.start,self.end-1).astype(np.int64)
        sid=self.account_ids(ob,sb,0,offset)
        is_rc_dual=None
        if 'unified_accounts' in m and 'sender_activity' not in m and 'global_receiver' not in m:
            rid,rb=self.receiver_unified_slots(bb,rb,sender_ids=sid,offset=offset)
            raw_r_slot=None
        else:
            rid=self.account_ids(bb,rb,1,offset,sender_ids=sid)
            raw_r_slot=rid&np.uint64((1<<31)-1)
            if self.rc_key is not None:
                pos=np.minimum(np.searchsorted(self.rc_key,rid),len(self.rc_key)-1)
                is_rc_dual=(self.rc_key[pos]==rid)
                rid=np.where(is_rc_dual,self.rc_val[pos],rid)
        self.current_pool_index=np.full(n,-1,dtype=np.int64)
        expected=m['levels'][m['bank_country'][ob]]+m['amount']['sender_factor_log10']*sb+m['amount']['receiver_factor_log10']*rb+m['bank_mu'][ob]
        frame=pd.DataFrame({'expected':expected,'rate':m['rates'][cur],'cur':np.array(m['currency_names'])[cur]})
        amount_seed=int(rng.integers(0,2**32))
        _,amt=generate_amounts(frame,m['amount'],amount_seed)
        dur=self.duration(path,pc)
        hidden=rng.random((n,max(width-1,1)))<m['gap_prob']
        hidden &= np.arange(hidden.shape[1])[None,:] < (pc-1)[:,None]
        label=np.full(n,'',dtype=object)
        occupied=np.zeros(n,dtype=bool)
        def take(k):
            available=np.flatnonzero(~occupied)
            if k>len(available):return None
            ix=rng.choice(available,k,replace=False);occupied[ix]=True
            return ix
        def copy_core(ix):
            for array in [path,pc,ob,bb,sb,rb,cur,sid,rid,amt,dur,hidden,record_tags,self.current_pool_index]:array[ix]=array[ix[0]]
            if is_rc_dual is not None:is_rc_dual[ix]=is_rc_dual[ix[0]]
        for kind,sizes,p in [('DUPLICATE_PAYMENT',m['duplicate_sizes'],m['duplicate_size_p']),
                             ('ROMANCE_SCAM',m['romance_sizes'],m['romance_size_p'])]:
            groups=int(rng.poisson(n*m['label_rates'].get(kind,0)/np.dot(sizes,p)))
            for _ in range(groups):
                k=int(rng.choice(sizes,p=p));ix=take(k)
                if ix is None:continue
                base=ix[0]
                es[base]=min(es[base],self.end-7201)
                if kind=='ROMANCE_SCAM' and self.romance_victims is not None:
                    self.romance_victim_bank(base,path,ob,cur,es,record_tags)
                elif kind=='ROMANCE_SCAM' and 'romance_sender_country' in m:
                    rsc = m['romance_sender_country']
                    rom_rng = np.random.default_rng(np.random.SeedSequence([self.seed, int(record_tags[base]), 77101]))
                    vc = int(rom_rng.choice(rsc['country_idx'], p=rsc['p']))
                    sampler = self.by_country_side['sender'] if (self.by_country_side is not None and np.any(m['bank_country'] == vc) and vc < len(self.by_country_side['sender'].size)) else self.by_country
                    first_bank = int(sampler.draw(np.array([vc], dtype=np.int64), rom_rng)[0])
                    path[base, 0] = first_bank
                    ob[base] = first_bank
                    home_cur = int(m['currency_home_v4'][vc]) if 'currency_home_v4' in m else -1
                    if home_cur >= 0 and rom_rng.random() < float(rsc['home_currency_prob']):
                        cur[base] = home_cur
                    else:
                        cur[base] = int(m['currency'].draw(np.array([vc], dtype=np.int64), rom_rng)[0])
                if kind=='ROMANCE_SCAM':
                    sb[base]=False
                    victim_slot=(3*2**29 if 'sender_activity' in m else 2**30)+offset+base
                    sid[base]=np.uint64(ob[base])*np.uint64(2**32)+np.uint64(victim_slot)
                    self.assign_scam_receiver(base,path,pc,bb,rb,rid,es,kind)
                    if is_rc_dual is not None:is_rc_dual[base]=False
                    dur[base]=self.duration(path[base:base+1],pc[base:base+1])[0]
                    ob[base]=path[base,0];bb[base]=path[base,pc[base]-1]
                copy_core(ix);label[ix]=kind
                if kind=='DUPLICATE_PAYMENT':
                    es[ix]=es[base]+np.r_[0,np.sort(rng.integers(1,7200,k-1))]
                else:
                    gaps=np.minimum(rng.exponential(216,k-1).astype(int)+1,2200)
                    es[ix]=es[base]+np.r_[0,np.cumsum(gaps)]
                    expected0=m['levels'][m['bank_country'][ob[base]]]+m['amount']['receiver_factor_log10']*rb[base]
                    growth = 1.5 ** np.arange(k)
                    noise = np.exp(rng.normal(0, .25, k))
                    if 'v10_fit' in m:
                        from romance_first_payment import first_amount
                        opening = first_amount(m['v10_fit'], record_tags[base], self.seed)
                        amounts = opening * growth * (noise / noise[0])
                    else:
                        amounts = .44 * 10**expected0 * growth * noise
                    amt[ix] = np.maximum(.01, np.round(amounts, 2))
                if 'v7_event_gaps' in m:
                    from payment_fidelity import event_times
                    event_times(es,ix,kind,m,record_tags,self.seed,self.end)
        for kind in ['CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM','FAT_FINGER_MISTAKE','CUSTOMER_RECALL']:
            ix=take(int(rng.poisson(n*m['label_rates'].get(kind,0))))
            if ix is None:continue
            label[ix]=kind
            if kind=='FAT_FINGER_MISTAKE':
                if 'ff_amount_res_q' in m:
                    _ = rng.choice(m['typo_k'],len(ix),p=m['typo_p'])  # preserve rng stream
                    ff_q = np.asarray(m['ff_amount_res_q'], dtype=np.float64)
                    u_ff = ((mix64(record_tags[ix] + np.uint64(self.seed + 71317)) >> np.uint64(11)) / float(1 << 53))
                    base_exp = m['levels'][m['bank_country'][ob[ix]]] + m['amount']['sender_factor_log10']*sb[ix] + m['amount']['receiver_factor_log10']*rb[ix] + m['bank_mu'][ob[ix]]
                    if 'v7_amount_offset' in m:
                        base_exp = base_exp + m['v7_amount_offset'][m['bank_country'][ob[ix]], sb[ix].astype(int), rb[ix].astype(int)]
                    res_draw = np.interp(u_ff, np.linspace(0.0, 1.0, len(ff_q)), ff_q)
                    amt[ix] = np.maximum(.01, np.round(10.0 ** np.clip(base_exp + res_draw, -2.0, 9.8), 2))
                else:
                    amt[ix]=np.maximum(.01,np.round(amt[ix]*10.**rng.choice(m['typo_k'],len(ix),p=m['typo_p']),2))
            elif kind in ('CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM'):
                for base in ix:
                    if kind=='CEO_SCAM':
                        sb[base]=True
                        victim_slot=(3*2**29 if 'sender_activity' in m else 2**30)+offset+base
                        sid[base]=np.uint64(ob[base])*np.uint64(2**32)+np.uint64(2**31+victim_slot)
                    self.assign_scam_receiver(base,path,pc,bb,rb,rid,es,kind)
                    if is_rc_dual is not None:is_rc_dual[base]=False
                    dur[base]=self.duration(path[base:base+1],pc[base:base+1])[0]
                # Changed sender/receiver attributes must feed the amount model.
                revised=m['levels'][m['bank_country'][ob[ix]]]+m['amount']['sender_factor_log10']*sb[ix]+m['amount']['receiver_factor_log10']*rb[ix]+m['bank_mu'][ob[ix]]
                if kind=='CEO_SCAM' and 'ceo_amount_res_q' in m:
                    _ = int(rng.integers(0, 2**32))  # preserve rng stream
                    ceo_q = np.asarray(m['ceo_amount_res_q'], dtype=np.float64)
                    u_ceo = ((mix64(record_tags[ix] + np.uint64(self.seed + 71329)) >> np.uint64(11)) / float(1 << 53))
                    if 'v7_amount_offset' in m:
                        revised = revised + m['v7_amount_offset'][m['bank_country'][ob[ix]], sb[ix].astype(int), rb[ix].astype(int)]
                    res_draw = np.interp(u_ceo, np.linspace(0.0, 1.0, len(ceo_q)), ceo_q)
                    amt[ix] = np.maximum(.01, np.round(10.0 ** np.clip(revised + res_draw, -2.0, 9.8), 2))
                else:
                    updated=pd.DataFrame({'expected':revised,'rate':m['rates'][cur[ix]],'cur':np.asarray(m['currency_names'])[cur[ix]]})
                    _,amt[ix]=generate_amounts(updated,m['amount'],int(rng.integers(0,2**32)))
        changed=np.zeros(0,dtype=np.int64)
        if 'two_bank_currency_tables' in m:
            from two_bank_currency import draw_two_bank_currency
            direct=np.flatnonzero((pc==2)&(label==''))
            revised_currency=draw_two_bank_currency(m,path[direct,0],path[direct,1],cur[direct],record_tags[direct],self.seed)
            changed=direct[revised_currency!=cur[direct]]
            cur[direct]=revised_currency
        # Each refinement of unlabelled payments runs when its own table is in the model. A model reduced to
        # 5 MB has no two-bank currency tables, and must still calibrate durations and refine amounts.
        if 'v7_fit' in m:
            from payment_fidelity import calibrate_duration, route_currency, reprice_ordinary
            ordinary=np.flatnonzero(label=='')
            if 'v7_currency' in m:
                cur[ordinary]=route_currency(m,path[ordinary],pc[ordinary],cur[ordinary],record_tags[ordinary],self.seed)
            if 'additive_timing' in m:
                from additive_fidelity import duration
                dur[ordinary]=duration(m,path[ordinary],pc[ordinary],record_tags[ordinary],self.seed)
            elif 'supported_routes' in m:
                from supported_fidelity import supported_duration
                dur[ordinary]=supported_duration(m,path[ordinary],pc[ordinary],dur[ordinary],record_tags[ordinary],self.seed)
            elif 'v7_duration' in m:
                rows=np.arange(n) if m.get('calibrate_labelled_durations') else ordinary
                dur[rows]=calibrate_duration(dur[rows],pc[rows],m['v7_duration'],record_tags[rows],self.seed)
                if 'scam_duration_quantiles' in m:
                    for skind, qv in m['scam_duration_quantiles'].items():
                        s_idx = np.flatnonzero(label == skind)
                        if len(s_idx):
                            key_sd = (sid[s_idx] ^ (rid[s_idx] * np.uint64(2654435761))) if skind == 'ROMANCE_SCAM' else record_tags[s_idx]
                            u_sd = ((mix64(key_sd + np.uint64(self.seed + 441131)) >> np.uint64(11)).astype(np.float64)) / float(1 << 53)
                            pos_f = u_sd * (len(qv) - 1)
                            lo_i = np.floor(pos_f).astype(np.int64)
                            hi_i = np.minimum(lo_i + 1, len(qv) - 1)
                            frac = pos_f - lo_i
                            val = qv[lo_i] + frac * (qv[hi_i] - qv[lo_i])
                            dur[s_idx] = np.maximum(1, np.floor(val + ((mix64(key_sd + np.uint64(self.seed + 441137)) >> np.uint64(11)).astype(np.float64) / float(1 << 53)))).astype(np.int64)
            if 'v7_amount_offset' in m:
                amt[ordinary]=reprice_ordinary(self,frame,es,cur,sb,rb,ob,record_tags,ordinary,amount_seed)
        elif len(changed):
            _,repriced=generate_amounts(frame.assign(rate=m['rates'][cur],cur=np.asarray(m['currency_names'])[cur]),m['amount'],amount_seed)
            amt[changed]=repriced[changed]
        if 'v9_fit' in m:
            from scam_senders import LABELS, scam_senders
            for kind in LABELS:
                indices=np.flatnonzero(label==kind)
                # Romance rows share their event tag, sender bank and type after copy_core.
                sid[indices]=scam_senders(m,kind,ob[indices],sb[indices],record_tags[indices],sid[indices],self.seed)
        es=np.minimum(es,self.end-1)
        sc=self.country[ob];bc=self.country[bb]
        # Ordinary residence is conditional on sender/bank country. Encode the
        # selected residence in the synthetic entity key so reuse stays consistent.
        h=mix64(rid+np.uint64(self.seed));h2=mix64(h)
        if 'residence_by_type' in m:
            res_key=m['bank_country'][bb].astype(np.int64)*2+rb.astype(np.int64)
            ri=m['residence_by_type'].draw_uniform(res_key,(h%2**32)/2**32,(h2%2**32)/2**32)
        else:
            ri=m['residence'].draw_uniform(m['bank_country'][bb],(h%2**32)/2**32,(h2%2**32)/2**32)
        if 'receiver_rank_residence' in m and raw_r_slot is not None:
            rrr=m['receiver_rank_residence']
            vals=rrr['vals']
            ord_mask=(label=='')&(raw_r_slot<vals.shape[1])
            if np.any(ord_mask):
                k_arr=rrr['keys']
                q_key=bb[ord_mask].astype(np.int64)*2+rb[ord_mask].astype(np.int64)
                pos=np.searchsorted(k_arr,q_key)
                valid=pos<len(k_arr)
                matched=valid.copy()
                matched[valid]=(k_arr[pos[valid]]==q_key[valid])
                if np.any(matched):
                    m_idx=np.flatnonzero(ord_mask)[matched]
                    v_res=vals[pos[matched],raw_r_slot[m_idx].astype(np.int64)]
                    ok_v=v_res!=255
                    if np.any(ok_v):
                        ri[m_idx[ok_v]]=v_res[ok_v].astype(ri.dtype)
        if 'joint_residence' in m:
            ordinary=~np.isin(label,['ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM'])
            context=m['bank_country'][ob[ordinary]]*len(m['countries'])+m['bank_country'][bb[ordinary]]
            entity_draw=mix64(rid[ordinary]+context.astype(np.uint64)*np.uint64(1000003)+np.uint64(self.seed))
            ri[ordinary]=m['joint_residence'].draw_uniform(context,(entity_draw%2**32)/2**32,(mix64(entity_draw)%2**32)/2**32)
            nr=len(m['residence_names'])
            slot_key=bb[ordinary].astype(np.int64)*2*nr+rb[ordinary].astype(int)*nr+ri[ordinary]
            if 'receiver_activity' in m:
                from generation_refinements import receiver_slots
                selected=receiver_slots(m,slot_key,sid[ordinary],record_tags[ordinary],self.seed,m['payee_preference'])
            else:
                capacity=sparse_lookup(m['receiver_slot_keys'],m['receiver_slot_values'],slot_key,1).astype(np.uint64)
                selected=mix64(rid[ordinary])%capacity
            rid[ordinary]=(rid[ordinary]//np.uint64(2**32))*np.uint64(2**32)+rb[ordinary].astype(np.uint64)*np.uint64(2**31)+selected
        if 'scam_activity' in m:
            scam=self.current_pool_index>=0
            ri[scam]=self.pool_residence[self.current_pool_index[scam]]
        repacked_rid=bb.astype(np.uint64)*np.uint64(2**40)+rb.astype(np.uint64)*np.uint64(2**39)+ri.astype(np.uint64)*np.uint64(2**31)+(rid%np.uint64(2**31))
        is_core_rid=None
        if 'unified_accounts' in m and 'sender_activity' not in m and 'global_receiver' not in m:
            is_core_rid=(~np.isin(label,['ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM']))&((rid&np.uint64((1<<31)-1))<np.uint64(1<<28))
            rid=np.where(is_core_rid,rid,repacked_rid)
        elif is_rc_dual is not None:
            is_core_rid=is_rc_dual&(~np.isin(label,['ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM']))
            rid=np.where(is_core_rid,rid,repacked_rid)
        else:
            rid=repacked_rid
        receiver_format_bank=bb
        if 'global_receiver' in m:
            from population_refinements import receiver_ids
            ordinary=~np.isin(label,['ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM'])
            receiver_format_bank=bb.copy()
            rid[ordinary],ri[ordinary],receiver_format_bank[ordinary]=receiver_ids(m,bb[ordinary],rb[ordinary],ri[ordinary],sid[ordinary],record_tags[ordinary],self.seed)
        if 'affiliation_fit' in m:
            from receiver_affiliations import add_second_observations
            extra_multibank=add_second_observations(self,rid,ri,receiver_format_bank,bb,rb,label,record_tags)
        if self.row_rid_overrides is not None:
            ov_rows,ov_rids,ov_core=self.row_rid_overrides
            lo_i=int(np.searchsorted(ov_rows,offset))
            hi_i=int(np.searchsorted(ov_rows,offset+n))
            if hi_i>lo_i:
                loc=ov_rows[lo_i:hi_i]-offset
                rid[loc]=ov_rids[lo_i:hi_i]
                if is_core_rid is not None:
                    is_core_rid[loc]=ov_core[lo_i:hi_i]
        rc=np.asarray(m['residence_names'],dtype=object)[ri.astype(int)]
        sacc=np.array([f'{c}SYNS{int(i):014d}' for c,i in zip(sc,sid)],dtype=object)
        racc=np.array([f'{c}SYNR{int(i):014d}' for c,i in zip(rc,rid)],dtype=object)
        route=self.codes[path[:,0]].copy()
        conv=np.zeros(n,dtype=np.int32)
        repeat=m.get('hidden_repeat_share')
        steps=np.array([';']+[';...'*k+';' for k in range(1,6)],dtype=object)
        for j in range(1,width):
            live=j<pc
            if repeat:
                # In the Swift file a step between two named banks hides a further bank again with the same
                # probability: of 789,558 hidden steps, 39,632 hide two banks or more, and 1,958 of those three or more.
                u=(mix64(record_tags[live]*np.uint64(64)+np.uint64(j)+np.uint64(self.seed+90001))%np.uint64(2**32)).astype(np.float64)/2**32
                more=np.minimum(np.floor(np.log(np.maximum(u,1e-12))/np.log(repeat)),4).astype(np.int64)
                route[live]=route[live]+steps[np.where(hidden[live,j-1],1+more,0)]+self.codes[path[live,j]]
            else:route[live]=route[live]+np.where(hidden[live,j-1],';...;',';')+self.codes[path[live,j]]
            conv[live]+=(m['zones'][m['bank_country'][path[live,j-1]]]!=m['zones'][m['bank_country'][path[live,j]]])
        keys=path[:,0].astype(np.int64)*m['nb']+path[np.arange(n),pc-1]
        covered_share=m['pcovered']
        if 'covered_pair_share' in m:
            # In the Swift file each bank pair keeps one payment type, and how often a pair is Covered depends on
            # the first bank. A pair without a stored type is Covered with its first bank's share of Covered pairs.
            covered_share=m['covered_pair_share'][path[:,0]]
        fallback=(mix64(keys+self.seed)%1_000_000)<covered_share*1_000_000
        covered=sparse_lookup(m['pair_type_keys'],m['pair_type_values'],keys,fallback).astype(bool)
        if 'event_routing_s16' in m:
            for skind, cfg in m['event_routing_s16'].items():
                s_idx = np.flatnonzero((label == skind) & (pc >= 3) & covered)
                if len(s_idx):
                    key_cov = (sid[s_idx] ^ (rid[s_idx] * np.uint64(2654435761))) if skind == 'ROMANCE_SCAM' else record_tags[s_idx]
                    u_cov = (mix64(key_cov + np.uint64(self.seed + 930103)) % np.uint64(2**32)).astype(np.float64) / 2**32
                    covered[s_idx] = u_cov < float(cfg['retain_covered'])
        ttype=np.where(pc==2,'Direct',np.where(covered,'Covered','Indirect'))
        if 'short_duration_curves' in m:
            from payment_fidelity import redistribute_short_durations

            short = np.flatnonzero((label == '') & (dur >= 1) & (dur <= 60))
            durations = dur[short]
            redistribute_short_durations(durations, pc[short], record_tags[short], self.seed,
                                         m['short_duration_curves'])
            dur[short] = durations
        if 'v7_duration_covered' in m:
            from payment_fidelity import calibrate_covered_durations
            ord_cov = np.flatnonzero((label == '') & (ttype == 'Covered'))
            if len(ord_cov):
                dur[ord_cov] = calibrate_covered_durations(dur[ord_cov], pc[ord_cov], ttype[ord_cov], m['v7_duration_covered'], record_tags[ord_cov], self.seed)
        out=pd.DataFrame(dict(es=es,cur=np.asarray(m['currency_names'])[cur],amt=amt,
            ob=self.codes[ob],bb=self.codes[bb],route=route,dur=dur,
            flag=np.where(hidden.any(axis=1),'N','Y'),conv=conv,pc=pc,ttype=ttype,
            sacc=sacc,racc=racc,sb=sb,rb=rb,label=label,scountry=sc,rcountry=rc))
        text_fields={'event_tag':record_tags}
        for side,ids,business,prob in [('s',sid,sb,m['structured_probability'][0]),('r',rid,rb,m['structured_probability'][1])]:
            hh=mix64(ids+np.uint64(self.seed+(side=='r')*31337))
            text_fields[side+'name']=np.where(business,self.companies[hh%len(self.people)],self.people[hh%len(self.people)])
            text_fields[side+'addr']=self.addresses[(hh>>np.uint64(13))%len(self.addresses)]
            text_fields[side+'city']=self.cities[(hh>>np.uint64(26))%len(self.cities)]
            text_fields[side+'struct']=(hh%1_000_000)<prob*1_000_000
            if 'account_formats' in m:
                from generation_refinements import account_representations
                multibank=None
                if side=='r' and 'receiver_multibank_v4' in m:
                    actor=(ids%np.uint64(2**31)).astype(np.int64)
                    known=ordinary&(actor<len(m['receiver_multibank_v4']))
                    multibank=np.zeros(n,dtype=bool)
                    multibank[known]=m['receiver_multibank_v4'][actor[known]]
                    if 'affiliation_fit' in m:
                        multibank|=extra_multibank
                account,tok,style=account_representations(m,ids,ob if side=='s' else receiver_format_bank,business,sc if side=='s' else rc,int(side=='r'),self.seed,record_tags,multibank,core_mask=(is_core_rid if side=='r' else None),assigner=self.acct_assigner)
                text_fields[side+'acc']=account;text_fields[side+'account_token']=tok;text_fields[side+'struct']=style
            else:text_fields[side+'account_token']=['/<chr:'+'9'*(len(s)-6)+'>' for s in out[side+'acc']]
            if 'v7_text' in m and not skip_text:
                if 'account_formats' not in m:
                    text_fields[side+'acc'] = out[side+'acc'].to_numpy()
                from payment_fidelity import party_layout
                party_layout(self,text_fields,side,int(side=='r'),business,ids,record_tags)
                if 'city_layout_fit' in m:
                    from party_city_fidelity import decorate_cities
                    decorate_cities(self,text_fields,side,int(side=='r'),business,sc if side=='s' else rc,ids if side=='s' else record_tags)
            if self.party_text is not None and not skip_text:
                # Final round: DETAILS and TOKENS follow the layouts counted in the Swift file.
                role = int(side == 'r')
                accounts = np.asarray(text_fields[side+'acc'] if side+'acc' in text_fields else out[side+'acc'], dtype=object)
                details, party_tokens = self.party_text.render(
                    role, business, sc if side == 's' else rc, accounts, text_fields[side+'account_token'],
                    mix64(ids + np.uint64(self.seed + 77003 + role)), mix64(np.asarray(record_tags, dtype=np.uint64) + np.uint64(self.seed + 91019 + role)),
                    banks=out['ob' if side == 's' else 'bb'].to_numpy(),
                    sender_slots=(ids & np.uint64((1 << 31) - 1)
                                  if role == 0 and (self.party_text.sender_rank_layouts or self.party_text.sender_rank_layouts_all) and 'sender_structure' in m
                                  and 'sender_activity' not in m and 'global_sender' not in m else None))
                text_fields[side+'details'] = details; text_fields[side+'tokens'] = party_tokens
        assert list(out.columns) and np.isfinite(amt).all() and (amt>0).all()
        if skip_text:
            text_fields['rid_u64']=rid
            text_fields['is_core_r']=is_core_rid if is_core_rid is not None else np.zeros(n,dtype=bool)
        return out.assign(**text_fields)

    def romance_victim_bank(self,base,path,ob,cur,es,record_tags):
        """The victim's bank, currency and hour, drawn from the victim's country (see romance_victim_countries)."""
        m=self.m;countries,cdf,banks=self.romance_victims
        p_home=float(m.get('romance_home_currency_prob',0.0))
        n_u=6 if p_home>0.0 else 5
        u=(mix64(record_tags[base:base+1]*np.uint64(8)+np.uint64(self.seed+77101+np.arange(n_u)))%np.uint64(2**32)).astype(np.float64)/2**32
        pick=min(int(np.searchsorted(cdf,u[0],side='right')),len(cdf)-1)
        if countries is None:
            bank=int(banks[pick]);country=int(m['bank_country'][bank])
        else:
            country=int(countries[pick])
            values,bank_cdf=banks[country]
            bank=int(values[min(int(np.searchsorted(bank_cdf,u[1],side='right')),len(values)-1)])
        path[base,0]=bank;ob[base]=bank
        if p_home>0.0 and 'currency_home_v4' in m:
            home_cur=int(m['currency_home_v4'][country])
            if home_cur>=0 and u[5]<p_home:
                cur[base]=home_cur
            else:
                cur[base]=int(m['currency'].draw_uniform(np.array([country]),u[2:3],u[3:4])[0])
        else:
            cur[base]=int(m['currency'].draw_uniform(np.array([country]),u[2:3],u[3:4])[0])
        day=es[base]//86400
        hour=m['hour'].draw_uniform(np.array([country]),u[4:5],u[3:4])
        if 'weekday_hours' in m:
            from additive_fidelity import clock_hours
            hour=clock_hours(m,np.array([day]),np.array([country]),hour,record_tags[base:base+1],self.seed)
        es[base]=min(int(day*86400+int(hour[0])*3600+es[base]%3600),self.end-7201)

    def assign_scam_receiver(self,base,path,pc,bb,rb,rid,es,kind=None):
        if 'scam_activity' in self.m:
            pool=int(self.m['scam_activity'].draw([0],self.rng)[0])
            if 'v7_network' in self.m:
                from payment_fidelity import uniforms
                if uniforms(self.scam_event_count,self.seed,671711)<self.m['v7_network']['additional_scam_novelty']:
                    pool=-1
                self.scam_event_count+=1
            if 'event_routing' in self.m:
                from additive_fidelity import scam_receiver
                pool=scam_receiver(self,pool,path[base,0],pc[base],kind,self.scam_event_count)
            if pool<0:pool=self.pool_tail_next;self.pool_tail_next+=1
            if pool>=len(self.pool_bank):raise ValueError('Scam pool reserve exhausted; increase its configured capacity')
            self.current_pool_index[base]=pool
        else:
            eligible=max(1,int(np.searchsorted(self.pool_birth,es[base],side='right')))
            pool=min(eligible-1,int(self.rng.random()**.4*eligible))
        bank=int(self.pool_bank[pool]);business=bool(self.pool_type[pool])
        path[base,pc[base]-1]=bank;bb[base]=bank;rb[base]=business
        rid[base]=np.uint64(bank)*np.uint64(2**32)+np.uint64(business)*np.uint64(2**31)+np.uint64(2**30+pool)


def rendered_select(variable_layout=False, direct_text=False):
    """Construct text and engineered TOKENS together; no source strings are copied."""
    parts=[]
    for s,role in [('s','ORDERING'),('r','BENEFICIARY')]:
        if direct_text:
            # party_text.py has already written both columns
            parts.extend([f"{s}acc AS {role}_ACCOUNT", f"{s}details AS {role}_DETAILS", f"{s}tokens AS {role}_TOKENS"])
            continue
        def wrapped(field,width,prefix):
            return f"'{prefix}'||substr({s}{field},1,{width})||CASE WHEN length({s}{field})>{width} THEN chr(10)||'{prefix}'||substr({s}{field},{width+1},{width}) ELSE '' END"
        structured=wrapped('name',33,'1/')+"||chr(10)||"+wrapped('addr',33,'2/')+f"||chr(10)||'3/'||{s}country||'/'||{s}city"
        unstructured=wrapped('name',35,'')+"||chr(10)||"+wrapped('addr',35,'')+f"||chr(10)||{s}city||' '||{s}country"
        details=f"'/'||substr({s}acc,7)||chr(10)||CASE WHEN {s}struct THEN {structured} ELSE {unstructured} END"
        tokens=(f"{s}account_token||chr(10)||"
            f"CASE WHEN {s}struct THEN CASE WHEN length({s}name)>33 THEN '<line_break:33>' ELSE '' END||'1/<business:'||length({s}name)||'>'||chr(10)||"
            f"CASE WHEN length({s}addr)>33 THEN '<line_break:33>' ELSE '' END||'2/<street:'||length({s}addr)||'>'||chr(10)||'3/<country_code:'||{s}country||'>/<city:'||{s}country||':'||length({s}city)||'>' "
            f"ELSE '<line_break:35><business:'||length({s}name)||'>'||chr(10)||'<street:'||length({s}addr)||'>'||chr(10)||'<city:'||{s}country||':'||length({s}city)||'> <country_code:'||{s}country||'>' END")
        if variable_layout:
            street,city=f'{s}street_present',f'{s}city_present'
            def optional(flag, fragment):
                return f"CASE WHEN {flag} THEN {fragment} ELSE '' END"
            street_line=optional(street,"chr(10)||"+wrapped('addr',33,'2/'))
            city_part=optional(city,f"'/'||{s}city")
            structured=wrapped('name',33,'1/')+f"||{street_line}||chr(10)||'3/'||{s}country||{city_part}"
            street_line=optional(street,"chr(10)||"+wrapped('addr',35,''))
            city_part=optional(city,f"{s}city||' '")
            unstructured=wrapped('name',35,'')+f"||{street_line}||chr(10)||{city_part}||{s}country"
            details=f"'/'||substr({s}acc,7)||chr(10)||CASE WHEN {s}struct THEN {structured} ELSE {unstructured} END"
            city_tag=f"'<city:'||{s}country||':'||length({s}city)||'>'"
            structured_street=optional(street,f"chr(10)||CASE WHEN length({s}addr)>33 THEN '<line_break:33>' ELSE '' END||'2/<street:'||length({s}addr)||'>'")
            plain_street=optional(street,f"chr(10)||'<street:'||length({s}addr)||'>'")
            structured_city=optional(city,"'/'||"+city_tag)
            plain_city=optional(city,city_tag+"||' '")
            country_tag=f"'<country_code:'||{s}country||'>'"
            tokens=(f"{s}account_token||chr(10)||CASE WHEN {s}struct THEN CASE WHEN length({s}name)>33 THEN '<line_break:33>' ELSE '' END"
                    f"||'1/<business:'||length({s}name)||'>'||{structured_street}||chr(10)||'3/'||{country_tag}||{structured_city}"
                    f" ELSE '<line_break:35><business:'||length({s}name)||'>'||{plain_street}||chr(10)||{plain_city}||{country_tag} END")
        parts.extend([f"{s}acc AS {role}_ACCOUNT",f"{details} AS {role}_DETAILS",f"{tokens} AS {role}_TOKENS"])
    return ("SELECT 'SYNTHETIC RECONSTRUCTION; not an original Swift record' AS DISCLAIMER,"
        "es AS EPOCH_SECONDS,cur AS CURRENCY_CODE,amt AS USD_AMOUNT,ob AS ORDERING_BIC8,bb AS BENEFICIARY_BIC8,"
        "route AS BIC8_PATH,dur AS TOTAL_DURATION,flag AS CONTINUITY_QFLAG,conv AS CURRENCY_CONVERSION_COUNT,"
        "pc AS PARTICIPANT_COUNT,ttype AS TRANSACTION_TYPE_CODE,"+','.join(parts)+","
        "CASE WHEN sb THEN 'B' ELSE 'C' END AS ORDERING_TYPE,CASE WHEN rb THEN 'B' ELSE 'C' END AS BENEFICIARY_TYPE,label AS ANOMALY_TYPE FROM chunk_frame")


def generate_dataset(model_dir,output,rows=10_000_000,seed=2026,chunk_size=200_000,window_total=None):
    """Run from the frozen local model only; fail rather than overwrite an existing run."""
    import duckdb
    import importlib.metadata
    import time
    if rows<=0 or chunk_size<1000:raise ValueError('rows must be positive; chunk size at least 1000')
    output=Path(output)
    if output.exists():raise FileExistsError(f'Choose a new output directory: {output}')
    output.mkdir(parents=True)
    model_path=Path(model_dir)/'model.pkl'
    # Only load model.pkl created locally by this project's fit command.
    model=pickle.loads(model_path.read_bytes())
    if model['version'] not in (1,2,VERSION,4,5,6,7,8,9,10):raise ValueError('Incompatible frozen model version')
    generator=PaymentGenerator(model,seed,rows,window_total);con=duckdb.connect();con.execute('SET threads=4')
    started=time.monotonic();parts=[]
    for offset in range(0,rows,chunk_size):
        n=min(chunk_size,rows-offset);frame=generator.chunk(n,offset)
        con.register('chunk_frame',frame)
        # Explicit column ordering is kept identical to the official 21-column schema.
        con.execute('CREATE OR REPLACE TEMP VIEW rendered AS '+rendered_select('v7_text' in model))
        file=output/f'payments-{offset//chunk_size:05d}.parquet'
        con.execute(f"COPY (SELECT {','.join(COLUMNS)} FROM rendered ORDER BY EPOCH_SECONDS) TO {sql_literal(file)} (FORMAT PARQUET,COMPRESSION ZSTD)")
        con.unregister('chunk_frame');parts.append({'file':file.name,'rows':n,'bytes':file.stat().st_size})
        print(f'Generated {offset+n:,}/{rows:,} rows ({time.monotonic()-started:.1f}s)',flush=True)
    con.close()
    manifest={'generator_version':max(VERSION,model['version']),'model_version':model['version'],'seed':seed,'rows':rows,'chunk_size':chunk_size,
        'calendar_start_utc':pd.Timestamp(generator.start,unit='s',tz='UTC').isoformat(),
        'calendar_end_exclusive_utc':'2023-08-01T00:00:00+00:00',
        'model_sha256':hashlib.sha256(model_path.read_bytes()).hexdigest(),
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'refinements_sha256':hashlib.sha256(Path(__file__).with_name('generation_refinements.py').read_bytes()).hexdigest() if model['version']>=2 else None,
        'population_code_sha256':hashlib.sha256(Path(__file__).with_name('population_refinements.py').read_bytes()).hexdigest() if model['version']>=3 else None,
        'three_bank_code_sha256':hashlib.sha256(Path(__file__).with_name('three_bank_routes.py').read_bytes()).hexdigest() if model['version']>=5 else None,
        'two_bank_currency_code_sha256':hashlib.sha256(Path(__file__).with_name('two_bank_currency.py').read_bytes()).hexdigest() if model['version']>=6 else None,
        **({'window_total_supplied':window_total,'fidelity_code_sha256':hashlib.sha256(Path(__file__).with_name('payment_fidelity.py').read_bytes()).hexdigest()} if model['version'] in (7,8,9,10) else {}),
        **({'v10_code_sha256':hashlib.sha256(Path(__file__).with_name('romance_first_payment.py').read_bytes()).hexdigest()} if 'v10_fit' in model else {}),
        **({'v9_code_sha256':hashlib.sha256(Path(__file__).with_name('scam_senders.py').read_bytes()).hexdigest()} if 'v9_fit' in model else {}),
        **({'v8_code_sha256':hashlib.sha256(Path(__file__).with_name('weekly_targets_and_scam_routes.py').read_bytes()).hexdigest(),'v8_calendar':generator.v8_calendar} if 'v8_fit' in model else {}),
        **({'supported_code_sha256':hashlib.sha256(Path(__file__).with_name('supported_fidelity.py').read_bytes()).hexdigest()} if 'supported_fit' in model else {}),
        **({'additive_code_sha256':hashlib.sha256(Path(__file__).with_name('additive_fidelity.py').read_bytes()).hexdigest()} if 'additive_fit' in model else {}),
        **({'affiliation_code_sha256':hashlib.sha256(Path(__file__).with_name('receiver_affiliations.py').read_bytes()).hexdigest(), 'affiliations_requested':generator.affiliations_requested,'affiliations_placed':generator.affiliations_placed} if 'affiliation_fit' in model else {}),
        **({'city_code_sha256':hashlib.sha256(Path(__file__).with_name('party_city_fidelity.py').read_bytes()).hexdigest()} if 'city_layout_fit' in model else {}),
        'calendar_week_levels':generator.calendar_levels,
        'calibration_source_sha256':model['source_sha256'],'generation_reads_source':False,
        'source_transaction_rows_resampled':0,'schema':COLUMNS,'parts':parts,
        'packages':{p:importlib.metadata.version(p) for p in ['Faker','numpy','pandas','duckdb']},
        'seconds':round(time.monotonic()-started,2),'reproducibility':'Same model, seed, versions and chunk size; no best seed selection',
        'model_summary':json.loads((Path(model_dir)/'model_summary.json').read_text())}
    (output/'run_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Complete: {rows:,} new rows, {len(parts)} Parquet parts',flush=True)
    return manifest


def generated_files(folder):
    """Use the manifest, avoiding macOS ._ resource forks on external volumes."""
    folder=Path(folder);manifest=json.loads((folder/'run_manifest.json').read_text())
    files=[str(folder/x['file']) for x in manifest['parts']]
    if not files or any(not Path(p).is_file() for p in files):raise ValueError('Missing generated Parquet part')
    return files,manifest


def conversion_errors(con,zone_map,table='generated_records'):
    """Check distinct country sequences once, avoiding a per-row linear map scan."""
    sequences=_frame(con,f"""SELECT array_to_string(list_transform(string_split(replace(BIC8_PATH,';...',''),';'),x->substr(x,5,2)),';') AS seq,
        CURRENCY_CONVERSION_COUNT AS conv,count(*) AS n FROM {table} GROUP BY ALL""")
    errors=0
    for seq,conv,n in sequences.itertuples(index=False):
        countries=seq.split(';')
        if any(c not in zone_map for c in countries):errors+=n;continue
        zones=[zone_map[c] for c in countries]
        if conv!=sum(a!=b for a,b in zip(zones,zones[1:])):errors+=n
    return int(errors)


def duplicate_group_errors(con,table='generated_records'):
    """Check time-local duplicate events; an account pair can have later events."""
    keys='ORDERING_ACCOUNT,BENEFICIARY_ACCOUNT,CURRENCY_CODE,USD_AMOUNT,BIC8_PATH,TOTAL_DURATION'
    return int(con.execute(f"""WITH a AS (SELECT *,EPOCH_SECONDS-lag(EPOCH_SECONDS) OVER(PARTITION BY {keys} ORDER BY EPOCH_SECONDS) AS gap
        FROM {table} WHERE ANOMALY_TYPE='DUPLICATE_PAYMENT'),
        b AS (SELECT *,sum(CASE WHEN gap IS NULL OR gap>7200 THEN 1 ELSE 0 END) OVER(PARTITION BY {keys} ORDER BY EPOCH_SECONDS) AS event FROM a)
        SELECT count(*) FROM (SELECT {keys},event,count(*) AS n,max(EPOCH_SECONDS)-min(EPOCH_SECONDS) AS span FROM b GROUP BY ALL)
        WHERE n NOT BETWEEN 2 AND 5 OR span>7200""").fetchone()[0])


def validate_dataset(work,generated,output):
    """Score fresh generated rows against the untouched full source and July.

    Hard schema/identity consistency checks and statistical fidelity diagnostics
    are deliberately separate. Passing the former does not imply the latter.
    """
    from notebook_support import exact_cdf_distance
    import time
    started=time.monotonic();output=Path(output);output.mkdir(parents=True,exist_ok=True)
    files,manifest=generated_files(generated)
    import duckdb
    con=duckdb.connect(str(Path(work)/'source_profiles.duckdb'),read_only=True)
    con.execute("SET memory_limit='3GB'");con.execute('SET threads=4')
    con.execute(f"SET temp_directory={sql_literal(output/'validation_spill')}")
    con.register('generated_records',con.read_parquet(files))
    schema=[r[0] for r in con.execute('DESCRIBE generated_records').fetchall()]
    count=int(con.execute('SELECT count(*) FROM generated_records').fetchone()[0])
    def bad(where):return int(con.execute('SELECT count(*) FROM generated_records WHERE '+where).fetchone()[0])
    hard={'expected_row_count':count==manifest['rows'],'same_21_column_schema':schema==COLUMNS,
        'null_required_field_rows':bad(' OR '.join(f'{c} IS NULL' for c in COLUMNS if c!='ANOMALY_TYPE')),
        'invalid_amount_rows':bad('USD_AMOUNT IS NULL OR NOT isfinite(USD_AMOUNT) OR USD_AMOUNT<=0'),
        'invalid_duration_rows':bad('TOTAL_DURATION IS NULL OR NOT isfinite(TOTAL_DURATION) OR TOTAL_DURATION<0'),
        'outside_calendar_rows':bad(f'EPOCH_SECONDS<{int(pd.Timestamp(manifest["calendar_start_utc"]).timestamp())} OR EPOCH_SECONDS>=1690848000'),
        'participant_count_errors':bad("PARTICIPANT_COUNT<>len(string_split(replace(BIC8_PATH,';...',''),';'))"),
        'continuity_errors':bad("(CONTINUITY_QFLAG='N')<>contains(BIC8_PATH,'...')"),
        'direct_type_errors':bad("(TRANSACTION_TYPE_CODE='Direct')<>(PARTICIPANT_COUNT=2)"),
        'romance_sender_errors':bad("ANOMALY_TYPE='ROMANCE_SCAM' AND ORDERING_TYPE<>'C'"),
        'ceo_sender_errors':bad("ANOMALY_TYPE='CEO_SCAM' AND ORDERING_TYPE<>'B'")}
    for side in ['ORDERING','BENEFICIARY']:
        hard[side.lower()+'_account_token_errors']=bad(f"""CASE WHEN starts_with({side}_TOKENS,'/<iban:') THEN
            try_cast(regexp_extract({side}_TOKENS,'^/<iban:([0-9]+)>',1) AS INTEGER)<>length({side}_ACCOUNT)-6
            OR NOT regexp_full_match(substr({side}_ACCOUNT,7),'[A-Z]{{2}}[0-9]{{20}}')
            WHEN starts_with({side}_TOKENS,'/<chr:') THEN
            regexp_extract({side}_TOKENS,'^/<chr:([^<>]*)>',1)<>regexp_replace(regexp_replace(substr({side}_ACCOUNT,7),'[0-9]','9','g'),'[A-Za-z]','A','g') ELSE TRUE END""")
        if 'city_layout_fit' in manifest['model_summary']:
            from party_city_fidelity import unexplained_overlong_lines
            allowed=manifest['model_summary']['city_layout_fit']['supported_city_lengths_by_country'][str(int(side=='BENEFICIARY'))]
            hard[side.lower()+'_unexplained_overlong_line_rows']=unexplained_overlong_lines(con,'generated_records',side,allowed)
        else:
            hard[side.lower()+'_overlong_line_rows']=bad(f"list_max(list_transform(string_split({side}_DETAILS,chr(10)),lambda x:length(x)))>35")
        conflicts=con.execute(f"""SELECT count(*) FROM (SELECT {side}_ACCOUNT FROM generated_records GROUP BY 1
            HAVING count(DISTINCT {side}_TYPE)>1 OR count(DISTINCT regexp_extract({side}_TOKENS,'<country_code:([A-Z]{{2}})>',1))>1)""").fetchone()[0]
        hard[side.lower()+'_account_attribute_conflicts']=int(conflicts)
    if 'accounts' in manifest['model_summary'].get('route_v4_components',[]):
        from route_refinements import account_evidence
        for role,counts in account_evidence(con,'generated_records',generated=True).items():
            hard[role+'_iban_country_errors']=counts['wrong_country']
            hard[role+'_iban_multibank_errors']=counts['multiple_banks']
    hard['source_bank_code_overlap']=int(con.execute("""SELECT count(*) FROM
        (SELECT ORDERING_BIC8 AS code FROM generated_records UNION SELECT BENEFICIARY_BIC8 FROM generated_records) g
        JOIN (SELECT unnest(string_split(route,';')) AS code FROM pay UNION SELECT ob FROM pay UNION SELECT bb FROM pay) s USING(code)""").fetchone()[0])
    zone_map=manifest['model_summary'].get('currency_zone_by_country')
    if zone_map:
        hard['conversion_count_errors']=conversion_errors(con,zone_map)
    print('Checking generated identity independence and anomaly groups',flush=True)
    con.execute('CREATE OR REPLACE TEMP TABLE original_accounts AS SELECT sacct AS id FROM pay UNION SELECT racct FROM pay')
    hard['source_account_identifier_overlap']=int(con.execute("""SELECT count(*) FROM
        (SELECT md5_number_lower(ORDERING_ACCOUNT) AS id FROM generated_records UNION SELECT md5_number_lower(BENEFICIARY_ACCOUNT) FROM generated_records) g
        JOIN original_accounts USING(id)""").fetchone()[0])
    hard['duplicate_group_signature_errors']=duplicate_group_errors(con)
    hard['romance_group_signature_errors']=int(con.execute("""SELECT count(*) FROM
        (SELECT ORDERING_ACCOUNT,BENEFICIARY_ACCOUNT FROM generated_records WHERE ANOMALY_TYPE='ROMANCE_SCAM'
         GROUP BY 1,2 HAVING count(*) NOT BETWEEN 2 AND 8 OR count(DISTINCT (CURRENCY_CODE,BIC8_PATH,TOTAL_DURATION))<>1
         OR max(EPOCH_SECONDS)-min(EPOCH_SECONDS)>7200)""").fetchone()[0])
    columns={
        'sender_country':"substr(ORDERING_BIC8,5,2)",'receiver_bank_country':"substr(BENEFICIARY_BIC8,5,2)",
        'receiver_country':"regexp_extract(BENEFICIARY_TOKENS,'<country_code:([A-Z]{2})>',1)",
        'currency':'CURRENCY_CODE','party_types':"ORDERING_TYPE||BENEFICIARY_TYPE",'route_length':'PARTICIPANT_COUNT',
        'transaction_type':'TRANSACTION_TYPE_CODE','conversions':'CURRENCY_CONVERSION_COUNT','continuity':'CONTINUITY_QFLAG',
        'weekday':'(floor(EPOCH_SECONDS/86400)::INTEGER+3)%7','hour':'floor(EPOCH_SECONDS/3600)::INTEGER%24',
        'anomaly':'ANOMALY_TYPE','duration_band':"CASE WHEN TOTAL_DURATION<10 THEN '1:under10' WHEN TOTAL_DURATION<100 THEN '2:10to100' WHEN TOTAL_DURATION<1000 THEN '3:100to1000' ELSE '4:1000plus' END",
        'amount_band':"CASE WHEN USD_AMOUNT<10 THEN '1:under10' WHEN USD_AMOUNT<100 THEN '2:10to100' WHEN USD_AMOUNT<1000 THEN '3:100to1000' WHEN USD_AMOUNT<10000 THEN '4:1000to10000' ELSE '5:10000plus' END"}
    source_columns={'sender_country':'sc','receiver_bank_country':'bc','receiver_country':'rc','currency':'cur',
        'party_types':"CASE WHEN sb THEN 'B' ELSE 'C' END||CASE WHEN rb THEN 'B' ELSE 'C' END",'route_length':'pc',
        'transaction_type':'ttype','conversions':'conv','continuity':'flag','weekday':'wd','hour':'hr','anomaly':'label',
        'duration_band':columns['duration_band'].replace('TOTAL_DURATION','dur'),
        'amount_band':columns['amount_band'].replace('USD_AMOUNT','amt')}
    joint=[('sender_country','currency'),('sender_country','receiver_bank_country'),('sender_country','receiver_country'),
           ('party_types','amount_band'),('route_length','duration_band'),('route_length','conversions')]
    distributions=[];metrics=[];sizes=[]
    def distribution(table,exprs,where):
        selected=','.join(f'CAST({x} AS VARCHAR) AS k{i}' for i,x in enumerate(exprs))
        return _frame(con,f'SELECT {selected},count(*) AS n FROM {table} WHERE {where} GROUP BY ALL')
    for phase,sw,gw in [('all','TRUE','TRUE'),('July',f'es>={CUT}',f'EPOCH_SECONDS>={CUT}')]:
        sn=int(con.execute(f'SELECT count(*) FROM pay WHERE {sw}').fetchone()[0]);gn=int(con.execute(f'SELECT count(*) FROM generated_records WHERE {gw}').fetchone()[0])
        sizes.append({'period':phase,'source':sn,'generated':gn})
        print(f'Comparing {phase}: {sn:,} original, {gn:,} generated',flush=True)
        for keys in [(k,) for k in columns]+joint:
            s=distribution('pay',[source_columns[k] for k in keys],sw)
            g=distribution('generated_records',[columns[k] for k in keys],gw)
            keycols=[f'k{i}' for i in range(len(keys))]
            joined=s.merge(g,on=keycols,how='outer',suffixes=('_source','_generated')).fillna(0)
            joined=joined.assign(p_source=joined.n_source/sn,p_generated=joined.n_generated/gn)
            tv=float(np.abs(joined.p_source-joined.p_generated).sum()/2)
            row={'period':phase,'feature':' x '.join(keys),'total_variation':tv,'percentage_points':100*tv,
                 'meaning':'Half the sum of absolute cell-share differences; zero means matching distributions.'}
            if len(keys)==2:
                independent=s.assign(p0=s.groupby('k0').n.transform('sum')/sn,
                                     p1=s.groupby('k1').n.transform('sum')/sn)
                # Include missing Cartesian cells: independent mass there also contributes.
                present_independent=float((independent.p0*independent.p1).sum())
                row['independent_marginals_baseline']=float((np.abs(independent.n/sn-independent.p0*independent.p1).sum()+1-present_independent)/2)
            metrics.append(row)
            joined.insert(0,'feature',' x '.join(keys));joined.insert(0,'period',phase)
            distributions.append(joined)
        for name,source_col,generated_col in [('amount','amt','USD_AMOUNT'),('duration','dur','TOTAL_DURATION')]:
            real=con.execute(f"SELECT {source_col} FROM pay WHERE {sw} AND label=''").fetchnumpy()[source_col]
            made=con.execute(f"SELECT {generated_col} FROM generated_records WHERE {gw} AND ANOMALY_TYPE=''").fetchnumpy()[generated_col]
            gap=exact_cdf_distance(real,made)
            metrics.append({'period':phase,'feature':name+'_cdf','exact_cdf_gap':gap,'percentage_points':100*gap,
                            'source_n':len(real),'generated_n':len(made),'source_median':float(np.median(real)),'generated_median':float(np.median(made))})
    # Compare group medians and fine amount details, exposing failures hidden by CDFs.
    sg=_frame(con,f"SELECT sc,sb,rb,count(*) AS n,median(amt) AS median FROM pay WHERE es>={CUT} AND label='' GROUP BY ALL")
    gg=_frame(con,f"SELECT substr(ORDERING_BIC8,5,2) AS sc,ORDERING_TYPE='B' AS sb,BENEFICIARY_TYPE='B' AS rb,count(*) AS n,median(USD_AMOUNT) AS median FROM generated_records WHERE EPOCH_SECONDS>={CUT} AND ANOMALY_TYPE='' GROUP BY ALL")
    groups=sg.merge(gg,on=['sc','sb','rb'],how='outer',suffixes=('_source','_generated'))
    groups=groups.assign(eligible=(groups.n_source>=300)&(groups.n_generated>=300),
                         generated_to_source_median=groups.median_generated/groups.median_source)
    eligible=groups[groups.eligible]
    amount_details=[]
    for pop,table,where,amt in [('source','pay',f'es>={CUT} AND label=\'\'','amt'),('generated','generated_records',f'EPOCH_SECONDS>={CUT} AND ANOMALY_TYPE=\'\'','USD_AMOUNT')]:
        result=con.execute(f"SELECT count(*),sum(({amt}=.01)::INT),sum(({amt}>=1000000)::INT),sum((round(100*{amt})%100=0)::INT) FROM {table} WHERE {where}").fetchone()
        amount_details.append(dict(population=pop,n=result[0],one_cent=result[1],million_plus=result[2],whole_amount=result[3]))
    numeric_hard=[v for k,v in hard.items() if k not in ('expected_row_count','same_21_column_schema')]
    all_hard=hard['expected_row_count'] and hard['same_21_column_schema'] and all(v==0 for v in numeric_hard)
    report={'seed':manifest['seed'],'rows':count,'schema_columns':len(schema),'population_sizes':sizes,
        'cohort_counts':_frame(con,"SELECT ANOMALY_TYPE AS label,ORDERING_TYPE AS sender_type,BENEFICIARY_TYPE AS receiver_type,count(*) AS records FROM generated_records GROUP BY ALL ORDER BY ALL").to_dict(orient='records'),
        'validator_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_sha256':manifest['calibration_source_sha256'],'model_sha256':manifest['model_sha256'],
        'generation_reads_source':False,'hard_checks':hard,'all_hard_checks_passed':bool(all_hard),
        'fidelity_metrics':metrics,'amount_detail_checks':amount_details,
        'country_type_medians':{'eligible_groups':len(eligible),'within_25_percent':int(eligible.generated_to_source_median.between(.75,1.25).sum())},
        'training':'Pre-July only; July was previously explored during original rule discovery.',
        'interpretation':'A full-schema standalone simulation with declared approximations, not an identified original generator.',
        'seconds':round(time.monotonic()-started,2),'limitations':manifest['model_summary']['limitations']}
    (output/'validation.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    pd.concat(distributions,ignore_index=True).to_csv(output/'distributions.csv',index=False)
    groups.to_csv(output/'country_type_amount_medians.csv',index=False)
    print(json.dumps({'all_hard_checks_passed':all_hard,'hard_checks':hard,'validation_seconds':report['seconds']},indent=2),flush=True)
    con.close()
    return report


def extra_diagnostics(work,generated,output):
    """Expose account-network and text-template gaps beyond structural validity."""
    files,manifest=generated_files(generated);work=Path(work);output=Path(output)
    import duckdb
    con=duckdb.connect(str(work/'source_profiles.duckdb'),read_only=True);con.execute("SET memory_limit='3GB'");con.execute('SET threads=4')
    con.execute(f"SET temp_directory={sql_literal(output/'extras_spill')}")
    con.register('generated_records',con.read_parquet(files))
    topology=[]
    for pop,table,sidecols in [('source','pay',[('sender','sacct'),('receiver','racct'),('pair','sacct,racct')]),
                              ('generated','generated_records',[('sender','ORDERING_ACCOUNT'),('receiver','BENEFICIARY_ACCOUNT'),('pair','ORDERING_ACCOUNT,BENEFICIARY_ACCOUNT')])]:
        for role,keys in sidecols:
            stats=con.execute(f"""SELECT count(*),sum(n),sum((n=1)::INTEGER),sum(CASE WHEN n>1 THEN n ELSE 0 END),max(n)
                FROM (SELECT count(*) AS n FROM {table} GROUP BY {keys})""").fetchone()
            topology.append({'population':pop,'role':role,'distinct_entities_or_pairs':stats[0],'payments':stats[1],
                'singleton_entities_or_pairs':stats[2],'payments_on_repeated_entities_or_pairs':stats[3],
                'repeated_payment_share':stats[3]/stats[1],'largest_payment_count':stats[4]})
    formatting=[]
    for pop,table,cols in [('source','pay',[('sender','sfmt','sdlen'),('receiver','rfmt','rdlen')]),
                          ('generated','generated_records',[('sender',"contains(ORDERING_DETAILS,chr(10)||'1/')",'length(ORDERING_DETAILS)'),
                                                            ('receiver',"contains(BENEFICIARY_DETAILS,chr(10)||'1/')",'length(BENEFICIARY_DETAILS)')])]:
        for role,fmt,length in cols:
            es='es' if pop=='source' else 'EPOCH_SECONDS'
            stats=con.execute(f'SELECT count(*),avg(({fmt})::INTEGER),median({length}),quantile_cont({length},.9) FROM {table} WHERE {es}>={CUT}').fetchone()
            formatting.append({'population':pop,'period':'July','role':role,'n':stats[0],'structured_share':stats[1],
                               'median_detail_length':stats[2],'p90_detail_length':stats[3]})
    source_format_cache=work/'source_iban_shares.json'
    if not source_format_cache.exists():
        source=work/'official_source.csv'
        rows=con.execute(f"""SELECT EPOCH_SECONDS>={CUT} AS july,count(*) AS n,
            avg(contains(ORDERING_TOKENS,'<iban:')::INTEGER) AS s,
            avg(contains(BENEFICIARY_TOKENS,'<iban:')::INTEGER) AS r,
            avg((list_max(list_transform(string_split(ORDERING_DETAILS,chr(10)),lambda x:length(x)))>35)::INTEGER),
            avg((list_max(list_transform(string_split(BENEFICIARY_DETAILS,chr(10)),lambda x:length(x)))>35)::INTEGER)
            FROM read_csv({sql_literal(source)}) GROUP BY 1""").fetchall()
        source_format_cache.write_text(json.dumps([{'july':r[0],'n':r[1],'sender_iban_share':r[2],'receiver_iban_share':r[3],
                                                   'sender_overlong_line_share':r[4],'receiver_overlong_line_share':r[5]} for r in rows],indent=2)+'\n')
    source_iban=json.loads(source_format_cache.read_text())
    generated_iban=con.execute(f"""SELECT count(*),avg(contains(ORDERING_TOKENS,'<iban:')::INTEGER),avg(contains(BENEFICIARY_TOKENS,'<iban:')::INTEGER),
        avg((list_max(list_transform(string_split(ORDERING_DETAILS,chr(10)),lambda x:length(x)))>35)::INTEGER),
        avg((list_max(list_transform(string_split(BENEFICIARY_DETAILS,chr(10)),lambda x:length(x)))>35)::INTEGER)
        FROM generated_records WHERE EPOCH_SECONDS>={CUT}""").fetchone()
    scam_labels="('ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM')"
    pool=[]
    for pop,table,es,label,account in [('source','pay','es','label','racct'),('generated','generated_records','EPOCH_SECONDS','ANOMALY_TYPE','BENEFICIARY_ACCOUNT')]:
        hit,n=con.execute(f"""WITH pool AS (SELECT DISTINCT {account} AS a FROM {table} WHERE {es}<{CUT} AND {label} IN {scam_labels})
            SELECT count(*) FILTER (WHERE {account} IN(SELECT a FROM pool)),count(*) FROM {table}
            WHERE {es}>={CUT} AND {label} IN {scam_labels}""").fetchone()
        pool.append({'population':pop,'July_scam_payments':n,'to_previous_scam_receiver':hit,'share':hit/n if n else None})
    result={'seed':manifest['seed'],'rows':manifest['rows'],'topology':topology,'party_text':formatting,
            'source_iban_shares':source_iban,'generated_July_iban_shares':{'n':generated_iban[0],'sender':generated_iban[1],'receiver':generated_iban[2],
                'sender_overlong_line_share':generated_iban[3],'receiver_overlong_line_share':generated_iban[4]},
            'previous_scam_receiver_share':pool,
            'interpretation':'These diagnose explicitly approximated mechanisms; their mismatch is not hidden by hard-check success.'}
    (output/'additional_diagnostics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');con.close()
    print('Account topology and party-text diagnostics saved',flush=True)
    return result
