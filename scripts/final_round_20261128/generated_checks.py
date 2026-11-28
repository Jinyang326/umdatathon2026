"""The facts measured by the final-round tests, on the payment file and on generated files.

Usage: generated_checks.py OUTPUT_NAME LABEL=FOLDER_WITH_PARQUET_PARTS ...   (the payment file is always measured first)
The same queries run on every file, so the columns are compared like for like. Aggregate results only.
"""
import sys

import numpy as np

from common import AUG, JUL, JUN, connect, save


def load(con, source):
    con.execute("DROP TABLE IF EXISTS p")
    if source is None:
        con.execute("""CREATE TEMP TABLE p AS SELECT es, cur, route, pc, ttype, label, sacct::VARCHAR AS sacct, racct::VARCHAR AS racct,
            bb, sc, dur::BIGINT AS dur, sb FROM src.pay""")
    else:
        con.execute(f"""CREATE TEMP TABLE p AS SELECT EPOCH_SECONDS AS es, CURRENCY_CODE AS cur, BIC8_PATH AS route, PARTICIPANT_COUNT AS pc,
            TRANSACTION_TYPE_CODE AS ttype, coalesce(ANOMALY_TYPE, '') AS label, ORDERING_ACCOUNT AS sacct, BENEFICIARY_ACCOUNT AS racct,
            BENEFICIARY_BIC8 AS bb, substr(ORDERING_BIC8, 5, 2) AS sc, TOTAL_DURATION::BIGINT AS dur, ORDERING_TYPE = 'B' AS sb
            FROM read_parquet('{source}/payments-*.parquet')""")


def currency(con):
    """T6, July: other-currency payments and the banks on their route."""
    con.execute("""CREATE OR REPLACE TEMP TABLE u AS SELECT row_number() OVER () AS id, es, cur,
        list_filter(str_split(route, ';'), t -> t <> '...') AS banks FROM p WHERE label = ''""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE home AS SELECT fc, arg_max(cur, n) AS hcur FROM (
        SELECT substr(banks[1], 5, 2) AS fc, cur, count(*) AS n FROM u WHERE es < {JUL} GROUP BY 1, 2) GROUP BY fc""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE t AS SELECT u.id, u.cur, h.fc, h.hcur, len(u.banks) AS nb, u.banks, (u.cur <> h.hcur) AS other
        FROM u JOIN home h ON h.fc = substr(u.banks[1], 5, 2) WHERE u.es >= {JUL}""")
    con.execute("""CREATE OR REPLACE TEMP TABLE pz AS SELECT DISTINCT x.id, h.hcur AS zcur
        FROM (SELECT id, unnest(banks) AS bank FROM t) x JOIN home h ON h.fc = substr(x.bank, 5, 2)""")
    n, other = con.execute("SELECT count(*), count_if(other) FROM t").fetchone()
    hit = con.execute("SELECT count(*) FROM t WHERE other AND EXISTS (SELECT 1 FROM pz WHERE pz.id = t.id AND pz.zcur = t.cur)").fetchone()[0]
    chance = con.execute("""WITH size AS (SELECT fc, nb, count(*) AS n FROM t GROUP BY 1, 2),
             hit AS (SELECT t.fc, t.nb, pz.zcur, count(*) AS k FROM pz JOIN t USING (id) GROUP BY 1, 2, 3)
        SELECT sum(coalesce(hit.k, 0) / size.n) FROM t JOIN size USING (fc, nb)
        LEFT JOIN hit ON hit.fc = t.fc AND hit.nb = t.nb AND hit.zcur = t.cur WHERE t.other""").fetchone()[0]
    last = con.execute("""SELECT count_if(t.cur = hl.hcur) FROM t JOIN home hl ON hl.fc = substr(t.banks[-1], 5, 2) WHERE t.other""").fetchone()[0]
    return {'other_currency_pct': round(100 * other / n, 2), 'pass_a_bank_of_that_currency_pct': round(100 * hit / other, 2),
            'chance_pct': round(100 * chance / other, 2), 'currency_of_the_last_bank_country_pct': round(100 * last / other, 2)}


def hours(con):
    """T7: hour shift of each sender-bank country against the largest country (all months)."""
    rows = con.execute("SELECT sc, ((es // 3600) + 72) % 168 AS h, count(*) FROM p WHERE label = '' GROUP BY 1, 2").fetchall()
    prof = {}
    for sc, h, n in rows:
        prof.setdefault(sc, np.zeros(168))[h] = n
    out = {}
    for c, q in prof.items():
        if q.sum() >= 6000 and c != 'US':
            cors = [np.corrcoef(np.roll(q, s), prof['US'])[0, 1] for s in range(168)]
            s = int(np.argmax(cors))
            out[c] = s if s < 84 else s - 168
    return out


def covered(con):
    """T2: Covered share of new bank pairs in July, in bands of the first bank's earlier Covered share."""
    con.execute("CREATE OR REPLACE TEMP TABLE routes AS SELECT es, left(route, 8) AS f, right(route, 8) AS l, ttype = 'Covered' AS covered, pc FROM p WHERE pc >= 3")
    con.execute(f"CREATE OR REPLACE TEMP TABLE prior AS SELECT f, l, bool_or(covered) AS cover FROM routes WHERE es < {JUL} GROUP BY f, l")
    p0 = con.execute("SELECT avg(cover::INT) FROM prior").fetchone()[0]
    rows = con.execute(f"""
        WITH first_new AS (SELECT f, l, covered FROM routes r ANTI JOIN prior q USING (f, l) WHERE es >= {JUL}
                           QUALIFY row_number() OVER (PARTITION BY f, l ORDER BY es, pc) = 1),
             send AS (SELECT f, count(*) AS n, sum(cover::INT) AS nc FROM prior GROUP BY f)
        SELECT CASE WHEN t < 0.02 THEN 'below 2%' WHEN t < 0.05 THEN '2% to 5%' WHEN t < 0.15 THEN '5% to 15%' ELSE '15% or more' END AS band,
               count(*), sum(covered::INT), min(t)
        FROM (SELECT x.covered, (coalesce(s.nc, 0) + 10 * {p0}) / (coalesce(s.n, 0) + 10) AS t FROM first_new x LEFT JOIN send s USING (f))
        GROUP BY 1 ORDER BY 4""").fetchall()
    total, cov = sum(r[1] for r in rows), sum(r[2] for r in rows)
    return {'earlier_pairs_covered_pct': round(100 * p0, 2), 'new_pairs': total, 'new_pairs_covered_pct': round(100 * cov / total, 2),
            'by_first_bank_tendency': {r[0]: {'pairs': r[1], 'covered_pct': round(100 * r[2] / r[1], 2)} for r in rows}}


def receivers(con):
    """T1, July: S1 to S4 for the payments of senders with earlier payments."""
    con.execute(f"CREATE OR REPLACE TEMP TABLE pairs AS SELECT sacct, bb, racct, count(*) AS k FROM p WHERE label = '' AND es < {JUL} GROUP BY ALL")
    con.execute("""CREATE OR REPLACE TEMP TABLE recv AS SELECT bb, racct, sum(k) AS c,
        row_number() OVER (PARTITION BY bb ORDER BY sum(k) DESC, racct) AS rk FROM pairs GROUP BY bb, racct""")
    x = con.execute(f"""SELECT count(*), avg((q.sacct IS NOT NULL)::INT), avg((r.racct IS NULL)::INT), avg((coalesce(r.rk, 0) = 1)::INT),
               avg((coalesce(r.rk, 99) <= 10)::INT)
        FROM p t LEFT JOIN pairs q USING (sacct, bb, racct) LEFT JOIN recv r USING (bb, racct)
        WHERE t.label = '' AND t.es >= {JUL} AND t.sacct IN (SELECT DISTINCT sacct FROM pairs)""").fetchone()
    return {'payments': x[0], 'S1_to_an_earlier_payee_pct': round(100 * x[1], 2), 'S2_to_a_new_account_pct': round(100 * x[2], 2),
            'S3_to_the_bank_top_receiver_pct': round(100 * x[3], 2), 'S4_to_the_bank_top_ten_pct': round(100 * x[4], 2)}


def victims(con):
    """T4: unlabelled payments of the victim's account before the day of the scam payment (median), for each scam type."""
    return {label: {'scam_payments': n, 'median_earlier_payments': med, 'without_any_unlabelled_payment_pct': round(100 * none, 1)}
            for label, n, med, none in con.execute("""
        WITH daily AS (SELECT sacct, es // 86400 AS d, count(*) AS n FROM p WHERE label = '' GROUP BY ALL),
             tot AS (SELECT sacct, count(*) AS total FROM p WHERE label = '' GROUP BY sacct),
             s AS (SELECT label, sacct, es // 86400 AS d, row_number() OVER () AS id FROM p WHERE label LIKE '%SCAM'),
             e AS (SELECT s.id, s.label, coalesce(sum(daily.n), 0) AS earlier FROM s LEFT JOIN daily ON daily.sacct = s.sacct AND daily.d < s.d GROUP BY ALL)
        SELECT e.label, count(*), median(e.earlier), avg((tot.sacct IS NULL)::INT)
        FROM e JOIN s USING (id) LEFT JOIN tot ON tot.sacct = s.sacct GROUP BY 1 ORDER BY 1""").fetchall()}


def durations(con):
    """T8, July: how close a two-bank payment is to the earlier median duration of its bank pair."""
    return {('slow pairs' if slow else 'fast pairs'): {'payments': n, 'typical_error_seconds': err}
            for slow, n, err in con.execute(f"""
        WITH two AS (SELECT es, left(route, 8) AS f, right(route, 8) AS l, dur FROM p WHERE label = '' AND pc = 2),
             h AS (SELECT f, l, median(dur) AS med FROM two WHERE es < {JUL} GROUP BY ALL HAVING count(*) >= 5)
        SELECT h.med >= 100, count(*), median(abs(two.dur - h.med)) FROM two JOIN h USING (f, l) WHERE two.es >= {JUL} GROUP BY 1 ORDER BY 1""").fetchall()}


con = connect()
files = {'payment file': None, **dict(a.split('=', 1) for a in sys.argv[2:])}
result, shifts = {}, {}
for name, source in files.items():
    load(con, source)
    shifts[name] = hours(con)
    result[name] = {'T6_currency_july': currency(con), 'T2_covered_new_pairs_july': covered(con), 'T1_receivers_july': receivers(con),
                    'T4_victims': victims(con), 'T8_durations_july': durations(con)}
    if source is not None:
        ref, mine = shifts['payment file'], shifts[name]
        both = [c for c in ref if c in mine]
        result[name]['T7_hour_shift'] = {'countries_compared': len(both), 'same_shift': sum(ref[c] == mine[c] for c in both),
                                         'within_one_hour': sum(min((ref[c] - mine[c]) % 168, (mine[c] - ref[c]) % 168) <= 1 for c in both)}
    print(name, 'done', flush=True)
save(sys.argv[1], result)
