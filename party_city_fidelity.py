"""Calibrate presentation rates and the verified long structured-city layout."""
import hashlib
from pathlib import Path

import numpy as np

from payment_fidelity import uniforms
from synthetic_generator import CUT, generated_files, sql_literal


def fit_party_layout(con,model,baseline_dir,parent_hash,source_path):
    files,run=generated_files(baseline_dir)
    if 'affiliation_fit' not in model or 'city_layout_fit' in model or run['model_sha256']!=parent_hash or run['calibration_source_sha256']!=model['source_sha256']:
        raise ValueError('Expected the matched V7 affiliation model and simulation')
    con.register('party_parent',con.read_parquet(files))
    size=len(model['format_countries'])
    codes={v:i for i,v in enumerate(model['format_countries'])}
    counts=[]
    observed=np.zeros((2,2,size,54),dtype=np.int64)
    for source in (True,False):
        table=f'read_csv({sql_literal(source_path)})' if source else 'party_parent'
        rows=con.execute(f"""WITH earlier AS (
            SELECT unnest([0,1]) AS role,unnest([ORDERING_TYPE,BENEFICIARY_TYPE])='B' AS business,
              unnest([ORDERING_DETAILS,BENEFICIARY_DETAILS]) AS d,unnest([ORDERING_TOKENS,BENEFICIARY_TOKENS]) AS t,
              unnest([substr(ORDERING_BIC8,5,2),coalesce(nullif(regexp_extract(BENEFICIARY_TOKENS,'<country_code:([A-Z]{{2}})>',1),''),
                nullif(regexp_extract(BENEFICIARY_TOKENS,'<city:([A-Z]{{2}}):',1),''),substr(BENEFICIARY_BIC8,5,2))]) AS country
            FROM {table} WHERE EPOCH_SECONDS<{CUT}),
            parsed AS (SELECT *,contains(d,chr(10)||'1/') AS structured,
              regexp_extract(d,'(?:^|\\n)3/([A-Z]{{2}})/([^\\n]+)(?:\\n|$)',1) AS city_country,
              length(regexp_extract(d,'(?:^|\\n)3/([A-Z]{{2}})/([^\\n]+)(?:\\n|$)',2)) AS city_len FROM earlier)
            SELECT role,business,country,structured,
              CASE WHEN structured AND city_country=country AND contains(t,'<city:'||country||':'||city_len||'>')
                   THEN city_len ELSE 0 END AS verified_city_length,count(*)
            FROM parsed GROUP BY ALL""").fetchall()
        stats=np.zeros((2,2,size,3),dtype=np.int64)
        for role,business,country,structured,length,n in rows:
            if country not in codes:
                continue
            key=(role,int(business),codes[country])
            stats[key]+=[n,n*structured,n*(length>0)]
            if source and 31<=length<=53:
                observed[key+(length,)]+=n
        counts.append(stats)
    actual,base=counts
    p=actual[:,:,:,1]/np.maximum(1,actual[:,:,:,0])
    q=base[:,:,:,1]/np.maximum(1,base[:,:,:,0])
    support=np.minimum(actual[:,:,:,0],base[:,:,:,0])
    delta=(p-q)*support/(support+100)
    flip=np.stack((np.maximum(delta,0)/np.maximum(1-q,1e-12),np.maximum(-delta,0)/np.maximum(q,1e-12)),axis=-1)
    target_mass=observed.sum(axis=-1)/np.maximum(1,actual[:,:,:,0])
    eligible=(q+delta)*base[:,:,:,2]/np.maximum(1,base[:,:,:,1])
    probability=np.clip(target_mass/np.maximum(eligible,1e-12),0,1)
    by_country={}
    for role in (0,1):
        by_country[str(role)]={c:np.flatnonzero(observed[role,:,i].sum(axis=0)).tolist()
            for c,i in codes.items() if observed[role,:,i].sum()}
    info={'parent_sha256':parent_hash,'cutoff':CUT,'validated_long_training_counts':observed.sum(axis=(1,2,3)).tolist(),
          'supported_city_lengths_by_country':by_country,'validator_version':2,
          'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return {**model,'style_transfer':flip,'long_city_probability':probability,
            'long_city_counts':observed,'city_layout_fit':info}


def calibrated_style(model,role,business,country,style,tags,seed):
    probability=model['style_transfer'][role,business.astype(int),country,style.astype(int)]
    return style^(uniforms(tags,seed,833611+role)<probability)


def city_strings(words,seed):
    # Construct names from complete fresh Faker place names. The recovered
    # information is the payload length, not the source's name or dictionary.
    rng=np.random.default_rng(seed+630013)
    options={}
    for value in sorted(set(words)):
        options.setdefault(len(value),[]).append(value)
    pools={}
    for length in range(31,54):
        pairs=[(left,length-left-1) for left in options if length-left-1 in options]
        spans=pairs or [(a,b,length-a-b-2) for a in options for b in options if length-a-b-2 in options]
        if not spans:
            raise ValueError(f'No fresh place-name combination for length {length}')
        values=[]
        for _ in range(32):
            sizes=spans[rng.integers(len(spans))]
            values.append(' '.join(rng.choice(options[n]) for n in sizes))
        pools[length]=np.asarray(values,dtype=object)
    return pools


def decorate_cities(generator,fields,side,role,business,country,tags):
    m=generator.m
    index=generator.format_country_index
    codes=np.fromiter((index[c] for c in country),dtype=int,count=len(country))
    key=(role,business.astype(int),codes)
    eligible=fields[side+'struct'] & fields[side+'city_present']
    take=np.flatnonzero(eligible & (uniforms(tags,generator.seed,733651+role)<m['long_city_probability'][key]))
    if not len(take):
        return
    cdf=np.cumsum(m['long_city_counts'][role,business[take].astype(int),codes[take]],axis=1)
    u=uniforms(tags[take],generator.seed,733699+role)
    lengths=(cdf<=u[:,None]*cdf[:,-1,None]).sum(axis=1)
    for length in np.unique(lengths):
        group=take[lengths==length]
        names=generator.long_city_strings[length]
        ix=(uniforms(tags[group],generator.seed,733711+role)*len(names)).astype(int)
        fields[side+'city'][group]=names[ix]


def unexplained_overlong_lines(con,table,role,support):
    """Only one terminal 3/CC/city line with its exact token may exceed 35."""
    import pandas as pd
    accepted=[(cc,length) for cc,lengths in support.items() for length in lengths]
    con.register('city_contract',pd.DataFrame(accepted,columns=['country','payload_length']))
    try:
        return int(con.execute(f"""WITH long_parts AS (
            SELECT {role}_DETAILS AS d,{role}_TOKENS AS t,string_split({role}_DETAILS,chr(10)) AS lines
            FROM {table} WHERE list_max(list_transform(string_split({role}_DETAILS,chr(10)),s->length(s)))>35),
            parsed AS (SELECT *,lines[-1] AS last,substr(last,3,2) AS cc,length(last)-5 AS n FROM long_parts)
            SELECT count(*) FROM parsed WHERE NOT (
                contains(d,chr(10)||'1/') AND len(list_filter(lines,s->length(s)>35))=1 AND
                regexp_full_match(last,'3/[A-Z]{{2}}/[^\\n]+') AND
                ends_with(t,'3/<country_code:'||cc||'>/<city:'||cc||':'||n||'>') AND
                EXISTS(SELECT 1 FROM city_contract WHERE country=cc AND payload_length=n))""").fetchone()[0])
    finally:
        con.unregister('city_contract')

