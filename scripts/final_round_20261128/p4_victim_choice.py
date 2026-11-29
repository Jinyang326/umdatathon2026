"""P4: how CEO and account replacement scam victims are chosen (card in final_round_test_cards_20261128.md).

Victim activity and the reference accounts are built as in t4_scam_victims.py; this test compares whole distributions.

Two victim groups are scored against the same reference draws. p4_victim_choice.json keeps the victims whose sender
has an ordinary payment somewhere in the file (the group reported first). p4_victim_choice_all_victims.json keeps
every labelled payment; a sender with no ordinary payment counts as zero earlier payments. Both use the ordinary
payments of the whole file for the draw weights, so the comparison looks back over the file.
"""
import math

import numpy as np

from common import connect, save

pay = connect()
pay.execute("CREATE TEMP TABLE daily AS SELECT sacct, es // 86400 AS d, count(*) AS n FROM src.pay WHERE label = '' GROUP BY ALL")
pay.execute("CREATE TEMP TABLE acct AS SELECT sacct, bool_or(sb) AS sb, count(*) AS total FROM src.pay WHERE label = '' GROUP BY sacct")
pay.execute("""CREATE TEMP TABLE scam AS SELECT label, sacct, sb, es // 86400 AS d FROM src.pay
    WHERE label IN ('CEO_SCAM', 'ACCOUNT_REPLACEMENT_SCAM')""")
pay.execute("CREATE TEMP TABLE cum AS SELECT sacct, d, sum(n) OVER (PARTITION BY sacct ORDER BY d) AS c FROM daily")
pay.execute("""CREATE TEMP TABLE before AS
    SELECT g.day, g.sacct, g.sb, g.total, coalesce(c.c, 0) AS earlier
    FROM (SELECT s.d AS day, a.sacct, a.sb, a.total FROM (SELECT DISTINCT d FROM scam) s CROSS JOIN acct a) g
    ASOF LEFT JOIN cum c ON g.sacct = c.sacct AND g.day > c.d""")

DRAWS = {'A: in proportion to its payments': 'k * b.total', 'B: every account equally likely': 'k',
         'C: in proportion to the square root of its payments': 'k * sqrt(b.total)',
         'D: as A, only accounts with an earlier payment': 'k * b.total * (b.earlier > 0)::INT'}
VICTIMS = {'with an ordinary payment': """SELECT b.earlier, count(*) FROM scam s JOIN before b ON b.day = s.d AND b.sacct = s.sacct
        WHERE s.label = ? AND s.sb = ? GROUP BY 1""",
           'all labelled payments': """SELECT coalesce(b.earlier, 0), count(*) FROM scam s
        LEFT JOIN before b ON b.day = s.d AND b.sacct = s.sacct WHERE s.label = ? AND s.sb = ? GROUP BY 1"""}


def score(victim_sql):
    result = {}
    for label, sb, n in pay.execute("SELECT label, sb, count(*) FROM scam GROUP BY ALL ORDER BY 1, 2").fetchall():
        victims = dict(pay.execute(victim_sql, [label, sb]).fetchall())
        m = sum(victims.values())
        weights = pay.execute(f"""WITH days AS (SELECT d, count(*) AS k FROM scam WHERE label = ? AND sb = ? GROUP BY d)
            SELECT b.earlier, {', '.join(f'sum({w})' for w in DRAWS.values())}
            FROM days JOIN before b ON b.day = days.d WHERE b.sb = ? GROUP BY 1 ORDER BY 1""", [label, sb, sb]).fetchall()
        support = sorted(set(victims) | {r[0] for r in weights})
        v = np.cumsum([victims.get(x, 0) for x in support]) / m
        by_value = {r[0]: r[1:] for r in weights}
        out = {'scam_payments_matched': m, 'critical_value_5pct': round(1.36 / math.sqrt(m), 4), 'draws': {}}
        for j, draw in enumerate(DRAWS):
            w = np.array([float(by_value.get(x, [0] * len(DRAWS))[j] or 0) for x in support])
            c = np.cumsum(w) / w.sum()
            median = support[int(np.searchsorted(c, 0.5))]
            out['draws'][draw] = {'ks_distance': round(float(np.max(np.abs(v - c))), 4), 'median_earlier_payments': median}
        out['victims_median_earlier_payments'] = support[int(np.searchsorted(v, 0.5))]
        best = min(out['draws'], key=lambda d: out['draws'][d]['ks_distance'])
        out['closest_draw'] = best
        out['pass'] = bool(out['draws'][best]['ks_distance'] < out['critical_value_5pct'])
        out['scam_payments_labelled'] = n
        result[f"{label} / {'business' if sb else 'individual'} sender"] = out
    return result


main = score(VICTIMS['with an ordinary payment'])
for out in main.values():
    del out['scam_payments_labelled']
save('p4_victim_choice', main)
save('p4_victim_choice_all_victims', score(VICTIMS['all labelled payments']))
