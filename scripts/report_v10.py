"""Refute the romance opening-amount change against matched V9 files and the source."""
import argparse
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy.stats import ks_2samp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.report_route_candidate import validation_gaps
from synthetic_generator import COLUMNS, CUT, generated_files, sql_literal


def series(con, table):
    rows = con.execute(f"""
        SELECT es, amt, lag(amt) OVER (PARTITION BY sacct,racct ORDER BY es,amt) AS previous
        FROM {table} WHERE label='ROMANCE_SCAM'
    """).df()
    groups = {}
    for period, july in [('before_july',False),('july',True)]:
        sample = rows[(rows.es >= CUT) == july]
        opening = sample[sample.previous.isna()].amt.to_numpy()
        later = sample.dropna(subset=['previous'])
        groups[period] = (opening, float(np.median(later.amt / later.previous)))
    return groups


def protected_rows(con, left, right):
    # Compare all columns outside the target, and all other columns on target rows.
    fields = ','.join("CASE WHEN ANOMALY_TYPE='ROMANCE_SCAM' THEN NULL ELSE USD_AMOUNT END"
                      if k == 'USD_AMOUNT' else k for k in COLUMNS)
    missing = extra = 0
    for a,b in zip(left,right,strict=True):
        x,y = [f'SELECT hash({fields}) AS digest FROM read_parquet({sql_literal(p)})' for p in (a,b)]
        low,high = con.execute(f"""WITH x AS ({x}), y AS ({y}) SELECT
            (SELECT count(*) FROM (FROM x EXCEPT ALL FROM y)),
            (SELECT count(*) FROM (FROM y EXCEPT ALL FROM x))""").fetchone()
        missing += low
        extra += high
    return [missing,extra]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('work','baseline','candidate','baseline-validation','candidate-validation','output'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args()
    runs = [generated_files(d) for d in (a.baseline,a.candidate)]
    old,new = [run[1] for run in runs]
    identity = json.loads((a.work/'source_identity.json').read_text())['sha256']
    fit = new['model_summary']['v10_fit']
    if (old['model_version'],new['model_version']) != (9,10) or old['model_sha256'] != fit['parent_sha256'] or new['calibration_source_sha256'] != identity or fit['cutoff'] != CUT:
        raise ValueError('Unmatched parent or calibration source')
    for k in ('rows','seed','chunk_size','schema','packages','calibration_source_sha256','window_total_supplied'):
        if old[k] != new[k]:
            raise ValueError(f'Run mismatch in {k}')
    checks = [json.loads((v/'validation.json').read_text()) for v in (a.baseline_validation,a.candidate_validation)]
    for run,check in zip((old,new),checks):
        if any(run[k] != check[k] for k in ('rows','seed','model_sha256')):
            raise ValueError('Wrong validation report')
    with duckdb.connect(config={'threads':4,'memory_limit':'2GB'}) as con:
        con.execute(f"ATTACH {sql_literal(a.work/'source_profiles.duckdb')} AS src (READ_ONLY)")
        obs = {'source':series(con,'src.pay')}
        for name,(files,_) in zip(('v9','v10'),runs):
            con.read_parquet(files).create_view('generated',replace=True)
            con.execute("""CREATE OR REPLACE TEMP VIEW events AS SELECT EPOCH_SECONDS es, USD_AMOUNT amt,
                ORDERING_ACCOUNT sacct,BENEFICIARY_ACCOUNT racct,ANOMALY_TYPE AS label FROM generated""")
            obs[name] = series(con,'events')
        differences = protected_rows(con,runs[0][0],runs[1][0])
    metrics = {}
    for period in obs['source']:
        src = obs['source'][period][0]
        metrics[period] = {}
        for name,samples in obs.items():
            values,growth = samples[period]
            metrics[period][name] = dict(series=len(values),median_usd=float(np.median(values)),
                median_growth=growth,ks_gap_pp=float(100*ks_2samp(src,values,method='asymp').statistic))
    gaps = [dict(period=r['period'],feature=r['feature'],v9_pp=r['v3_gap_pp'],v10_pp=r['v4_gap_pp'],change_pp=r['change_pp'])
            for r in validation_gaps(*checks)]
    gates = {
        '26_structural':len(checks[1]['hard_checks'])==26 and checks[1]['all_hard_checks_passed'],
        '44_distributions':len(gaps)==44 and max(r['change_pp'] for r in gaps)<=.5,
        'protected_row_hashes':differences==[0,0],
        'closer_median':all(abs(g['v10']['median_usd']-g['source']['median_usd']) < abs(g['v9']['median_usd']-g['source']['median_usd']) for g in metrics.values()),
        'closer_distribution':all(g['v10']['ks_gap_pp'] < g['v9']['ks_gap_pp'] for g in metrics.values()),
        'growth_preserved':all(abs(g['v10']['median_growth']-g['v9']['median_growth']) < .05 for g in metrics.values())}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(dict(seed=new['seed'],rows=new['rows'],source_sha256=identity,
        model_sha256=new['model_sha256'],fit=fit,metrics=metrics,protected_hash_differences=differences,
        structural_checks=checks[1]['hard_checks'],distribution_gaps=gaps,gates=gates),indent=2,allow_nan=False)+'\n')
    print(metrics['july'],gates,flush=True)
    if not all(gates.values()):
        raise SystemExit(1)


if __name__=='__main__':
    main()
