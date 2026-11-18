"""Covered share of scam payments on routes of three or more banks: source, V7 and V8, before and in July."""
import argparse
import glob
import json
from pathlib import Path

import duckdb

CUT = 1688169600
LABELS = ('CEO_SCAM', 'ACCOUNT_REPLACEMENT_SCAM', 'ROMANCE_SCAM')


def counts(con, files):
    q = f"""SELECT ANOMALY_TYPE, EPOCH_SECONDS >= {CUT} AS july, count(*) FILTER(WHERE TRANSACTION_TYPE_CODE='Covered'), count(*)
            FROM read_parquet({files}) WHERE PARTICIPANT_COUNT >= 3 AND ANOMALY_TYPE IN {LABELS} GROUP BY 1, 2"""
    out = {l: {'before_july': [0, 0], 'july': [0, 0]} for l in LABELS}
    for label, july, hit, n in con.execute(q).fetchall():
        out[label]['july' if july else 'before_july'] = [int(hit), int(n)]
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--v7', type=Path, nargs=3, required=True)
    p.add_argument('--v8', type=Path, nargs=3, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    con = duckdb.connect(str(a.work / 'source_profiles.duckdb'), read_only=True)
    source = {l: {} for l in LABELS}
    for label in LABELS:
        for name, cond in (('before_july', f'es < {CUT}'), ('july', f'es >= {CUT}')):
            for table in ('train', 'pay'):
                cols = {r[0] for r in con.execute(f'DESCRIBE {table}').fetchall()}
                if {'label', 'ttype', 'es', 'pc'} <= cols:
                    hit, n = con.execute(f"SELECT count(*) FILTER(WHERE ttype='Covered'), count(*) FROM {table} WHERE label=? AND pc>=3 AND {cond}", [label]).fetchone()
                    if n:
                        source[label][name] = [int(hit), int(n)]
                        break
    result = {'source': source, 'routes': 'three or more banks', 'cutoff_epoch': CUT}
    for name, dirs in (('v7', a.v7), ('v8', a.v8)):
        runs = [counts(con, sorted(glob.glob(f'{d}/payments-*.parquet'))) for d in dirs]
        result[name] = {'seeds': [str(d.name) for d in dirs], 'per_seed': runs,
                        'pooled': {l: {k: [sum(r[l][k][0] for r in runs), sum(r[l][k][1] for r in runs)] for k in ('before_july', 'july')} for l in LABELS}}
    a.output.write_text(json.dumps(result, indent=2) + '\n')
    for l in LABELS:
        print(l, 'source', source[l], 'v7', result['v7']['pooled'][l], 'v8', result['v8']['pooled'][l])


if __name__ == '__main__':
    main()
