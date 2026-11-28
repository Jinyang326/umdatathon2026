"""T2a and T2b (gap 2): Covered payments on new bank pairs.

Pair definitions follow scripts/open_gaps_20261119/routes.py: routes with three or more banks, the pair is the
first and last bank, a pair is new when it has no earlier such route, and its type is that of its first payment.
"""
import numpy as np
from scipy.optimize import minimize

from common import AUG, JUL, JUN, MAY16, connect, save

con = connect()
con.execute("""CREATE TEMP TABLE routes AS SELECT es, left(route, 8) AS f, right(route, 8) AS l, ttype = 'Covered' AS covered, pc
    FROM src.pay WHERE pc >= 3""")
con.execute("CREATE TEMP TABLE direct AS SELECT es, left(route, 8) AS f, right(route, 8) AS l FROM src.pay WHERE pc = 2")


def new_pairs(cut, end):
    """New pairs of the window with the two bank tendencies and the earlier direct links, all from before `cut`."""
    con.execute(f"CREATE OR REPLACE TEMP TABLE prior AS SELECT f, l, bool_or(covered) AS cover FROM routes WHERE es < {cut} GROUP BY f, l")
    p0 = con.execute("SELECT avg(cover::INT) FROM prior").fetchone()[0]
    return p0, con.execute(f"""
        WITH first_new AS (SELECT f, l, covered FROM routes r ANTI JOIN prior p USING (f, l)
                           WHERE es >= {cut} AND es < {end} QUALIFY row_number() OVER (PARTITION BY f, l ORDER BY es, pc) = 1),
             send AS (SELECT f, count(*) AS n, sum(cover::INT) AS nc FROM prior GROUP BY f),
             recv AS (SELECT l, count(*) AS n, sum(cover::INT) AS nc FROM prior GROUP BY l),
             d AS (SELECT DISTINCT f, l FROM direct WHERE es < {cut})
        SELECT x.covered::INT AS y, substr(x.f, 5, 2) || substr(x.l, 5, 2) AS corridor,
               (coalesce(send.nc, 0) + 10 * {p0}) / (coalesce(send.n, 0) + 10) AS tf,
               (coalesce(recv.nc, 0) + 10 * {p0}) / (coalesce(recv.n, 0) + 10) AS tl,
               (d1.f IS NOT NULL)::INT AS direct_same, (d1.f IS NOT NULL OR d2.f IS NOT NULL)::INT AS direct_either
        FROM first_new x LEFT JOIN send USING (f) LEFT JOIN recv USING (l)
        LEFT JOIN d d1 ON d1.f = x.f AND d1.l = x.l LEFT JOIN d d2 ON d2.f = x.l AND d2.l = x.f
        ORDER BY x.f, x.l""").df()


def t2a(df, column, rng):
    y, g = df['y'].to_numpy(), df[column].to_numpy().astype(bool)
    diff = y[g].mean() - y[~g].mean()
    order = np.argsort(df['corridor'].to_numpy(), kind='stable')
    ys, gs = y[order], g[order]
    bounds = np.flatnonzero(np.r_[True, df['corridor'].to_numpy()[order][1:] != df['corridor'].to_numpy()[order][:-1], True])
    sims = []
    for _ in range(999):
        z = ys.copy()
        for a, b in zip(bounds[:-1], bounds[1:]):
            if b - a > 1:
                z[a:b] = rng.permutation(z[a:b])
        sims.append(z[gs].mean() - z[~gs].mean())
    lo, hi = np.percentile(sims, [2.5, 97.5])
    return {'pairs_with_a_direct_link': int(g.sum()), 'covered_with_pct': round(100 * y[g].mean(), 3),
            'pairs_without': int((~g).sum()), 'covered_without_pct': round(100 * y[~g].mean(), 3),
            'difference_points': round(100 * diff, 3), 'shuffles_middle_95_points': [round(100 * lo, 3), round(100 * hi, 3)],
            'outside_the_shuffles': bool(diff < lo or diff > hi)}


def fit(df, logit_inputs):
    y = df['y'].to_numpy()
    X = np.c_[np.ones(len(df)), inputs(df, logit_inputs)]
    nll = lambda b: np.sum(np.logaddexp(0, X @ b) - y * (X @ b))
    return minimize(nll, np.zeros(3), method='BFGS').x


def inputs(df, logit_inputs):
    t = df[['tf', 'tl']].to_numpy()
    return np.log(t / (1 - t)) if logit_inputs else t


def apply(beta, df, logit_inputs):
    y = df['y'].to_numpy()
    p = 1 / (1 + np.exp(-(np.c_[np.ones(len(df)), inputs(df, logit_inputs)] @ beta)))
    order = np.argsort(p, kind='stable')
    groups, inside = [], 0
    for part in np.array_split(order, 10):
        e, sd, o = p[part].sum(), np.sqrt((p[part] * (1 - p[part])).sum()), int(y[part].sum())
        ok = abs(o - e) <= 1.96 * sd
        inside += ok
        groups.append({'pairs': len(part), 'expected': round(float(e), 1), 'observed': o, 'inside_95_range': bool(ok)})
    top = np.argsort(-p, kind='stable')[:round(len(y) * 0.01)]
    return {'fitted_numbers': [round(float(b), 4) for b in beta], 'pairs': len(y), 'covered_observed': int(y.sum()),
            'covered_expected': round(float(p.sum()), 1), 'expected_over_observed': round(float(p.sum() / y.sum()), 3),
            'groups_inside_95_range': int(inside), 'groups': groups,
            'top_1_pct': {'pairs': len(top), 'covered': int(y[top].sum()), 'expected': round(float(p[top].sum()), 1)}}


rng = np.random.default_rng(2026)
p_may, may = new_pairs(MAY16, JUN)
p_jun, june = new_pairs(JUN, JUL)
p_jul, july = new_pairs(JUL, AUG)
result = {'new_pairs': {'16 to 31 May': [len(may), int(may.y.sum())], 'June': [len(june), int(june.y.sum())], 'July': [len(july), int(july.y.sum())]},
          'covered_share_of_earlier_pairs_pct': {'before 16 May': round(100 * p_may, 3), 'before June': round(100 * p_jun, 3), 'before July': round(100 * p_jul, 3)},
          'T2a': {m: {'same_direction': t2a(d, 'direct_same', rng), 'either_direction': t2a(d, 'direct_either', rng)} for m, d in [('June', june), ('July', july)]},
          'T2b': {}}
for label, logit_inputs in [('tendencies_as_they_are', False), ('tendencies_on_the_logit_scale', True)]:
    result['T2b'][label] = {'June (fitted on 16 to 31 May)': apply(fit(may, logit_inputs), june, logit_inputs),
                            'July (fitted on June)': apply(fit(june, logit_inputs), july, logit_inputs)}
# Reported with T2b: how the Covered share of new pairs moves with each tendency (July, tendencies from before July).
table = []
for name, col in [('first bank', 'tf'), ('last bank', 'tl')]:
    q = np.quantile(july[col], [0, .5, .8, .9, .95, .99, 1])
    for a, b in zip(q[:-1], q[1:]):
        m = (july[col] >= a) & (july[col] <= b)
        table.append({'tendency_of': name, 'from_pct': round(100 * a, 2), 'to_pct': round(100 * b, 2), 'pairs': int(m.sum()), 'covered_pct': round(100 * july.y[m].mean(), 2)})
result['covered_share_by_tendency_july'] = table
# Reported with the tests: Covered pairs are the busier pairs (pairs before June, by their number of payments).
result['covered_share_by_pair_volume_before_june'] = [
    {'payments_on_the_pair': b, 'pairs': n, 'covered_pct': c} for b, n, c, _ in con.execute(f"""
        SELECT CASE WHEN n = 1 THEN '1' WHEN n = 2 THEN '2' WHEN n <= 4 THEN '3 to 4' WHEN n <= 9 THEN '5 to 9' WHEN n <= 29 THEN '10 to 29' ELSE '30 or more' END,
               count(*), round(100 * avg(c::INT), 2), min(n) AS m
        FROM (SELECT f, l, bool_or(covered) AS c, count(*) AS n FROM routes WHERE es < {JUN} GROUP BY f, l) GROUP BY 1 ORDER BY m""").fetchall()]
save('t2_covered_on_new_pairs', result)
