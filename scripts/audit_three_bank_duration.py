"""Compare frozen V4 duration terms on the same observed routes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import pickle
import sys

import duckdb
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from synthetic_generator import CUT, mix64, sparse_lookup


JUNE_START=1685577600


def duration_scores(actual, predicted):
    predicted=np.maximum(1,np.rint(predicted))
    return {'median_seconds':float(np.median(predicted)), 'p90_seconds':float(np.quantile(predicted,.9)),
            'r_squared':float(1-np.mean((actual-predicted)**2)/np.var(actual)),
            'median_absolute_error_seconds':float(np.median(np.abs(actual-predicted)))}


def audit(con, model, seed):
    con.execute(f"""CREATE TEMP TABLE duration_banks AS
        SELECT code,row_number() OVER(ORDER BY code)-1 AS id FROM (
          SELECT unnest(string_split(route,';')) AS code FROM pay WHERE es<{CUT}
          UNION SELECT ob FROM pay WHERE es<{CUT} UNION SELECT bb FROM pay WHERE es<{CUT})""")
    bank_countries=con.execute('SELECT substr(code,5,2) AS country FROM duration_banks ORDER BY id').fetchnumpy()['country']
    if not np.array_equal(bank_countries,np.asarray(model['countries'])[model['bank_country']]):
        raise ValueError('Bank ordering differs from the frozen model')
    data=con.execute("""WITH eligible AS (
        SELECT es,dur,pc,string_split(route,';') AS nodes FROM pay WHERE label='' AND pc IN (2,3))
        SELECT es,dur,pc,origin.id AS b0,middle.id AS b1,coalesce(last.id,-1) AS b2
        FROM eligible JOIN duration_banks origin ON origin.code=nodes[1]
        JOIN duration_banks middle ON middle.code=nodes[2]
        LEFT JOIN duration_banks last ON last.code=nodes[3]
        WHERE pc=2 OR last.id IS NOT NULL ORDER BY es,pc,b0,b1,b2,dur""").fetchnumpy()
    result={}
    es=data['es']
    for period, mask in [('pre_june',es<JUNE_START),('june',(es>=JUNE_START)&(es<CUT)),('july',es>=CUT)]:
        result[period]={}
        for length in (2,3):
            keep=mask&(data['pc']==length)
            nodes=[data[f'b{position}'][keep] for position in range(length)]
            actual=data['dur'][keep]
            additive=sum(model['bank_time'][index] for index in nodes)-(length-2)*model['correction']
            fitted=additive.copy()
            guessed=additive.copy()
            for start,end in zip(nodes,nodes[1:]):
                keys=start*model['nb']+end
                hashed=mix64(keys+seed)
                fallback=np.zeros(len(keys))
                delayed=(hashed%1_000_000)<model['delay_probability']*1_000_000
                if len(model['delay_values']):
                    fallback[delayed]=model['delay_values'][(hashed[delayed]//1_000_000)%len(model['delay_values'])]
                fitted+=sparse_lookup(model['pair_delay_keys'],model['pair_delay_values'],keys,0)
                guessed+=sparse_lookup(model['pair_delay_keys'],model['pair_delay_values'],keys,fallback)
            noise=np.random.default_rng(seed).choice(model['noise'],len(actual))
            alternatives={'additive_only':additive, 'known_delays_with_noise':fitted+noise,'frozen_v4':guessed+noise}
            result[period][str(length)]={'eligible_payments':len(actual),'source_median_seconds':float(np.median(actual)),
                'source_p90_seconds':float(np.quantile(actual,.9)),
                **{name:duration_scores(actual,values) for name,values in alternatives.items()}}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for argument in ('work','model','output'):
        parser.add_argument('--'+argument,type=Path,required=True)
    parser.add_argument('--seed',type=int,default=2026)
    args=parser.parse_args()
    source=json.loads((args.work/'source_identity.json').read_text())
    blob=(args.model/'model.pkl').read_bytes()
    model=pickle.loads(blob)
    if model['version']!=4 or model['source_sha256']!=source['sha256']:
        raise ValueError('The audit requires the matching frozen V4 model and source cache')
    with duckdb.connect(str(args.work/'source_profiles.duckdb'),read_only=True,
                        config={'threads':4,'memory_limit':'3GB'}) as con:
        result=audit(con,model,args.seed)
    output={'source':source,'model_sha256':hashlib.sha256(blob).hexdigest(),'noise_seed':args.seed,
            'scope':'Unlabelled source payments with all banks in the pre-July model; frozen bank and delay fits include June.',
            'source_rows_generated':0,'by_period_and_bank_count':result}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
