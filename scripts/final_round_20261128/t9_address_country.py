"""T9: which country does a party's address show?

Run after version 11 failed, to find why version 10 spreads a bank's payments over too many receivers.
Measures, for senders and receivers: how many addresses show no country, how often the country shown is the
country of the account's bank, and how many countries one account shows. Reads the organisers' CSV (set
PEARSEN_CSV). Saves aggregate results only.
"""
import os
from pathlib import Path

import duckdb

from common import JUL, JUN, save

CSV = Path(os.environ.get('PEARSEN_CSV', '/Volumes/Backup/[Participants] Datathon 2026 Materials/'
                                         'swift_umdac_datathon_2026_fictitious_payment_data.csv'))
os.chdir(CSV.parent)
con = duckdb.connect(config={'threads': 8, 'memory_limit': '8GB', 'temp_directory': '/tmp/pearsen_duck_tmp'})
# The country an address shows: its country-code token, or else the country of its city token (the same reading
# as the calibration database, which then falls back to the bank's country when the address shows none).
CODE = ("coalesce(nullif(regexp_extract({side}_TOKENS, '<country_code:([A-Z]{{2}})>', 1), ''), "
        "regexp_extract({side}_TOKENS, '<city:([A-Z]{{2}}):', 1))")
# Accounts are compared as the exact strings of the file. (A first run compared 64-bit hashes of them and
# reported 27 accounts with two countries; those were hash collisions.)
con.execute(f"""CREATE TABLE p AS SELECT EPOCH_SECONDS::BIGINT AS es, coalesce(ANOMALY_TYPE, '') AS label,
        ORDERING_ACCOUNT AS sa, substr(ORDERING_BIC8, 5, 2) AS sbank, {CODE.format(side='ORDERING')} AS sshown,
        BENEFICIARY_ACCOUNT AS ra, substr(BENEFICIARY_BIC8, 5, 2) AS rbank, {CODE.format(side='BENEFICIARY')} AS rshown,
        starts_with(BENEFICIARY_TOKENS, '/<iban:') AS riban
    FROM read_csv('{CSV.name}', header=true, all_varchar=true)""")
result = {'payments': con.execute("SELECT count(*) FROM p").fetchone()[0]}
for side, a, bank, shown in [('receiver', 'ra', 'rbank', 'rshown'), ('sender', 'sa', 'sbank', 'sshown')]:
    none = con.execute(f"SELECT count_if({shown} = '') FROM p").fetchone()[0]
    out = {'payments_without_a_country_in_the_address': none, 'pct': round(100 * none / result['payments'], 2)}
    for period, where in [('whole file', 'TRUE'), ('before June', f'es < {JUN}'), ('June', f'es >= {JUN} AND es < {JUL}'), ('July', f'es >= {JUL}')]:
        x = con.execute(f"""SELECT count(*), count_if({shown} = {bank}) FROM p WHERE label = '' AND {shown} <> '' AND {where}""").fetchone()
        out[f'addresses_with_a_country_that_show_the_bank_country_pct, {period}'] = round(100 * x[1] / x[0], 3)
    x = con.execute(f"""SELECT count(*), count_if(other = 0), count_if(other = 1), count_if(other >= 2), count_if(shown >= 2), sum(n) FILTER (other >= 2)
        FROM (SELECT {a}, count(*) AS n, count(DISTINCT {shown}) AS shown, count(DISTINCT {shown}) FILTER ({shown} <> {bank}) AS other
              FROM p WHERE {shown} <> '' GROUP BY {a} HAVING count(*) >= 2)""").fetchone()
    out['accounts_with_two_or_more_payments'] = {
        'accounts': x[0], 'no_country_other_than_the_bank_country': x[1], 'one_other_country': x[2], 'two_or_more_other_countries': x[3],
        'payments_of_accounts_with_two_or_more_other_countries': x[5] or 0, 'accounts_showing_two_or_more_countries_in_all': x[4]}
    result[side] = out
x = con.execute("""SELECT riban, count(*), count_if(rshown = rbank) FROM p WHERE label = '' AND rshown <> '' GROUP BY 1 ORDER BY 1""").fetchall()
result['receiver_by_account_format'] = {('account written as an IBAN' if k else 'other account formats'): {'payments': n, 'bank_country_pct': round(100 * b / n, 2)} for k, n, b in x}
x = con.execute("""SELECT label, count(*), count_if(rshown = rbank) FROM p WHERE rshown <> '' GROUP BY 1 ORDER BY 2 DESC""").fetchall()
result['receiver_by_label'] = {(k or 'no label'): {'payments': n, 'bank_country_pct': round(100 * b / n, 2)} for k, n, b in x}
# Is the choice made again for every payment? Pairs of sender and receiver with 5 to 20 ordinary payments.
x = con.execute("""WITH q AS (SELECT sa, ra, count(*) AS n, count_if(rshown = rbank) AS b FROM p WHERE label = '' AND rshown <> '' GROUP BY 1, 2 HAVING count(*) BETWEEN 5 AND 20),
                        r AS (SELECT sum(b) / sum(n) AS rate FROM q)
    SELECT count(*), avg((b > 0 AND b < n)::INT), avg(1 - pow(1 - (SELECT rate FROM r), n) - pow((SELECT rate FROM r), n)) FROM q""").fetchone()
result['pairs_with_5_to_20_payments'] = {'pairs': x[0], 'show_both_countries_pct': round(100 * x[1], 2), 'expected_if_drawn_for_every_payment_pct': round(100 * x[2], 2)}
save('t9_address_country', result)
