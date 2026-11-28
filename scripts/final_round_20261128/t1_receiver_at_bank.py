"""T1 (gap 1): is the receiver drawn at the beneficiary's bank, and how?

For each test month, the mechanisms A, B and D of the card give every earlier receiver at the payment's
beneficiary bank a probability. The expected values of S1 to S5 follow from those probabilities without
simulation and are compared with the file.
"""
import numpy as np

from common import AUG, JUL, JUN, MAY16, connect, save

con = connect()
con.execute("CREATE TEMP TABLE u AS SELECT es, sacct, racct, bb, sc, rc, bc FROM src.pay WHERE label = ''")


def prepare(start, end):
    """History before `start` and the payments of [start, end) from senders with history."""
    con.execute(f"CREATE OR REPLACE TEMP TABLE pairs AS SELECT sacct, bb, racct, count(*) AS k FROM u WHERE es < {start} GROUP BY ALL")
    con.execute("""CREATE OR REPLACE TEMP TABLE recv AS SELECT bb, racct, sum(k) AS c,
        row_number() OVER (PARTITION BY bb ORDER BY sum(k) DESC, racct) AS rk FROM pairs GROUP BY bb, racct""")
    con.execute("""CREATE OR REPLACE TEMP TABLE bank AS SELECT bb, sum(c) AS n, count(*) AS k, max(c) AS top1,
        sum(c) FILTER (rk <= 10) AS top10 FROM recv GROUP BY bb""")
    con.execute("""CREATE OR REPLACE TEMP TABLE own AS SELECT p.sacct, p.bb, count(*) AS m, sum(p.k) AS own_n, sum(r.c) AS c_bank,
        coalesce(sum(p.k) FILTER (r.rk = 1), 0) AS own_top1, coalesce(sum(p.k) FILTER (r.rk <= 10), 0) AS own_top10
        FROM pairs p JOIN recv r USING (bb, racct) GROUP BY p.sacct, p.bb""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE t AS SELECT x.sacct, x.racct, x.bb, x.sc, x.rc, x.bc FROM u x
        WHERE x.es >= {start} AND x.es < {end} AND x.sacct IN (SELECT DISTINCT sacct FROM pairs)""")


def new_share(start, end):
    """Share of a bank's payments in [start, end) that go to an account with no payment received before `start`."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE nu AS
        WITH seen AS (SELECT DISTINCT bb, racct FROM u WHERE es < {start})
        SELECT x.bb, avg((s.racct IS NULL)::INT) AS nu FROM u x LEFT JOIN seen s USING (bb, racct)
        WHERE x.es >= {start} AND x.es < {end} GROUP BY x.bb""")
    return con.execute(f"""WITH seen AS (SELECT DISTINCT bb, racct FROM u WHERE es < {start})
        SELECT avg((s.racct IS NULL)::INT) FROM u x LEFT JOIN seen s USING (bb, racct) WHERE x.es >= {start} AND x.es < {end}""").fetchone()[0]


JOINED = """t LEFT JOIN bank b USING (bb) LEFT JOIN nu USING (bb) LEFT JOIN own o USING (sacct, bb)
            LEFT JOIN pairs p USING (sacct, bb, racct) LEFT JOIN recv r USING (bb, racct)"""


def measure(nu_all, pi):
    """Observed S1 to S4 and their expected values under A, B and D. `nu` holds the new-account share of each bank."""
    v = f"CASE WHEN b.n IS NULL THEN 1 ELSE coalesce(nu.nu, {nu_all}) END"      # banks without history: every account is new
    h = "(o.sacct IS NOT NULL)::INT"
    base = {'S1': "coalesce(o.c_bank, 0) / b.n", 'S3': "b.top1 / b.n", 'S4': "b.top10 / b.n"}
    even = {'S1': "coalesce(o.m, 0) / b.k", 'S3': "1 / b.k", 'S4': "least(10, b.k) / b.k"}
    mine = {'S1': "1", 'S3': "o.own_top1 / o.own_n", 'S4': "o.own_top10 / o.own_n"}
    cols = ["count(*)", "avg((p.sacct IS NOT NULL)::INT)", "avg((r.racct IS NULL)::INT)", "avg((coalesce(r.rk, 0) = 1)::INT)",
            "avg((coalesce(r.rk, 99) <= 10)::INT)", f"avg({v})", f"avg((1 - {h} * {pi}) * {v})", f"avg({h})", "count_if(b.n IS NULL)"]
    for s in ('S1', 'S3', 'S4'):
        cols += [f"avg(coalesce((1 - {v}) * {even[s]}, 0))", f"avg(coalesce((1 - {v}) * {base[s]}, 0))",
                 f"avg(coalesce({h} * {pi} * {mine[s]}, 0) + (1 - {h} * {pi}) * coalesce((1 - {v}) * {base[s]}, 0))"]
    x = con.execute(f"SELECT {', '.join(cols)} FROM {JOINED}").fetchone()
    pct = lambda z: round(100 * z, 3)
    out = {'payments': x[0], 'payments_at_banks_without_history': x[8], 'sender_has_an_earlier_payee_at_the_bank_pct': pct(x[7]),
           'file': {'S1': pct(x[1]), 'S2': pct(x[2]), 'S3': pct(x[3]), 'S4': pct(x[4])},
           'A': {'S2': pct(x[5])}, 'B': {'S2': pct(x[5])}, 'D': {'S2': pct(x[6])}}
    for i, s in enumerate(('S1', 'S3', 'S4')):
        for j, mech in enumerate('ABD'):
            out[mech][s] = pct(x[9 + 3 * i + j])
    return out


def fit_pi(nu_all):
    """Probability that a sender with an earlier payee at the bank pays one of them again, chosen so that the expected S1 equals the file."""
    v = f"CASE WHEN b.n IS NULL THEN 1 ELSE coalesce(nu.nu, {nu_all}) END"
    obs, base, room = con.execute(f"""SELECT sum((p.sacct IS NOT NULL)::INT), sum(coalesce((1 - {v}) * coalesce(o.c_bank, 0) / b.n, 0)),
        sum((o.sacct IS NOT NULL)::INT * (1 - coalesce((1 - {v}) * coalesce(o.c_bank, 0) / b.n, 0))) FROM {JOINED}""").fetchone()
    return float((obs - base) / room)


def s5(start, nu_all, pi, rng):
    v = f"CASE WHEN b.n IS NULL THEN 1 ELSE coalesce(nu.nu, {nu_all}) END"
    # Country shares at each bank: of earlier payments (pw) and of earlier accounts (pa, each account once, its most frequent country).
    con.execute(f"""CREATE OR REPLACE TEMP TABLE pw AS SELECT bb, rc, count(*) / sum(count(*)) OVER (PARTITION BY bb) AS share
        FROM u WHERE es < {start} GROUP BY bb, rc""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE pa AS SELECT bb, rc, count(*) / sum(count(*)) OVER (PARTITION BY bb) AS share
        FROM (SELECT bb, racct, mode(rc) AS rc FROM u WHERE es < {start} GROUP BY bb, racct) GROUP BY bb, rc""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE own_rc AS SELECT sacct, bb, rc, count(*) / sum(count(*)) OVER (PARTITION BY sacct, bb) AS share
        FROM u WHERE es < {start} GROUP BY sacct, bb, rc""")
    # Weight of each part for the payments of each sender country at each bank.
    con.execute(f"""CREATE OR REPLACE TEMP TABLE w AS SELECT t.sc, t.bb, any_value(t.bc) AS bc, count(*) AS n, any_value(b.n IS NULL) AS no_history,
        any_value({v}) AS nu, sum((o.sacct IS NOT NULL)::INT) AS n_own
        FROM t LEFT JOIN bank b USING (bb) LEFT JOIN nu USING (bb) LEFT JOIN own o USING (sacct, bb) GROUP BY t.sc, t.bb""")
    parts = {
        'A': "SELECT w.sc, pa.rc, sum(w.n * pa.share) AS e FROM w JOIN pa USING (bb) GROUP BY ALL",
        'B': """SELECT sc, rc, sum(e) AS e FROM (
                    SELECT w.sc, pw.rc, w.n * (1 - w.nu) * pw.share AS e FROM w JOIN pw USING (bb)
                    UNION ALL SELECT w.sc, pa.rc, w.n * w.nu * pa.share FROM w JOIN pa USING (bb)) GROUP BY ALL""",
        'D': f"""SELECT sc, rc, sum(e) AS e FROM (
                    SELECT w.sc, pw.rc, (w.n - {pi} * w.n_own) * (1 - w.nu) * pw.share AS e FROM w JOIN pw USING (bb)
                    UNION ALL SELECT w.sc, pa.rc, (w.n - {pi} * w.n_own) * w.nu * pa.share FROM w JOIN pa USING (bb)
                    UNION ALL SELECT x.sc, r.rc, {pi} * x.n * r.share FROM (SELECT sacct, bb, sc, count(*) AS n FROM t GROUP BY ALL) x
                              JOIN own_rc r USING (sacct, bb)) GROUP BY ALL"""}
    out = {}
    for mech, sql in parts.items():
        # Payments at banks without history take the country of the bank.
        con.execute(f"""CREATE OR REPLACE TEMP TABLE e AS SELECT sc, rc, sum(e) AS e FROM ({sql}
            UNION ALL SELECT sc, bc, sum(n) FROM w WHERE no_history GROUP BY ALL) GROUP BY ALL""")
        tv, n_e, n_o = con.execute("""SELECT 0.5 * sum(abs(coalesce(e.e, 0) / (SELECT sum(e) FROM e) - coalesce(x.n, 0) / (SELECT count(*) FROM t))),
                   (SELECT sum(e) FROM e), (SELECT count(*) FROM t)
            FROM e FULL JOIN (SELECT sc, rc, count(*) AS n FROM t GROUP BY ALL) x USING (sc, rc)""").fetchone()
        out[mech] = round(100 * tv, 3)
        if mech == 'B':     # what chance alone gives: the distance between the expected shares and one random draw of the same size
            e = con.execute("SELECT e FROM e").fetchnumpy()['e']
            draw = rng.multinomial(int(n_o), e / e.sum())
            out['chance_alone_under_B'] = round(100 * 0.5 * np.abs(draw / draw.sum() - e / e.sum()).sum(), 3)
    # Reference: the receiver country is independent of the bank (overall shares of earlier payments).
    tv = con.execute(f"""WITH g AS (SELECT rc, count(*) / (SELECT count(*) FROM u WHERE es < {start}) AS share FROM u WHERE es < {start} GROUP BY rc),
             e AS (SELECT s.sc, g.rc, s.n * g.share AS e FROM (SELECT sc, count(*) AS n FROM t GROUP BY sc) s CROSS JOIN g)
        SELECT 0.5 * sum(abs(coalesce(e.e, 0) - coalesce(x.n, 0))) / (SELECT count(*) FROM t)
        FROM e FULL JOIN (SELECT sc, rc, count(*) AS n FROM t GROUP BY ALL) x USING (sc, rc)""").fetchone()[0]
    out['receiver_country_independent_of_the_bank'] = round(100 * tv, 3)
    return out


rng = np.random.default_rng(2026)
result = {}
# (test month, its start and end, the month before it with its own start)
for name, start, end, w_start in [('June', JUN, JUL, MAY16), ('July', JUL, AUG, JUN)]:
    # The month before: the new-account share of each bank, and the fitted probability of D.
    prepare(w_start, start)
    nu_before = new_share(w_start, start)
    pi = fit_pi(nu_before)
    con.execute("CREATE OR REPLACE TEMP TABLE nu_keep AS SELECT * FROM nu")
    # The test month, with the new-account shares of the month before (the card) ...
    prepare(start, end)
    con.execute("CREATE OR REPLACE TEMP TABLE nu AS SELECT * FROM nu_keep")
    card = measure(nu_before, pi)
    card['S5'] = s5(start, nu_before, pi, rng)
    # ... and with the test month's own new-account shares, to separate "which earlier receiver" from "how many new accounts".
    nu_own = new_share(start, end)
    own_pi = fit_pi(nu_own)
    own = measure(nu_own, pi)
    own['S5'] = s5(start, nu_own, pi, rng)
    for block in (card, own):
        block['pass'] = {m: bool(all(abs(block[m][s] - block['file'][s]) <= 1 for s in ('S1', 'S3', 'S4')) and block['S5'][m] < 1) for m in 'ABD'}
    result[name] = {'new_account_share_in_the_month_before_pct': round(100 * nu_before, 3), 'new_account_share_in_the_test_month_pct': round(100 * nu_own, 3),
                    'fitted_probability_of_D_from_the_month_before': round(pi, 4), 'same_probability_fitted_on_the_test_month': round(own_pi, 4),
                    'with_new_account_shares_of_the_month_before': card, 'with_new_account_shares_of_the_test_month': own}

# Also reported: is an account's share of its bank's payments in June the same as before June?
rows = con.execute(f"""
    WITH pre AS (SELECT bb, racct, count(*) AS c, sum(count(*)) OVER (PARTITION BY bb) AS n FROM u WHERE es < {JUN} GROUP BY bb, racct),
         jun AS (SELECT bb, racct, count(*) AS c FROM u WHERE es >= {JUN} AND es < {JUL} GROUP BY bb, racct),
         tot AS (SELECT bb, count(*) AS n FROM u WHERE es >= {JUN} AND es < {JUL} GROUP BY bb)
    SELECT pre.c / pre.n AS before, coalesce(jun.c, 0) / tot.n AS after, pre.c AS c
    FROM pre JOIN tot USING (bb) LEFT JOIN jun USING (bb, racct) WHERE pre.c >= 20""").fetchnumpy()
b, a = rows['before'], rows['after']
result['share_in_june_against_share_before'] = {
    'receivers_with_20_or_more_earlier_payments': len(b), 'slope_through_zero': round(float((a * b).sum() / (b * b).sum()), 4),
    'correlation': round(float(np.corrcoef(a, b)[0, 1]), 4), 'total_share_before_pct_points': round(float(b.sum()), 1),
    'ratio_of_total_shares': round(float(a.sum() / b.sum()), 4)}
save('t1_receiver_at_bank', result)
