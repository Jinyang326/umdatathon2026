"""Write FINAL_ROUND_CHANGES.md: how the final-round tests of 28 November 2026 change the business-rule map.

The map itself (build.py, BUSINESS_RULE_MAP.md) now carries these changes; this page sets each changed
statement beside the one submitted on 19 November 2026. It reads the aggregate results in outputs/final_round_20261128/, checks every number it
quotes against them and records the SHA-256 value of each file read. It reads no payment data.

    python business_rule_map/final_round.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READ = {}


def load(name):
    path = f'outputs/final_round_20261128/{name}.json'
    raw = read_source(path)
    READ[path] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


if 'read_source' not in globals():
    def read_source(path):
        return (ROOT / path).read_bytes()

    def has_source(path):
        return (ROOT / path).is_file()


def pct(x, digits=1):
    return f'{x:.{digits}f}%'


t1, t1b, t2, t4 = load('t1_receiver_at_bank'), load('t1b_country_links'), load('t2_covered_on_new_pairs'), load('t4_scam_victims')
t5, t6, t7, tz = load('t5_pair_amount_level'), load('t6_currency_against_chance'), load('t7_hour_shift_by_country'), load('t7b_shift_against_time_zones')
t8, t9, noise = load('t8_duration_bunching'), load('t9_address_country'), load('comparison_noise_floor')
v10, v11 = load('generated_checks_v10'), load('v11_report')
h1, p1, p2, p4 = load('h1_bank_holidays'), load('p1_currency_choice'), load('p2_covered_prior_info'), load('p4_victim_choice')
p5, p5b = load('p5_report'), load('p5b_report')
p4_all, rh = load('p4_victim_choice_all_victims'), load('receiver_history_report')

# ------------------------------------------------------------------ numbers, each checked against its file
local = tz['quietest_local_days']
assert (t7['countries'], t7['stable_countries']) == (102, 102)
assert tz['15 January 2023']['shift_equals_a_zone_of_the_country'] == 100
assert (local['countries_with_one_whole_hour_january_offset'], local['saturday_and_sunday']) == (83, 83)
july6 = t6['July']
assert (july6['share_pct'], july6['chance_share_pct']) == (80.79, 34.66)
last = round(100 * july6['currency_is_home_currency_of']['last_bank_country'] / july6['other_currency_payments'], 1)
assert last == 57.7
victims = t4['victim_activity']
ar_i, ar_b = victims['ACCOUNT_REPLACEMENT_SCAM / individual sender'], victims['ACCOUNT_REPLACEMENT_SCAM / business sender']
romance = victims['ROMANCE_SCAM / individual sender']
scams = sum(t4[m]['account_replacement_scams'] for m in ('May', 'June', 'July'))
assert scams == 649 and sum(t4[m]['to_an_account_paid_before'] for m in ('May', 'June', 'July')) == 0
assert (ar_i['victims_median_earlier_payments'], ar_b['victims_median_earlier_payments']) == (20, 134)
assert (ar_i['reference_every_payment_equally_likely'], ar_b['reference_every_payment_equally_likely']) == (23, 180)
assert (romance['scam_payments_from_accounts_without_unlabelled_payments'], romance['scam_payments']) == (1685, 2476)
r9 = t9['receiver']['accounts_with_two_or_more_payments']
assert (r9['accounts'], r9['accounts_showing_two_or_more_countries_in_all'], t9['receiver']['pct']) == (479239, 0, 18.28)
assert t4['receiver_accounts_with_two_or_more_payments']['same_text_every_time_pct_of_accounts'] == 0.44
bands = v10['payment file']['T2_covered_new_pairs_july']['by_first_bank_tendency']
assert (bands['below 2%']['covered_pct'], bands['15% or more']['covered_pct']) == (0.77, 16.79)
direct = t2['T2a']['July']['same_direction']
assert (direct['covered_with_pct'], direct['covered_without_pct']) == (2.46, 1.72)
assert (round(t5['June']['correlation_of_distance_with_pair_level'], 3), round(t5['July']['correlation_of_distance_with_pair_level'], 3)) == (0.003, -0.001)
slow = t8['July']['slow pairs']
assert (slow['M1_times_chance'], slow['typical_error_of_earlier_median_seconds']) == (0.97, 4.0)
s3_p5 = [p5['runs'][str(s)]['receivers_july']['p5']['S3'] for s in (2026, 7, 42)]
assert not p5['passed'] and (min(s3_p5), max(s3_p5), p5['pass_mark']['largest_rise_points']) == (12.36, 12.37, 0.454)
assert p5['patched_validator_on_version_10_largest_change_points'] == 0.0
s3_p5b = [p5b['runs'][str(s)]['receivers_july']['p5b']['S3'] for s in (2026, 7, 42)]
assert not p5b['passed'] and (min(s3_p5b), max(s3_p5b), p5b['pass_mark']['largest_rise_points']) == (12.22, 12.27, 1.086)
f1 = t1['July']['with_new_account_shares_of_the_month_before']['file']
assert (f1['S1'], f1['S3']) == (21.262, 16.999)
keep = t1['share_in_june_against_share_before']
assert round(keep['slope_through_zero'], 2) == 0.97
bank_link = next(c for c in t1b['July']['cases'] if c['drawn'] == 'given the beneficiary bank')
assert (bank_link['distance_points'], bank_link['chance_alone_points']) == (14.13, 2.0)
rows = {(r['period'], r['comparison']): r for r in noise['rows']}
a, b = rows[('July', 'sender_country x receiver_country')], rows[('July', 'sender_country x receiver_bank_country')]
assert (a['version_10_largest_of_three_runs'], a['chance_typical'], b['version_10_largest_of_three_runs'], b['chance_typical']) == (2.993, 2.58, 2.658, 2.302)
s3_v10 = [v10[f'v10-seed-{s}']['T1_receivers_july']['S3_to_the_bank_top_receiver_pct'] for s in (2026, 7, 42)]
s3_v11 = [v11['runs'][str(s)]['receivers_july']['v11']['S3'] for s in (2026, 7, 42)]
assert (min(s3_v10), max(s3_v10), min(s3_v11), max(s3_v11), v11['passed']) == (10.13, 10.16, 10.69, 10.72, False)

sa_eid = [d['ratio'] for d in h1['SA']['test_days']]
assert (min(sa_eid), max(sa_eid), h1['SA']['pass'], h1['US']['pass']) == (1.136, 1.632, False, False)
banks = p1['July']['features']['number of banks']
assert (round(banks['2']['pct'], 1), round(banks['5 or more']['pct'], 1), p1['verdict']['number of banks']['passes']) == (6.0, 11.9, True)
auc0, auc1 = p2['start bank share alone']['auc_july'], p2['all inputs known before the first payment']['auc_july']
assert (auc0, auc1, p2['pass']) == (0.7799, 0.8303, False)
ks = {k: v['draws']['A: in proportion to its payments']['ks_distance'] for k, v in p4.items()}
crit = {k: v['critical_value_5pct'] for k, v in p4.items()}
assert [p4[k]['pass'] for k in ('ACCOUNT_REPLACEMENT_SCAM / individual sender', 'ACCOUNT_REPLACEMENT_SCAM / business sender', 'CEO_SCAM / business sender')] == [True, True, False]
b_all = p4_all['ACCOUNT_REPLACEMENT_SCAM / business sender']
ks_b_all, crit_b_all, n_b_all = b_all['draws']['A: in proportion to its payments']['ks_distance'], b_all['critical_value_5pct'], b_all['scam_payments_matched']
n_b, n_i = p4['ACCOUNT_REPLACEMENT_SCAM / business sender']['scam_payments_matched'], p4['ACCOUNT_REPLACEMENT_SCAM / individual sender']['scam_payments_matched']
assert (ks_b_all, crit_b_all, n_b_all, b_all['pass'], n_b, n_i) == (0.0617, 0.0603, 508, False, 503, 136)
h1_dates = len(h1['SA']['test_days']) + len(h1['US']['test_days'])
assert h1_dates == 8
s3_rh = [r['candidate']['july']['top_1_pct'] for r in rh['runs']]
rh_worse = max(g['change_pp'] for r in rh['runs'] for g in r['distribution_gaps'])
assert not rh['adopt'] and (f'{min(s3_rh):.2f}', f'{max(s3_rh):.2f}', f'{rh_worse:.2f}') == ('14.90', '15.01', '2.04')

CHANGES = [
    ('R013', 'Time', 'Weekdays are busier than weekends, and each sender country has its own busy hours.',
     f"Each country's week is the United States week moved by a whole number of hours, the same in May, June and July ({t7['stable_countries']} of {t7['countries']} countries). "
     f"The shifts equal January time zones (IANA time zone database, version 2026f) for {tz['15 January 2023']['shift_equals_a_zone_of_the_country']} of {t7['countries']} countries, so the file has no daylight saving time. On the eight holiday dates tested there is no holiday drop beyond other countries: on the Saudi working days of the 2023 Eid al-Adha holiday, Saudi payments ran at "
     f"{min(sa_eid):.2f} to {max(sa_eid):.2f} times nearby weeks, as every other country's did (H1). "
     f"On each country's own clock, Saturday and Sunday are the two quietest days ({local['saturday_and_sunday']} of {local['countries_with_one_whole_hour_january_offset']} countries with one whole-hour offset).",
     'Stronger', 'T7, H1'),
    ('R018, with R021', 'Currency', 'The currency is the home currency of the country of the first bank on the route (93.4% of payments).',
     f"Adds: another currency is nearly always that of a country on the route, {pct(july6['share_pct'])} of other-currency July payments against {pct(july6['chance_share_pct'])} "
     f"with routes swapped at random. {pct(last)} take the currency of the last bank's country. The share rises with the number of banks: "
     f"{pct(banks['2']['pct'])} with two, {pct(banks['5 or more']['pct'])} with five or more (P1).",
     'Stronger', 'T6, P1'),
    ('R014', 'Scams', 'Romance scams are sent by individuals and CEO scams by businesses; typing mistakes have the largest amounts.',
     f"Adds: account replacement scams go to an account the sender never paid (0 of {scams}). Among victims with an ordinary payment in the file ({n_i} and {n_b} payments), "
     f"activity looks like a draw in proportion to ordinary payments (victims' median {ar_i['victims_median_earlier_payments']:g} and "
     f"{ar_b['victims_median_earlier_payments']:g} earlier payments; the sender of a random payment {ar_i['reference_every_payment_equally_likely']:g} and "
     f"{ar_b['reference_every_payment_equally_likely']:g}; P4: Kolmogorov-Smirnov distance {ks['ACCOUNT_REPLACEMENT_SCAM / individual sender']} and "
     f"{ks['ACCOUNT_REPLACEMENT_SCAM / business sender']}, below the 5% limits {crit['ACCOUNT_REPLACEMENT_SCAM / individual sender']} and "
     f"{crit['ACCOUNT_REPLACEMENT_SCAM / business sender']}). With all {n_b_all} business payments the distance is {ks_b_all} against {crit_b_all}, so the business result is "
     f"sensitive to the victims left out. The draw weights use the ordinary payments of the whole file, so the test looks back over the file. How CEO victims are chosen stays unknown. "
     f"{romance['scam_payments_from_accounts_without_unlabelled_payments']:,} of {romance['scam_payments']:,} romance scam payments come from accounts with no ordinary payment.",
     'New finding', 'T4, P4'),
    ('R012', 'Parties', 'An account keeps its customer type and its country when it appears again in the same role.',
     f"Unchanged, and confirmed on the whole file with the exact account strings ({r9['accounts_showing_two_or_more_countries_in_all']} of {r9['accounts']:,} receiver accounts with two countries). "
     f"{pct(t9['receiver']['pct'], 2)} of receiver addresses show no country; the text after the account line repeats exactly for "
     f"{pct(t4['receiver_accounts_with_two_or_more_payments']['same_text_every_time_pct_of_accounts'], 2)} of repeated receiver accounts.",
     'Confirmed', 'T4, T9'),
    ('R003', 'Routing', 'With three or more banks, the first and the last bank together decide whether a payment is Covered or Indirect.',
     f"Adds: the start bank's earlier Covered share helps rank new bank pairs (July: {pct(bands['below 2%']['covered_pct'], 2)} Covered below 2%, "
     f"{pct(bands['15% or more']['covered_pct'], 2)} at 15% or more). A direct link between the two banks raises the chance "
     f"({pct(direct['covered_with_pct'], 2)} against {pct(direct['covered_without_pct'], 2)} in July). Inputs known before a pair's first payment rank new pairs "
     f"better (area under the curve {auc1:.2f} against {auc0:.2f}), with no exact rule (P2).",
     'Narrower limit', 'T2a, T2b, P2'),
    ('R006', 'Amounts', 'Around the expected amount, the real amounts are scattered in one bell curve on a logarithmic scale.',
     'Adds: a pair of sender and receiver has no amount level of its own (correlation 0.003 in June and -0.001 in July).',
     'Narrower limit', 'T5'),
    ('R015', 'Duration', 'A fitted time for each bank on the route explains the duration (and the trend of R002).',
     f"Adds: no batches at slow bank pairs (whole-minute durations {slow['M1_times_chance']:.2f} times chance in July); half of the payments on a known pair are "
     f"within {slow['typical_error_of_earlier_median_seconds']:.0f} seconds of its earlier median time.",
     'Narrower limit', 'T8'),
    ('Step 11, receivers', 'Parties', 'Who pays whom is not recovered.',
     f"Still not recovered. Measured: a bank's busiest earlier receiver gets {pct(f1['S3'])} of its July payments; busy receivers keep their share "
     f"({keep['slope_through_zero']:.2f} times the earlier share); senders return to an earlier payee {pct(f1['S1'])} of the time; the sender's country matters beyond the bank "
     f"({bank_link['distance_points']:.1f} points against {bank_link['chance_alone_points']:.1f} by chance). "
     f"Leaving the country out of {pct(t9['receiver']['pct'], 2)} of addresses after the receiver is chosen gives {min(s3_p5):.2f}% to {max(s3_p5):.2f}% for the busiest "
     f"receiver in a rebuild, but four receiver-country comparisons get worse by up to {p5['pass_mark']['largest_rise_points']:.2f} points (P5, not adopted).",
     'Clearer limit', 'T1, T9, P5'),
]

RECOVERY = []
if has_source('outputs/final_round_20261128/recovery_pair_occupancy.json'):
    occupancy = load('recovery_pair_occupancy')
    pairs = occupancy['source_projections']['July']
    receivers = occupancy['source_receiver_link_projections']['July']
    covered = load('recovery_followup_covered')
    currency = load('recovery_followup_currency')['July']['log_loss']
    ranking = load('recovery_followup_receivers')['July']['all']
    base, first_route = covered['earlier endpoint information'], covered['earlier information and first route']
    RECOVERY = [
        ('New bank pairs', f"Earlier frequencies estimate {pairs['estimated_new_pairs']:,} new July pairs, "
         f"against {pairs['actual_new_pairs']:,} in the file on routes of at least three banks.",
         'The Good–Toulmin estimate uses the observed July volume. The original endpoint choices remain open.'),
        ('New bank–receiver links', f"Earlier frequencies estimate {receivers['estimated_new_pairs']:,} July links "
         f"on unlabelled payments, against {receivers['actual_new_pairs']:,} in the file. "
         f"Ranking by the sender's country reduced top-pick accuracy from {ranking['bank_top1'] / ranking['payments']:.2%} "
         f"to {ranking['context_top1'] / ranking['payments']:.2%}.",
         'The count uses the observed July volume. Individual receiver choice remains open.'),
        ('Covered on new bank pairs', f"Adding the first observed route improves July AUC from {base['auc_july']:.3f} "
         f"to {first_route['auc_july']:.3f}. {first_route['top_group_precision']:.1%} of the "
         f"{covered['july_covered']:,} top-ranked new pairs were Covered.",
         'This is a conditional ranking on a supplied route.'),
        ('Switching payment currency', f"Adding route composition lowers July log loss from "
         f"{currency['country and bank count']:.4f} to {currency['country and route composition']:.4f}.",
         'Individual currency switches remain open.'),
    ]

lines = [
    '# Business-rule map: changes from the final-round tests',
    '',
    'The tests of 28 November change the statements below. The [business-rule map](../BUSINESS_RULE_MAP.md) now carries them; '
    'the map as submitted on 19 November 2026 is at snapshot `cbaeda1`. Full record: '
    '[`reviews/final_round_results_20261128.md`](../reviews/final_round_results_20261128.md); the cards, written before the tests: '
    '[`reviews/final_round_test_cards_20261128.md`](../reviews/final_round_test_cards_20261128.md).',
    '',
    '| Rule | Group | As submitted | After the final-round tests | Change | Test |',
    '| --- | --- | --- | --- | --- | --- |',
    *[f'| {r} | {g} | {old} | {new} | {kind} | {test} |' for r, g, old, new, kind, test in CHANGES],
    '',
    '## How close the rebuild is',
    '',
    f"- **As submitted:** the largest gaps are July sender country against receiver country ({a['version_10_largest_of_three_runs']:.2f} points) and against receiver-bank country "
    f"({b['version_10_largest_of_three_runs']:.2f} points): who pays whom.",
    f"- **After the final-round tests:** two files drawn from the same rules differ by {a['chance_typical']:.2f} and {b['chance_typical']:.2f} points on these two comparisons, "
    f"so each gap is about 0.4 points above the simulated average. The simulation draws payments independently, while real payments reuse accounts and routes, "
    f"so the 0.4 points is not a measure of the model's error. {noise['comparisons'] - noise['above_chance']} of the {noise['comparisons']} comparisons are within the simulated range.",
    f"- **The largest miss** is how concentrated receivers are: a bank's busiest earlier receiver gets {pct(f1['S3'], 2)} of its July payments in the file and "
    f"{min(s3_v10):.2f}% to {max(s3_v10):.2f}% in version 10. Version 11, which draws the receiver's country for the bank itself, reached {min(s3_v11):.2f}% to {max(s3_v11):.2f}% "
    'and was rejected. The receiver repair (P5) reached '
    f"{min(s3_p5):.2f}% to {max(s3_p5):.2f}% but made four receiver-country comparisons worse by up to {p5['pass_mark']['largest_rise_points']:.2f} points and is not adopted; "
    f"a second version (P5b) reached {min(s3_p5b):.2f}% to {max(s3_p5b):.2f}% with the same four comparisons worse by up to {p5b['pass_mark']['largest_rise_points']:.2f} points. "
    f"A third (receiver history, run by Codex), which reads each receiver's country from its earlier addresses, reached {min(s3_rh):.2f}% to {max(s3_rh):.2f}% "
    f"with the same four comparisons worse by up to {rh_worse:.2f} points. Version 10 stays.",
    '',
    *(['## Statistical recovery follow-up', '',
       'These estimates use earlier payment frequencies and a published statistical method. Banking practice is discussed separately below.',
       '', *[f'- **{title}.** {result} {limit}' for title, result, limit in RECOVERY],
       '', '[Reproducible tests and limits](../reviews/recovery_followup_20261129.md).', ''] if RECOVERY else []),
    '## Where the file differs from reality',
    '',
    '- In the United States, clocks move one hour forward from the second Sunday of March to the first Sunday of November '
    '([NIST](https://www.nist.gov/pml/div688/dst.cfm)). In the file, the hour shifts between countries keep their winter values from May to July.',
    '- Saudi Arabia moved its official weekend to Friday and Saturday in 2013, for its ministries, its central bank and all financial institutions '
    '([Crowell & Moring](https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013)). '
    'In December 2021 the United Arab Emirates became the only Gulf country without a Friday and Saturday weekend '
    '([Al Jazeera](https://www.aljazeera.com/amp/economy/2021/12/7/uae-announces-changes-to-workweek-for-employees-of-govt-sector)). '
    'In the file, Saudi Arabia, Qatar, Bahrain, Kuwait and Oman have their quietest local days on Saturday and Sunday, like every other country.',
    '',
    '## References',
    '',
    '- Al Jazeera. (2021, December 7). *UAE announces 4.5-day workweek, Saturday-Sunday weekend*. '
    'https://www.aljazeera.com/amp/economy/2021/12/7/uae-announces-changes-to-workweek-for-employees-of-govt-sector',
    '- Crowell & Moring. (2013, June 24). *Saudi Arabia changes weekend to Friday/Saturday from 29 June 2013* [Client alert]. '
    'https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013',
    '- Internet Assigned Numbers Authority. (2026, October 27). *Time zone database* (Version 2026f) [Data set]. https://www.iana.org/time-zones',
    '- National Institute of Standards and Technology. (n.d.). *Daylight saving time (DST)*. https://www.nist.gov/pml/div688/dst.cfm',
    '',
    '## Files read',
    '',
    'Built by `business_rule_map/final_round.py`. Every number above is read from these files and checked against them.',
    '',
    '| File | SHA-256 |',
    '| --- | --- |',
    *[f'| `{p}` | `{h}` |' for p, h in sorted(READ.items())],
    '',
]
if __name__ == '__main__':
    (Path(__file__).resolve().parent / 'FINAL_ROUND_CHANGES.md').write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines[:16]))
