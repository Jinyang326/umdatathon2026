"""Pre-July-only refinements for activity, recurring payees and account formats.

Frequency histograms and representation templates are fitted observations, not
identified original selection algorithms. No source account IDs are serialized.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import least_squares


NEW_SLOT = 1 << 29
POOL_SLOT = 1 << 30
VIRTUAL_SLOT = NEW_SLOT + POOL_SLOT
SLOT_MASK = (1 << 29) - 1


def fit_frequency_moments(counts, multiplicity):
    """Fit discounted activity plus a singleton tail to two training moments."""
    c,f=np.asarray(counts,float),np.asarray(multiplicity,float)
    n=float(np.dot(c,f));k=float(f.sum());single=float(f[c==1].sum())
    def expected(d,tail):
        lam=n*(1-tail)*(c-d)/(n-d*k)
        return np.dot(f,-np.expm1(-lam))+n*tail,np.dot(f,lam*np.exp(-lam))+n*tail
    def residual(x):
        a,b=expected(*x)
        return [(a-k)/max(k,1),(b-single)/max(single,1)]
    result=least_squares(residual,[min(.9,single/max(k,1)),max(1e-5,single/n/2)],
                         bounds=([0,0],[.999999,.95]),xtol=1e-12,ftol=1e-12,gtol=1e-12)
    d,tail=map(float,result.x);pk,ps=expected(d,tail)
    return {'discount':d,'tail_probability':tail,'observations':int(n),'entities':int(k),
            'singletons':int(single),'expected_entities_at_training_size':float(pk),
            'expected_singletons_at_training_size':float(ps),
            'moment_relative_error':float(np.linalg.norm(residual(result.x)))}


def activity_sampler(histogram):
    """Synthesize weighted actor ranks from count histograms, not source actors."""
    from synthetic_generator import ConditionalAlias
    total=histogram.groupby('count',as_index=False).entities.sum()
    fit=fit_frequency_moments(total['count'],total.entities)
    global_singleton_share=fit['singletons']/fit['observations']
    tables={}
    for key,g in histogram.groupby('key',sort=True):
        g=g.sort_values('count',ascending=False)
        frequency=np.repeat(g['count'].to_numpy(),g.entities.to_numpy(dtype=int)).astype(float)
        singleton_fraction=float(np.sum(frequency==1)/frequency.sum())
        tail=min(.99,fit['tail_probability']*singleton_fraction/max(global_singleton_share,1e-12))
        old=np.maximum(frequency-fit['discount'],1e-8)
        weights=np.r_[old*(1-tail)/old.sum(),tail]
        tables[int(key)]=(np.r_[np.arange(len(old),dtype=np.int64),-1],weights)
    return ConditionalAlias(tables,tables,([-1],[1.])),fit


def receiver_slots(model,keys,sender_ids,draw_tags,seed,preference):
    """Weighted independent payees mixed with a stable preferred payee per context."""
    from synthetic_generator import mix64
    keys=np.asarray(keys,dtype=np.int64);tags=np.asarray(draw_tags,dtype=np.uint64)
    h=mix64(tags+keys.astype(np.uint64)*np.uint64(1000003)+np.uint64(seed))
    base=model['receiver_activity'].draw_uniform(keys,(h%2**32)/2**32,(mix64(h)%2**32)/2**32)
    base=np.where(base<0,NEW_SLOT+(tags & np.uint64(SLOT_MASK)).astype(np.int64),base)
    preferred=mix64(np.asarray(sender_ids,dtype=np.uint64)+keys.astype(np.uint64)*np.uint64(1000033)+np.uint64(seed))
    anchor=model['receiver_activity'].draw_uniform(keys,(preferred%2**32)/2**32,(mix64(preferred)%2**32)/2**32)
    anchor=np.where(anchor<0,VIRTUAL_SLOT+(preferred & np.uint64(SLOT_MASK)).astype(np.int64),anchor)
    gate=(mix64(h+np.asarray(sender_ids,dtype=np.uint64))%2**32)/2**32
    return np.where(gate<preference,anchor,base).astype(np.uint64)


def calibrate_preference(con,model):
    """Choose the recurring-payee fraction against training pair reuse only."""
    from synthetic_generator import mix64
    nr=len(model['residence_names']);rci={c:i for i,c in enumerate(model['residence_names'])}
    contexts=con.execute("""SELECT a.id AS ob,b.id AS bb,sb,rb,rc FROM train p
        JOIN banks a ON p.ob=a.code JOIN banks b ON p.bb=b.code
        WHERE label='' ORDER BY es,sacct,racct""").df()
    n=len(contexts);rng=np.random.default_rng(20261116)
    sk=contexts.ob.to_numpy(dtype=np.int64)*2+contexts.sb.to_numpy(dtype=int)
    si=model['sender_activity'].draw(sk,rng)
    si=np.where(si<0,NEW_SLOT+np.arange(n),si).astype(np.uint64)
    sid=contexts.ob.to_numpy(dtype=np.uint64)*np.uint64(2**32)+contexts.sb.to_numpy(dtype=np.uint64)*np.uint64(2**31)+si
    rc=contexts.rc.map(rci).to_numpy(dtype=np.int64)
    rk=(contexts.bb.to_numpy(dtype=np.int64)*2+contexts.rb.to_numpy(dtype=int))*nr+rc
    prefix=contexts.bb.to_numpy(dtype=np.uint64)*np.uint64(2**40)+contexts.rb.to_numpy(dtype=np.uint64)*np.uint64(2**39)+rc.astype(np.uint64)*np.uint64(2**31)
    tags=np.arange(n,dtype=np.uint64)
    base=prefix+receiver_slots(model,rk,sid,tags,20261116,0)
    anchor=prefix+receiver_slots(model,rk,sid,tags,20261116,1)
    # Reuse exactly the gates used by the generation function.
    h=mix64(tags+rk.astype(np.uint64)*np.uint64(1000003)+np.uint64(20261116))
    gate=(mix64(h+sid)%2**32)/2**32
    source=con.execute("""SELECT sum(CASE WHEN n>1 THEN n ELSE 0 END)::DOUBLE/sum(n) FROM
        (SELECT sacct,racct,count(*) AS n FROM train WHERE label='' GROUP BY sacct,racct)""").fetchone()[0]
    hashed_sender=mix64(sid)
    def share(p):
        keys=hashed_sender ^ mix64(np.where(gate<p,anchor,base))
        _,counts=np.unique(keys,return_counts=True)
        return float(counts[counts>1].sum()/n)
    low,high=0.,1.;f0,f1=share(0),share(1);history=[(0.,f0),(1.,f1)]
    if source<=f0:p=0.
    elif source>=f1:p=1.
    else:
        for _ in range(7):
            p=(low+high)/2;fp=share(p);history.append((p,fp))
            if fp<source:low=p
            else:high=p
        p=min(history,key=lambda x:abs(x[1]-source))[0]
    return float(p),{'training_payments':n,'target_repeated_pair_payment_share':float(source),
                     'independent_weighted_accounts_share':f0,'fully_preferred_payees_share':f1,
                     'selected_probability':float(p),'training_grid':history,
                     'scope':'Calibrated on pre-July unlabelled contexts; hash-based pair counts are a calibration approximation.'}


def fit_refinements(con,model,source):
    """Fit new components with an explicit cutoff in every source query."""
    from synthetic_generator import CUT,ConditionalAlias,sql_literal
    print('Fitting activity histograms and recurring-payee preference before July',flush=True)
    nr=len(model['residence_names']);rci={c:i for i,c in enumerate(model['residence_names'])}
    rows=[]
    for side,acc,bank,business in [('sender','sacct','ob','sb'),('receiver','racct','bb','rb')]:
        residence=',rc' if side=='receiver' else ''
        f=con.execute(f"""SELECT id,business{residence},n AS count,count(*) AS entities FROM
            (SELECT b.id,p.{business} AS business{residence},p.{acc},count(*) AS n FROM train p
             JOIN banks b ON p.{bank}=b.code WHERE label='' GROUP BY ALL) GROUP BY ALL""").df()
        if side=='sender':key=f.id.astype(np.int64)*2+f.business.astype(int)
        else:key=(f.id.astype(np.int64)*2+f.business.astype(int))*nr+f.rc.map(rci)
        f=f.assign(key=key)
        model[side+'_activity'],moments=activity_sampler(f[['key','count','entities']])
        rows.append({'role':side,**moments})
    model['activity_moment_fits']=rows
    model['payee_preference'],model['payee_preference_fit']=calibrate_preference(con,model)

    print('Fitting shared scam-receiver event activity before July',flush=True)
    hist=con.execute("""SELECT n AS count,count(*) AS entities FROM
        (SELECT racct,count(*) AS n FROM (SELECT label,sacct,racct FROM train
          WHERE label IN ('ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM') GROUP BY ALL)
         GROUP BY racct) GROUP BY n""").df().assign(key=0)
    model['scam_activity'],model['scam_activity_fit']=activity_sampler(hist)
    poolmeta=con.execute("""SELECT b.id AS bank,rb,rc,count(*) AS n FROM train p JOIN banks b ON bb=b.code
        WHERE label IN ('ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM') GROUP BY ALL""").df()
    model['scam_metadata']={'bank':poolmeta.bank.to_numpy(),'business':poolmeta.rb.to_numpy(),
                            'residence':poolmeta.rc.map(rci).to_numpy(),'p':poolmeta.n.to_numpy()/poolmeta.n.sum()}
    model['activity_fit_code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    return fit_account_formats(con,model,source)


def fit_account_formats(con,model,source):
    from synthetic_generator import CUT,ConditionalAlias,sql_literal
    print('Fitting account representation templates before July',flush=True)
    # Only masked account patterns and aggregate context counts leave this query.
    side_queries=[]
    for role,side in enumerate(['ORDERING','BENEFICIARY']):
        side_queries.append(f"""SELECT {role} AS role,{side}_BIC8 AS bank,{side}_TYPE='B' AS business,
            coalesce(nullif(regexp_extract({side}_TOKENS,'<country_code:([A-Z]{{2}})>',1),''),
                     nullif(regexp_extract({side}_TOKENS,'<city:([A-Z]{{2}}):',1),''),substr({side}_BIC8,5,2)) AS country,
            contains({side}_TOKENS,'<iban:') AS iban,
            regexp_replace(regexp_replace(regexp_replace(substr({side}_ACCOUNT,7),'[0-9]','9','g'),'[A-Z]','A','g'),'[a-z]','a','g') AS mask,
            CASE WHEN regexp_matches(substr({side}_ACCOUNT,7),'^[A-Za-z]{{2}}[0-9]{{20}}$') THEN substr({side}_ACCOUNT,7,2) ELSE '' END AS iban_country,
            contains({side}_DETAILS,chr(10)||'1/') AS structured,EPOCH_SECONDS AS es
            FROM read_csv({sql_literal(source)}) WHERE EPOCH_SECONDS<{CUT}""")
    con.execute('CREATE OR REPLACE TEMP TABLE format_training AS '+ ' UNION ALL '.join(side_queries))
    max_es=con.execute('SELECT max(es) FROM format_training').fetchone()[0]
    if max_es>=CUT:raise AssertionError('Future data entered format calibration')
    f=con.execute("""SELECT role,b.id AS bank,business,country,iban,mask,iban_country,count(*) AS n
        FROM format_training f JOIN banks b ON f.bank=b.code GROUP BY ALL""").df()
    format_countries=sorted(set(model['countries'])|set(model['residence_names'])|set(f.country))
    fc={c:i for i,c in enumerate(format_countries)};nc=len(fc)
    catalog=f[['mask','iban_country']].drop_duplicates().sort_values(['mask','iban_country']).reset_index(drop=True)
    catalog_index={tuple(r):i for i,r in enumerate(catalog.itertuples(index=False,name=None))}
    f=f.assign(key=((f.role.astype(np.int64)*model['nb']+f.bank)*2+f.business.astype(int))*nc+f.country.map(fc),
               value=[catalog_index[(r.mask,r.iban_country)] for r in f.itertuples()])
    tables={int(k):(g.value.to_numpy(),g.n.to_numpy()) for k,g in f.groupby('key')}
    overall=f.groupby('value').n.sum()
    model['account_formats']=ConditionalAlias(tables,tables,(overall.index.to_numpy(),overall.to_numpy()))
    model['format_catalog']=[tuple(r) for r in catalog.itertuples(index=False,name=None)]
    model['format_countries']=format_countries
    style=con.execute("""SELECT role,b.id AS bank,business,country,avg(structured::INTEGER) AS probability
        FROM format_training f JOIN banks b ON f.bank=b.code GROUP BY ALL""").df()
    style=style.assign(key=((style.role.astype(np.int64)*model['nb']+style.bank)*2+style.business.astype(int))*nc+style.country.map(fc)).sort_values('key')
    model['structured_keys']=style.key.to_numpy();model['structured_probabilities']=style.probability.to_numpy()
    family=con.execute("""SELECT role,b.id AS bank,business,country,structured,avg(iban::INTEGER) AS probability
        FROM format_training f JOIN banks b ON f.bank=b.code WHERE regexp_matches(iban_country,'^[A-Z]{2}$') GROUP BY ALL""").df()
    family=family.assign(key=(((family.role.astype(np.int64)*model['nb']+family.bank)*2+family.business.astype(int))*nc+family.country.map(fc))*2+family.structured.astype(int)).sort_values('key')
    model['iban_presentation_keys']=family.key.to_numpy();model['iban_presentation_probabilities']=family.probability.to_numpy()
    model['iban_presentation_fallback']=float(f.loc[f.iban,'n'].sum()/f.loc[f.iban_country.str.match('^[A-Z]{2}$'),'n'].sum())
    model['format_fit_summary']={'cutoff_max_timestamp':int(max_es),'account_template_count':len(catalog),
        'iban_share_by_role':{str(int(k)):float(g.loc[g.iban,'n'].sum()/g.n.sum()) for k,g in f.groupby('role')},
        'iban_lengths':sorted({len(r.mask) for r in catalog.itertuples() if r.iban_country}),
        'mask_capacity_fallback':'A metadata overflow bucket preserves short masks where possible; masks beyond the six-character metadata capacity use a nine-digit surrogate.',
        'iban_interpretation':'IBAN-style tokens describe the fitted 22-character representation; source checksums do not support a valid-IBAN rule.'}
    model['version']=2
    model['format_fit_code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return model


def base36(number,width=6):
    alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';s=''
    for _ in range(width):s=alphabet[number%36]+s;number//=36
    if number:raise ValueError('Identifier metadata capacity exceeded')
    return s


def pattern_capacity(pattern):
    capacity=1
    for c in pattern:
        if c=='9':capacity*=10
        elif c in ('A','a'):capacity*=26
    return capacity


def encode_pattern(pattern,indices):
    """A bijective mixed-radix encoding within a masked account pattern."""
    indices=np.asarray(indices,dtype=np.uint64).copy();columns=[]
    digits=np.array(list('0123456789'),dtype=object);letters=np.array(list('ABCDEFGHIJKLMNOPQRSTUVWXYZ'),dtype=object)
    for char in reversed(pattern):
        if char in ('9','A','a'):
            radix=10 if char=='9' else 26
            alphabet=digits if char=='9' else letters if char=='A' else np.array(list('abcdefghijklmnopqrstuvwxyz'),dtype=object)
            columns.append(alphabet[indices%radix]);indices//=np.uint64(radix)
        else:columns.append(np.full(len(indices),char,dtype=object))
    if np.any(indices):raise ValueError('Account index exceeds template capacity')
    result=np.full(len(indices),'',dtype=object)
    for column in reversed(columns):result=result+column
    return result


def _coprime_ab(cache, key, mod, seed, mix64):
    val = cache.get(key)
    if val is None:
        h = int(mix64(np.uint64(key[0] * 1000003 + key[1] * 7919 + seed + 70117)))
        a = (h % max(mod - 2, 1)) + 1
        while math.gcd(a, mod) != 1:
            a = (a + 1) % mod or 1
        b = int(mix64(np.uint64(key[0] * 2654435761 + key[1] * 104729 + seed + 30199))) % mod
        val = cache[key] = (a, b)
    return val


def _prefix_spec(cache, lv, hv):
    key = (lv, hv)
    val = cache.get(key)
    if val is not None:
        return val
    sl, sh = f"{lv:06d}", f"{hv:06d}"
    pref = 0
    while pref < 6 and sl[pref] == sh[pref]:
        pref += 1
    if pref == 0:
        cache[key] = False
        return False
    bases, offsets, cap = [], [], 1
    for d in range(6):
        if d < pref:
            if sl[d] == "0":
                bases.append(1); offsets.append(0)
            else:
                bases.append(9); offsets.append(1); cap *= 9
        else:
            bases.append(10); offsets.append(0); cap *= 10
    if cap < 5000:
        cache[key] = False
        return False
    res = (tuple(bases), tuple(offsets), cap)
    cache[key] = res
    return res


def _encode_mixed_radix(val, bases, offsets):
    out, mult = 0, 1
    for d in range(5, -1, -1):
        b = bases[d]
        if b > 1:
            dig = offsets[d] + (val % b)
            val //= b
        else:
            dig = offsets[d]
        out += dig * mult
        mult *= 10
    return out


def serial_pattern(pattern,ids,role,seed,serial_lo=None,serial_hi=None,banks=None,template=0,assigner=None):
    """Fill a masked account the way the Swift file does: the digits are a six-digit number fixed per account,
    right-aligned and padded with zeros on the left (with fewer than six digit places, its last digits); every
    letter is drawn per account; other characters stay as they are in the mask."""
    from synthetic_generator import mix64
    raw_serial=mix64(np.asarray(ids,dtype=np.uint64)+np.asarray(role,dtype=np.uint64)*np.uint64(7919)+np.uint64(104729))
    places=sum(c=='9' for c in pattern)
    if serial_lo is not None and serial_hi is not None:
        lo=np.asarray(serial_lo,dtype=np.uint64)
        hi=np.asarray(serial_hi,dtype=np.uint64)
        span=np.maximum(hi-lo+np.uint64(1),np.uint64(1))
        d0=(np.uint64(1)+(raw_serial%np.uint64(9)))*np.uint64(100000)
        d1=(np.uint64(1)+((raw_serial//np.uint64(9))%np.uint64(9)))*np.uint64(10000)
        s_nz2=d0+d1+((raw_serial//np.uint64(81))%np.uint64(10000))
        same_d0=(lo>=np.uint64(100000))&((lo//np.uint64(100000))==(hi//np.uint64(100000)))&(((lo//np.uint64(10000))%np.uint64(10))!=np.uint64(0))&(((hi//np.uint64(10000))%np.uint64(10))!=np.uint64(0))
        serial=np.where(span>=np.uint64(50000),lo+(raw_serial%span),
                        np.where(same_d0,s_nz2,
                                 np.where(lo>=np.uint64(100000),np.uint64(100000)+(raw_serial%np.uint64(900000)),
                                          np.where(lo>=np.uint64(10000),np.uint64(10000)+(raw_serial%np.uint64(90000)),
                                                   np.where(lo>=np.uint64(1000),np.uint64(1000)+(raw_serial%np.uint64(9000)),
                                                            lo+(raw_serial%span))))))
        if assigner is not None and banks is not None and places >= 6:
            _, _, coprime_cache, noniban_map, noniban_seq = assigner
            b_list, er_list, id_list = banks.tolist(), role.tolist(), ids.tolist()
            lo_list, hi_list, span_list = lo.tolist(), hi.tolist(), span.tolist()
            serial_out = serial.tolist()
            t_int = int(template)
            pref_cache = {}
            for k in range(len(b_list)):
                b_i = b_list[k]
                key = (b_i, t_int, er_list[k], id_list[k])
                seq = noniban_map.get(key)
                if seq is None:
                    bk = (b_i, t_int)
                    seq = noniban_seq.get(bk, 0)
                    noniban_seq[bk] = seq + 1
                    noniban_map[key] = seq
                sp, lv, hv = span_list[k], lo_list[k], hi_list[k]
                if sp >= 50000:
                    a, b_off = _coprime_ab(coprime_cache, (b_i * 31 + t_int, sp), sp, seed, mix64)
                    serial_out[k] = lv + (a * seq + b_off) % sp
                else:
                    spec = _prefix_spec(pref_cache, lv, hv)
                    if spec:
                        bases, offsets, cap = spec
                        a, b_off = _coprime_ab(coprime_cache, (b_i * 31 + t_int, cap), cap, seed, mix64)
                        serial_out[k] = _encode_mixed_radix((a * seq + b_off) % cap, bases, offsets)
                    elif lv >= 100000:
                        a, b_off = _coprime_ab(coprime_cache, (b_i * 31 + t_int, 900000), 900000, seed, mix64)
                        serial_out[k] = 100000 + (a * seq + b_off) % 900000
                    elif lv >= 10000:
                        a, b_off = _coprime_ab(coprime_cache, (b_i * 31 + t_int, 90000), 90000, seed, mix64)
                        serial_out[k] = 10000 + (a * seq + b_off) % 90000
                    elif lv >= 1000:
                        a, b_off = _coprime_ab(coprime_cache, (b_i * 31 + t_int, 9000), 9000, seed, mix64)
                        serial_out[k] = 1000 + (a * seq + b_off) % 9000
            serial = np.asarray(serial_out, dtype=np.uint64)
    else:
        serial=raw_serial%np.uint64(10**6)
    text=np.array([f'{int(v):06d}' for v in serial],dtype=object)
    digits=np.array([('0'*max(places-6,0)+t)[-places:] if places else '' for t in text],dtype=object)
    letters=np.array(list('ABCDEFGHIJKLMNOPQRSTUVWXYZ'),dtype=object)
    result=np.full(len(serial),'',dtype=object);seen=0
    for i,char in enumerate(pattern):
        if char=='9':
            result=result+np.array([d[seen] for d in digits],dtype=object);seen+=1
        elif char in ('A','a'):
            result=result+letters[mix64(np.asarray(ids,dtype=np.uint64)+np.uint64(seed+i*733))%26]
        else:result=result+char
    return result


def encode_identity_pattern(pattern,local,contexts,ids,seed):
    """Keep a unique suffix while randomising longer identifier prefixes."""
    from synthetic_generator import mix64
    target=min(pattern_capacity(pattern),2**29)
    capacity=1;cut=len(pattern)
    while cut>0 and capacity<target:
        cut-=1;c=pattern[cut]
        capacity*=10 if c=='9' else 26 if c in ('A','a') else 1
    if capacity<target:raise ValueError('Account mask has insufficient identifier capacity')
    rotation=mix64(contexts.astype(np.uint64)+np.uint64(seed))%np.uint64(capacity)
    unique=(local.astype(np.uint64)+rotation)%np.uint64(capacity)
    suffix=encode_pattern(pattern[cut:],unique)
    prefix=np.full(len(local),'',dtype=object)
    for i,char in enumerate(pattern[:cut]):
        if char in ('A','a','9'):
            chars='0123456789' if char=='9' else 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if char=='A' else 'abcdefghijklmnopqrstuvwxyz'
            prefix+=np.array(list(chars),dtype=object)[mix64(ids+np.uint64(seed+i*733))%len(chars)]
        else:prefix+=char
    return prefix+suffix


def account_representations(model,ids,banks,business,countries,role,seed,record_tags,multibank=None,core_mask=None,core_share=None,assigner=None):
    """Generate stable account strings and matching chr/iban engineered tokens."""
    from synthetic_generator import mix64,sparse_lookup
    nr=len(model['residence_names']);nc=len(model['format_countries'])
    ci={c:i for i,c in enumerate(model['format_countries'])}
    country=np.array([ci[c] for c in countries],dtype=np.int64)
    keys=((role*model['nb']+banks.astype(np.int64))*2+business.astype(int))*nc+country
    slot_arr=(np.asarray(ids,dtype=np.uint64)&np.uint64((1<<31)-1))
    if core_mask is not None:
        is_core_recv=(role==1)&np.asarray(core_mask,dtype=bool)
    else:
        is_core_recv=(role==1)&('unified_accounts' in model)&(slot_arr<np.uint64(1<<28))
    if np.any(is_core_recv):
        core_sb=((np.asarray(ids,dtype=np.uint64)>>np.uint64(31))&np.uint64(1)).astype(np.int64)
        eff_role=np.where(is_core_recv,0,role).astype(np.int64)
        eff_biz=np.where(is_core_recv,core_sb,business.astype(np.int64))
    else:
        eff_role=np.full(len(ids),role,dtype=np.int64)
        eff_biz=business.astype(np.int64)
    h=mix64(ids+np.uint64(seed)+eff_role.astype(np.uint64)*np.uint64(31337))
    format_key = (eff_role * 2 + eff_biz) * nc + country if model.get('compact_fit') else ((eff_role * model['nb'] + banks.astype(np.int64)) * 2 + eff_biz) * nc + country
    if model.get('account_format_by_bank_country'):
        # Final package: the format follows the country of the account's bank, as in the Swift file.
        format_key = (eff_role * 2 + eff_biz) * len(model['countries']) + model['bank_country'][banks]
    selected=model['account_formats'].draw_uniform(format_key,(h%2**32)/2**32,(mix64(h)%2**32)/2**32)
    if 'bank_format' in model:
        # In the Swift file the format is a property of the bank: a bank writes every account as an IBAN or every
        # account in one other format, the same for its senders and receivers. Receivers at a few banks use a second
        # format; an account keeps its format.
        own=model['bank_format'][banks].astype(np.int64)
        if role==1:
            second=model['bank_second_format'][banks].astype(np.int64)
            sf_share=model['bank_second_format_share'][banks]
            if core_share is not None:
                sf_share=np.clip(sf_share/np.maximum(1.0-core_share[banks],0.05),0.0,1.0)
            switch=(second>=0)&(((mix64(h+np.uint64(4099))%2**32)/2**32)<sf_share)
            if 'unified_accounts' in model or model.get('rank_coupled_accounts'):
                switch&=(~is_core_recv)
            if model.get('second_format_tail_only'):
                slot_id=(ids%np.uint64(2**31)).astype(np.int64)
                switch&=(slot_id!=0)
            own=np.where(switch,second,own)
        selected=np.where(own>=0,own,selected.astype(np.int64))
    if role==0:context=banks.astype(np.int64)*2+business.astype(int)
    else:
        rci={c:i for i,c in enumerate(model['residence_names'])}
        rc=np.array([rci[c] for c in countries],dtype=np.int64)
        context=(banks.astype(np.int64)*2+business.astype(int))*nr+rc
        if np.any(is_core_recv):
            context=np.where(is_core_recv,banks.astype(np.int64)*2+eff_biz,context)
    slot=(ids%np.uint64(2**31)).astype(np.int64);kind=slot//NEW_SLOT;local=slot%NEW_SLOT
    context=(context*4+kind)*2+eff_role
    stride=model['nb']*16*max(nr,1)+2
    buckets=(36**6)//stride
    minimum_capacity=int(np.ceil(2**29/buckets))
    probability = model['structured_probability'][role]
    if len(model['structured_keys']):
        probability = sparse_lookup(model['structured_keys'], model['structured_probabilities'], keys, probability)
    # Sender presentation is stable per account in training; receiver formatting
    # can vary across records. Duplicate/series rows share their presentation tag.
    presentation_ids=ids if role==0 else np.asarray(record_tags,dtype=np.uint64)
    record_hash=mix64(presentation_ids+np.uint64(seed+role*31337))
    structured=((record_hash%2**32)/2**32)<probability
    v8_draws=None
    if role==0 and 'v8_sender_rank' in model:
        # V8: low-discrepancy draws over the sender's activity rank; new accounts keep the hash.
        from weekly_targets_and_scam_routes import stratified_sender_draws
        v8_draws=stratified_sender_draws(model,ids,seed)
        structured=np.where(np.isnan(v8_draws[0]),structured,v8_draws[0]<probability)
    if 'style_transfer' in model:
        from party_city_fidelity import calibrated_style
        structured=calibrated_style(model,role,business,country,structured,presentation_ids,seed)
    presentation = np.full(len(ids), model['iban_presentation_fallback'])
    if len(model['iban_presentation_keys']):
        presentation = sparse_lookup(model['iban_presentation_keys'], model['iban_presentation_probabilities'],
                                     keys*2+structured.astype(int), presentation)
    iban_draw=(mix64(record_hash)%2**32)/2**32
    if v8_draws is not None:
        iban_draw=np.where(np.isnan(v8_draws[1]),iban_draw,v8_draws[1])
    has_serial_range = ('country_serial_lo' in model and 'country_serial_hi' in model)
    result=np.empty(len(ids),dtype=object);tokens=np.empty(len(ids),dtype=object)
    order=np.argsort(selected);cuts=np.r_[0,np.flatnonzero(np.diff(selected[order]))+1,len(order)]
    for start,end in zip(cuts[:-1],cuts[1:]):
        take=order[start:end];template=selected[take[0]];mask,cc=model['format_catalog'][int(template)];country_prefix=bool(cc)
        working=mask[2:] if country_prefix else mask
        written=working
        capacity=pattern_capacity(working)
        if capacity<minimum_capacity:working='9'*max(len(working),9);capacity=10**len(working)
        if capacity<2**29:
            bucket=local[take]//capacity;local_values=local[take]%capacity
        else:bucket=np.zeros(len(take),dtype=np.int64);local_values=local[take]
        ctx=context[take]+bucket*stride
        prefix=np.array([base36(int(c)) for c in ctx],dtype=object)
        body=encode_identity_pattern(working,local_values,ctx,ids[take],seed)
        if has_serial_range:
            bc_idx=model['bank_country'][banks[take]]
            s_lo=model['country_serial_lo'][bc_idx].astype(np.uint64)
            s_hi=model['country_serial_hi'][bc_idx].astype(np.uint64)
        if country_prefix:
            body=cc+body
            mask_token='<chr:'+''.join('A' if c.isalpha() else c for c in mask)+'>'
            token=np.where((iban_draw[take]<presentation[take])&cc.isupper(),np.array([f'<iban:{len(s)}>' for s in body],dtype=object),mask_token)
            if 'iban_templates_v4' in model and model['iban_templates_v4'][template]:
                bank_country=np.asarray(model['countries'],dtype=object)[model['bank_country'][banks[take]]]
                body=bank_country+np.array([value[2:] for value in body],dtype=object)
                if model.get('iban_bank_body') and len(mask)==22:
                    # In the Swift file every IBAN body is the account bank's four digits (the first four characters
                    # of its bank code), eight zeros and six digits that are not a running number. The two check
                    # digits stay as drawn; the six digits are fixed per account.
                    bc_raw = model['bank_codes']
                    bc_arr = np.array([bc_raw[i:i+8].decode('ascii') for i in range(0, len(bc_raw), 8)], dtype=object) if isinstance(bc_raw, (bytes, bytearray)) else np.asarray(bc_raw, dtype=object)
                    bank_digits=np.array([code[:4] for code in bc_arr[banks[take]]],dtype=object)
                    raw_six=mix64(ids[take]+eff_role[take].astype(np.uint64)*np.uint64(7919)+np.uint64(104729))
                    six=(s_lo+(raw_six%np.maximum(s_hi-s_lo+np.uint64(1),np.uint64(1)))) if has_serial_range else (raw_six%np.uint64(10**6))
                    if assigner is not None and model.get('account_serial_digits'):
                        iban_map, iban_seq, coprime_cache, _, _ = assigner
                        b_list = banks[take].tolist()
                        er_list = eff_role[take].tolist()
                        id_list = ids[take].tolist()
                        lo_list = s_lo.tolist() if has_serial_range else [0] * len(b_list)
                        hi_list = s_hi.tolist() if has_serial_range else [999999] * len(b_list)
                        six_out = six.tolist()
                        use_mod97 = bool(model.get('iban_mod97_s21'))
                        chk_out = None if use_mod97 else [0] * len(b_list)
                        for k in range(len(b_list)):
                            if er_list[k] != 0:
                                continue
                            b_i = b_list[k]
                            key = (b_i, 0, id_list[k])
                            seq = iban_map.get(key)
                            if seq is None:
                                seq = iban_seq.get(b_i, 0)
                                iban_seq[b_i] = seq + 1
                                iban_map[key] = seq
                            span_k = max(hi_list[k] - lo_list[k] + 1, 1)
                            if use_mod97:
                                a, b_off = _coprime_ab(coprime_cache, (b_i, span_k), span_k, seed, mix64)
                                six_out[k] = lo_list[k] + (a * seq + b_off) % span_k
                            else:
                                mod_k = 97 * span_k
                                a, b_off = _coprime_ab(coprime_cache, (b_i, mod_k), mod_k, seed, mix64)
                                perm = (a * seq + b_off) % mod_k
                                chk_out[k] = perm % 97
                                six_out[k] = lo_list[k] + (perm // 97)
                        six = np.asarray(six_out, dtype=np.uint64)
                    if 'recv_iban_d0_cdf' in model:
                        ro_mask = eff_role[take] == 1
                        if np.any(ro_mask):
                            r6 = raw_six[ro_mask]
                            u_d0 = ((mix64(r6 + np.uint64(331)) >> np.uint64(11)) / float(1 << 53))
                            d0_ro = np.searchsorted(model['recv_iban_d0_cdf'], u_d0, side='right').clip(0, 9).astype(np.uint64)
                            rem5 = mix64(r6 + np.uint64(773)) % np.uint64(100000)
                            six = six.copy()
                            six[ro_mask] = d0_ro * np.uint64(100000) + rem5
                    body=np.array([b[:4]+d+'00000000'+f'{int(s):06d}' for b,d,s in zip(body,bank_digits,six)],dtype=object)
                    if model.get('account_serial_digits'):
                        if model.get('iban_mod97_s21'):
                            # 100.000% of Swift IBANs satisfy check_digits == serial % 97.
                            check = six % np.uint64(97)
                        else:
                            check=mix64(ids[take]+eff_role[take].astype(np.uint64)*np.uint64(7919)+np.uint64(204731))%np.uint64(97)
                        body=np.array([b[:2]+f'{int(k):02d}'+b[4:] for b,k in zip(body,check)],dtype=object)
                if multibank is not None:
                    shared=multibank[take]
                    body[shared]='X'+body[shared]
                    token[shared]='<chr:A'+mask_token[5:]
        else:
            # Final round: a short mask is written as it stands, as in the Swift file, where accounts in a short
            # format share their text; earlier packages widened it to nine digits to keep every account distinct.
            shown=written if model.get('account_mask_as_written') else working
            pattern=''.join('A' if c.isalpha() else '9' if c.isdigit() else c for c in shown)
            token=np.full(len(body),f'<chr:{pattern}>',dtype=object)
            if model.get('account_serial_digits'):
                body=serial_pattern(pattern,ids[take],eff_role[take],seed,s_lo,s_hi,banks=banks[take],template=int(template),assigner=assigner) if has_serial_range else serial_pattern(pattern,ids[take],eff_role[take],seed)
        # Every account in the Swift file starts with _FAKE_; the research export keeps a unique six-character prefix.
        result[take]=('_FAKE_'+body) if model.get('swift_account_prefix') else prefix+body;tokens[take]='/'+token
    return result,tokens,structured
