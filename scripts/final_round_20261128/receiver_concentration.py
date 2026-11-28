"""Why a bank's payments are spread over more receivers in the generated files than in the payment file.

Usage: receiver_concentration.py LABEL=FOLDER_WITH_PARQUET_PARTS ...   (the payment file is measured first)
Payments without a label. The receiver country is read as in the calibration database: the address's country
code, or else its city's country, or else the bank's country. Aggregate results only.
"""
import sys

from common import JUL, connect, save

con = connect()
SHOWN = ("coalesce(nullif(regexp_extract(BENEFICIARY_TOKENS, '<country_code:([A-Z]{2})>', 1), ''), "
         "nullif(regexp_extract(BENEFICIARY_TOKENS, '<city:([A-Z]{2}):', 1), ''), substr(BENEFICIARY_BIC8, 5, 2))")
result = {}
for name, source in {'payment file': None, **dict(a.split('=', 1) for a in sys.argv[1:])}.items():
    con.execute("DROP TABLE IF EXISTS p")
    if source is None:
        con.execute("CREATE TEMP TABLE p AS SELECT es, racct::VARCHAR AS racct, bb, rc, bc FROM src.pay WHERE label = ''")
    else:
        con.execute(f"""CREATE TEMP TABLE p AS SELECT EPOCH_SECONDS AS es, BENEFICIARY_ACCOUNT AS racct, BENEFICIARY_BIC8 AS bb,
            {SHOWN} AS rc, substr(BENEFICIARY_BIC8, 5, 2) AS bc
            FROM read_parquet('{source}/payments-*.parquet') WHERE coalesce(ANOMALY_TYPE, '') = ''""")
    out = {'payments_whose_country_is_the_bank_country_pct': round(100 * con.execute("SELECT avg((rc = bc)::INT) FROM p").fetchone()[0], 2)}
    for label, where in [('all payments', 'TRUE'), ('country other than the bank country', 'rc <> bc'), ('country equal to the bank country', 'rc = bc')]:
        share = con.execute(f"""WITH a AS (SELECT bb, racct, count(*) AS c FROM p WHERE es < {JUL} AND {where} GROUP BY ALL),
                                     b AS (SELECT bb, sum(c) AS n, max(c) AS top FROM a GROUP BY bb)
                                SELECT sum(top) / sum(n) FROM b""").fetchone()[0]
        out[f'busiest_receiver_share_of_its_bank_before_july_pct, {label}'] = round(100 * share, 2)
    k = con.execute(f"""SELECT count(*), count_if(k > 1) FROM (SELECT racct, count(DISTINCT rc) AS k FROM p WHERE es < {JUL} GROUP BY 1 HAVING count(*) >= 20)""").fetchone()
    out['accounts_with_20_or_more_payments_before_july'] = {'accounts': k[0], 'show_more_than_one_country': k[1]}
    sizes = con.execute("""SELECT sum(c) FILTER (c >= 1000) / sum(c), sum(c) FILTER (c >= 100 AND c < 1000) / sum(c),
                                  sum(c) FILTER (c >= 10 AND c < 100) / sum(c), sum(c) FILTER (c < 10) / sum(c), count_if(c >= 1000)
                           FROM (SELECT racct, count(*) AS c FROM p GROUP BY 1)""").fetchone()
    out['share_of_payments_by_size_of_the_receiver_pct'] = {'1,000 or more payments': round(100 * sizes[0], 1), '100 to 999': round(100 * sizes[1], 1),
                                                            '10 to 99': round(100 * sizes[2], 1), 'fewer than 10': round(100 * sizes[3], 1)}
    out['receivers_with_1000_or_more_payments'] = sizes[4]
    result[name] = out
save('receiver_concentration', result)
