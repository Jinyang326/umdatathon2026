"""Pre-July actor profiles and calendar intensity for the v3 experiment.

Actor ranks are anonymous fitted profiles, not original account identifiers.
Bank affiliation and representation bank are separate from canonical identity.
"""
from pathlib import Path
import hashlib

import numpy as np
import pandas as pd

from generation_refinements import NEW_SLOT, fit_frequency_moments


def fit_actor_roster(con, model, side):
    from synthetic_generator import ConditionalAlias
    account, bank, business = ('sacct','ob','sb') if side=='sender' else ('racct','bb','rb')
    country='sc' if side=='sender' else 'rc'
    # Raw/hashed source keys are used locally to link affiliations, then discarded.
    edges=con.execute(f"""SELECT {account} AS account,b.id AS bank,{business} AS business,
        {country} AS country,count(*) AS n FROM train p JOIN banks b ON p.{bank}=b.code
        WHERE label='' GROUP BY ALL""").df()
    profiles=edges.groupby('account',sort=True).agg(n=('n','sum'),business=('business','min'))
    modal=edges.sort_values(['account','n','bank','country'],ascending=[True,False,True,True]).drop_duplicates('account').set_index('account')
    profiles=profiles.join(modal[['bank','country']])
    # Rank by properties before assigning fresh IDs; no source-key array is saved.
    profiles=profiles.sort_values(['business','country','bank','n'],ascending=[True,True,True,False])
    rank=pd.Series(np.arange(len(profiles),dtype=np.int64),index=profiles.index)
    edges=edges.assign(actor=edges.account.map(rank))
    rc={c:i for i,c in enumerate(model['residence_names'])}
    if side=='receiver':
        edges['country']=edges.actor.map(pd.Series(profiles.country.to_numpy(),index=np.arange(len(profiles))))
        edges['key']=(edges.bank.astype(np.int64)*2+edges.business.astype(int))*len(rc)+edges.country.map(rc)
    else:edges['key']=edges.bank.astype(np.int64)*2+edges.business.astype(int)
    counts=profiles.n.value_counts().sort_index()
    fit=fit_frequency_moments(counts.index,counts.to_numpy())
    grouped=edges.groupby(['key','actor'],as_index=False).n.sum()
    tables={};repeat_tables={};singleton_mass={}
    for key,g in grouped.groupby('key',sort=True):
        w=np.maximum(g.n.to_numpy()-fit['discount'],1e-8)
        tables[int(key)]=(g.actor.to_numpy(),w)
        repeat=profiles.n.to_numpy()[g.actor.to_numpy()]>1
        singleton_mass[int(key)]=float(w[~repeat].sum()/w.sum())
        if repeat.any():repeat_tables[int(key)]=(g.actor.to_numpy()[repeat],w[repeat])
    result={'sampler':ConditionalAlias(tables,tables,([-1],[1.])),
            'bank':profiles.bank.to_numpy(dtype=np.int32),'business':profiles.business.to_numpy(dtype=bool),
            'country':profiles.country.to_numpy(),'frequency':profiles.n.to_numpy(dtype=np.int64),
            'fit':fit,'actors':len(profiles)}
    result['repeat_sampler']=ConditionalAlias(repeat_tables,repeat_tables,([-1],[1.]))
    result['singleton_mass_keys']=np.array(sorted(singleton_mass),dtype=np.int64)
    result['singleton_mass']=np.array([singleton_mass[k] for k in sorted(singleton_mass)])
    if side=='receiver':result['residence']=profiles.country.map(rc).to_numpy(dtype=np.int32)
    result['fit']['affiliation_rows']=len(grouped)
    result['fit']['scope']='Anonymous pre-July account profiles with linked bank affiliations; observed spans are not account lifetimes.'
    return result


def draw_roster(roster,keys,tags,seed):
    from synthetic_generator import mix64,sparse_lookup
    h=mix64(np.asarray(tags,dtype=np.uint64)+np.asarray(keys,dtype=np.uint64)*np.uint64(1000003)+np.uint64(seed))
    selected=roster['sampler'].draw_uniform(keys,(h%2**32)/2**32,(mix64(h)%2**32)/2**32).astype(np.int64)
    retention=roster.get('singleton_retention',1.)
    if retention<1:
        q=sparse_lookup(roster['singleton_mass_keys'],roster['singleton_mass'],keys,0.)
        keep=retention/(retention*q+1-q)
        single=(selected>=0)&(roster['frequency'][np.maximum(selected,0)]==1)
        redraw=single&((mix64(h+np.uint64(97001))%2**32)/2**32>=keep)
        hh=mix64(h[redraw]+np.uint64(99001))
        selected[redraw]=roster['repeat_sampler'].draw_uniform(np.asarray(keys)[redraw],(hh%2**32)/2**32,(mix64(hh)%2**32)/2**32)
    return selected


def sender_ids(model,banks,business,tags,seed):
    from synthetic_generator import mix64
    roster=model['global_sender'];keys=banks.astype(np.int64)*2+business.astype(int)
    selected=draw_roster(roster,keys,tags,seed)
    novelty=(mix64(np.asarray(tags,dtype=np.uint64)+np.uint64(seed+69001))%2**32)/2**32
    selected=np.where(novelty<roster.get('sampling_tail_probability',roster.get('fit',{}).get('tail_probability',0.)), -1,selected)
    local=np.where(selected>=0,selected,NEW_SLOT+np.asarray(tags,dtype=np.int64))
    return banks.astype(np.uint64)*np.uint64(2**32)+business.astype(np.uint64)*np.uint64(2**31)+local.astype(np.uint64)


def receiver_ids(model,banks,business,residence,sender,tags,seed,preference=None):
    from synthetic_generator import mix64
    roster=model['global_receiver'];nr=len(model['residence_names'])
    keys=(banks.astype(np.int64)*2+business.astype(int))*nr+residence
    tags=np.asarray(tags,dtype=np.uint64);sender=np.asarray(sender,dtype=np.uint64)
    base=draw_roster(roster,keys,tags,seed)
    # Several recurring payees avoid concentrating every repeat at one anchor.
    count=int(model.get('payee_anchor_count',2))
    slot=mix64(tags+sender+np.uint64(seed))%np.uint64(count)
    anchor_tags=mix64(sender+slot*np.uint64(1000033))
    anchor=draw_roster(roster,keys,anchor_tags,seed)
    h=mix64(tags+keys.astype(np.uint64)*np.uint64(1000003)+sender+np.uint64(seed))
    probability=model['global_payee_preference'] if preference is None else preference
    use_anchor=(h%2**32)/2**32<probability
    selected=np.where(use_anchor,anchor,base)
    # Novelty is an event decision, independent of the recurring-payee decision.
    # Drawing the tail inside each anchor would turn "new" accounts into a
    # second recurring population and invalidate the fitted occupancy moments.
    novelty=(mix64(tags+np.uint64(seed+79001))%2**32)/2**32
    selected=np.where(novelty<roster.get('sampling_tail_probability',roster.get('fit',{}).get('tail_probability',0.)), -1,selected)
    initial=selected
    if 'additional_affiliations' in model:
        from supported_fidelity import assign_affiliation
        selected=assign_affiliation(model,keys,selected,tags,seed)
    elif 'v7_edges' in model:
        from payment_fidelity import refine_receiver
        selected=refine_receiver(model,keys,selected,tags,seed,banks)
    if 'identity_fit' in model:
        from supported_fidelity import prefer_frequent_receivers
        selected=prefer_frequent_receivers(model,keys,selected,tags,seed)
        actor_for_slot=selected
    else:
        # Retain the historical slot assignment in frozen ablation runs.
        actor_for_slot=initial
    local=np.where(actor_for_slot>=0,actor_for_slot,NEW_SLOT+tags.astype(np.int64))
    fmt_bank=banks.copy();ri=residence.copy();known=selected>=0
    fmt_bank[known]=roster['bank'][selected[known]]
    ri[known]=roster['residence'][selected[known]]
    identity=fmt_bank.astype(np.uint64)*np.uint64(2**40)+business.astype(np.uint64)*np.uint64(2**39)+ri.astype(np.uint64)*np.uint64(2**31)+local.astype(np.uint64)
    return identity,ri,fmt_bank


def fit_calendar(con):
    """Fit historical weekly levels and expose uncertain future weekly intensity."""
    daily=con.execute("SELECT dy,wd,count(*) AS n FROM train GROUP BY ALL ORDER BY dy").df()
    daily['week']=(daily.dy+3)//7
    complete=daily[daily.groupby('week').dy.transform('size').eq(7)]
    shape=complete.groupby('wd').n.mean().reindex(range(7)).to_numpy()
    shape=shape/shape.mean()
    exposure=np.ones(len(daily))
    first=int(con.execute('SELECT min(es) FROM train').fetchone()[0])
    exposure[0]=(86400-first%86400)/86400
    weekly=daily.assign(level=daily.n/(shape[daily.wd.to_numpy()]*exposure)).groupby('week').agg(level=('level','mean'),days=('dy','size'))
    # Include only complete weeks in the predictive intensity distribution.
    levels=weekly.loc[weekly.days.eq(7),'level'].to_numpy()
    checks=[]
    for j in range(3,len(levels)):
        history=levels[:j];actual=levels[j]
        trend=np.polyfit(np.arange(j),history,1)
        for method,pred in [('stationary',history.mean()),('linear_trend',max(1,np.polyval(trend,j)))]:
            checks.append(dict(method=method,week_index=j,actual=float(actual),prediction=float(pred),absolute_relative_error=float(abs(pred-actual)/actual)))
    score=pd.DataFrame(checks).groupby('method').absolute_relative_error.mean()
    # Distributional bootstrap is always centered on the selected point model;
    # uncertainty is retained rather than fitting a future-month correction.
    selected='stationary'
    if len(score):
        comparison=pd.DataFrame(checks).pivot(index='week_index',columns='method',values='absolute_relative_error')
        advantage=comparison.stationary-comparison.linear_trend
        # Prefer the simpler forecast unless its loss exceeds the rival by more
        # than one standard error across chronological development weeks.
        if advantage.mean()>advantage.std(ddof=1)/np.sqrt(len(advantage)):selected='linear_trend'
    return {'weekday_shape':shape,'weeks':weekly.index.to_numpy(dtype=int),'levels':weekly.level.to_numpy(),
            'observed_days':weekly.days.to_numpy(dtype=int),'predictive_levels':levels,
            'selected_point_model':selected,'selection_rule':'One-standard-error preference for stationary over linear trend on pre-July one-week-ahead errors','backtests':checks,
            'scope':'Historical weekly levels fitted before July; future weekly intensity is a bootstrap simulation, not recovered future volume.'}


def calendar_probabilities(calendar,days,start,seed):
    rng=np.random.default_rng(seed+27183)
    weeks=(days+3)//7;known={int(w):float(v) for w,v in zip(calendar['weeks'],calendar['levels'])}
    history=calendar['predictive_levels'];center=float(history.mean())
    last=max(known);levels={}
    if calendar['selected_point_model']=='linear_trend':
        coef=np.polyfit(calendar['weeks'],calendar['levels'],1)
    for week in np.unique(weeks):
        if week in known:levels[int(week)]=known[int(week)]
        else:
            point=max(center*.25,float(np.polyval(coef,week))) if calendar['selected_point_model']=='linear_trend' else center
            levels[int(week)]=float(rng.choice(history)/center*point)
    mass=np.array([levels[int(w)] for w in weeks])*calendar['weekday_shape'][(days+3)%7]
    mass[0]*=(86400-start%86400)/86400
    # A partial first day must not set the intensity of its whole week.
    return mass/mass.sum(),{str(k):v for k,v in levels.items()}


def fit_population(con,model,experimental_weekly=False):
    from synthetic_generator import CUT,ConditionalAlias,mix64
    assert con.execute('SELECT max(es) FROM train').fetchone()[0]<CUT
    print('Fitting global anonymous actors and affiliations',flush=True)
    for side in ['sender','receiver']:model['global_'+side]=fit_actor_roster(con,model,side)
    model['role_probability_by_bank']={}
    for side,bank,business in [('sender','ob','sb'),('receiver','bb','rb')]:
        f=con.execute(f"SELECT b.id,avg({business}::INTEGER) AS p FROM train p JOIN banks b ON p.{bank}=b.code WHERE label='' GROUP BY b.id").df()
        values=np.full(model['nb'],float(con.execute(f"SELECT avg({business}::INTEGER) FROM train WHERE label=''").fetchone()[0]))
        values[f.id.to_numpy()]=f.p.to_numpy();model['role_probability_by_bank'][side]=values
    for side,bank,endpoint in [('sender','ob',"split_part(route,';',1)"),('receiver','bb',"right(route,8)")]:
        f=con.execute(f"""SELECT a.id AS key,b.id AS value,count(*) AS n FROM train p
            JOIN banks a ON {endpoint}=a.code JOIN banks b ON p.{bank}=b.code
            WHERE label='' AND NOT contains(route,p.{bank}) GROUP BY ALL""").df()
        tables={int(k):(g.value.to_numpy(),g.n.to_numpy()) for k,g in f.groupby('key')}
        overall=f.groupby('value').n.sum()
        model['omission_'+side]=ConditionalAlias(tables,tables,(overall.index.to_numpy(),overall.to_numpy()))
    # Select the number of preferred payees from the earlier repeated-pair
    # distribution, weighting senders rather than allowing one huge sender to dominate.
    anchors=con.execute("""SELECT median(k) FROM (SELECT sacct,count(*) AS k FROM
        (SELECT sacct,racct,count(*) AS n FROM train WHERE label='' GROUP BY ALL HAVING n>=2)
        GROUP BY sacct)""").fetchone()[0]
    model['payee_anchor_count']=max(1,min(16,int(round(anchors))))
    contexts=con.execute("""SELECT a.id AS ob,b.id AS bb,sb,rb,rc FROM train p
        JOIN banks a ON p.ob=a.code JOIN banks b ON p.bb=b.code WHERE label='' ORDER BY es,sacct,racct""").df()
    nr=len(model['residence_names']);rci={c:i for i,c in enumerate(model['residence_names'])}
    tags=np.arange(len(contexts),dtype=np.uint64)
    sid=sender_ids(model,contexts.ob.to_numpy(),contexts.sb.to_numpy(),tags,20261117)
    ri=contexts.rc.map(rci).to_numpy(dtype=int)
    target=float(con.execute("SELECT sum(n) FILTER(WHERE n>1)::DOUBLE/sum(n) FROM (SELECT sacct,racct,count(*) n FROM train WHERE label='' GROUP BY ALL)").fetchone()[0])
    target_entities,target_singletons=map(int,con.execute("SELECT count(*),sum(n=1) FROM (SELECT racct,count(*) n FROM train WHERE label='' GROUP BY racct)").fetchone())
    history=[]
    def score(p):
        rid,_,_=receiver_ids(model,contexts.bb.to_numpy(),contexts.rb.to_numpy(),ri,sid,tags,20261117,p)
        _,occupied=np.unique(rid,return_counts=True)
        _,counts=np.unique(mix64(sid)^mix64(rid),return_counts=True)
        value=float(counts[counts>1].sum()/len(tags))
        history.append(dict(probability=float(p),pair_reuse=value,receiver_entities=len(occupied),receiver_singletons=int((occupied==1).sum()),
            novelty_probability=model['global_receiver'].get('sampling_tail_probability',model['global_receiver']['fit']['tail_probability'])))
        history[-1]['singleton_retention']=model['global_receiver'].get('singleton_retention',1.)
        return value
    def calibrate(retention):
        model['global_receiver']['singleton_retention']=retention
        for iteration in range(5):
            start=len(history);lo,hi=0.,1.;f0,f1=score(0),score(1)
            if target<=f0:p=0.
            elif target>=f1:p=1.
            else:
                for _ in range(7):
                    p=(lo+hi)/2
                    if score(p)<target:lo=p
                    else:hi=p
                p=min(history[start:],key=lambda x:abs(x['pair_reuse']-target))['probability']
            chosen=min((x for x in history[start:] if x['probability']==p),key=lambda x:abs(x['pair_reuse']-target))
            relative_error=(target_entities-chosen['receiver_entities'])/target_entities
            print(f'Pre-July joint calibration r={retention:.4f}, iteration {iteration+1}: count error {relative_error:.3%}, singleton error {(chosen["receiver_singletons"]-target_singletons)/target_singletons:.3%}',flush=True)
            if abs(relative_error)<.005 or iteration==4:return chosen
            current=chosen['novelty_probability']
            model['global_receiver']['sampling_tail_probability']=float(np.clip(current+1.5*(target_entities-chosen['receiver_entities'])/len(tags),0.,.95))
    candidates=[calibrate(1.)]
    if abs(candidates[0]['receiver_singletons']/target_singletons-1)>.01:
        low,high=.02,1.;candidates.append(calibrate(low))
        for _ in range(3):
            best=min(candidates,key=lambda c:abs(c['receiver_singletons']/target_singletons-1)+abs(c['receiver_entities']/target_entities-1))
            if abs(best['receiver_singletons']/target_singletons-1)<.01:break
            middle=np.sqrt(low*high);candidate=calibrate(middle);candidates.append(candidate)
            if candidate['receiver_singletons']<target_singletons:high=middle
            else:low=middle
    chosen=min(candidates,key=lambda c:abs(c['receiver_singletons']/target_singletons-1)+abs(c['receiver_entities']/target_entities-1))
    p=chosen['probability'];model['global_receiver']['singleton_retention']=chosen['singleton_retention']
    model['global_receiver']['sampling_tail_probability']=chosen['novelty_probability']
    model['global_payee_preference']=p
    model['global_preference_fit']={'target':target,'grid':history,'selected_probability':p,
        'target_receiver_entities':target_entities,'selected_calibration':chosen,
        'target_receiver_singletons':target_singletons,
        'anchor_count':model['payee_anchor_count'],'scope':'Pre-July unlabelled contexts; hash-pair calibration approximation, exact final topology scoring.'}
    model['calendar_v3']=fit_calendar(con)
    model['calendar_mode']='weekly' if experimental_weekly else 'v2'
    model['population_fit_code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    model['version']=3
    return model
