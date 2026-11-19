"""Cross-check the opening-amount conclusions from the original CSV and the matched Parquets."""
import argparse
import json
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from notebook_support import fingerprint
from synthetic_generator import CUT, generated_files


def openings(con):
    # One row per pair. Use the first timestamp and an explicit secondary tie break.
    # Keep event spans to check whether a pair improperly joins distant series.
    events = con.sql("""
        SELECT min(EPOCH_SECONDS::BIGINT) AS started,
               arg_min(USD_AMOUNT::DOUBLE,struct_pack(t:=EPOCH_SECONDS::BIGINT,a:=USD_AMOUNT::DOUBLE)) AS opening,
               max(EPOCH_SECONDS::BIGINT)-min(EPOCH_SECONDS::BIGINT) AS span
        FROM records WHERE ANOMALY_TYPE='ROMANCE_SCAM'
        GROUP BY ORDERING_ACCOUNT,BENEFICIARY_ACCOUNT
    """).df()
    return {p: events[(events.started>=CUT)==flag] for p,flag in [('before_july',False),('july',True)]}


def distance(a,b):
    support = np.union1d(a,b)
    share = lambda x: np.searchsorted(np.sort(x),support,side='right') / len(x)
    return float(100*np.max(np.abs(share(a)-share(b))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('source','reports','output'):
        p.add_argument('--'+key,required=True,type=Path)
    for key in ('baseline','candidate'):
        p.add_argument('--'+key,required=True,type=Path,nargs='+')
    args = p.parse_args()
    identity = fingerprint(args.source)['sha256']
    result = {}
    with duckdb.connect(config={'threads':4,'memory_limit':'2GB'}) as con:
        con.read_csv(str(args.source),all_varchar=True).create_view('records')
        original = openings(con)
        for before,after in zip(args.baseline,args.candidate,strict=True):
            versions = [generated_files(d) for d in (before,after)]
            seed = versions[1][1]['seed']
            report = json.loads((args.reports/f'final-{seed}.json').read_text())
            if (seed in result or report['source_sha256']!=identity or
                versions[0][1]['seed']!=seed or versions[1][1]['model_sha256']!=report['model_sha256'] or
                versions[0][1]['model_sha256']!=report['fit']['parent_sha256']):
                raise ValueError('Cross-check inputs do not match the run')
            outputs = {'source':original}
            for key,(files,_) in zip(('v9','v10'),versions):
                con.read_parquet(files).create_view('records',replace=True)
                outputs[key] = openings(con)
            result[seed] = {}
            for period,source in original.items():
                metrics = {}
                for version,data in outputs.items():
                    event = data[period]
                    obs = dict(series=len(event),median_usd=float(np.median(event.opening)),
                               ks_gap_pp=distance(source.opening,event.opening))
                    expected = report['metrics'][period][version]
                    if any(not np.isclose(v,expected[k],rtol=0,atol=1e-8) for k,v in obs.items()):
                        raise ValueError(f'{seed} {period} {version} differs from the saved report')
                    metrics[version] = dict(**obs,span_over_two_hours=int((event.span>7200).sum()))
                result[seed][period] = metrics
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(source_sha256=identity,runs=result),indent=2)+'\n')


if __name__=='__main__':
    main()
