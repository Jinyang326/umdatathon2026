"""Numbers from the final-round tests of 28 November 2026, read from outputs/final_round_20261128 (aggregate results only).

Each value used on a dashboard page or slide of version 5 is checked here against its file, so a changed result stops the build.
"""
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / 'outputs' / 'final_round_20261128'


def _load(name):
    return json.loads((RESULTS / f'{name}.json').read_text())


_t6, _t7, _tz = _load('t6_currency_against_chance'), _load('t7_hour_shift_by_country'), _load('t7b_shift_against_time_zones')
_t2, _t4, _noise = _load('t2_covered_on_new_pairs'), _load('t4_scam_victims'), _load('comparison_noise_floor')
_v10 = _load('generated_checks_v10')

# Currency (T6), July
CUR_SHARE, CUR_CHANCE = _t6['July']['share_pct'], _t6['July']['chance_share_pct']
assert (CUR_SHARE, CUR_CHANCE) == (80.79, 34.66)
CUR_LAST = round(100 * _t6['July']['currency_is_home_currency_of']['last_bank_country'] / _t6['July']['other_currency_payments'], 1)
assert CUR_LAST == 57.7

# Time (T7, T7b)
TZ_COUNTRIES, TZ_JANUARY, TZ_JUNE = _t7['countries'], _tz['15 January 2023']['shift_equals_a_zone_of_the_country'], _tz['15 June 2023']['shift_equals_a_zone_of_the_country']
assert (TZ_COUNTRIES, TZ_JANUARY, TZ_JUNE, _t7['stable_countries']) == (102, 100, 50, 102)
TZ_LOCAL = _tz['quietest_local_days']
assert (TZ_LOCAL['countries_with_one_whole_hour_january_offset'], TZ_LOCAL['saturday_and_sunday']) == (83, 83)
assert TZ_LOCAL['gulf_countries']['SA']['two_quietest_local_days'] == ['Sat', 'Sun']

# Routing (T2a, T2b), July
_direct = _t2['T2a']['July']['same_direction']
NEW_DIRECT, NEW_NO_DIRECT = _direct['covered_with_pct'], _direct['covered_without_pct']
assert (NEW_DIRECT, NEW_NO_DIRECT, _direct['outside_the_shuffles']) == (2.46, 1.72, True)
_bands = _v10['payment file']['T2_covered_new_pairs_july']['by_first_bank_tendency']
NEW_LOW, NEW_HIGH = _bands['below 2%']['covered_pct'], _bands['15% or more']['covered_pct']
assert (NEW_LOW, NEW_HIGH) == (0.77, 16.79)

# Scam victims (T4)
_v = _t4['victim_activity']
AR_BUSINESS = _v['ACCOUNT_REPLACEMENT_SCAM / business sender']
AR_INDIVIDUAL = _v['ACCOUNT_REPLACEMENT_SCAM / individual sender']
assert (AR_BUSINESS['victims_median_earlier_payments'], AR_BUSINESS['reference_every_payment_equally_likely'], AR_BUSINESS['reference_every_account_equally_likely']) == (134, 180, 2)
assert (AR_INDIVIDUAL['victims_median_earlier_payments'], AR_INDIVIDUAL['reference_every_payment_equally_likely']) == (20, 23)
AR_PAID_BEFORE = sum(_t4[m]['to_an_account_paid_before'] for m in ('May', 'June', 'July'))
AR_TOTAL = sum(_t4[m]['account_replacement_scams'] for m in ('May', 'June', 'July'))
assert (AR_PAID_BEFORE, AR_TOTAL) == (0, 649)

# Generator (chance in the comparisons; receivers)
_rows = {(r['period'], r['comparison']): r for r in _noise['rows']}
CHANCE_RC = _rows[('July', 'sender_country x receiver_country')]['chance_typical']
CHANCE_BC = _rows[('July', 'sender_country x receiver_bank_country')]['chance_typical']
assert (CHANCE_RC, CHANCE_BC) == (2.58, 2.302)
TOP1_FILE = _v10['payment file']['T1_receivers_july']['S3_to_the_bank_top_receiver_pct']
TOP1_V10 = [_v10[f'v10-seed-{s}']['T1_receivers_july']['S3_to_the_bank_top_receiver_pct'] for s in (2026, 7, 42)]
assert (TOP1_FILE, min(TOP1_V10), max(TOP1_V10)) == (17.0, 10.13, 10.16)

# Sources fetched on 28 November 2026 for these additions
BASEL = ('Basel Committee on Banking Supervision. (2009, May). Due diligence and transparency regarding cover payment messages related to '
         'cross-border wire transfers. https://comptrollerofthecurrency.gov/news-issuances/bulletins/2009/bulletin-2009-36b.pdf')
CROWELL = ('Crowell & Moring. (2013, June 24). Saudi Arabia changes weekend to Friday/Saturday from 29 June 2013 [Client alert]. '
           'https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013')
FDIC = 'FDIC Office of Inspector General. (n.d.). Public service alert: Money mules. https://www.fdicoig.gov/public-service-alert-money-mules'
ARAB_NEWS = 'Arab News. (2013, June 28). It\'s a Friday-Saturday weekend. https://www.arabnews.com/news/455923'
IANA = 'Internet Assigned Numbers Authority. (2026, October 27). Time zone database (Version 2026f) [Data set]. https://www.iana.org/time-zones'
NIST_DST = 'National Institute of Standards and Technology. (n.d.). Daylight saving time (DST). https://www.nist.gov/pml/div688/dst.cfm'

# Queue tests (29 November 2026): H1 bank holidays, P1 currency choice, P2 Covered on new pairs, P4 victim choice
_h1, _p1, _p2, _p4 = (_load(n) for n in ('h1_bank_holidays', 'p1_currency_choice', 'p2_covered_prior_info', 'p4_victim_choice'))
SA_EID = [d['ratio'] for d in _h1['SA']['test_days']]
SA_EID_CONTROL = [d['control_ratio'] for d in _h1['SA']['test_days']]
US_HOLIDAYS = [d['ratio'] for d in _h1['US']['test_days']]
assert (min(SA_EID), max(SA_EID), _h1['SA']['pass'], _h1['US']['pass']) == (1.136, 1.632, False, False)
_banks = _p1['July']['features']['number of banks']
CUR_TWO_BANKS, CUR_FIVE_BANKS = _banks['2']['pct'], _banks['5 or more']['pct']
assert (round(CUR_TWO_BANKS, 1), round(CUR_FIVE_BANKS, 1), _p1['verdict']['number of banks']['passes']) == (6.0, 11.9, True)
AUC_START, AUC_ALL = _p2['start bank share alone']['auc_july'], _p2['all inputs known before the first payment']['auc_july']
TOP_START, TOP_ALL = _p2['start bank share alone']['top_group_covered_pct'], _p2['all inputs known before the first payment']['top_group_covered_pct']
assert (AUC_START, AUC_ALL, TOP_START, TOP_ALL, _p2['pass']) == (0.7799, 0.8303, 20.97, 22.84, False)
_ar_i, _ar_b, _ceo = (_p4[k] for k in ('ACCOUNT_REPLACEMENT_SCAM / individual sender', 'ACCOUNT_REPLACEMENT_SCAM / business sender', 'CEO_SCAM / business sender'))
KS_AR_I, KS_AR_B = _ar_i['draws']['A: in proportion to its payments']['ks_distance'], _ar_b['draws']['A: in proportion to its payments']['ks_distance']
CRIT_AR_I, CRIT_AR_B = _ar_i['critical_value_5pct'], _ar_b['critical_value_5pct']
assert (KS_AR_I, CRIT_AR_I, KS_AR_B, CRIT_AR_B, _ar_i['pass'], _ar_b['pass'], _ceo['pass']) == (0.0502, 0.1166, 0.0568, 0.0606, True, True, False)

# Sources fetched on 28 and 29 November 2026 for the queue results
FED_FRPS = ('Board of Governors of the Federal Reserve System. (n.d.). Federal Reserve Payments Study: 2021 detailed data. '
            'https://www.federalreserve.gov/paymentsystems/frps-dfips-cy-2021.htm')
SAKAGUCHI = ('Sakaguchi, H., Gathergood, J., & Stewart, N. (2020). How preferences for round numbers affect choices: Stickiness and jumpiness '
             'in credit card payments (CeDEx Discussion Paper No. 2020-20). University of Nottingham. https://nottingham.ac.uk/cedex/documents/papers/cedex-discussion-paper-2020-20.pdf')
SAMA_RULE = ("Saudi Central Bank. (2018). Working hours of banks' remittance centers. https://www.rulebook.sama.gov.sa/en/node/1835")
SAUDI_EXPAT = ('Saudi Expatriates. (2023, March 6). Central bank announces Ramadan working hours, Eid al-Fitr holidays. '
               'https://saudi-expatriates.com/2023/03/central-bank-announces-ramadan-working-hours-eid-al-fitr-holidays.html')
NWS = 'National Weather Service. (n.d.). Astronomical data. https://www.weather.gov/fwd/astrodata'
OPM = 'U.S. Office of Personnel Management. (n.d.). Federal holidays. https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/'
SANKAR = ('Sankar, V. (2009, May 26). SWIFT message MT202 COV: What are the background and impact points for banks? The Global Treasurer. '
          'https://www.theglobaltreasurer.com/2009/05/26/swift-message-mt202-cov-what-are-the-background-and-impact-points-for-banks/')

# Receiver repair (P5, run 29 November 2026): not adopted; the busiest receiver's share against version 10.
_p5 = _load('p5_report')
TOP1_P5 = [_p5['runs'][str(s)]['receivers_july']['p5']['S3'] for s in (2026, 7, 42)]
P5_WORSE = _p5['pass_mark']['largest_rise_points']
P5_WORSE_COUNT = max(len([r for r in _p5['runs'][str(s)]['all_44'] if r['change'] > 0]) for s in (2026, 7, 42))
assert not _p5['passed'] and (min(TOP1_P5), max(TOP1_P5), P5_WORSE, P5_WORSE_COUNT) == (12.36, 12.37, 0.454, 4)

# Expected impact of the scam review list in July (impact_numbers.py).
IMPACT = _load('impact_numbers')
assert (IMPACT['flagged_july_payments'], IMPACT['scam_payments_flagged'], IMPACT['scam_payments_july'], IMPACT['precision_pct'],
        IMPACT['share_found_pct'], IMPACT['usd_value_share_found_pct']) == (2622, 715, 1251, 27.3, 57.2, 59.8)
IMPACT_USD_FOUND = IMPACT['usd_scam_value_flagged'] / 1e6
IMPACT_USD_ALL = IMPACT['usd_scam_value_july'] / 1e6
IMPACT_ONE_IN = IMPACT['july_payments'] / IMPACT['scam_payments_july']
assert (f'{IMPACT_USD_FOUND:.1f}', f'{IMPACT_USD_ALL:.1f}', round(IMPACT_ONE_IN, -2)) == ('211.5', '353.7', 2300)

# P4 with every labelled payment (Codex audit, 29 November 2026): 10 of 649 account replacement payments come from a
# sender with no ordinary payment; counting them as zero earlier payments, the business result fails narrowly.
_p4_all = _load('p4_victim_choice_all_victims')
_ar_b_all = _p4_all['ACCOUNT_REPLACEMENT_SCAM / business sender']
_ar_i_all = _p4_all['ACCOUNT_REPLACEMENT_SCAM / individual sender']
KS_AR_B_ALL, CRIT_AR_B_ALL, N_AR_B_ALL = _ar_b_all['draws']['A: in proportion to its payments']['ks_distance'], _ar_b_all['critical_value_5pct'], _ar_b_all['scam_payments_matched']
N_AR_B, N_AR_I, N_AR_I_ALL = _ar_b['scam_payments_matched'], _ar_i['scam_payments_matched'], _ar_i_all['scam_payments_matched']
assert (KS_AR_B_ALL, CRIT_AR_B_ALL, N_AR_B_ALL, _ar_b_all['pass'], _ar_i_all['pass'], N_AR_B, N_AR_I, N_AR_I_ALL) == (0.0617, 0.0603, 508, False, True, 503, 136, 141)

# Second receiver repair (P5b) and the receiver-history test (Codex): neither adopted.
_p5b = _load('p5b_report')
TOP1_P5B = [_p5b['runs'][str(s)]['receivers_july']['p5b']['S3'] for s in (2026, 7, 42)]
P5B_WORSE = _p5b['pass_mark']['largest_rise_points']
assert not _p5b['passed'] and (min(TOP1_P5B), max(TOP1_P5B), P5B_WORSE) == (12.22, 12.27, 1.086)
_rh = _load('receiver_history_report')
TOP1_RH = [r['candidate']['july']['top_1_pct'] for r in _rh['runs']]
RH_WORSE = max(g['change_pp'] for r in _rh['runs'] for g in r['distribution_gaps'])
assert not _rh['adopt'] and (f'{min(TOP1_RH):.2f}', f'{max(TOP1_RH):.2f}', f'{RH_WORSE:.2f}') == ('14.90', '15.01', '2.04')

# Saudi and US holiday dates tested (H1): five Saudi working days inside the Eid al-Adha closure and three US holidays.
H1_DATES = len(_h1['SA']['test_days']) + len(_h1['US']['test_days'])
_jul4 = [d for d in _h1['US']['test_days'] if d['local_day'] == '2023-07-04'][0]
assert (H1_DATES, _jul4['ratio'], _jul4['control_ratio']) == (8, 0.561, 0.57)
IMPACT_NOT_SCAM = IMPACT['flagged_july_payments'] - IMPACT['scam_payments_flagged']
assert IMPACT_NOT_SCAM == 1907

# Exploratory recovery follow-up. Volumes, routes and beneficiary banks are supplied inputs.
_occupancy = _load('recovery_pair_occupancy')
PAIR_FORECAST = _occupancy['source_projections']['July']
RECEIVER_LINK_FORECAST = _occupancy['source_receiver_link_projections']['July']
CURRENCY_SWITCH = _load('recovery_followup_currency')['July']['log_loss']
COVERED_FOLLOWUP = _load('recovery_followup_covered')
COVERED_AFTER = COVERED_FOLLOWUP['earlier information and first route']
COVERED_BEFORE = COVERED_FOLLOWUP['earlier endpoint information']
RECEIVER_RANKING = _load('recovery_followup_receivers')['July']['all']
NEW_TO_BANK_PCT = 100 * RECEIVER_RANKING['receiver_absent_from_bank_history'] / RECEIVER_RANKING['payments']
GOOD_TOULMIN = ('Good, I. J., & Toulmin, G. H. (1956). The number of new species, and the increase in population coverage, '
                'when a sample is increased. Biometrika, 43(1–2), 45–63. https://doi.org/10.1093/biomet/43.1-2.45')
assert (PAIR_FORECAST['estimated_new_pairs'], PAIR_FORECAST['actual_new_pairs'],
        RECEIVER_LINK_FORECAST['estimated_new_pairs'], RECEIVER_LINK_FORECAST['actual_new_pairs']) == (95956, 95890, 634147, 633762)
assert (f"{COVERED_BEFORE['auc_july']:.3f}", f"{COVERED_AFTER['auc_july']:.3f}", f'{NEW_TO_BANK_PCT:.2f}',
        f"{CURRENCY_SWITCH['country and bank count']:.4f}", f"{CURRENCY_SWITCH['country and route composition']:.4f}") == (
            '0.831', '0.843', '22.76', '0.2308', '0.2293')
