"""Supported-route timing and new receiver affiliations for the second V7 candidate."""
import hashlib
from pathlib import Path

import numpy as np

from payment_fidelity import calibrate_duration, uniforms
from synthetic_generator import CUT, generated_files, mix64
from three_bank_routes import JointCounts
from two_bank_currency import bank_index


def route_hashes(path):
    """Order-sensitive hash over visible, anonymous bank IDs; ignore padding."""
    result=np.full(len(path),14695981039346656037,dtype=np.uint64)
    for column in path.T:
        live=column>=0
        result[live]=(result[live]^column[live].astype(np.uint64))*np.uint64(1099511628211)
    return result


def fit_supported_routes(con,model):
    banks=bank_index(con,model)
    codes=dict(zip(banks.code,banks.bank_id))
    rows=con.execute("""SELECT route,count(*) AS n,median(dur) AS center
        FROM train WHERE label='' GROUP BY route HAVING count(*)>=3""").fetchall()
    keys=[]
    for start in range(0,len(rows),50000):
        block=rows[start:start+50000]
        paths=[r.split(';') for r,_,_ in block]
        path=np.full((len(paths),max(map(len,paths))),-1,dtype=np.int32)
        for i,nodes in enumerate(paths):
            path[i,:len(nodes)]=[codes[v] for v in nodes]
        keys.append(route_hashes(path))
    keys=np.concatenate(keys)
    if len(np.unique(keys))!=len(keys):
        raise ValueError('Collision in supported route hashes')
    order=np.argsort(keys)
    counts=np.asarray([n for _,n,_ in rows])
    medians=np.asarray([m for _,_,m in rows])
    # Learn the within-route residual distribution on frequent routes only.
    residual=con.execute("""WITH m AS (SELECT route,median(dur) AS center FROM train
        WHERE label='' GROUP BY route HAVING count(*)>=20)
        SELECT quantile_disc(dur-center,?) FROM train JOIN m USING(route) WHERE label=''""",
        [np.linspace(.001,.999,999).tolist()]).fetchone()[0]
    return {'keys':keys[order],'center':medians[order],'noise':np.array(residual),'support':int(counts.sum())}


def supported_duration(model,path,pc,parent,tags,seed):
    # Large global corrections on already accurate rare routes can make individual
    # predictions much worse. Bound that fallback and use repeat-route evidence
    # wherever the earlier dataset supplies an independent timing distribution.
    curve=calibrate_duration(parent,pc,model['v7_duration'])
    result=parent+np.clip(curve-parent,-2,2)
    data=model['supported_routes']
    query=route_hashes(path)
    at=np.searchsorted(data['keys'],query)
    found=(at<len(data['keys']))&(data['keys'][np.minimum(at,len(data['keys'])-1)]==query)
    noise=data['noise']
    values=data['center'][at[found]]+noise[(uniforms(tags[found],seed,651991)*len(noise)).astype(int)]
    result[found]=np.maximum(1,np.rint(values)).astype(np.int64)
    return result


def new_affiliations(model, missing):
    # Each new edge attaches a fresh anonymous actor at its primary bank to
    # another bank previously observed for the same type and residence.
    roster=model['global_receiver']
    sampler=roster['sampler']
    keys=np.repeat(sampler.keys,sampler.sampler.size[:len(sampler.keys)])
    ids=sampler.sampler.values[:len(keys)]
    span=2*len(model['residence_names'])
    primary=roster['bank'][ids]
    secondary=keys//span!=primary
    source_key=primary*span+keys%span
    available=(~secondary)&(~model['receiver_multibank_v4'][ids])&(roster['frequency'][ids]>=2)
    groups,starts,counts=np.unique(keys[available],return_index=True,return_counts=True)
    candidates=ids[available]
    pool={k:candidates[i:i+n] for k,i,n in zip(groups,starts,counts)}
    order=np.argsort(source_key[secondary],kind='stable')
    origins=source_key[secondary][order]
    destinations=keys[secondary][order]
    groups,starts,counts=np.unique(origins,return_index=True,return_counts=True)
    rng=np.random.default_rng(20261118)
    actor_ids=[]
    new_keys=[]
    for k,i,n in zip(groups,starts,counts):
        actors=pool.get(k)
        if actors is None:
            continue
        size=min(len(actors),int(np.ceil(n*missing)))
        if size:
            selected=rng.choice(actors,size=size,replace=False)
            targets=rng.choice(destinations[i:i+n],size=size)
            actor_ids.extend(selected)
            new_keys.extend(targets)
    actor_ids=np.asarray(actor_ids,dtype=np.int64)
    new_keys=np.asarray(new_keys,dtype=np.int64)
    if not len(actor_ids):
        raise ValueError('No compatible secondary affiliations')
    multibank=model['receiver_multibank_v4'].copy()
    multibank[actor_ids]=True
    return JointCounts(new_keys,actor_ids,np.ones(len(actor_ids),dtype=np.int64)),multibank


def fit_supported(con,model,baseline_dir,parent_hash):
    from scripts.audit_actor_growth import compare
    if model.get('version')!=7 or 'supported_routes' in model:
        raise ValueError('Expected the first frozen V7 model')
    files,run=generated_files(baseline_dir)
    if run['model_sha256']!=parent_hash or run['calibration_source_sha256']!=model['source_sha256']:
        raise ValueError('Mismatch between parent and simulation')
    con.register('fresh',con.read_parquet(files))
    windows=compare(con)
    last=windows[str(CUT)]
    target,old=[last['receiver'][k] for k in ('source','generated')]
    excess=np.mean([old[k]-target[k] for k in ('distinct','singletons')])/old['rows']
    fraction=float(np.clip(excess/model['global_receiver']['sampling_tail_probability'],0,1))
    source,base=model['v7_network']['affiliations']
    missing=max(0,source['multibank']-base['multibank']*source['payments']/base['payments'])
    # Allow an unseen primary or repeated draw to leave some new edges unobserved.
    expansion=2*missing/max(1,source['multibank'])
    edges,mask=new_affiliations(model,expansion)
    route=fit_supported_routes(con,model)
    grid=model['global_preference_fit']['grid']
    selected=model['global_preference_fit']['selected_calibration']
    points=sorted((x['probability'],x['pair_reuse']) for x in grid if x['singleton_retention']==selected['singleton_retention']
                  and x['novelty_probability']==selected['novelty_probability'] and x['probability']>=.9)
    low,high=points[0],points[-1]
    slope=(high[1]-low[1])/(high[0]-low[0])
    gap=np.median([d['pair']['source']['repeat_pct']-d['pair']['generated']['repeat_pct'] for d in windows.values()])
    anchor=float(np.clip(selected['probability']+gap/(100*slope),0,1))
    info={'parent_sha256':parent_hash,'source_sha256':model['source_sha256'],'cutoff':CUT,
          'supported_paths':len(route['keys']),'supported_payments':route['support'],
          'additional_affiliations':int(edges.support.sum()),'redirect_fraction_of_novelty':fraction,
          'preferred_payee_probability':anchor,'fit_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return {**model,'supported_routes':route,'additional_affiliations':edges,'receiver_multibank_v4':mask,
            'global_payee_preference':anchor,'supported_fit':info}


def assign_affiliation(model,keys,selected,tags,seed):
    edges=model['additional_affiliations']
    at=edges.lookup(keys)
    offered=(selected<0)&(uniforms(tags,seed,817021)<model['supported_fit']['redirect_fraction_of_novelty'])
    chosen=np.flatnonzero(offered&(edges.support[at]>0))
    result=selected.copy()
    result[chosen]=edges.draw(at[chosen],uniforms(tags[chosen],seed,817031))
    # Sparse contexts without a new secondary edge may still have a regular
    # supported recurring payee. Keep novelty when both options are unavailable.
    missing=np.flatnonzero(offered&(edges.support[at]==0))
    roster=model['global_receiver']['repeat_sampler']
    if len(missing):
        result[missing]=roster.draw_uniform(keys[missing],uniforms(tags[missing],seed,817041),uniforms(tags[missing],seed,817051))
    return result



def fit_identity(con,model,baseline_dir,parent_hash):
    from synthetic_generator import PaymentGenerator
    if 'bounded_fit' not in model or 'identity_fit' in model:
        raise ValueError('Identity correction requires the bounded timing parent')
    files,run=generated_files(baseline_dir)
    if run['model_sha256']!=parent_hash or run['calibration_source_sha256']!=model['source_sha256']:
        raise ValueError('Mismatched earlier receiver simulation')
    con.register('identity_sim',con.read_parquet(files))
    source_banks=bank_index(con,model)
    source_index=dict(zip(source_banks.code,source_banks.bank_id))
    aliases=PaymentGenerator(model,run['seed'],run['rows']).codes
    sim_index={code:i for i,code in enumerate(aliases)}
    residences={code:i for i,code in enumerate(model['residence_names'])}
    n_res=len(residences)
    profiles=[]
    for query,index in [("SELECT racct AS a,bb,rb,rc FROM train WHERE label=''",source_index),
                        (f"""SELECT BENEFICIARY_ACCOUNT AS a,BENEFICIARY_BIC8 AS bb,BENEFICIARY_TYPE='B' AS rb,
                        regexp_extract(BENEFICIARY_TOKENS,'<country_code:([A-Z]{{2}})>',1) AS rc
                        FROM identity_sim WHERE ANOMALY_TYPE='' AND EPOCH_SECONDS<{CUT}""",sim_index)]:
        rows=con.execute(f"""WITH earlier AS MATERIALIZED ({query}),top_receivers AS
            (SELECT a FROM earlier GROUP BY 1 ORDER BY count(*) DESC,a LIMIT 10)
            SELECT bb,rb,rc,count(*),count(*) FILTER(WHERE a IN(SELECT a FROM top_receivers))
            FROM earlier GROUP BY 1,2,3""").fetchall()
        profiles.append({(index[bank]*2+int(business))*n_res+residences[res]:(n,hit)
                         for bank,business,res,n,hit in rows if bank in index and res in residences})
    roster=model['global_receiver']
    top=np.argsort(-roster['frequency'],kind='stable')[:10]
    sampler=roster['sampler']
    keys=np.repeat(sampler.keys,sampler.sampler.size[:len(sampler.keys)])
    actors=sampler.sampler.values[:len(keys)]
    take=np.isin(actors,top)
    keys,actors=keys[take],actors[take]
    targets=JointCounts(keys,actors,roster['frequency'][actors])
    probability=np.zeros(len(targets.keys)+1)
    for i,key in enumerate(targets.keys):
        ns,cs=profiles[0].get(key,(0,0))
        nb,cb=profiles[1].get(key,(0,0))
        if min(ns,nb)>=100:
            p,q=cs/ns,cb/nb
            probability[i]=max(0,p-q)/max(1-q,1e-12)*min(ns,nb)/(min(ns,nb)+100)
    info={'parent_sha256':parent_hash,'cutoff':CUT,'active_concentration_contexts':int(np.sum(probability>0)),
          'canonical_selected_slot':True,'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return {**model,'identity_fit':info,'top_receiver_transfer':(targets,top,probability)}


def prefer_frequent_receivers(model,keys,selected,tags,seed):
    table,top,p=model['top_receiver_transfer']
    at=table.lookup(keys)
    donor=~np.isin(selected,top)
    take=np.flatnonzero(donor&(uniforms(tags,seed,753211)<p[at]))
    result=selected.copy()
    result[take]=table.draw(at[take],uniforms(tags[take],seed,753223))
    return result

