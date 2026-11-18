"""How much the July share of sender records with a structured layout moves between seeds.

Each sender account keeps one layout in a run, so the share moves with the layouts of the busiest
senders. With July weights w and the overall share q, the expected spread between seeds is
sqrt(sum(w^2) q (1 - q)). The observed values come from the V7 runs and from the V8 runs that
tested low-discrepancy layouts.
"""
import argparse
import glob
import json
import math
from pathlib import Path

import duckdb

CUT = 1688169600


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True, help='A V7 run directory (payments-*.parquet)')
    p.add_argument('--reports', type=Path, nargs='+', required=True, help='V8 reports with v7 and v8 sender layout shares')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    files = sorted(glob.glob(f'{a.run}/payments-*.parquet'))
    rows = duckdb.connect().execute(f"""SELECT count(*) n, max(contains(ORDERING_DETAILS, chr(10) || '1/')::INT) s
        FROM read_parquet({files}) WHERE EPOCH_SECONDS >= {CUT} GROUP BY ORDERING_ACCOUNT ORDER BY n DESC""").fetchall()
    total = sum(n for n, _ in rows)
    q = sum(n * s for n, s in rows) / total
    w = [n / total for n, _ in rows]
    spread = lambda k: 100 * math.sqrt(sum(x * x for x in w[:k]) * q * (1 - q))
    observed = {}
    for r in a.reports:
        d = json.loads(r.read_text())
        observed[r.name] = {k: d['metrics']['sender_structured_pct'][k] for k in ('source', 'v7', 'v8')}
    out = {'run': a.run.name, 'july_sender_rows': total, 'sender_accounts': len(rows), 'structured_pct': 100 * q,
           'largest_senders_pct_of_july_rows': [100 * x for x in w[:10]],
           'expected_seed_spread_pp': spread(len(w)), 'expected_seed_spread_from_10_largest_pp': spread(10),
           'observed': observed}
    a.output.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'observed'}, indent=1))


if __name__ == '__main__':
    main()
