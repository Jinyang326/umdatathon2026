"""T5 (gap 5): does a pair of sender and receiver have an amount level of its own?"""
import numpy as np

from common import TESTS, connect, save

con = connect()
con.execute("CREATE TEMP TABLE u AS SELECT es, sb::INT AS sb, rb::INT AS rb, sc, ob, sacct, racct, log10(amt) AS la FROM src.pay WHERE label = ''")
result = {}
for name, (start, end) in TESTS.items():
    # Expected amount as in R006: sender country, multiplied once for a business sender and once for a business receiver.
    cells = con.execute("SELECT sb, rb, sc, count(*) AS n, median(la) AS m FROM u WHERE es < ? GROUP BY ALL HAVING count(*) >= 300", [start]).df()
    names = sorted(cells['sc'].unique()); pos = {c: i for i, c in enumerate(names)}
    X = np.zeros((len(cells), 2 + len(names)))
    X[:, 0], X[:, 1] = cells['sb'], cells['rb']
    X[np.arange(len(cells)), 2 + cells['sc'].map(pos).values] = 1
    w = np.sqrt(cells['n'].values)
    beta = np.linalg.lstsq(X * w[:, None], cells['m'].values * w, rcond=None)[0]
    con.execute("CREATE OR REPLACE TEMP TABLE lv (sc VARCHAR, lv DOUBLE)")
    con.executemany("INSERT INTO lv VALUES (?, ?)", [(c, float(v)) for c, v in zip(names, beta[2:])])
    con.execute(f"""CREATE OR REPLACE TEMP TABLE d AS
        SELECT u.es, u.ob, u.sacct, u.racct, u.la, u.la - (lv.lv + {beta[0]} * u.sb + {beta[1]} * u.rb) AS e
        FROM u JOIN lv USING (sc) WHERE u.es < {end}""")
    con.execute(f"CREATE OR REPLACE TEMP TABLE bank AS SELECT ob, avg(e) AS mu FROM d WHERE es < {start} GROUP BY ob HAVING count(*) >= 100")
    con.execute("CREATE OR REPLACE TEMP TABLE r AS SELECT d.*, d.e - coalesce(b.mu, 0) AS r FROM d LEFT JOIN bank b USING (ob)")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE pair AS SELECT ob, sacct, racct, count(*) AS n, sum(r) AS s
        FROM r WHERE es < {start} GROUP BY ALL""")
    a = con.execute(f"""SELECT count(*), var_pop(r.la), avg(r.e * r.e), avg(r.r * r.r),
            avg(pow(r.r - p.s / p.n, 2)), avg(pow(r.r - p.s / (p.n + 2), 2)), avg(p.n), median(p.n),
            corr(r.r, p.s / p.n),
            avg(CASE WHEN p.n >= 5 THEN r.r * r.r END), avg(CASE WHEN p.n >= 5 THEN pow(r.r - p.s / p.n, 2) END), count_if(p.n >= 5)
        FROM r JOIN pair p USING (ob, sacct, racct) WHERE r.es >= {start}""").fetchone()
    whole = con.execute(f"SELECT count(*), var_pop(la), avg(e * e), avg(r * r) FROM r WHERE es >= {start}").fetchone()
    result[name] = {
        'all_payments': {'payments': whole[0], 'explained_expected_amount_pct': round(100 * (1 - whole[2] / whole[1]), 2),
                         'explained_with_sender_bank_pct': round(100 * (1 - whole[3] / whole[1]), 2)},
        'payments_to_an_earlier_payee': a[0], 'mean_earlier_payments_of_the_pair': round(a[6], 2), 'median_earlier_payments_of_the_pair': a[7],
        'explained_base_pct': round(100 * (1 - a[3] / a[1]), 2),
        'explained_with_pair_level_pct': round(100 * (1 - a[4] / a[1]), 2),
        'explained_with_shrunk_pair_level_pct': round(100 * (1 - a[5] / a[1]), 2),
        'rise_points': round(100 * (a[3] - a[4]) / a[1], 2), 'rise_points_shrunk': round(100 * (a[3] - a[5]) / a[1], 2),
        'correlation_of_distance_with_pair_level': round(a[8], 4),
        'pairs_with_five_or_more_earlier_payments': {'payments': a[11], 'left_over_base': round(a[9], 4), 'left_over_with_pair_level': round(a[10], 4)},
    }
save('t5_pair_amount_level', result)
