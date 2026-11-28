"""How far apart would two random draws from the same distribution be, for each of the 44 comparisons of version 10?

The 44 comparisons measure the distance between the payment file and a generated file. Two files drawn from the
very same rules would still differ by chance. This script estimates that chance distance for every comparison:
two random draws of the compared sizes from the file's own shares, 20 times. It also measures how far the
file's June is from its July.
"""
import json
from pathlib import Path

import numpy as np

from common import JUL, JUN, connect, save

REPO = Path(__file__).resolve().parents[2]
EXPR = {'sender_country': 'sc', 'receiver_bank_country': 'bc', 'receiver_country': 'rc', 'currency': 'cur',
        'party_types': "CASE WHEN sb THEN 'B' ELSE 'C' END || CASE WHEN rb THEN 'B' ELSE 'C' END", 'route_length': 'pc',
        'transaction_type': 'ttype', 'conversions': 'conv', 'continuity': 'flag', 'weekday': 'wd', 'hour': 'hr', 'anomaly': 'label',
        'duration_band': "CASE WHEN dur < 10 THEN 1 WHEN dur < 100 THEN 2 WHEN dur < 1000 THEN 3 ELSE 4 END",
        'amount_band': "CASE WHEN amt < 10 THEN 1 WHEN amt < 100 THEN 2 WHEN amt < 1000 THEN 3 WHEN amt < 10000 THEN 4 ELSE 5 END"}
JOINT = [('sender_country', 'currency'), ('sender_country', 'receiver_bank_country'), ('sender_country', 'receiver_country'),
         ('party_types', 'amount_band'), ('route_length', 'duration_band'), ('route_length', 'conversions')]

gaps = {}
for seed in (2026, 7, 42):
    for g in json.loads((REPO / 'outputs' / 'generation_v10' / f'final-{seed}.json').read_text())['distribution_gaps']:
        gaps.setdefault((g['period'], g['feature']), []).append(g['v10_pp'])

con = connect()
rng = np.random.default_rng(2026)
rows = []
for period, where in [('all', 'TRUE'), ('July', f'es >= {JUL}')]:
    n = con.execute(f"SELECT count(*) FROM src.pay WHERE {where}").fetchone()[0]
    for keys in [(k,) for k in EXPR] + JOINT:
        cols = ', '.join(f"CAST({EXPR[k]} AS VARCHAR)" for k in keys)
        counts = con.execute(f"SELECT count(*) FROM src.pay WHERE {where} GROUP BY {cols}").fetchnumpy()['count_star()'].astype(float)
        p = counts / counts.sum()
        draws = [100 * 0.5 * np.abs(rng.multinomial(n, p) / n - rng.multinomial(n, p) / n).sum() for _ in range(20)]
        row = {'period': period, 'comparison': ' x '.join(keys), 'cells': len(p), 'version_10_largest_of_three_runs': round(max(gaps[(period, ' x '.join(keys))]), 3),
               'chance_typical': round(float(np.mean(draws)), 3), 'chance_largest_of_20': round(float(np.max(draws)), 3)}
        if period == 'July':     # how far the file's own June is from its July
            tv = con.execute(f"""WITH a AS (SELECT {cols} AS k, count(*) / sum(count(*)) OVER () AS p FROM src.pay WHERE es >= {JUN} AND es < {JUL} GROUP BY ALL),
                                      b AS (SELECT {cols} AS k, count(*) / sum(count(*)) OVER () AS p FROM src.pay WHERE es >= {JUL} GROUP BY ALL)
                                 SELECT 0.5 * sum(abs(coalesce(a.p, 0) - coalesce(b.p, 0))) FROM a FULL JOIN b USING (k)""".replace(f"{cols} AS k", f"concat_ws('|', {cols}) AS k")).fetchone()[0]
            row['file_june_against_file_july'] = round(100 * tv, 3)
        rows.append(row)
    # The two curve comparisons (amount and duration, unlabelled payments): largest gap between two cumulative curves.
    m = con.execute(f"SELECT count(*) FROM src.pay WHERE {where} AND label = ''").fetchone()[0]
    for name in ('amount_cdf', 'duration_cdf'):
        rows.append({'period': period, 'comparison': name, 'version_10_largest_of_three_runs': round(max(gaps[(period, name)]), 3),
                     'chance_typical': round(100 * 0.8687 * (2 / m) ** 0.5, 3), 'chance_largest_of_20': round(100 * 1.358 * (2 / m) ** 0.5, 3)})
for r in rows:
    r['times_chance'] = round(r['version_10_largest_of_three_runs'] / r['chance_typical'], 1)
    r['above_chance'] = bool(r['version_10_largest_of_three_runs'] > r['chance_largest_of_20'])
result = {'comparisons': len(rows), 'above_chance': sum(r['above_chance'] for r in rows),
          'within_chance': [f"{r['period']}: {r['comparison']}" for r in rows if not r['above_chance']],
          'note': 'Chance distances are drawn from the shares seen in the file, so cells the file never shows count as impossible; the true chance distance is a little larger.',
          'rows': rows}
save('comparison_noise_floor', result)
