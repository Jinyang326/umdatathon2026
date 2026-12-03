"""Pre-period distribution calibration of the generator."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from notebook_support import infer_rates
from route_refinements import prepare_routes
from synthetic_generator import CUT, generated_files, mix64


def uniforms(tags, seed, salt):
    return (mix64(np.asarray(tags, dtype=np.uint64) + np.uint64(seed + salt)) >> np.uint64(11)) / 2**53


def currency_counts(con, table, currency_names, cutoff):
    prepare_routes(con, table, fit_home=(table == 'pay'))
    # Use a topology available before assigning currency. Every category with a
    # positive target must be feasible on the route, including the off-route case.
    rows = con.execute("""WITH r AS (
        SELECT least(len(nodes),4) AS k,first_home AS home,cur,
          coalesce(node_home[2]<>first_home,false) AS crosses,
          len(list_filter(node_home, x -> x<>first_home AND x IS DISTINCT FROM node_home[2]))>0 AS later,
          CASE WHEN cur=first_home THEN 0 WHEN cur=node_home[2] THEN 1
               WHEN list_contains(node_home,cur) THEN 2 ELSE 3 END AS category
        FROM route_currencies WHERE first_home IS NOT NULL AND es<?)
        SELECT k,home,crosses,later,category,cur,count(*) FROM r GROUP BY ALL""", [cutoff]).fetchall()
    size = len(currency_names)
    index = {code:i for i,code in enumerate(currency_names)}
    counts = np.zeros((3*size*4,4,size), dtype=np.int64)
    for length,home,crosses,later,category,code,n in rows:
        key = ((length-2)*size + index[home])*4 + crosses*2 + later
        counts[key,category,index[code]] += n
    return counts


def fit_currency(source, baseline):
    a,b = source.sum(axis=2),baseline.sum(axis=2)
    p = a / np.maximum(1,a.sum(axis=1,keepdims=True))
    q = b / np.maximum(1,b.sum(axis=1,keepdims=True))
    support = np.minimum(a.sum(axis=1),b.sum(axis=1))[:,None]
    # Move only the excess V6 mass, shrinking sparse cells towards their parent.
    move = np.maximum(q-p,0) / np.maximum(q,1e-15) * support/(support+32)
    deficit = np.maximum(p-q,0)
    cdf = np.cumsum(deficit,axis=1)/np.maximum(deficit.sum(axis=1,keepdims=True),1e-15)
    return {'move':move,'cdf':cdf,'weights':source}


def route_currency(model, path, pc, base, tags, seed):
    home = model['currency_home_v4'][model['bank_country'][np.maximum(path,0)]].copy()
    home[path<0] = -1
    first,second = home[:,0],home[:,1]
    other = (home>=0)&(home!=first[:,None])&(home!=second[:,None])
    size = len(model['currency_names'])
    key = ((np.minimum(pc,4)-2)*size + np.maximum(first,0))*4 + 2*((second>=0)&(second!=first)) + other.any(axis=1)
    category = np.select([base==first,base==second,(home==base[:,None]).any(axis=1)], [0,1,2],default=3)
    fitted = model['v7_currency']
    active = np.flatnonzero((first>=0)&(uniforms(tags,seed,120001)<fitted['move'][key,category]))
    result = base.copy()
    target = np.sum(uniforms(tags[active],seed,120011)[:,None]>=fitted['cdf'][key[active]],axis=1).clip(max=3)
    result[active[target==0]] = first[active[target==0]]
    result[active[target==1]] = second[active[target==1]]
    for choice in (2,3):
        rows = active[target==choice]
        if not len(rows):
            continue
        available = np.zeros((len(rows),size+1),dtype=bool)
        available[np.arange(len(rows))[:,None],home[rows]] = True
        available = available[:,:size]
        if choice==3:
            available = ~available
        else:
            available[np.arange(len(rows)),first[rows]] = False
            valid = second[rows]>=0
            available[np.flatnonzero(valid),second[rows][valid]] = False
        weights = np.cumsum(available*(fitted['weights'][key[rows],choice]+0.01),axis=1)
        supported = weights[:,-1]>0
        draws = uniforms(tags[rows],seed,120031)*weights[:,-1]
        result[rows[supported]] = (weights[supported]<=draws[supported,None]).sum(axis=1)
    return result


def duration_quantiles(con, table, cutoff):
    # Infrequent route lengths share the last group. Pin the extrapolated
    # tails to the parent's additive slope outside the supported quantiles.
    probabilities = np.linspace(.0005,.9995,1001).tolist()
    return dict(con.execute(f"""SELECT least(pc,6),quantile_disc(dur,?) FROM {table}
        WHERE label='' AND es<? GROUP BY 1""",[probabilities,cutoff]).fetchall())


def calibrate_duration(duration, pc, curves, record_tags=None, seed=0):
    result = duration.copy()
    tags_arr = np.asarray(record_tags, dtype=np.uint64) if record_tags is not None else None
    for length,(x,y) in curves.items():
        take = np.minimum(pc,6)==length
        if not np.any(take):
            continue
        values = duration[take].astype(np.float64)
        if tags_arr is not None:
            from synthetic_generator import mix64
            hi = values > 60.0
            if np.any(hi):
                u_pre = ((mix64(tags_arr[take][hi] + np.uint64(seed + 88101)) >> np.uint64(11)).astype(np.float64)) * (1.0 / (1 << 53))
                values = values.copy()
                values[hi] = values[hi] + (u_pre - 0.5)
            cont = values + np.interp(values, x, y - x)
            u_rnd = ((mix64(tags_arr[take] + np.uint64(seed + 88109)) >> np.uint64(11)).astype(np.float64)) * (1.0 / (1 << 53))
            rounded = np.where(cont > 60.0, np.floor(cont + u_rnd), np.rint(cont))
            result[take] = np.maximum(1, rounded).astype(np.int64)
        else:
            result[take] = np.maximum(1,np.rint(values+np.interp(values,x,y-x))).astype(np.int64)
    return result


def calibrate_covered_durations(duration, pc, ttype, curves, record_tags, seed):
    """Apply pre-July Covered duration quantile mapping after short-duration redistribution."""
    from synthetic_generator import mix64
    result = duration.copy()
    tags_arr = np.asarray(record_tags, dtype=np.uint64)
    is_cov = (ttype == 'Covered')
    for length, (x, y) in curves.items():
        take = is_cov & (np.minimum(pc, 6) == length)
        if not np.any(take):
            continue
        vals = duration[take].astype(np.float64)
        hi = vals > 60.0
        if np.any(hi):
            u_pre = ((mix64(tags_arr[take][hi] + np.uint64(seed + 88211)) >> np.uint64(11)).astype(np.float64)) * (1.0 / (1 << 53))
            vals = vals.copy()
            vals[hi] = vals[hi] + (u_pre - 0.5)
        cont = vals + np.interp(vals, x, y - x)
        u_rnd = ((mix64(tags_arr[take] + np.uint64(seed + 88217)) >> np.uint64(11)).astype(np.float64)) * (1.0 / (1 << 53))
        result[take] = np.maximum(1, np.floor(cont + u_rnd)).astype(np.int64)
    return result


def redistribute_short_durations(duration, participants, record_tags, seed, curves):
    """Split crowded seconds across nearby ranks in the observed short-duration distribution."""
    from synthetic_generator import mix64

    for group, (generated_cdf, reference_cdf) in curves.items():
        rows = np.flatnonzero(np.minimum(participants, 6) == group)
        seconds = duration[rows]
        ranks = mix64(record_tags[rows] + np.uint64(seed + 43777)) >> np.uint64(11)
        fractions = ranks.astype(np.float64) * (1.0 / (1 << 53))
        left, right = generated_cdf[seconds - 1], generated_cdf[seconds]
        quantiles = np.minimum(left + (right - left) * fractions, np.nextafter(1.0, 0.0))
        supported = right > left
        duration[rows[supported]] = np.searchsorted(reference_cdf, quantiles[supported], side="right")


def fit_curves(source, base):
    curves = {}
    for length in source.keys() & base.keys():
        before = np.asarray(base[length],dtype=float)
        after = np.asarray(source[length],dtype=float)
        x,indices,counts = np.unique(before,return_index=True,return_counts=True)
        # Tied parent observations receive the middle target rank.
        curves[length] = (x,after[indices+(counts-1)//2])
    return curves


def fit_day_rates(con, model, cutoff):
    import duckdb
    training = con.execute("""SELECT cur,dy,amt,la,label FROM pay WHERE es<? AND label=''""",[cutoff]).df()
    with duckdb.connect(config={'threads':4}) as rate_con:
        rate_con.register('pay',training)
        rates = infer_rates(rate_con)
    start = model['source_start']//86400
    days = cutoff//86400-start
    table = np.tile(model['rates'],(days,1))
    names = {cur:i for i,cur in enumerate(model['currency_names'])}
    good = rates[rates.support>=5]
    for row in good.itertuples():
        table[row.dy-start,names[row.cur]] = row.rate
    return table, len(good)


def simulated_rates(history, days, seed):
    # Draw synchronized seven-day blocks across currencies to preserve
    # within-week variation and shared movements. Each new date has one rate.
    if days<=len(history):
        return history[:days].copy()
    rng = np.random.default_rng(seed+331533)
    block = min(7,len(history))
    extra = days-len(history)
    starts = rng.integers(0,len(history)-block+1,(extra+block-1)//block)
    return np.vstack((history,history[(starts[:,None]+np.arange(block)).ravel()[:extra]]))


def fit_amounts(con,model,cutoff):
    groups = []
    for table, country in [('pay','sc'),('baseline_projection','sc')]:
        groups.append(con.execute(f"""SELECT {country},sb,rb,count(*) AS n,median(log10(amt)) AS center,
            count(*) FILTER (WHERE amt=.01) AS cents,count(*) FILTER (WHERE amt<=1) AS small
            FROM {table} WHERE label='' AND es<? GROUP BY 1,2,3""",[cutoff]).df())
    joined = groups[0].merge(groups[1],on=['sc','sb','rb'],suffixes=('_source','_base'))
    offsets = np.zeros((len(model['countries']),2,2))
    cent_probability = np.zeros((2,2))
    countries = {c:i for i,c in enumerate(model['countries'])}
    for row in joined.itertuples():
        support = min(row.n_source,row.n_base)
        if support>=300:
            offsets[countries[row.sc],int(row.sb),int(row.rb)] = (row.center_source-row.center_base)*support/(support+1000)
    for (sb,rb),data in joined.groupby(['sb','rb']):
        source_rate = data.cents_source.sum()/data.n_source.sum()
        expected = source_rate*data.n_base.sum()
        cent_probability[int(sb),int(rb)] = np.clip((expected-data.cents_base.sum())/
            max(1,data.small_base.sum()-data.cents_base.sum()),0,1)
    return offsets,cent_probability


def reprice_ordinary(generator,frame,es,cur,sb,rb,ob,tags,ordinary,amount_seed):
    from notebook_support import generate_amounts
    model = generator.m
    rates = generator.daily_fx[es//86400-generator.days[0],cur]
    cur_names = np.asarray(model['currency_names'])[cur]
    fx_jitter = float(model.get('fx_row_jitter', 0.0))
    if fx_jitter > 0.0:
        non_usd = cur_names != 'USD'
        rates = rates.copy()
        rates[non_usd] *= 1.0 + fx_jitter * (2.0 * uniforms(tags[non_usd], generator.seed, 332029) - 1.0)
    sender,receiver = sb.astype(int),rb.astype(int)
    adjustment = model['v7_amount_offset'][model['bank_country'][ob],sender,receiver]
    updated = frame.assign(expected=frame.expected+adjustment,rate=rates,cur=cur_names)
    _,amount = generate_amounts(updated,model['amount'],amount_seed)
    tiny = (amount<=1)&(uniforms(tags,generator.seed,332020)<model['v7_cent'][sender,receiver])
    amount[tiny] = .01
    return amount[ordinary]


def fit_text(con, source_path, cutoff):
    from synthetic_generator import sql_literal
    # Save only joint template presence and aggregate detail-length quantiles.
    rows = con.execute(f"""WITH parties AS (
        SELECT unnest([0,1]) AS role,unnest([ORDERING_TYPE,BENEFICIARY_TYPE]) AS typ,
          unnest([ORDERING_DETAILS,BENEFICIARY_DETAILS]) AS detail,
          unnest([ORDERING_TOKENS,BENEFICIARY_TOKENS]) AS tokens
        FROM read_csv({sql_literal(source_path)}) WHERE EPOCH_SECONDS<? AND coalesce(ANOMALY_TYPE,'')='')
        SELECT role,typ='B',contains(detail,chr(10)||'1/'),
          contains(tokens,'<street:'),contains(tokens,'<city:'),count(*),
          quantile_disc(length(detail),?) FROM parties GROUP BY 1,2,3,4,5""",
        [cutoff,np.linspace(0,1,101).tolist()]).fetchall()
    return {(r,b,s):[(street,city,n,np.asarray(q)) for rr,bb,ss,street,city,n,q in rows if (rr,bb,ss)==(r,b,s)]
            for r,b,s,*_ in rows}


def word_pools(generator):
    # All alternatives are freshly generated strings or complete words from them.
    pools = []
    for words in (generator.people,generator.companies,generator.addresses,generator.cities):
        variants = set(words)
        variants.update(word.split()[0] for word in words)
        if words is generator.addresses:
            variants.update(str(word)+' Suite '+str(i%900+1) for i,word in enumerate(words))
        strings = np.asarray(sorted(variants,key=lambda w:(len(w),w)),dtype=object)
        lengths = np.array([len(x) for x in strings])
        pools.append((strings,lengths))
    return pools


def nearest_words(pool, target, u):
    strings,lengths = pool
    right = np.searchsorted(lengths,target).clip(0,len(lengths)-1)
    left = np.maximum(0,right-1)
    wanted = np.where(np.abs(lengths[left]-target)<np.abs(lengths[right]-target),lengths[left],lengths[right])
    low = np.searchsorted(lengths,wanted)
    high = np.searchsorted(lengths,wanted,side='right')
    return strings[low+(u*(high-low)).astype(int)]


def party_layout(generator,fields,side,role,business,ids,tags):
    style = fields[side+'struct']
    account_len = np.fromiter((len(x)-6 for x in fields[side+'acc']),dtype=int,count=len(ids))
    # Style may vary on receipt, but identical event tags reproduce the full text.
    actor_hash = mix64(ids+np.uint64(generator.seed+31337*role))
    street = np.ones(len(ids),dtype=bool)
    city = street.copy()
    target = np.zeros(len(ids),dtype=int)
    for (r,b,s),patterns in generator.m['v7_text'].items():
        if r!=role:
            continue
        take = np.flatnonzero((business==b)&(style==s))
        weights = np.cumsum([row[2] for row in patterns])
        selected = np.searchsorted(weights,uniforms(actor_hash[take],0,401)*weights[-1],side='right')
        for i,(has_street,has_city,_,quantiles) in enumerate(patterns):
            here = take[selected==i]
            street[here],city[here] = has_street,has_city
            target[here] = quantiles[(uniforms(actor_hash[here],0,409)*100).astype(int)]
    # Fixed syntax includes the account, separator lines and the country code.
    fixed = account_len + 1+1+1+2 + 5*style.astype(int) + (1+2*style.astype(int))*street + city
    budget = np.maximum(1,target-fixed)
    name_len = np.rint(budget/(1+1.45*street+.65*city)).astype(int)
    for b in (False,True):
        take = business==b
        fields[side+'name'][take] = nearest_words(generator.word_pools[int(b)],name_len[take],uniforms(actor_hash[take],0,421))
    used = np.fromiter((len(x) for x in fields[side+'name']),dtype=int,count=len(ids))
    remaining = budget-used
    fields[side+'addr'] = nearest_words(generator.word_pools[2],remaining/(1+.45*city),uniforms(actor_hash,0,431))
    used_address = np.fromiter((len(x) for x in fields[side+'addr']),dtype=int,count=len(ids))
    fields[side+'city'] = nearest_words(generator.word_pools[3],remaining-street*used_address,uniforms(actor_hash,0,433))
    fields[side+'street_present'],fields[side+'city_present'] = street,city


def fit_event_gaps(con,cutoff):
    # Exclude boundary-crossing events without looking beyond the fit cutoff.
    rows = con.execute("""WITH t AS (SELECT label,sacct,racct,es,
        min(es) OVER w AS begin_time,max(es) OVER w AS end_time,count(*) OVER w AS size,
        es-lag(es) OVER (PARTITION BY label,sacct,racct ORDER BY es) AS gap
        FROM pay WHERE es<? AND label IN ('ROMANCE_SCAM','DUPLICATE_PAYMENT')
        WINDOW w AS (PARTITION BY label,sacct,racct))
        SELECT label,size,quantile_disc(gap,?) FROM t WHERE gap>0 AND end_time<?-7200
        AND begin_time>(SELECT min(es) FROM train)+7200 AND end_time-begin_time<=7200
        GROUP BY 1,2 HAVING count(*)>=20""",[cutoff,np.linspace(.005,.995,101).tolist(),cutoff]).fetchall()
    return {(kind,k):np.asarray(q) for kind,k,q in rows}


def event_times(timestamps, indices, kind, model, tags, seed, end):
    q = model['v7_event_gaps'].get((kind,len(indices)))
    if q is None:
        return
    start = timestamps[indices[0]]
    u = uniforms(tags[indices[0]]+np.arange(1,len(indices),dtype=np.uint64),seed,590171)
    steps = np.maximum(1,np.interp(u,np.linspace(.005,.995,len(q)),q).round()).astype(int)
    span = steps.cumsum()
    if span[-1]>7199:
        span = np.maximum.accumulate(np.rint(span*(7199/span[-1])).astype(int)-np.arange(len(span)))+np.arange(len(span))
    timestamps[indices[1:]] = np.minimum(end-1,start+span)



def fit_network(con,model,cutoff):
    from three_bank_routes import JointCounts
    sources = [('pay','racct','bb','es','label'),
               ('v6_calibration','BENEFICIARY_ACCOUNT','BENEFICIARY_BIC8','EPOCH_SECONDS','ANOMALY_TYPE')]
    affiliation,prior = [],[]
    for table,account,bank,es,label in sources:
        extra,total,actors = con.execute(f"""WITH edges AS (
            SELECT {account} AS a,{bank},count(*) AS n FROM {table} WHERE {es}<? AND {label}='' GROUP BY 1,2),
            sums AS (SELECT a,sum(n) AS total,max(n) AS primary_n,count(*) AS banks FROM edges GROUP BY 1)
            SELECT sum(total-primary_n),sum(total),count(*) FILTER(WHERE banks>1) FROM sums""",[cutoff]).fetchone()
        affiliation.append({'secondary_payments':int(extra),'payments':int(total),'multibank':int(actors)})
        folds = []
        for cut in np.arange(model['source_start']//86400+15,cutoff//86400-13,15)*86400:
            hit,n = con.execute(f"""WITH a AS (SELECT {es} AS t,{account} AS id FROM {table}
                WHERE {label} IN ('CEO_SCAM','ROMANCE_SCAM','ACCOUNT_REPLACEMENT_SCAM') AND {es}<?)
                SELECT count(*) FILTER(WHERE id IN(SELECT id FROM a WHERE t<?)),count(*) FROM a WHERE t>=?""",
                [int(cut)+14*86400,int(cut),int(cut)]).fetchone()
            if n:
                folds.append({'start':int(cut),'hits':hit,'total':n})
        prior.append(folds)
    roster=model['global_receiver']
    alias=roster['sampler']
    keys=np.repeat(alias.keys,alias.sampler.size[:len(alias.keys)])
    actors=alias.sampler.values[:len(keys)]
    supported=keys//(2*len(model['residence_names']))!=roster['bank'][actors]
    edges=JointCounts(keys[supported],actors[supported],np.ones(supported.sum(),dtype=np.int64))
    rate=lambda data: data['secondary_payments']/data['payments']
    novelty=roster.get('sampling_tail_probability',roster['fit']['tail_probability'])
    fraction=float(np.clip((rate(affiliation[0])-rate(affiliation[1]))/max(novelty,1e-9),0,1))
    # Existing V6 draws concentrate secondary payments in fewer observed actors.
    multiplicity=lambda a:a['secondary_payments']/max(1,a['multibank'])
    redistribute=float(np.clip(1-multiplicity(affiliation[0])/multiplicity(affiliation[1]),0,1))
    reuse=[sum(row['hits'] for row in folds)/max(1,sum(row['total'] for row in folds)) for folds in prior]
    fresh=float(np.clip(1-np.sqrt(reuse[0]/max(reuse[1],1e-9)),0,1))
    return edges,{'affiliations':affiliation,'earlier_scam_windows':prior,'novelty_redirect':fraction,
                  'secondary_redistribution':redistribute,'additional_scam_novelty':fresh}


def refine_receiver(model,keys,selected,tags,seed,banks):
    edges,params=model['v7_edges'],model['v7_network']
    alternate=(selected>=0)&(model['global_receiver']['bank'][np.maximum(selected,0)]!=banks)
    probability=np.where(selected<0,params['novelty_redirect'],alternate*params['secondary_redistribution'])
    at=edges.lookup(keys)
    take=np.flatnonzero((edges.support[at]>0)&(uniforms(tags,seed,291011)<probability))
    result=selected.copy()
    result[take]=edges.draw(at[take],uniforms(tags[take],seed,291023))
    return result


def calendar_weights(history, days, cutoff_day, parent_weights, window_total=None):
    past=days<cutoff_day
    weights=parent_weights.copy()
    if len(history)!=past.sum() or len(history)==0 or not (~past).any():
        raise ValueError('Calendar window does not match the fitted daily counts')
    total=history.sum()
    if window_total is not None and window_total<=total:
        raise ValueError('Supplied full-window total must exceed fitted historical payments')
    past_mass=parent_weights[past].sum() if window_total is None else total/window_total
    weights[past]=past_mass*history/total
    weights[~past]=(1-past_mass)*parent_weights[~past]/parent_weights[~past].sum()
    return weights/weights.sum()



def fit_fidelity(con, model, baseline_dir, parent_hash, *, cutoff=CUT):
    if model.get('version')!=6 or cutoff>CUT or cutoff<=model['source_start']:
        raise ValueError('V7 requires an earlier fit window and a frozen V6 parent')
    files,manifest = generated_files(baseline_dir)
    if manifest['model_sha256']!=parent_hash or manifest['calibration_source_sha256']!=model['source_sha256']:
        raise ValueError('Calibration simulation does not match the frozen V6 parent')
    con.register('v6_calibration',con.read_parquet(files))
    con.execute("""CREATE OR REPLACE TEMP VIEW baseline_projection AS SELECT EPOCH_SECONDS AS es,
        ANOMALY_TYPE AS label, BIC8_PATH AS route, CURRENCY_CODE AS cur, TOTAL_DURATION AS dur,
        substr(ORDERING_BIC8,5,2) AS sc, PARTICIPANT_COUNT AS pc, USD_AMOUNT AS amt,ORDERING_TYPE='B' AS sb,BENEFICIARY_TYPE='B' AS rb
        FROM v6_calibration""")
    src = currency_counts(con,'pay',model['currency_names'],cutoff)
    sim = currency_counts(con,'baseline_projection',model['currency_names'],cutoff)
    durations = [duration_quantiles(con,table,cutoff) for table in ('pay','baseline_projection')]
    rates,rate_days = fit_day_rates(con,model,cutoff)
    offsets,cents = fit_amounts(con,model,cutoff)
    source_path=Path(con.execute("SELECT path FROM duckdb_databases() WHERE path IS NOT NULL LIMIT 1").fetchone()[0]).parent/'official_source.csv'
    text = fit_text(con,source_path,cutoff)
    event_gaps=fit_event_gaps(con,cutoff)
    edges,network=fit_network(con,model,cutoff)
    daily=con.execute("SELECT dy,count(*) FROM pay WHERE es<? GROUP BY dy ORDER BY dy",[cutoff]).fetchall()
    history=np.zeros(cutoff//86400-model['source_start']//86400,dtype=np.int64)
    for day,n in daily:
        history[day-model['source_start']//86400]=n
    return {**model,'v7_history':history,'v7_edges':edges,'v7_network':network,'v7_amount_offset':offsets,'v7_cent':cents,'v7_event_gaps':event_gaps,'v7_text':text,'version':7,'v7_currency':fit_currency(src,sim),
            'v7_duration':fit_curves(*durations),'v7_rates':rates,
            'v7_fit':{'cutoff':cutoff,'mapped_source_rows':int(src.sum()),'mapped_baseline_rows':int(sim.sum()),
                'network':network,'supported_currency_days':rate_days,'baseline_seed':manifest['seed'],'baseline_rows':manifest['rows'],
                'parent_sha256':parent_hash,'fit_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}

