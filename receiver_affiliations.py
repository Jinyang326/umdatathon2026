"""Generate additional observed second-bank relationships within supported country corridors."""
import hashlib
from pathlib import Path

import numpy as np

from generation_refinements import NEW_SLOT
from synthetic_generator import CUT, generated_files


def multibank_at_exposure(con,table,account,bank,clock,label,cut,p):
    if not 0<p<=1:
        raise ValueError('Thinning probability must be in (0,1]')
    # Zero and exactly one retained bank are the complementary cases.
    value=con.execute(f"""WITH edges AS (
        SELECT {account} AS a,{bank},count(*) AS n FROM {table} WHERE {clock}<? AND {label}='' GROUP BY 1,2),
        totals AS (SELECT *,sum(n) OVER(PARTITION BY a) AS total FROM edges),
        chances AS (SELECT a,1-pow(?,any_value(total))-
            sum((1-pow(?,n))*pow(?,total-n)) AS multi FROM totals GROUP BY a HAVING count(*)>1)
        SELECT coalesce(sum(multi),0) FROM chances""",[cut,1-p,1-p,1-p]).fetchone()[0]
    return float(value)


def fit_affiliations(con,model,baseline_dir,parent_hash):
    if 'identity_fit' not in model or 'affiliation_fit' in model:
        raise ValueError('Expected the corrected V7 receiver model')
    files,run=generated_files(baseline_dir)
    if run['model_sha256']!=parent_hash or run['calibration_source_sha256']!=model['source_sha256'] or run.get('window_total_supplied') is not None:
        raise ValueError('Expected the matched unconditional calibration run')
    con.register('affiliation_sim',con.read_parquet(files))
    sources=[('pay','racct','bb','es','label'),('affiliation_sim','BENEFICIARY_ACCOUNT','BENEFICIARY_BIC8','EPOCH_SECONDS','ANOMALY_TYPE')]
    windows=[]
    for cut in (1685577600,1686873600,CUT):
        totals=[con.execute(f"SELECT count(*) FROM {t} WHERE {lb}='' AND {es}<?",[cut]).fetchone()[0] for t,_,_,es,lb in sources]
        common=min(totals)
        counts=[multibank_at_exposure(con,*fields,cut,common/n) for fields,n in zip(sources,totals)]
        exposure=common**2/run['rows']
        windows.append({'cutoff':cut,'common_earlier_exposure':common,'source_multibank':counts[0],'baseline_multibank':counts[1],
                        'two_observation_exposure':exposure,'shortfall':counts[0]-counts[1]})
    x=np.array([row['two_observation_exposure'] for row in windows])
    y=np.array([row['shortfall'] for row in windows])
    rate=float(np.clip(x@y/(x@x),0,.1))
    earlier=float(x[:-1]@y[:-1]/(x[:-1]@x[:-1]))
    # Learn eligible canonical-bank countries from actual earlier affiliations.
    # Count distinct edges, so a single very active receiver cannot dominate.
    rows=con.execute("""WITH edges AS (
        SELECT racct,bb,rb,rc,count(*) AS n FROM train WHERE label='' GROUP BY ALL),
        ranked AS (SELECT *,first_value(bb) OVER(PARTITION BY racct ORDER BY n DESC,bb,rb,rc) AS canonical FROM edges)
        SELECT rb,rc,substr(bb,5,2),substr(canonical,5,2),count(*) FROM ranked WHERE bb<>canonical GROUP BY ALL""").fetchall()
    countries={c:i for i,c in enumerate(model['countries'])}
    residences={r:i for i,r in enumerate(model['residence_names'])}
    corridors={}
    for business,rc,dest,orig,n in sorted(rows):
        if rc in residences and orig in countries and dest in countries:
            key=(int(business),residences[rc],countries[dest])
            corridors.setdefault(key,[]).append((countries[orig],n))
    corridors={k:(np.array([r[0] for r in vals]),np.cumsum([r[1] for r in vals])) for k,vals in corridors.items()}
    return {**model,'affiliation_corridors':corridors,'affiliation_fit':{'cutoff':CUT,'parent_sha256':parent_hash,
            'reference_rows':run['rows'],'pair_probability':rate,'windows':windows,'earlier_fit_end_june_prediction':earlier*x[-1],
            'corridor_groups':len(corridors),'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}


def add_second_observations(generator,rid,residence,primary,bank,business,labels,tags):
    model=generator.m
    fit=model['affiliation_fit']
    rng=np.random.default_rng(np.random.SeedSequence([generator.seed,int(tags.min()),410899]))
    active=labels==''
    slot=(rid%np.uint64(2**31)).astype(np.int64)
    available=active&(slot>=NEW_SLOT)&(slot<2*NEW_SLOT)
    extra=np.zeros(len(rid),dtype=bool)
    if not available.any():
        return extra
    sample_fraction=min(1.,generator.rows/fit['reference_rows'])
    target=rng.binomial(len(rid),fit['pair_probability']*sample_fraction)
    donors={}
    country=model['bank_country']
    for row in rng.permutation(np.flatnonzero(available)):
        key=(int(business[row]),int(residence[row]),int(country[primary[row]]))
        donors.setdefault(key,[]).append(row)
    roster=model['global_receiver']
    known=active&(slot<len(roster['frequency']))
    counts=roster['frequency'][np.minimum(slot,len(roster['frequency'])-1)]
    # A previously retained account/bank occurrence protects existing affiliations.
    secondary=np.flatnonzero(known&(primary!=bank))
    surplus=[]
    for row in secondary:
        edge=(int(rid[row]),int(bank[row]))
        if edge in generator.seen_secondary:
            surplus.append(row)
        else:
            generator.seen_secondary.add(edge)
    ordinary=np.flatnonzero(known&(primary==bank)&(counts>=5)&~np.isin(slot,generator.top_receiver_slots))
    # Shuffle a bounded reserve first to avoid materialising unnecessary candidates.
    reserve=rng.choice(ordinary,min(len(ordinary),max(100,target*12)),replace=False)
    used=0
    for row in np.r_[rng.permutation(np.asarray(surplus,dtype=int)),reserve]:
        if used>=target:
            break
        typ,res,dest=int(business[row]),int(residence[row]),int(country[bank[row]])
        corridor=model['affiliation_corridors'].get((typ,res,dest))
        if corridor is None:
            continue
        origins,weights=corridor
        origin=origins[np.searchsorted(weights,rng.integers(weights[-1]),side='right')]
        options=donors.get((typ,res,int(origin)))
        if not options:
            continue
        # Search a small random subset rather than pairing an account with its own bank.
        eligible=next((i for i in range(len(options)-1,max(-1,len(options)-9),-1) if primary[options[i]]!=bank[row]),None)
        if eligible is None:
            continue
        options[eligible],options[-1]=options[-1],options[eligible]
        donor=options.pop()
        rid[row],primary[row]=rid[donor],primary[donor]
        extra[row]=extra[donor]=True
        used+=1
    generator.affiliations_placed+=used
    generator.affiliations_requested+=target
    return extra

