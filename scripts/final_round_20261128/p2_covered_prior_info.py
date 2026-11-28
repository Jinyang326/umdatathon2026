"""P2: Covered on new bank pairs, using only information known before the pair's first payment (card in final_round_test_cards_20261128.md)."""
import numpy as np
from scipy.optimize import minimize
from scipy.stats import rankdata

from common import AUG, JUL, JUN, connect, save

con = connect()
con.execute("""CREATE TEMP TABLE routes AS SELECT es, left(route, 8) AS f, right(route, 8) AS l, ttype = 'Covered' AS covered
    FROM src.pay WHERE pc >= 3""")
con.execute("CREATE TEMP TABLE direct AS SELECT es, left(route, 8) AS f, right(route, 8) AS l FROM src.pay WHERE pc = 2")
con.execute("""CREATE TEMP TABLE seen AS SELECT bank, min(es) AS t0 FROM (
    SELECT left(route, 8) AS bank, es FROM src.pay UNION ALL SELECT right(route, 8), es FROM src.pay) GROUP BY bank""")
INPUTS = ['tf', 'tl', 'log_routes_from_start', 'log_routes_to_end', 'days_start_known', 'days_end_known', 'earlier_two_bank_route']


def new_pairs(cut, end):
    """New pairs of [cut, end) with inputs computed from payments before `cut` only."""
    con.execute(f"CREATE OR REPLACE TEMP TABLE prior AS SELECT f, l, bool_or(covered) AS cover, count(*) AS n FROM routes WHERE es < {cut} GROUP BY f, l")
    p0 = con.execute("SELECT avg(cover::INT) FROM prior").fetchone()[0]
    return con.execute(f"""
        WITH first_new AS (SELECT f, l, covered FROM routes r ANTI JOIN prior p USING (f, l)
                           WHERE es >= {cut} AND es < {end} QUALIFY row_number() OVER (PARTITION BY f, l ORDER BY es) = 1),
             send AS (SELECT f, count(*) AS n, sum(cover::INT) AS nc, sum(n) AS routes FROM prior GROUP BY f),
             recv AS (SELECT l, count(*) AS n, sum(cover::INT) AS nc, sum(n) AS routes FROM prior GROUP BY l),
             d AS (SELECT DISTINCT f, l FROM direct WHERE es < {cut}),
             s0 AS (SELECT bank, t0 FROM seen WHERE t0 < {cut})
        SELECT x.covered::INT AS y,
               (coalesce(send.nc, 0) + 10 * {p0}) / (coalesce(send.n, 0) + 10) AS tf,
               (coalesce(recv.nc, 0) + 10 * {p0}) / (coalesce(recv.n, 0) + 10) AS tl,
               ln(1 + coalesce(send.routes, 0)) AS log_routes_from_start, ln(1 + coalesce(recv.routes, 0)) AS log_routes_to_end,
               coalesce(({cut} - a.t0) / 86400.0, 0) AS days_start_known, coalesce(({cut} - b.t0) / 86400.0, 0) AS days_end_known,
               (d.f IS NOT NULL)::INT AS earlier_two_bank_route
        FROM first_new x LEFT JOIN send USING (f) LEFT JOIN recv USING (l)
        LEFT JOIN d ON d.f = x.f AND d.l = x.l LEFT JOIN s0 a ON a.bank = x.f LEFT JOIN s0 b ON b.bank = x.l
        ORDER BY x.f, x.l""").df()


def fit(X, y):
    X1 = np.c_[np.ones(len(X)), X]
    nll = lambda b: np.sum(np.logaddexp(0, X1 @ b) - y * (X1 @ b))
    grad = lambda b: X1.T @ (1 / (1 + np.exp(-(X1 @ b))) - y)
    return minimize(nll, np.zeros(X1.shape[1]), jac=grad, method='BFGS').x


def auc(score, y):
    r = rankdata(score)
    pos = y == 1
    return (r[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * (~pos).sum())


june, july = new_pairs(JUN, JUL), new_pairs(JUL, AUG)
mu, sd = june[INPUTS].mean(), june[INPUTS].std().replace(0, 1)
std = lambda df, cols: ((df[cols] - mu[cols]) / sd[cols]).to_numpy()
result = {'pairs': {'June': len(june), 'July': len(july)}, 'covered': {'June': int(june.y.sum()), 'July': int(july.y.sum())}}
k = int(july.y.sum())
for name, cols in (('start bank share alone', ['tf']), ('all inputs known before the first payment', INPUTS)):
    b = fit(std(june, cols), june.y.to_numpy())
    s_jun, s_jul = std(june, cols) @ b[1:] + b[0], std(july, cols) @ b[1:] + b[0]
    top = np.argsort(-s_jul, kind='stable')[:k]
    result[name] = {'auc_june_fit': round(auc(s_jun, june.y.to_numpy()), 4), 'auc_july': round(auc(s_jul, july.y.to_numpy()), 4),
                    'top_group_size': k, 'covered_in_top_group': int(july.y.to_numpy()[top].sum()),
                    'top_group_covered_pct': round(100 * july.y.to_numpy()[top].mean(), 2),
                    'coefficients': dict(zip(['intercept'] + cols, np.round(b, 4).tolist()))}
base, full = result['start bank share alone'], result['all inputs known before the first payment']
result['auc_gain'] = round(full['auc_july'] - base['auc_july'], 4)
result['top_group_gain_points'] = round(full['top_group_covered_pct'] - base['top_group_covered_pct'], 2)
result['pass'] = bool(result['auc_gain'] >= 0.02 and result['top_group_gain_points'] >= 5)
save('p2_covered_prior_info', result)
