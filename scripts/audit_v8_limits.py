"""Check which V8 plan targets the payments before July can teach, using the source and the V7 run of seed 2026."""
import argparse
import json
from pathlib import Path
import sys

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic_generator import CUT, generated_files

JUNE = 1685577600
SCAMS = "('ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM')"


def tv(con, expr, a, b):
    q = f"SELECT {expr} AS k,count(*) AS n FROM {{}} WHERE {{}} GROUP BY 1"
    x = con.execute(q.format(*a)).df().set_index('k').n
    y = con.execute(q.format(*b)).df().set_index('k').n
    k = x.index.union(y.index)
    x, y = x.reindex(k, fill_value=0), y.reindex(k, fill_value=0)
    return float(50 * np.abs(x / x.sum() - y / y.sum()).sum())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--v7-run', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    files, run = generated_files(a.v7_run)
    con = duckdb.connect(str(a.work / 'source_profiles.duckdb'), read_only=True)
    con.execute('SET threads=6')
    con.register('v7_files', con.read_parquet(files))
    con.execute("""CREATE TEMP VIEW g AS SELECT EPOCH_SECONDS AS es,ANOMALY_TYPE AS label,ORDERING_ACCOUNT AS sacct,BENEFICIARY_ACCOUNT AS racct,
        TRANSACTION_TYPE_CODE AS ttype,PARTICIPANT_COUNT AS pc,substr(ORDERING_BIC8,5,2) AS sc,
        regexp_extract(BENEFICIARY_TOKENS,'<country_code:([A-Z]{2})>',1) AS rc,substr(BENEFICIARY_BIC8,5,2) AS bc FROM v7_files""")
    out = {'source_rows': int(con.execute('SELECT count(*) FROM pay').fetchone()[0]), 'v7_run_seed': run['seed'], 'v7_model_sha256': run['model_sha256']}
    # 3. Country pairs: the gap between two samples of the source itself.
    half = "(hash(sacct||racct||es::VARCHAR)%2)"
    out['country_pairs'] = {name: {
        'source_before_july_vs_july_pp': tv(con, expr, ('pay', f'es<{CUT}'), ('pay', f'es>={CUT}')),
        'source_july_half_vs_half_pp': tv(con, expr, ('pay', f'es>={CUT} AND {half}=0'), ('pay', f'es>={CUT} AND {half}=1')),
        'v7_july_vs_source_july_pp': tv(con, expr, ('pay', f'es>={CUT}'), ('g', f'es>={CUT}'))}
        for name, expr in [('sender_country_x_receiver_country', "sc||'-'||rc"), ('sender_country_x_receiver_bank_country', "sc||'-'||bc")]}
    # 7. Event timing: duplicate and romance gaps by month, source and V7.
    gaps = {}
    for t in ('pay', 'g'):
        for lo, hi, name in [(0, JUNE, 'May'), (JUNE, CUT, 'June'), (CUT, 2 ** 40, 'July'), (0, CUT, 'before_July')]:
            for label, med, n in con.execute(f"""WITH x AS (SELECT label,es,es-lag(es) OVER(PARTITION BY label,sacct,racct ORDER BY es) AS gap
                FROM {t} WHERE label IN ('ROMANCE_SCAM','DUPLICATE_PAYMENT'))
                SELECT label,median(gap),count(*) FROM x WHERE es>={lo} AND es<{hi} AND gap BETWEEN 1 AND 7200 GROUP BY 1""").fetchall():
                gaps.setdefault(label, {}).setdefault(('source' if t == 'pay' else 'v7'), {})[name] = {'median_seconds': float(med), 'gaps': n}
    out['event_gaps'] = gaps
    covered = {}
    for t, who in (('pay', 'source'), ('g', 'v7')):
        for lo, hi, name in [(0, CUT, 'before_July'), (CUT, 2 ** 40, 'July')]:
            for label, n, c in con.execute(f"""SELECT label,count(*),count(*) FILTER(WHERE ttype='Covered') FROM {t}
                WHERE label IN {SCAMS} AND pc>=3 AND es>={lo} AND es<{hi} GROUP BY 1""").fetchall():
                covered.setdefault(label, {}).setdefault(who, {})[name] = {'long_routes': n, 'covered': c, 'covered_pct': 100 * c / n}
    out['scam_long_routes_covered'] = covered
    # 4. Scam receiver reuse in June and July.
    reuse = {}
    for t, who in (('pay', 'source'), ('g', 'v7')):
        for lo, hi, name in [(JUNE, CUT, 'June'), (CUT, 2 ** 40, 'July')]:
            h, n = con.execute(f"""WITH s AS (SELECT es,racct FROM {t} WHERE label IN {SCAMS})
                SELECT count(*) FILTER(WHERE racct IN (SELECT racct FROM s WHERE es<{lo})),count(*) FROM s WHERE es>={lo} AND es<{hi}""").fetchone()
            reuse.setdefault(who, {})[name] = {'share_pct': 100 * h / n, 'scam_payments': n}
    out['scam_receiver_reuse'] = reuse
    # 5. Busiest receivers: share of the ten largest accounts before July.
    top = {}
    for t, who in (('pay', 'source'), ('g', 'v7')):
        top[who] = float(con.execute(f"""SELECT 100*sum(n) FILTER(WHERE pos<=10)/sum(n) FROM (SELECT count(*) AS n,
            row_number() OVER(ORDER BY count(*) DESC) AS pos FROM {t} WHERE es<{CUT} GROUP BY racct)""").fetchone()[0])
    out['top10_receivers_before_july_pct'] = top
    # 2. Amount medians by country and customer types: how often the source before July predicts its own July median.
    amount = json.loads((Path(__file__).resolve().parents[1] / 'outputs' / 'generation_v7' / 'amount_median_transfer.json').read_text())
    out['amount_groups'] = {k: amount[k] for k in ('cohorts', 'earlier_source_median_within_25pct', 'v6_within_25pct', 'v7_within_25pct')}
    con.close()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out, indent=1)[:3000])


if __name__ == '__main__':
    main()
