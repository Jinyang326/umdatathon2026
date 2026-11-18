"""Test the currency adjustment on June after fitting its excess and deficit before June."""
import argparse
import json
from pathlib import Path
import sys

import duckdb
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from payment_fidelity import currency_counts, fit_currency
from synthetic_generator import CUT, generated_files

JUNE=1685577600


def rates(counts):
    mapped=counts.sum()
    foreign=counts[:,1:].sum()
    match=counts[:,1:3].sum()
    return {'mapped':float(mapped),'foreign_pct':float(100*foreign/mapped),'match_pct':float(100*match/foreign)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('work','baseline','output'):
        p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args()
    files,run=generated_files(args.baseline)
    identity=json.loads((args.work/'source_identity.json').read_text())
    if run['model_version']!=6 or run['calibration_source_sha256']!=identity['sha256']:
        raise ValueError('Expected the official source and its V6 simulation')
    with duckdb.connect(str(args.work/'source_profiles.duckdb'),read_only=True,config={'threads':4}) as con:
        codes=[row[0] for row in con.execute('SELECT DISTINCT cur FROM train ORDER BY 1').fetchall()]
        con.register('parent_run',con.read_parquet(files))
        con.execute("""CREATE TEMP VIEW baseline_projection AS SELECT EPOCH_SECONDS AS es,ANOMALY_TYPE AS label,
            BIC8_PATH AS route,CURRENCY_CODE AS cur FROM parent_run""")
        early=[currency_counts(con,t,codes,JUNE) for t in ('pay','baseline_projection')]
        combined=[currency_counts(con,t,codes,CUT) for t in ('pay','baseline_projection')]
    fitted=fit_currency(*early)
    source,baseline=[(all_rows-prior).sum(axis=2) for all_rows,prior in zip(combined,early)]
    move=baseline*fitted['move']
    mix=np.diff(fitted['cdf'],prepend=0,axis=1)
    candidate=baseline-move+move.sum(axis=1)[:,None]*mix
    if not np.allclose(candidate.sum(axis=1),baseline.sum(axis=1)):
        raise ValueError('Transfer lost payments')
    groups=np.arange(len(baseline))//(4*len(codes))+2
    results={name:{key:rates(rows if key=='all' else rows[groups==int(key)]) for key in ('2','3','4','all')}
             for name,rows in [('source',source),('v6',baseline),('earlier_fit_expectation',candidate)]}
    args.output.write_text(json.dumps({'source':identity,'baseline_sha256':run['model_sha256'],'seed':run['seed'],
        'scope':'June, using adjustment counts fitted before June. Frozen V6 and the home-currency map include June. Four denotes four or more banks.',
        'expected_category_rates':results},indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

