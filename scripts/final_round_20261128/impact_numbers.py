"""Expected impact of the scam review list in July: payments flagged, scam payments and their US dollar value.

The list holds every receiver account of a scam-labelled payment before July (the Scams dashboard, page 10). A July
payment is flagged when its receiver is on the list. The script checks that it reproduces the dashboard's counts
(2,622 flagged, 715 scam payments, 1,251 July scam payments) before it reports the dollar values.
Only aggregates are written.
"""
from common import JUL as CUT, connect, save

SCAMS = ('ROMANCE_SCAM', 'CEO_SCAM', 'ACCOUNT_REPLACEMENT_SCAM')

con = connect()
scams = ', '.join(f"'{s}'" for s in SCAMS)
row = con.execute(f"""
WITH listed AS (SELECT DISTINCT racct FROM src.pay WHERE es < {CUT} AND label IN ({scams})),
july AS (SELECT p.*, (l.racct IS NOT NULL) AS flagged FROM src.pay p LEFT JOIN listed l USING (racct) WHERE p.es >= {CUT})
SELECT count(*), count_if(flagged), count_if(flagged AND label IN ({scams})), count_if(label IN ({scams})),
       sum(amt) FILTER (WHERE flagged AND label IN ({scams})), sum(amt) FILTER (WHERE label IN ({scams})),
       count(DISTINCT racct) FILTER (WHERE flagged), (SELECT count(*) FROM listed)
FROM july""").fetchone()
july, flagged, hit, scam_payments, usd_hit, usd_scams, flagged_accounts, listed_accounts = row
assert (flagged, hit, scam_payments) == (2622, 715, 1251), 'the list does not reproduce the Scams dashboard'
save('impact_numbers', {
    'july_payments': july, 'listed_receiver_accounts_before_july': listed_accounts,
    'flagged_july_payments': flagged, 'flagged_receiver_accounts': flagged_accounts,
    'flagged_per_million_july_payments': round(1e6 * flagged / july, 1),
    'scam_payments_flagged': hit, 'scam_payments_july': scam_payments,
    'precision_pct': round(100 * hit / flagged, 1), 'share_found_pct': round(100 * hit / scam_payments, 1),
    'scam_rate_pct': round(100 * scam_payments / july, 3),
    'expected_scams_in_as_many_random_reviews': round(flagged * scam_payments / july, 2),
    'usd_scam_value_flagged': round(usd_hit, 2), 'usd_scam_value_july': round(usd_scams, 2),
    'usd_value_share_found_pct': round(100 * usd_hit / usd_scams, 1)})
