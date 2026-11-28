"""T1, reported with the test: how the sender's country is linked to the receiver's country and to the receiver's bank.

For the payments of a test window, the expected shares of (sender country, target) are built from the history
when the target is drawn from `given` alone. The distance to the file is compared with the distance that chance
alone gives (one random draw of the same size from the expected shares).
"""
import numpy as np

from common import AUG, JUL, JUN, MAY16, connect, save

con = connect()
# The database's receiver country falls back to the bank's country when the address shows no country (19.1% of
# payments, see t9_address_country.py). Those payments are left out here: rows whose country equals the bank's.
con.execute("CREATE TEMP TABLE u AS SELECT es, bb, sc, bc, rc, 'x' AS one FROM src.pay WHERE label = '' AND rc <> bc")
rng = np.random.default_rng(2026)
CASES = [('independent of the sender country', 'one', 'rc'), ('given the beneficiary bank', 'bb', 'rc'), ('given the country of the beneficiary bank', 'bc', 'rc'),
         ('independent of the sender country', 'one', 'bc'), ("given the receiver's country", 'rc', 'bc')]
result = {}
for name, start, end in [('16 to 31 May', MAY16, JUN), ('June', JUN, JUL), ('July', JUL, AUG)]:
    n = con.execute(f"SELECT count(*) FROM u WHERE es >= {start} AND es < {end}").fetchone()[0]
    out = []
    for label, given, target in CASES:
        con.execute(f"""CREATE OR REPLACE TEMP TABLE cond AS SELECT g, y, k / sum(k) OVER (PARTITION BY g) AS w
            FROM (SELECT {given} AS g, {target} AS y, count(*) AS k FROM u WHERE es < {start} GROUP BY 1, 2)""")
        con.execute(f"""CREATE OR REPLACE TEMP TABLE e AS SELECT x.sc, c.y, sum(x.n * c.w) AS e
            FROM (SELECT sc, {given} AS g, count(*) AS n FROM u WHERE es >= {start} AND es < {end} GROUP BY 1, 2) x JOIN cond c USING (g) GROUP BY 1, 2""")
        total = con.execute("SELECT sum(e) FROM e").fetchone()[0]
        tv = con.execute(f"""SELECT 0.5 * sum(abs(coalesce(e.e, 0) / {total} - coalesce(o.n, 0) / {n}))
            FROM e FULL JOIN (SELECT sc, {target} AS y, count(*) AS n FROM u WHERE es >= {start} AND es < {end} GROUP BY 1, 2) o USING (sc, y)""").fetchone()[0]
        ev = con.execute("SELECT e FROM e").fetchnumpy()['e']
        draw = rng.multinomial(n, ev / ev.sum())
        out.append({'target': {'rc': "receiver's country", 'bc': "country of the beneficiary bank"}[target], 'drawn': label,
                    'distance_points': round(100 * tv, 2), 'chance_alone_points': round(100 * 0.5 * np.abs(draw / n - ev / ev.sum()).sum(), 2)})
    result[name] = {'payments': n, 'cases': out}
# The strongest links before June: receiver countries that a sender country pays at least twice as often as all senders do.
result['examples_before_june'] = [
    {'sender_country': a, 'receiver_country': b, 'share_pct': s, 'times_the_overall_share': t} for a, b, s, t in con.execute(f"""
        WITH o AS (SELECT rc, count(*) / sum(count(*)) OVER () AS p FROM u WHERE es < {JUN} GROUP BY rc),
             s AS (SELECT sc, rc, count(*) AS n, count(*) / sum(count(*)) OVER (PARTITION BY sc) AS p FROM u WHERE es < {JUN} GROUP BY sc, rc)
        SELECT s.sc, s.rc, round(100 * s.p, 1), round(s.p / o.p, 1) FROM s JOIN o USING (rc)
        WHERE s.n >= 20000 AND s.p >= 2 * o.p ORDER BY s.n DESC LIMIT 8""").fetchall()]
save('t1b_country_links', result)
