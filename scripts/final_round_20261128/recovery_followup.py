"""Check additional recovery mechanisms on June and July with earlier-month history.

The observed route and beneficiary bank are supplied inputs. These are conditional
tests and do not generate payment rows. Save only aggregate metrics.
"""
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import rankdata

from common import TESTS, connect, save


def currency(con, start, end):
    con.execute("""
        CREATE OR REPLACE TEMP TABLE home AS
        SELECT fc, cur FROM (
          SELECT substr(route, 5, 2) fc, cur, count(*) n
          FROM src.pay WHERE label = '' AND es < ? GROUP BY 1, 2
        ) QUALIFY row_number() OVER (PARTITION BY fc ORDER BY n DESC, cur) = 1
    """, [start])
    con.execute("""
        CREATE OR REPLACE TEMP TABLE currency_cells AS
        WITH inputs AS (
          SELECT es < ? AS history, h.fc, h.cur AS home_currency, p.cur,
                 least(pc, 5) AS banks,
                 list_distinct(list_transform(
                   list_filter(string_split(route, ';'), b -> b <> '...'),
                   b -> substr(b, 5, 2)
                 )) AS countries,
                 hl.cur AS last_currency
          FROM src.pay p JOIN home h ON h.fc = substr(route, 5, 2)
          LEFT JOIN home hl ON hl.fc = substr(right(route, 8), 5, 2)
          WHERE label = '' AND es < ?
        )
        SELECT history, i.fc, banks, least(len(countries), 4) AS country_count,
               coalesce(last_currency <> home_currency, false) AS different_end,
               count(*) n, count_if(cur <> home_currency) k
        FROM inputs i GROUP BY ALL
    """, [start, end])
    rows = con.execute("""
        WITH hist AS (SELECT * FROM currency_cells WHERE history),
        overall AS (SELECT sum(k) / sum(n) p FROM hist),
        country AS (SELECT fc, sum(k) k, sum(n) n FROM hist GROUP BY fc),
        length AS (SELECT fc, banks, sum(k) k, sum(n) n FROM hist GROUP BY fc, banks),
        scored AS (
          SELECT t.n, t.k, o.p p0,
                 (coalesce(c.k, 0) + 50 * o.p) / (coalesce(c.n, 0) + 50) p1,
                 (coalesce(l.k, 0) + 50 * p1) / (coalesce(l.n, 0) + 50) p2,
                 (coalesce(h.k, 0) + 100 * p2) / (coalesce(h.n, 0) + 100) p3
          FROM currency_cells t CROSS JOIN overall o
          LEFT JOIN country c USING (fc)
          LEFT JOIN length l USING (fc, banks)
          LEFT JOIN hist h USING (fc, banks, country_count, different_end)
          WHERE NOT t.history
        )
        SELECT unnest(['overall', 'country', 'country and bank count', 'country and route composition']) AS method,
               sum(n) AS payments, sum(k) AS switched,
               unnest(list_value(
                 -sum(k * ln(p0) + (n-k) * ln(1-p0)) / sum(n),
                 -sum(k * ln(p1) + (n-k) * ln(1-p1)) / sum(n),
                 -sum(k * ln(p2) + (n-k) * ln(1-p2)) / sum(n),
                 -sum(k * ln(p3) + (n-k) * ln(1-p3)) / sum(n)
               )) AS log_loss,
               sum(CASE WHEN k > 0 AND k < n THEN n ELSE 0 END) / sum(n) AS payments_in_mixed_cells
        FROM scored
    """).fetchall()
    return {'payments': rows[0][1], 'switched': rows[0][2],
            'share_in_cells_with_both_outcomes': rows[0][4],
            'log_loss': {method: loss for method, _, _, loss, _ in rows}}


def receivers(con, start, end):
    con.execute("""
        CREATE OR REPLACE TEMP TABLE receiver_history AS
        SELECT bb, sc, racct, count(*) n
        FROM src.pay WHERE label = '' AND es < ? AND bb <> ''
        GROUP BY ALL
    """, [start])
    rows = con.execute("""
        WITH at_bank AS (
          SELECT bb, racct,
                 row_number() OVER (PARTITION BY bb ORDER BY sum(n) DESC, racct) AS bank_rank
          FROM receiver_history GROUP BY bb, racct
        ), by_country AS (
          SELECT bb, sc, racct,
                 row_number() OVER (PARTITION BY bb, sc ORDER BY n DESC, racct) AS country_rank
          FROM receiver_history
        ), country_pool AS (
          SELECT bb, sc, count(*) AS size FROM receiver_history GROUP BY bb, sc
        ), sender_pairs AS (
          SELECT DISTINCT sacct, racct FROM src.pay WHERE label = '' AND es < $start
        ), cohort AS (
          SELECT p.bb, p.sc, p.racct, s.racct IS NOT NULL AS own_payee
          FROM src.pay p LEFT JOIN sender_pairs s USING (sacct, racct)
          WHERE p.label = '' AND p.es >= $start AND p.es < $end AND p.bb <> ''
        ), evaluated AS (
          SELECT own_payee, bank_rank,
                 CASE
                   WHEN size >= 10 THEN country_rank
                   ELSE bank_rank
                 END AS context_rank
          FROM cohort
          LEFT JOIN at_bank USING (bb, racct)
          LEFT JOIN by_country USING (bb, sc, racct)
          LEFT JOIN country_pool USING (bb, sc)
        )
        SELECT CASE WHEN grouping(own_payee) = 1 THEN 'all' WHEN own_payee THEN 'repeat payee'
                    ELSE 'new to sender' END AS cohort,
               count(*) n, count_if(bank_rank IS NULL),
               count_if(bank_rank = 1), count_if(context_rank = 1),
               count_if(bank_rank <= 10), count_if(context_rank <= 10)
        FROM evaluated GROUP BY GROUPING SETS ((), (own_payee))
        ORDER BY cohort
    """, {'start': start, 'end': end}).fetchall()
    return {cohort: dict(zip(
        ('payments', 'receiver_absent_from_bank_history', 'bank_top1', 'context_top1',
         'bank_top10', 'context_top10'), counts
    )) for cohort, *counts in rows}


def covered_pairs(con, start, end):
    return con.execute("""
        WITH routes AS (
          SELECT es, left(route, 8) AS first, right(route, 8) AS last, route, pc,
                 (ttype = 'Covered')::INT AS covered
          FROM src.pay WHERE pc >= 3 AND es < $end
        ), prior AS (
          SELECT first, last, max(covered) AS y, count(*) AS n
          FROM routes WHERE es < $start GROUP BY first, last
        ), first_payment AS (
          SELECT r.* FROM routes r ANTI JOIN prior USING (first, last)
          WHERE es >= $start
          QUALIFY row_number() OVER (PARTITION BY first, last ORDER BY es, route, pc) = 1
        ), origins AS (
          SELECT first, count(*) AS n, sum(y) AS k, sum(n) AS payments
          FROM prior GROUP BY first
        ), destinations AS (
          SELECT last, count(*) AS n, sum(y) AS k, sum(n) AS payments
          FROM prior GROUP BY last
        ), direct AS (
          SELECT DISTINCT left(route, 8) AS first, right(route, 8) AS last
          FROM src.pay WHERE pc = 2 AND es < $start
        ), base AS (SELECT avg(y) AS p FROM prior)
        SELECT f.covered,
               (coalesce(o.k, 0) + 10*p) / (coalesce(o.n, 0) + 10) AS origin_share,
               (coalesce(d.k, 0) + 10*p) / (coalesce(d.n, 0) + 10) AS destination_share,
               ln(1 + coalesce(o.payments, 0)) AS origin_count,
               ln(1 + coalesce(d.payments, 0)) AS destination_count,
               (dd.first IS NOT NULL)::INT AS prior_direct,
               least(pc, 6) AS bank_count,
               (substr(f.first, 5, 2) = substr(f.last, 5, 2))::INT AS same_country,
               (strpos(f.route, '...') > 0)::INT AS has_hidden_part,
               len(list_distinct(list_transform(
                 list_filter(string_split(f.route, ';'), b -> b <> '...'),
                 b -> substr(b, 5, 2)
               ))) AS countries
        FROM first_payment f CROSS JOIN base
        LEFT JOIN origins o USING (first)
        LEFT JOIN destinations d USING (last)
        LEFT JOIN direct dd ON dd.first = f.first AND dd.last = f.last
        ORDER BY f.first, f.last
    """, {'start': start, 'end': end}).fetchnumpy()


def test_covered(con):
    june, july = (covered_pairs(con, *window) for window in TESTS.values())
    y_june, y_july = june.pop('covered'), july.pop('covered')
    positives = int(y_july.sum())
    result = {'june_pairs': len(y_june), 'july_pairs': len(y_july), 'july_covered': positives}
    features = list(june)
    for name, columns in (('origin share', features[:1]),
                          ('earlier endpoint information', features[:5]),
                          ('earlier information and first route', features)):
        train = np.column_stack([june[k] for k in columns])
        test = np.column_stack([july[k] for k in columns])
        center = train.mean(axis=0)
        scale = train.std(axis=0)
        scale[scale == 0] = 1
        x_train = np.column_stack([np.ones(len(train)), (train-center) / scale])
        x_test = np.column_stack([np.ones(len(test)), (test-center) / scale])

        def loss(weights):
            logits = x_train @ weights
            value = np.mean(np.logaddexp(0, logits) - y_june * logits)
            gradient = x_train.T @ (expit(logits) - y_june) / len(train)
            return value, gradient

        fit = minimize(loss, np.zeros(x_train.shape[1]), jac=True, method='BFGS', tol=1e-8)
        if not fit.success and np.max(np.abs(fit.jac)) > 1e-6:
            raise RuntimeError(f"Covered model failed for {name}: {fit.message}")
        score = x_test @ fit.x
        positive_ranks = rankdata(score)[y_july == 1].sum()
        auc = (positive_ranks - positives * (positives+1)/2) / (positives * (len(score)-positives))
        n_top = int(y_july[np.argsort(-score, kind='stable')[:positives]].sum())
        result[name] = {'auc_july': auc, 'covered_in_top_group': n_top,
                        'top_group_precision': n_top / positives}
    return result


if __name__ == '__main__':
    test = sys.argv[1]
    con = connect()
    if test == 'covered':
        result = test_covered(con)
    else:
        run = {'currency': currency, 'receivers': receivers}[test]
        result = {}
        for month, (start, end) in TESTS.items():
            result[month] = run(con, start, end)
            print(month, 'complete', flush=True)
    save(f'recovery_followup_{test}', result)
