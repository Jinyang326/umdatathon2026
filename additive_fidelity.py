"""Learn bank and adjacent-bank timing from all earlier route lengths (R015)."""
import hashlib
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import LinearOperator, cg

from payment_fidelity import uniforms
from synthetic_generator import CUT, generated_files, sparse_lookup
from two_bank_currency import bank_index


def fit_timing(con,model):
    banks=bank_index(con,model)
    codes=dict(zip(banks.code,banks.bank_id))
    nb=model['nb']
    row_counts=[]
    response=[]
    edge_keys=[]
    bank_ids=[]
    path_lengths=[]
    cur=con.execute("""SELECT route,count(*),avg(dur) FROM train WHERE label='' GROUP BY route ORDER BY route""")
    while block:=cur.fetchmany(50000):
        paths=[[codes[b] for b in route.split(';')] for route,_,_ in block]
        bank_ids.append(np.fromiter((b for path in paths for b in path),dtype=np.int32))
        edge_keys.append(np.fromiter((a*nb+b for path in paths for a,b in zip(path,path[1:])),dtype=np.int64))
        path_lengths.extend(map(len,paths))
        row_counts.extend(n for _,n,_ in block)
        response.extend(y for _,_,y in block)
    banks=np.concatenate(bank_ids); del bank_ids
    keys=np.concatenate(edge_keys); del edge_keys
    lengths=np.asarray(path_lengths,dtype=np.int32)
    del path_lengths
    n=len(lengths)
    w=np.asarray(row_counts,dtype=float); del row_counts
    rows=np.arange(n,dtype=np.int32)
    bank_rows=np.repeat(rows,lengths)
    edge_rows=np.repeat(rows,lengths-1)
    first=np.r_[0,np.cumsum(lengths[:-1])]
    interior=np.ones(len(banks),dtype=bool)
    interior[first]=False;interior[first+lengths-1]=False
    prior_bank=np.bincount(bank_rows,weights=model['bank_time'][banks],minlength=n)
    prior_pair=sparse_lookup(model['pair_delay_keys'],model['pair_delay_values'],keys,0)
    residual=np.asarray(response)-prior_bank+(lengths-2)*model['correction']-np.bincount(edge_rows,weights=prior_pair,minlength=n)
    del response,prior_pair
    unique,idx=np.unique(keys,return_inverse=True)
    support=np.bincount(idx,weights=w[edge_rows])
    supported=support>=3
    keep=supported[idx]
    edge_table=unique[supported]
    edge_cols=np.cumsum(supported,dtype=np.int32)-1
    col=np.concatenate((banks,banks[interior]+nb,edge_cols[idx[keep]]+2*nb))
    row=np.concatenate((bank_rows,bank_rows[interior],edge_rows[keep]))
    X=csr_matrix((np.ones(len(row)),(row,col)),shape=(n,2*nb+len(edge_table)))
    del col,row,edge_rows,bank_rows,idx,keys,banks
    X.sum_duplicates()
    Xt=X.transpose().tocsr()
    # Ridge counts in payment units shrink poorly identified effects toward V6.
    penalty=np.r_[np.full(nb,15.),np.full(nb,30.),np.full(len(edge_table),3.)]
    beta=np.zeros(X.shape[1])
    iterations=[]
    for robust in (False,True):
        error=residual-X@beta
        weights=w*np.minimum(1,60/np.maximum(np.abs(error),1e-9)) if robust else w
        diagonal=(X.power(2).T@weights)+penalty
        mul=lambda z:Xt@(weights*(X@z))+penalty*z
        A=LinearOperator((len(beta),len(beta)),matvec=mul,dtype=float)
        M=LinearOperator(A.shape,matvec=lambda z:z/diagonal,dtype=float)
        steps=[]
        beta,status=cg(A,Xt@(weights*residual),x0=beta,M=M,maxiter=160,rtol=1e-7,callback=lambda _:steps.append(1))
        if status!=0 or not np.isfinite(beta).all():
            raise ValueError(f'Timing fit did not converge ({status})')
        iterations.append(len(steps))
    return {'bank':model['bank_time']+beta[:nb],'middle':beta[nb:2*nb],'edge_keys':edge_table,
            'edge':beta[2*nb:]+sparse_lookup(model['pair_delay_keys'],model['pair_delay_values'],edge_table,0),
            'route_groups':n,'rows':int(w.sum()),'iterations':iterations}


def duration(model,path,pc,tags,seed):
    data=model['additive_timing']
    values=-(pc-2)*model['correction']
    nb=model['nb']
    for j in range(path.shape[1]):
        live=j<pc
        b=path[live,j]
        values[live]+=data['bank'][b]
        if j:
            middle=j<pc[live]-1
            values[np.flatnonzero(live)[middle]]+=data['middle'][b[middle]]
            key=path[live,j-1].astype(np.int64)*nb+b
            values[live]+=sparse_lookup(data['edge_keys'],data['edge'],key,0.)
    noise=model['supported_routes']['noise']
    result=np.maximum(1,np.rint(values+noise[(uniforms(tags,seed,651991)*len(noise)).astype(int)])).astype(np.int64)
    if 'bounded_curves' in model:
        from payment_fidelity import calibrate_duration
        aligned=calibrate_duration(result,pc,model['bounded_curves'])
        result=np.maximum(1,result+np.clip(aligned-result,-2,2))
    return result


def fit_event_routing(con):
    result={}
    for label in ('CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM','ROMANCE_SCAM'):
        counts=[]
        for table,kind,route,time,length in [('train','label','ttype','es','pc'),
                ('earlier_sim','ANOMALY_TYPE','TRANSACTION_TYPE_CODE','EPOCH_SECONDS','PARTICIPANT_COUNT')]:
            hit,n=con.execute(f"SELECT count(*) FILTER(WHERE {route}='Covered'),count(*) FROM {table} WHERE {kind}=? AND {time}<? AND {length}>=3",[label,CUT]).fetchone()
            counts.append((hit,n))
        (s,a),(b,n)=counts
        # Posterior means retain nonzero probabilities even in sparse labels.
        result[label]={'source':[s,a],'baseline':[b,n],'retain_covered':min(1.,((s+.5)/(a+1))/((b+.5)/(n+1)))}
    return result


def scam_receiver(generator,prior,first,length,kind,event):
    if length<3 or prior<0:
        return prior
    model=generator.m
    def covered(pool):
        key=first.astype(np.int64)*model['nb']+generator.pool_bank[pool]
        default=(int(mix(key+generator.seed))%1_000_000)<model['pcovered']*1_000_000
        return bool(sparse_lookup(model['pair_type_keys'],model['pair_type_values'],np.atleast_1d(key),default)[0])
    from synthetic_generator import mix64 as mix
    keep=model['event_routing'][kind]['retain_covered']
    if not covered(prior) or uniforms(event,generator.seed,930103)<keep:
        return prior
    # Keep the primary RNG and the receiver pool intact. The final type is
    # always determined by the same endpoint-pair rule used on ordinary routes.
    rng=np.random.default_rng(np.random.SeedSequence([generator.seed,int(event),930107]))
    for other in model['scam_activity'].draw(np.zeros(16,dtype=int),rng):
        if other>=0 and not covered(other):
            return int(other)
    return prior


def stable_amount_offsets(con,model):
    frames=[]
    for table,es,lb,amount,sc,sb,rb in [('train','es','label','amt','sc','sb','rb'),
        ('earlier_sim','EPOCH_SECONDS','ANOMALY_TYPE','USD_AMOUNT','substr(ORDERING_BIC8,5,2)',"ORDERING_TYPE='B'","BENEFICIARY_TYPE='B'")]:
        frames.append(con.execute(f"""SELECT {sc} AS country,{sb} AS sender,{rb} AS receiver,{es}>=1685577600 AS june,
            count(*) AS n,quantile_disc(log10({amount}),[.35,.4,.45,.5,.55,.6,.65]) AS q
            FROM {table} WHERE {lb}='' AND {es}<? GROUP BY 1,2,3,4 HAVING count(*)>=300""",[CUT]).df())
    m=frames[0].merge(frames[1],on=['country','sender','receiver','june'])
    lookup={k:i for i,k in enumerate(model['countries'])}
    offsets=model['v7_amount_offset'].copy()
    for (country,sb,rb),g in m.groupby(['country','sender','receiver']):
        if len(g)!=2:
            continue
        deltas=np.array([np.median(a-b) for a,b in zip(g.q_x,g.q_y)])
        if np.prod(deltas)>0:
            # Both earlier windows must agree on the direction. Use the smaller
            # correction to avoid chasing June-specific FX/rounding boundaries.
            shift=np.sign(deltas[0])*np.min(np.abs(deltas))
            offsets[lookup[country],int(sb),int(rb)]+=shift
    return offsets


def fit_additive(con,model,baseline_dir,parent_hash):
    if 'supported_fit' not in model or 'additive_fit' in model:
        raise ValueError('Additive fitting requires the supported-route V7 candidate')
    files,run=generated_files(baseline_dir)
    if run['model_sha256']!=model['supported_fit']['parent_sha256'] or run['calibration_source_sha256']!=model['source_sha256']:
        raise ValueError('Expected the original full V7 calibration simulation')
    con.register('earlier_sim',con.read_parquet(files))
    timing=fit_timing(con,model)
    events=fit_event_routing(con)
    offsets=stable_amount_offsets(con,model)
    return {**model,'additive_timing':timing,'event_routing':events,'v7_amount_offset':offsets,
            'additive_fit':{'cutoff':CUT,'parent_sha256':parent_hash,'calibration_sim_sha256':run['model_sha256'],
             'payments':timing['rows'],'route_groups':timing['route_groups'],'supported_adjacent_pairs':len(timing['edge_keys']),
             'iterations':timing['iterations'],'event_routing':events,'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}



def fit_bounded(con,model,baseline_dir,parent_hash):
    from payment_fidelity import duration_quantiles, fit_curves
    if 'additive_fit' not in model or 'bounded_fit' in model:
        raise ValueError('Expected the first fitted additive variant')
    files,run=generated_files(baseline_dir)
    if run['model_sha256']!=parent_hash or run['calibration_source_sha256']!=model['source_sha256']:
        raise ValueError('Mismatched additive timing calibration')
    con.register('additive_rows',con.read_parquet(files))
    con.execute("""CREATE TEMP VIEW timing_parent AS SELECT ANOMALY_TYPE AS label,EPOCH_SECONDS AS es,
        PARTICIPANT_COUNT AS pc,TOTAL_DURATION AS dur FROM additive_rows""")
    curves=fit_curves(duration_quantiles(con,'pay',CUT),duration_quantiles(con,'timing_parent',CUT))
    countries={c:i for i,c in enumerate(model['countries'])}
    hist=np.zeros((len(countries),7,24),dtype=float)
    for code,day,hour,n in con.execute("SELECT sc,wd,hr,count(*) FROM train WHERE label='' GROUP BY 1,2,3").fetchall():
        hist[countries[code],day,hour]=n
    return {**model,'bounded_curves':curves,'weekday_hours':hist,'bounded_fit':{'parent_sha256':parent_hash,
            'source_sha256':model['source_sha256'],'cutoff':CUT,'max_timing_shift_seconds':2,
            'weekday_hour_fit_rows':int(hist.sum()),'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}


def clock_hours(model,days,bank_countries,prior,tags,seed):
    weekday=(days+3)%7
    histogram=model['weekday_hours'][bank_countries,weekday]
    total=histogram.sum(axis=1)
    # R013 country/week-hour profiles. Cells with little earlier evidence
    # borrow from the frozen country's all-week hour distribution.
    use=uniforms(tags,seed,930301)<total/(total+48)
    result=prior.copy()
    thresholds=uniforms(tags[use],seed,930307)*total[use]
    result[use]=(np.cumsum(histogram[use],axis=1)<=thresholds[:,None]).sum(axis=1)
    return result

