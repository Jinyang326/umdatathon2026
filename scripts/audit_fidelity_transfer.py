"""Cross-check observed-route timing and the daily FX recovered from fresh payments."""
import argparse
import hashlib
import json
from pathlib import Path
import pickle
import sys
import tempfile

import duckdb
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from notebook_support import infer_rates
from payment_fidelity import calibrate_duration
from synthetic_generator import CUT, PaymentGenerator, generated_files, sql_literal
from two_bank_currency import bank_index

JUNE = 1685577600


def observed_duration(con,model,seed,start=JUNE,stop=CUT):
    banks=bank_index(con,model)
    mapping=dict(zip(banks.code,banks.bank_id))
    rows=con.execute("""SELECT pc,route,dur FROM pay WHERE es>=? AND es<? AND label=''
        AND hash(es,sacct,racct)%16=0 ORDER BY es,sacct,racct""",[start,stop]).fetchall()
    paths=[route.split(';') for _,route,_ in rows]
    eligible=[i for i,path in enumerate(paths) if all(code in mapping for code in path)]
    lengths=np.asarray([rows[i][0] for i in eligible],dtype=int)
    actual=np.asarray([rows[i][2] for i in eligible])
    path=np.full((len(eligible),max(lengths)),-1,dtype=np.int32)
    for k,i in enumerate(eligible):
        path[k,:lengths[k]]=[mapping[code] for code in paths[i]]
    generator=PaymentGenerator(model,seed,len(eligible))
    before=generator.duration(path,lengths)
    if 'additive_timing' in model:
        from additive_fidelity import duration
        after=duration(model,path,lengths,np.arange(len(before)),seed)
    elif 'supported_routes' in model:
        from supported_fidelity import supported_duration
        after=supported_duration(model,path,lengths,before,np.arange(len(before)),seed)
    else:
        after=calibrate_duration(before,lengths,model['v7_duration'])
    out={}
    for key,mask in [('all',np.ones(len(eligible),dtype=bool)),('2',lengths==2),('3',lengths==3),('4+',lengths>=4)]:
        truth=actual[mask]
        out[key]={'n':len(truth),'source_median':float(np.median(truth))}
        for name,prediction in [('v6',before[mask]),('v7',after[mask])]:
            out[key][name]={'r2':float(1-np.mean((truth-prediction)**2)/truth.var()),
                            'median_absolute_error':float(np.median(np.abs(truth-prediction))),
                            'median':float(np.median(prediction))}
    return out


def fx_rates(con,stmt):
    con.execute('CREATE OR REPLACE TEMP VIEW pay AS '+stmt)
    rates=infer_rates(con)
    return rates[rates.support>=5][['cur','dy','rate']].copy()


def check_fx(con,files,reference,model):
    con.register('fx_candidates',con.read_parquet(files))
    fresh=fx_rates(con,"SELECT CURRENCY_CODE AS cur,EPOCH_SECONDS//86400 AS dy,USD_AMOUNT AS amt,log10(USD_AMOUNT) AS la,ANOMALY_TYPE AS label FROM fx_candidates")
    paired=reference.merge(fresh,on=['cur','dy'],suffixes=('_source','_generated'))
    scores={}
    for name,mask in [('earlier',paired.dy<CUT//86400),('july',paired.dy>=CUT//86400)]:
        f=paired[mask]
        error=np.abs((np.log10(f.rate_generated/f.rate_source)+.5)%1-.5)
        scores[name]={'currency_days':len(f),'median_absolute_log10_mantissa_error':float(np.median(error)),
                      'share_within_0_1_percent':float(np.mean(error<np.log10(1.001)))}
    # Compare each output currency/day against the rate assigned by *its own* model.
    if model is not None:
        seed,base=model
        gen=PaymentGenerator(base,seed,1)
        index={cur:i for i,cur in enumerate(base['currency_names'])}
        rates=gen.daily_fx[fresh.dy.to_numpy()-gen.days[0],fresh.cur.map(index).to_numpy()]
        error=np.abs((np.log10(fresh.rate/rates)+.5)%1-.5)
        scores['internal_recovery']={'currency_days':len(error),'share_within_0_1_percent':float(np.mean(error<np.log10(1.001)))}
    return scores,paired


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('work','model','baseline','candidate','output'):
        p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args()
    files,run=generated_files(args.candidate)
    base,baseline=generated_files(args.baseline)
    blob=(args.model/'model.pkl').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=run['model_sha256'] or run['model_summary']['v7_fit']['parent_sha256']!=baseline['model_sha256']:
        raise ValueError('Mismatched V7 candidate or V6 parent')
    if any(run[k]!=baseline[k] for k in ('rows','seed','schema','chunk_size','calibration_source_sha256')):
        raise ValueError('Rerun with a matched parent')
    model=pickle.loads(blob)
    with tempfile.TemporaryDirectory() as tmp, duckdb.connect(config={'threads':4,'memory_limit':'2GB','temp_directory':tmp}) as con:
        con.execute(f"ATTACH {sql_literal(args.work/'source_profiles.duckdb')} AS src (READ_ONLY)")
        con.execute('CREATE TEMP VIEW pay AS SELECT * FROM src.pay')
        duration=observed_duration(con,model,run['seed'])
        july=observed_duration(con,model,run['seed'],CUT,1690848000)
        reference=fx_rates(con,'SELECT * FROM src.pay')
        old,old_days=check_fx(con,base,reference,None)
        new,new_days=check_fx(con,files,reference,(run['seed'],model))
        common=old_days.merge(new_days,on=['cur','dy','rate_source'],suffixes=('_v6','_v7'))
        shared={}
        for name,mask in [('earlier',common.dy<CUT//86400),('july',common.dy>=CUT//86400)]:
            df=common[mask]
            shared[name]={'currency_days':len(df)}
            for version in ('v6','v7'):
                err=np.abs((np.log10(df['rate_generated_'+version]/df.rate_source)+.5)%1-.5)
                shared[name][version+'_within_0_1_percent']=float(np.mean(err<np.log10(1.001)))
        fx={'v6':old,'v7':new,'common_currency_days':shared}
    args.output.write_text(json.dumps({'rows':run['rows'],'seed':run['seed'],'parent_sha256':baseline['model_sha256'],
        'model_sha256':run['model_sha256'],'june_observed_route_duration':duration,'july_observed_route_duration':july,'currency_day_mantissas':fx,
        'scope':'Timing on 1/16 deterministic samples of actual June and July routes. Frozen parameters include June. Each FX comparison uses supported intersecting currency-days. July rates are simulated.'},indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

