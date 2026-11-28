"""Numbers of the seven further dashboard pages, read from the aggregate data of each group (dashboard/<group>/data).
The code of each block is the numbers section of the version 3 page build, unchanged, with its checks (assert). No raw payment data is read."""
from pathlib import Path
from types import SimpleNamespace
import csv, json, math, statistics
from layout import share, width

def parties(DASH):
    D = DASH / 'parties' / 'data'
    N = {k: v['value'] for k, v in json.loads((D / 'parties_numbers.json').read_text()).items() if k != 'what'}     # copied by script from the saved summary of the account profiles notebook
    SENDER, RECEIVER = 'ORDERING', 'BENEFICIARY'                        # the two roles as the notebook names them
    same = {(r['role'], r['attribute']): r for r in N['what_stays_the_same']}
    july = {(r['role'], r['attribute']): r for r in N['july_from_history']}
    ways = {(r['role'], r['model']): r for r in N['country_in_july_three_ways']}
    form = {(r['role'], r['account_form']): r for r in N['bank_by_form_of_account_number']}

    n_type = same[SENDER, 'type']['eligible_keys'] + same[RECEIVER, 'type']['eligible_keys']
    n_country = same[SENDER, 'country']['eligible_keys'] + same[RECEIVER, 'country']['eligible_keys']
    for role in (SENDER, RECEIVER):
        assert same[role, 'type']['conflicting_keys'] == same[role, 'country']['conflicting_keys'] == 0, 'an account changes its customer type or its country'
        assert july[role, 'type']['contradictions'] == july[role, 'country']['contradictions'] == 0
    text_sender, text_receiver = same[SENDER, 'details']['stable_key_percent'], same[RECEIVER, 'details']['stable_key_percent']
    r_account, r_bank, r_bank_country = (ways[RECEIVER, m] for m in ('Earlier role/account country', 'Earlier bank-specific majority', 'Earlier bank-country majority'))
    s_account, s_bank, s_bank_country = (ways[SENDER, m] for m in ('Earlier role/account country', 'Earlier bank-specific majority', 'Earlier bank-country majority'))
    assert r_account['matches'] == r_account['eligible'] == r_bank['eligible'] == r_bank_country['eligible'], 'the three ways are not compared on the same July records'
    assert s_account['matches'] == s_bank['matches'] == s_bank_country['matches'] == s_account['eligible']
    changed = same[RECEIVER, 'bank']['conflicting_keys']; n_receiver = same[RECEIVER, 'bank']['eligible_keys']; n_sender = same[SENDER, 'bank']['eligible_keys']
    assert same[SENDER, 'bank']['conflicting_keys'] == 0 and 8.5 < n_receiver / changed < 9.5, 'the wording "one receiver account in nine" no longer fits'
    IBAN, OTHER_FORM = 'IBAN-shaped identifier', 'Other identifier'
    assert form[RECEIVER, OTHER_FORM]['bank_conflicting_keys'] == changed and form[RECEIVER, IBAN]['bank_conflicting_keys'] == 0
    assert form[RECEIVER, IBAN]['repeated_keys'] + form[RECEIVER, OTHER_FORM]['repeated_keys'] == n_receiver
    bank_july = july[RECEIVER, 'bank']; assert july[SENDER, 'bank']['contradictions'] == 0
    cover = lambda role, attribute: july[role, attribute]['coverage_percent_of_all_July']
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

def party_details(DASH):
    D = DASH / 'party_details' / 'data'
    N = json.loads((D / 'party_numbers.json').read_text())                 # totals taken from the saved evidence of the two party text notebooks
    R = json.loads((D / 'receiver_country_followup.json').read_text())    # written by the party text notebook, follow-up on the receiver's country

    s_scope, s_match = N['sender']['texts_with_one_country'], N['sender']['country_equals_bank_country']
    r_scope, r_match = N['receiver']['texts_with_one_country'], N['receiver']['country_equals_bank_country']
    assert s_scope == s_match, 'a sender text names another country than the country of its bank'
    assert r_scope == R['eligible_records'] and r_match == R['tag_equals_own_bank_country'], 'the two evidence files disagree on the receiver scope'
    chance = R['chance_own_bank_percent']; r_sender_bank = R['tag_equals_sender_bank_country']; chance_sender = R['chance_sender_bank_percent']
    link, link_july, link_shuffled = (R['correlation'][k] for k in ('all', 'july', 'after_shuffling'))
    activity = {row['records of the receiver account']: row['correlation'] for row in R['by_account_activity']}
    assert list(activity) == ['1', '2 to 5', '6 to 50', '51 or more']
    accounts = next(row for row in R['agreement_by_left_side'] if row['left side'] == 'Receiver account')
    assert accounts['groups with two tags or more'] == 0, 'a receiver account names two countries'
    names, addresses = N['name_blocks'], N['address_blocks']
    for b in (names, addresses):
        assert b['fit_cut_33'] == b['checked'] and b['fit_cut_33_july'] == b['checked_july'], 'the cut after 33 does not fit every checked block'
    misses = [names['checked'] - names[f'fit_cut_{c}'] for c in (32, 34, 35)]

    COUNTRY = {'US': 'United States', 'SG': 'Singapore', 'NL': 'Netherlands', 'LU': 'Luxembourg', 'JP': 'Japan', 'IT': 'Italy', 'IM': 'Isle of Man', 'HK': 'Hong Kong',
               'GB': 'United Kingdom', 'FR': 'France', 'FI': 'Finland', 'DE': 'Germany', 'CN': 'China', 'CH': 'Switzerland', 'BE': 'Belgium', 'AU': 'Australia',
               'BR': 'Brazil', 'ET': 'Ethiopia', 'ID': 'Indonesia', 'IN': 'India', 'KP': 'North Korea', 'KR': 'South Korea', 'MX': 'Mexico', 'PK': 'Pakistan',
               'UA': 'Ukraine', 'VN': 'Vietnam'}
    partner = {row['bank_country']: row for row in N['partners_16_largest_bank_countries']}
    ladder = [row for row in R['largest_bank_countries'] if row['bank_country'] in partner]          # the 16 largest bank countries, already in order from Z to A
    assert len(ladder) == 16 and [r['bank_country'] for r in ladder] == sorted(partner, reverse=True)
    assert all(partner[r['bank_country']]['most_common'] == r['most_common_tag'] for r in ladder)
    assert [r['most_common_tag'] for r in ladder] == sorted(r['most_common_tag'] for r in ladder), 'the most common receiver countries do not run from A to Z'
    assert (ladder[0]['bank_country'], ladder[0]['most_common_tag'], ladder[-1]['bank_country'], ladder[-1]['most_common_tag']) == ('US', 'BR', 'AU', 'VN')
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

def time(DASH):
    D = DASH / 'time' / 'data'
    RAW = json.loads((D / 'time_numbers.json').read_text())             # copied by script from the saved outputs of the arrival timing notebook
    N = {k: v['value'] for k, v in RAW.items() if isinstance(v, dict)}
    L = {r['metric']: r for r in csv.DictReader((D / 'results_ledger_time.csv').open(encoding='utf-8'))}     # the two Time rows of the results table of the final notebook
    assert RAW['local_time_zones_verified'] is False                    # the R013 notebook did not check time zones; version 5 takes that check from final_round_numbers

    DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


    def weekdays(period):
        """Payments per day of each weekday, with the average weekend day of the same period as 1."""
        per_day = {r['weekday']: r['payments_per_day'] for r in N['payments_per_day_by_weekday'] if r['period'] == period}
        weekend = (per_day['Saturday'] + per_day['Sunday']) / 2
        return [per_day[d] / weekend for d in DAYS]


    before, july = weekdays('Earlier'), weekdays('July')
    W = N['weekday_against_weekend']
    assert abs(sum(before[:5]) / 5 - W['before_july']) < 1e-6 and abs(sum(july[:5]) / 5 - W['july']) < 1e-6, 'the table by weekday and the ratio of the notebook disagree'
    july_weeks = [w['ratio'] for w in W['by_week'] if w['period'] == 'July']; assert len(july_weeks) == 4
    H = N['noon_against_midnight']; hours = N['payments_per_hour']
    assert H['noon_hours_utc'] == [12, 13, 14, 15, 16, 17] and H['midnight_hours_utc'] == [0, 1, 2, 3, 4, 5], 'the wording of the two windows no longer fits'
    noon = lambda key: sum(h[key] for h in hours if 12 <= h['hour_utc'] <= 17) / sum(h[key] for h in hours if h['hour_utc'] <= 5)
    assert abs(noon('july_per_hour') - H['july']) < 1e-3 and abs(noon('before_july_per_hour') - H['before_july']) < 1e-3
    noon_weeks = [w['ratio'] for w in H['by_week'] if w['period'] == 'July']; assert len(noon_weeks) == 4
    share_of_day = lambda key: [100 * h[key] / sum(x[key] for x in hours) for h in hours]
    week_pattern = N['whole_week_pattern_july_distance_points']
    G = N['sender_country_groups']; assert G['groups'] == G['closer_to_own_pattern'] == 97
    C = N['country_patterns_july_distance_points']; n_countries_july = RAW['country_patterns_july_distance_points']['july_payments']
    assert RAW['country_patterns_july_distance_points']['reference_country'] == 'US'
    weeks = N['weeks']; assert len(weeks['before_july']) == 8 and len(weeks['july']) == 4
    explained, explained_one = 100 * float(L['Country hourly-profile R²']['value']), 100 * float(L['Country hourly-profile R²']['baseline'])
    cells_of_day_check = int(float(L['Country hourly-profile R²']['population']))        # one cell for each sender country and hour of the day
    assert cells_of_day_check % 24 == 0, 'the check on the hours of the day no longer has 24 cells for each country'
    countries_of_day_check = cells_of_day_check // 24
    assert 'country totals supplied' in L['Country hourly-profile R²']['conditions'], 'the check on the hours of the day no longer uses the July totals'

    COUNTRY = {'US': 'United States', 'CH': 'Switzerland', 'GB': 'United Kingdom', 'FR': 'France', 'DE': 'Germany', 'SG': 'Singapore', 'CN': 'China', 'IT': 'Italy',
               'BE': 'Belgium', 'LU': 'Luxembourg'}
    moves = N['moves_of_the_ten_largest_sender_countries']; us = moves[0]
    assert us['sender_country'] == 'US' and us['move_in_hours_of_the_week'] == 0
    earlier = {}                                                        # hours earlier than the United States -> countries
    for m in moves[1:]:
        hours_earlier = 168 - m['move_in_hours_of_the_week']
        # the busiest six hours of the country, chosen before July, start that many hours before those of the United States
        assert (us['busiest_six_hours_start_utc_before_july'] - m['busiest_six_hours_start_utc_before_july']) % 24 == hours_earlier % 24 and hours_earlier < 24
        earlier.setdefault(hours_earlier, []).append(COUNTRY[m['sender_country']])
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

def institutions(DASH):
    D = DASH / 'institutions' / 'data'
    N = {k: v['value'] for k, v in json.loads((D / 'institution_numbers.json').read_text()).items()}     # numbers of the notebook on the missing customer bank, each with its sentence
    L = {r['metric']: r for r in csv.DictReader((D / 'results_ledger_institutions.csv').open())}          # the two rows of the results table of the final notebook
    CUR = json.loads((D / 'currency_of_payments_without_sender_bank.json').read_text())['sender_bank_missing']['value']     # from the notebook on the currency of a payment
    july_s, july_r = 100 * float(L['Sender-bank omission share']['value']), 100 * float(L['Receiver-bank omission share']['value'])
    before_s, before_r = 100 * float(L['Sender-bank omission share']['baseline']), 100 * float(L['Receiver-bank omission share']['baseline'])
    assert [round(july_s, 2), round(july_r, 2)] == N['july_missing_percent_sender_receiver'], 'the notebook and the results table disagree on July'
    assert [round(before_s, 2), round(before_r, 2)] == N['missing_percent_sender_receiver'], 'the notebook and the results table disagree on the share before July'
    miss_s, miss_r = N['missing_percent_sender_receiver']
    assert 4.5 < miss_s < 5.5 and 4.5 < miss_r < 5.5, 'the wording "1 in 20" no longer fits'
    both, independent = N['both_missing_percent_actual_and_if_independent']
    TESTED = N['sender_banks_tested_and_all']
    assert TESTED['tested'] == N['spread_between_sender_banks']['banks'] and TESTED['tested'] + TESTED['not_tested'] == TESTED['all'], 'the count of sender banks compared does not add up'
    assert round(100 * TESTED['payments_in_tested_banks'] / TESTED['payments'], 1) == TESTED['percent_of_payments'], 'the share of payments in the banks compared does not fit'
    labels = N['labels']; scam = [r for r in labels if 'scam' in r[0].lower()]
    n_scam = sum(r[1] for r in scam); assert sum(r[3] for r in scam) == 0 and n_scam == 4070
    plain = labels[0]; assert plain[0] == 'No anomaly label' and plain[1] == N['payments_without_label'] and plain[2] == CUR['payments']
    romance = next(r for r in labels if r[0] == 'Romance scam'); assert romance[2] == romance[3] == 0
    expected_scam = round(n_scam * plain[3] / plain[1])                 # scam payments that would miss the receiver's bank at the share of payments without a label
    spread = N['spread_between_sender_banks']
    assert N['july_scam_exception'] == 0



    def paired_rows(p, x, top, pitch, rows, label_w, right, ceiling, ticks, rule=None):
        """Rows with two bars each (sender's end, receiver's end) on a shared scale in percent. rows: (name, sender value, receiver value, words after each bar, words for a zero)."""
        left = x + label_w; X = lambda v: left + (right - left) * v / ceiling
        bottom = top + pitch * len(rows)
        for v in ticks:
            p.line(X(v), top - 4, X(v), bottom); p.text(X(v), bottom + 15, f'{v}%', 11, M, anchor='middle')
        if rule is not None:
            p.line(X(rule), top - 4, X(rule), bottom, RULES, 1.6, [5, 4])
        for i, (name, a, b, after, zero) in enumerate(rows):
            y = top + pitch * i + pitch / 2
            p.text(x, y + 4, name, 12.5, INK, True, fit=label_w - 8)
            for k, (v, col) in enumerate(((a, FILE), (b, LIGHT))):
                by = y - 12 + k * 13
                if v == 0:
                    p.box(left, by, 2.5, 11, RULES); p.text(left + 8, by + 10, zero[k], 11.5, RULES, True)
                else:
                    p.box(left, by, X(v) - left, 11, col, 2)
                    end = p.text(max(X(v), X(rule) if rule is not None else 0) + 7, by + 10, f'{v:.2f}%', 11.5, INK, True)
                    if after: p.text(end + 6, by + 10, after[k], 11, M)
        return bottom
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

def amounts(DASH):
    D = DASH / 'amounts' / 'data'
    def rows(name):
        with (D / name).open(encoding='utf-8') as f:
            return list(csv.DictReader(f))


    N = {k: v['value'] for k, v in json.loads((D / 'amount_rule_numbers.json').read_text()).items()}
    groups = rows('amount_groups.csv')
    cells = [r for r in groups if r['family'] == 'Country and types']                  # July groups of sender country and customer types: actual and from the recovered rules
    assert len(cells) > 100
    TYPES = [('Sender individual; receiver individual', 'Individual to individual'), ('Sender individual; receiver business', 'Individual to business'),
             ('Sender business; receiver individual', 'Business to individual'), ('Sender business; receiver business', 'Business to business')]
    by_country = {}
    for r in cells:
        country, kind = r['group'].split(' | ', 1)
        by_country.setdefault(country, {})[kind] = (float(r['real_median_usd']), float(r['generated_median_usd']))
    full = [v for v in by_country.values() if len(v) == 4]                              # sender countries that have all four groups
    base = TYPES[0][0]
    ratios = [(name, statistics.median(v[key][0] / v[base][0] for v in full), statistics.median(v[key][1] / v[base][1] for v in full)) for key, name in TYPES]
    assert ratios[0][1] == ratios[0][2] == 1 and N['business_factor'] == 7.41 and abs(ratios[3][1] - 55.5) < 0.1, 'the wording "7.4 times" or "55 times" no longer fits'
    shape = {r['check']: r for r in rows('amount_shape.csv')}
    coverage = {r['reason']: int(r['payments']) for r in rows('amount_coverage.csv')}
    n_cohort, n_unlabelled = coverage['Full conditional cohort'], coverage['Unlabelled July population']
    ledger = [r for r in rows('results_ledger.csv') if r['group'] == 'Amounts' and r['metric'] == 'Log-amount R²']
    assert len(ledger) == 1
    explained, types_alone = 100 * float(ledger[0]['value']), 100 * float(ledger[0]['baseline'])
    differences = sorted(abs(float(r['median_relative_error'])) for r in cells)
    within_25 = sum(d <= 0.25 for d in differences)
    lo_c, hi_c = N['country_typical_usd_min_max']; lo_e, hi_e = N['euro_countries_typical_usd_min_max']
    july_8, expected_8 = N['within_8_times_july_and_expected_percent']
    stable = N['countries_within_25_percent_in_july']
    july_sender, july_receiver = N['business_factor_july_sender_receiver']
    countries = json.loads((D / 'sender_country_levels.json').read_text())          # typical amount between two individuals, for every sender country (whole file)
    levels = countries['all_countries_typical_usd']; euro = countries['euro_countries']
    assert (round(min(levels)), round(max(levels)), len(levels)) == (lo_c, hi_c, N['sender_countries']), 'the country levels differ from the numbers copied from the notebook'
    assert (round(min(e['typical_usd'] for e in euro)), round(max(e['typical_usd'] for e in euro))) == (lo_e, hi_e)
    round_usd = shape['One significant digit, USD >= 100']; round_other = shape['One significant digit, non-USD >= 100']
    accident = N['round_by_accident_percent']
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

def scams(DASH):
    D = DASH / 'scams' / 'data'
    N = {k: v['value'] for k, v in json.loads((D / 'scam_numbers.json').read_text()).items()}
    S = json.loads((D / 'romance_series.json').read_text())           # written by the notebook on duplicate payments and romance scam series
    SENDERS = json.loads((D / 'senders_by_label.json').read_text())   # payments by label, kind of sender and period, counted over the whole file
    TYPES = json.loads((D / 'customer_types_by_label.json').read_text())   # payments by label and by kind of sender and receiver (see its "status")

    labels = N['labels_whole_file']
    SCAMS = ('Romance scam', 'CEO scam', 'Account replacement scam')
    CODE = {'ROMANCE_SCAM': 'Romance scam', 'CEO_SCAM': 'CEO scam', 'ACCOUNT_REPLACEMENT_SCAM': 'Account replacement scam', 'DUPLICATE_PAYMENT': 'Duplicate payment',
            'FAT_FINGER_MISTAKE': 'Typing mistake', 'CUSTOMER_RECALL': 'Customer recall', '': 'No anomaly label'}
    senders = {name: [0, 0] for name in CODE.values()}                 # name -> [sent by an individual, all], whole file
    for code, business, july, n in SENDERS['sender_by_label']:
        senders[CODE[code]][1] += n
        if not business: senders[CODE[code]][0] += n
    assert all(senders[k][1] == labels[k] for k in labels), 'the two notebooks count the labels differently'
    assert sum(v[1] for v in senders.values()) == 10_000_000
    n_scam = sum(labels[k] for k in SCAMS)

    types = {r[0]: r[1:] for r in TYPES['rows']}                       # name -> [payments, ind to ind, ind to bus, bus to ind, bus to bus]
    for name, (n, ii, ib, bi, bb) in types.items():                    # the count of customer types must agree with the notebook's sender counts
        assert n == ii + ib + bi + bb == senders[name][1] and ii + ib == senders[name][0], f'customer types of {name} do not agree with the sender counts'
    scam_to_business = sum(types[k][2] + types[k][4] for k in SCAMS)
    plain_to_business = types['No anomaly label'][2] + types['No anomaly label'][4]
    fixed_senders = labels['Romance scam'] + labels['CEO scam']
    assert types['Romance scam'][3] + types['Romance scam'][4] == 0 and types['CEO scam'][1] + types['CEO scam'][2] == 0

    pool = N['pool_july']; pool_hit, pool_scams, pool_share = N['pool_scam_payments_july']
    assert pool_scams == sum(n for name, n, _ in pool if name in SCAMS) and pool_hit == sum(h for name, _, h in pool if name in SCAMS)
    assert f'{100 * pool_hit / pool_scams:.1f}' == f'{pool_share}'
    no_label = next(r for r in pool if r[0] == 'No anomaly label'); no_label_share = 100 * no_label[2] / no_label[1]
    pool_marked, pool_precision, scam_rate = N['pool_precision_july']
    accounts_all, _, _, _, accounts_shared = N['pool_accounts_whole_file']
    series_found, series_labelled, series_others = N['series_july']
    arrive_found, _, _ = N['series_as_payments_arrive']
    series_before, _ = N['series_before_july']
    against = {int(k): v for k, v in S['against_expected'].items()}
    assert (f'{S["growth"]:.2f}', f'{against[1]:.2f}', f'{against[3]:.2f}', f'{against[8]:.1f}') == ('1.50', '0.44', '1.18', '8.0')
    (_, simple_found, simple_marked), _, (_, full_found, full_marked) = S['series_steps']     # the rule in steps: found and marked in July
    assert simple_found == full_found == series_found and full_marked == series_found + series_others
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

def payment_errors(DASH):
    D = DASH / 'payment_errors' / 'data'
    N = {k: v['value'] for k, v in json.loads((D / 'error_numbers.json').read_text()).items()}
    C = json.loads((D / 'duplicate_rule_steps.json').read_text())     # written by the notebook on duplicate payments and romance scam series
    T = json.loads((D / 'typing_mistakes.json').read_text())          # written by the notebook on typing mistakes

    labels = N['labels_whole_file']
    n_groups, n_copies, per_original = N['copies_before_july']
    assert sum(per_original.values()) == n_groups and sum(int(k) * v for k, v in per_original.items()) == n_copies
    assert sorted(per_original) == ['1', '2', '3', '4'], 'the wording "one to four times" no longer fits'
    copy_typical, copy_last, _ = N['copy_minutes']; assert copy_last < 120, 'the wording "within two hours" no longer fits'
    copies_found, copies_labelled, copies_others = N['copies_july']
    copies_arrive, _, _ = N['copies_as_payments_arrive']
    copy_steps = [(found, marked) for _, found, marked in C['copy_steps']]
    assert all(f == copies_found for f, _ in copy_steps) and copy_steps[2][1] == copies_found + copies_others
    moves = [('Divided by 100', T['weights']['-2']), ('Multiplied by 10', T['weights']['1']), ('Multiplied by 100', T['weights']['2']),
             ('Multiplied by 1,000', T['weights']['3']), ('Multiplied by 10,000', T['weights']['4'])]
    assert abs(sum(v for _, v in moves) - 1) < 0.001, 'the five moves do not carry all typing mistakes'
    whole_typo, whole_ord, whole_pred = N['typing_whole_usd']; limit_found, limit_precision = N['typing_limit_1000']
    assert (f'{100 * T["whole_typo"]:.1f}', f'{100 * T["whole_ord"]:.1f}', f'{100 * T["whole_pred"]:.1f}') == (f'{whole_typo}', f'{whole_ord}', f'{whole_pred}')
    mark_1000 = next(m for m in T['marks'] if m[0] == '1,000 times')
    assert (f'{100 * mark_1000[1]:.1f}', f'{100 * mark_1000[3]:.1f}') == (f'{limit_found}', f'{limit_precision}')
    gap = 100 * T['gap']; typical_times = T['typical_times']
    return SimpleNamespace(**{k: v for k, v in locals().items() if not k.startswith("_")})

