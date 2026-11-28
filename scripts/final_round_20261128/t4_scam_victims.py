"""T4 (gap 4): does an account replacement scam copy a payee the sender already paid, and who becomes a victim?

Reads the organisers' CSV for the beneficiary text (set PEARSEN_CSV to its path). Saves aggregate results only.
"""
import os
from pathlib import Path

import duckdb

from common import AUG, JUL, JUN, connect, save

CSV = Path(os.environ.get('PEARSEN_CSV', '/Volumes/Backup/[Participants] Datathon 2026 Materials/'
                                         'swift_umdac_datathon_2026_fictitious_payment_data.csv'))
os.chdir(CSV.parent)      # opened by name from its own folder, because DuckDB reads [ ] in a folder name as a pattern
# The beneficiary text is read once into a working file outside the repository.
con = duckdb.connect(os.environ.get('PEARSEN_T4_WORK', '/tmp/pearsen_t4_work.duckdb'),
                     config={'threads': 8, 'memory_limit': '8GB', 'temp_directory': '/tmp/pearsen_duck_tmp'})
# Beneficiary text after the account line, and the name key of the card.
TEXT = "substr(BENEFICIARY_DETAILS, instr(BENEFICIARY_DETAILS, chr(10)) + 1)"
KEY = f"left(upper(regexp_replace(regexp_replace(replace({TEXT}, chr(10), ''), '^1/', ''), '[^A-Za-z0-9]', '', 'g')), 12)"
con.execute(f"""CREATE TABLE IF NOT EXISTS b AS
    SELECT EPOCH_SECONDS::BIGINT AS es, ORDERING_ACCOUNT AS oa, BENEFICIARY_ACCOUNT AS ba, coalesce(ANOMALY_TYPE, '') AS label,
           hash({TEXT}) AS text_hash, {KEY} AS name_key
    FROM read_csv('{CSV.name}', header=true, all_varchar=true)""")
result = {'payments_read': con.execute("SELECT count(*) FROM b").fetchone()[0]}

# First: is the text after the account line the same every time an account receives?
a = con.execute("""SELECT count(*), sum(n), count_if(texts = 1), sum(CASE WHEN texts = 1 THEN n END), count_if(keys = 1), sum(CASE WHEN keys = 1 THEN n END)
    FROM (SELECT ba, count(*) AS n, count(DISTINCT text_hash) AS texts, count(DISTINCT name_key) AS keys FROM b GROUP BY ba HAVING count(*) >= 2)""").fetchone()
result['receiver_accounts_with_two_or_more_payments'] = {
    'accounts': a[0], 'payments': a[1], 'same_text_every_time_pct_of_accounts': round(100 * a[2] / a[0], 2),
    'same_name_key_every_time_pct_of_accounts': round(100 * a[4] / a[0], 2), 'same_name_key_every_time_pct_of_payments': round(100 * a[5] / a[1], 2)}
k = con.execute("""SELECT count(*), count_if(accounts = 1) FROM (SELECT name_key, count(DISTINCT ba) AS accounts FROM b GROUP BY 1)""").fetchone()
result['name_keys'] = {'distinct': k[0], 'used_by_one_account_only_pct': round(100 * k[1] / k[0], 2)}

# The rule: the scam payment's name key equals the name key of an earlier payee of the same sender with another account.
con.execute("CREATE OR REPLACE TEMP TABLE v AS SELECT * FROM b WHERE oa IN (SELECT oa FROM b WHERE label = 'ACCOUNT_REPLACEMENT_SCAM')")
# First unlabelled payment of each sender to each account, and the two earliest accounts for each sender and name key.
con.execute("CREATE OR REPLACE TEMP TABLE first_pay AS SELECT oa, ba, min(name_key) AS name_key, min(es) AS t FROM v WHERE label = '' GROUP BY oa, ba")
con.execute("""CREATE OR REPLACE TEMP TABLE by_key AS SELECT oa, name_key, t, ba, row_number() OVER (PARTITION BY oa, name_key ORDER BY t, ba) AS k
    FROM (SELECT oa, name_key, ba, min(es) AS t FROM v WHERE label = '' GROUP BY ALL) QUALIFY k <= 2""")
con.execute("""CREATE OR REPLACE TEMP TABLE checked AS
    SELECT p.es, p.label, coalesce(f.t < p.es, false) AS paid_before,
           coalesce(CASE WHEN k1.ba <> p.ba THEN k1.t < p.es ELSE k2.t < p.es END, false) AS copies_a_payee,
           coalesce(h.t < p.es, false) AS sender_has_history
    FROM v p LEFT JOIN first_pay f ON f.oa = p.oa AND f.ba = p.ba
    LEFT JOIN by_key k1 ON k1.oa = p.oa AND k1.name_key = p.name_key AND k1.k = 1
    LEFT JOIN by_key k2 ON k2.oa = p.oa AND k2.name_key = p.name_key AND k2.k = 2
    LEFT JOIN (SELECT oa, min(t) AS t FROM first_pay GROUP BY oa) h ON h.oa = p.oa
    WHERE p.label IN ('', 'ACCOUNT_REPLACEMENT_SCAM')""")
result['senders_with_an_account_replacement_scam'] = con.execute("SELECT count(DISTINCT oa), count(*) FROM v").fetchone()
for name, (start, end) in {'May': (0, JUN), 'June': (JUN, JUL), 'July': (JUL, AUG)}.items():
    s = con.execute(f"""SELECT count(*), count_if(copies_a_payee), count_if(paid_before), count_if(sender_has_history)
        FROM checked WHERE label <> '' AND es >= {start} AND es < {end}""").fetchone()
    c = con.execute(f"""SELECT count(*), count_if(copies_a_payee) FROM checked
        WHERE label = '' AND NOT paid_before AND sender_has_history AND es >= {start} AND es < {end}""").fetchone()
    result[name] = {
        'account_replacement_scams': s[0], 'copy_an_earlier_payee': s[1], 'copy_pct': round(100 * s[1] / s[0], 2),
        'to_an_account_paid_before': s[2], 'sender_has_earlier_payments': s[3],
        'control_payments_to_a_new_account': c[0], 'control_copy_an_earlier_payee': c[1],
        'control_copy_pct': round(100 * c[1] / c[0], 3) if c[0] else None}

# Victim activity: earlier unlabelled payments of the victim's account before the day of the scam payment, against
# two reference draws from the sender accounts of the same customer type on the same day.
pay = connect()
pay.execute("""CREATE TEMP TABLE daily AS SELECT sacct, es // 86400 AS d, count(*) AS n FROM src.pay WHERE label = '' GROUP BY ALL""")
pay.execute("CREATE TEMP TABLE acct AS SELECT sacct, bool_or(sb) AS sb, count(*) AS total FROM src.pay WHERE label = '' GROUP BY sacct")
pay.execute("""CREATE TEMP TABLE scam AS SELECT label, sacct, sb, es // 86400 AS d FROM src.pay
    WHERE label IN ('ROMANCE_SCAM', 'CEO_SCAM', 'ACCOUNT_REPLACEMENT_SCAM')""")
pay.execute("CREATE TEMP TABLE cum AS SELECT sacct, d, sum(n) OVER (PARTITION BY sacct ORDER BY d) AS c FROM daily")
pay.execute("""CREATE TEMP TABLE before AS
    SELECT g.day, g.sacct, g.sb, g.total, coalesce(c.c, 0) AS earlier
    FROM (SELECT s.d AS day, a.sacct, a.sb, a.total FROM (SELECT DISTINCT d FROM scam) s CROSS JOIN acct a) g
    ASOF LEFT JOIN cum c ON g.sacct = c.sacct AND g.day > c.d""")
activity = {}
for label, sb, n in pay.execute("SELECT label, sb, count(*) FROM scam GROUP BY ALL ORDER BY 1, 2").fetchall():
    victims = pay.execute("""SELECT median(b.earlier), avg((b.earlier = 0)::INT), count(DISTINCT s.sacct) FROM scam s
        JOIN before b ON b.day = s.d AND b.sacct = s.sacct WHERE s.label = ? AND s.sb = ?""", [label, sb]).fetchone()
    missing = pay.execute("SELECT count(*) FROM scam s WHERE s.label = ? AND s.sb = ? AND s.sacct NOT IN (SELECT sacct FROM acct)", [label, sb]).fetchone()[0]
    ref = pay.execute("""
        WITH days AS (SELECT d, count(*) AS k FROM scam WHERE label = ? AND sb = ? GROUP BY d),
             mix AS (SELECT b.earlier, days.k AS w_account, days.k * b.total AS w_payment FROM days JOIN before b ON b.day = days.d WHERE b.sb = ?),
             cum AS (SELECT earlier, sum(w_account) OVER (ORDER BY earlier) / sum(w_account) OVER () AS ca,
                            sum(w_payment) OVER (ORDER BY earlier) / sum(w_payment) OVER () AS cp FROM mix)
        SELECT min(CASE WHEN ca >= 0.5 THEN earlier END), min(CASE WHEN cp >= 0.5 THEN earlier END) FROM cum""", [label, sb, sb]).fetchone()
    from math import log
    closer = 'every payment equally likely' if abs(log(1 + victims[0]) - log(1 + ref[1])) < abs(log(1 + victims[0]) - log(1 + ref[0])) else 'every account equally likely'
    activity[f"{label} / {'business' if sb else 'individual'} sender"] = {
        'scam_payments': n, 'victim_accounts': victims[2], 'scam_payments_from_accounts_without_unlabelled_payments': missing,
        'victims_median_earlier_payments': victims[0], 'victims_with_no_earlier_payment_pct': round(100 * victims[1], 1),
        'reference_every_account_equally_likely': ref[0], 'reference_every_payment_equally_likely': ref[1], 'closer': closer}
result['victim_activity'] = activity
save('t4_scam_victims', result)
