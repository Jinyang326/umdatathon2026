"""Choose a currency blend on June using new counts fitted before June."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import pickle
import sys
from tempfile import TemporaryDirectory

import duckdb
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from route_refinements import prepare_routes
from synthetic_generator import CUT, PaymentGenerator, generated_files, sql_literal
from two_bank_currency import draw_two_bank_currency, fit_two_bank_currency


JUNE_START=1685577600


def cohorts(con):
    return {length:np.array(row,dtype=float) for length,*row in con.execute(f"""SELECT
        len(nodes)=2 AS direct,count(first_home),count(*) FILTER(WHERE cur<>first_home),
        count(*) FILTER(WHERE cur<>first_home AND list_contains(node_home,cur))
        FROM route_currencies WHERE es>={JUNE_START} AND es<{CUT} GROUP BY 1""").fetchall()}


def rates(row):
    mapped,foreign,match=row
    return {'foreign_pct':100*foreign/mapped,'match_pct':100*match/foreign}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('work','model','baseline','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args=parser.parse_args()
    blob=(args.model/'model.pkl').read_bytes()
    model=pickle.loads(blob)
    files,manifest=generated_files(args.baseline)
    identity=json.loads((args.work/'source_identity.json').read_text())
    if not (manifest['model_sha256']==hashlib.sha256(blob).hexdigest() and
            manifest['calibration_source_sha256']==identity['sha256']==model['source_sha256']):
        raise ValueError('June comparison requires the matching source, V5 model and run')
    seed=manifest['seed']
    with TemporaryDirectory(prefix='datathon-currency-transfer-') as spill:
        with duckdb.connect(config={'threads':4,'memory_limit':'3GB','temp_directory':spill}) as con:
            con.execute(f"ATTACH {sql_literal(args.work/'source_profiles.duckdb')} AS source (READ_ONLY)")
            con.execute('CREATE TEMP VIEW pay AS SELECT * FROM source.pay')
            fitted=fit_two_bank_currency(con,model,cutoff=JUNE_START)
            prepare_routes(con)
            source=cohorts(con)
            con.register('bench',con.read_parquet(files))
            con.execute("""CREATE TEMP VIEW projected AS SELECT BIC8_PATH AS route,
                EPOCH_SECONDS AS es,CURRENCY_CODE AS cur,ANOMALY_TYPE AS label FROM bench""")
            prepare_routes(con,'projected',fit_home=False)
            baseline=cohorts(con)
            data=con.execute(f"""SELECT nodes[1] AS first,nodes[2] AS last,cur,count(*) AS total
                FROM visible_routes WHERE len(nodes)=2 AND es>={JUNE_START} AND es<{CUT}
                GROUP BY ALL ORDER BY 1,2,3""").df()
    generator=PaymentGenerator(model,seed,manifest['rows'])
    bank_ids={code:index for index,code in enumerate(generator.codes)}
    currency_ids={code:index for index,code in enumerate(model['currency_names'])}
    count=data.total.to_numpy()
    first=np.repeat(data['first'].map(bank_ids).to_numpy(),count)
    last=np.repeat(data['last'].map(bank_ids).to_numpy(),count)
    prior=np.repeat(data.cur.map(currency_ids).to_numpy(),count)
    revised=draw_two_bank_currency(fitted,first,last,prior,np.arange(len(first)),seed)
    home=model['currency_home_v4'][model['bank_country']]
    mapped=home[first]>=0
    foreign=mapped&(revised!=home[first])
    direct_new=np.array([mapped.sum(),foreign.sum(),(foreign&(revised==home[last])).sum()],dtype=float)
    assert direct_new[0]==baseline[True][0]
    reference={'two_bank':rates(source[True]),'all':rates(source[True]+source[False])}
    legacy={'two_bank':rates(baseline[True]),'all':rates(baseline[True]+baseline[False])}
    candidates=[]
    for retained in (0.,.1,.2,.3):
        direct=retained*baseline[True]+(1-retained)*direct_new
        metrics={'two_bank':rates(direct),'all':rates(direct+baseline[False])}
        error=lambda group,metric: abs(metrics[group][metric]-reference[group][metric])
        meets_match=all(abs(legacy[group]['match_pct']-reference[group]['match_pct'])-error(group,'match_pct')>=min_gain
                        for group,min_gain in [('two_bank',15),('all',8)])
        candidates.append({'v5_share':retained,'metrics':metrics,'match_gain_requirements_met':meets_match,
                           'worst_incidence_gap_pp':max(error(group,'foreign_pct') for group in metrics)})
    selected=min((row for row in candidates if row['match_gain_requirements_met']),
                 key=lambda row:(row['worst_incidence_gap_pp'],row['v5_share']),default=None)
    output={'source':identity,'fit':fitted['two_bank_currency_fit'],'baseline_model_sha256':manifest['model_sha256'],
            'scope':'June unlabelled payments; new counts fitted before June. Frozen V5 fallback includes June.',
            'criterion':'Minimise the worse of the two-bank and overall incidence gaps among blends meeting the match gain requirements on June.',
            'rates':{'source':reference,'v5':legacy},'candidates':candidates,'selected':selected}
    args.output.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print(json.dumps(output,indent=2))


if __name__=='__main__':
    main()
