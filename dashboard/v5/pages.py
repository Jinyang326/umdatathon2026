"""Version 4 of five dashboard pages: Overview, Routing, Currency, Amounts I, Duration. Every number is read from the aggregate files
in ../<group>/data/ and ./data/ (two chart tables re-created by running notebook cells R006:6 and R018:10 unchanged; the rival test summary).
Build every page with build_dashboards.py -> out/*.pdf, *.png, *.svg (one set per page and per chart) and the merged 11-page PDF
(the Overview page is built but not merged)."""
from pathlib import Path
import csv, json, math
from layout_v4 import *
import layout_v4 as LV
import final_round_numbers as FR        # version 5: results of the final-round tests (28 November 2026)

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
if (HERE.parent / 'layout.py').is_file():          # in the repository: dashboard/v4, beside the other dashboard folders
    SRC = SRC2 = HERE.parent; EXTRA = HERE / 'data'
    RIVAL, GEN = REPO / 'outputs/rival_tests_and_column_sweep/summary.json', REPO / 'outputs/generation_v4'
else:                                             # the working copy used while drafting
    SRC = HERE.parent / 'src'; SRC2 = HERE.parent / 'src2' / 'dashboard'; EXTRA = HERE / 'extra'
    RIVAL, GEN = EXTRA / 'rival_summary.json', EXTRA / 'generation_v4'
OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
FILE_SRC = 'Data: provided file of 10,000,000 fictitious payments, 30 Apr to 31 Jul 2023.'

def rows(path):
    with open(path, encoding='utf-8') as f: return list(csv.DictReader(f))
def j(path, drop=('what',)):
    return {k: v['value'] if isinstance(v, dict) and 'value' in v else v for k, v in json.loads(Path(path).read_text()).items() if k not in drop}
def axis_y(p, left, right, Y, ticks, fmt):
    for t in ticks: p.line(left, Y(t), right, Y(t), RULE, 1); text(p, left - 8, Y(t) + 4, fmt(t), 11, GREY_T, anchor='end')

# ================================================================ numbers
R = j(SRC / 'routing/data/routing_numbers.json')
groups = R['groupings']; pair = groups[-1]; assert pair['groups_with_both_types'] == 0
JT = R['july_test']; assert JT['right'] == JT['on_a_pair_seen_before_july']
cover = 100 * JT['on_a_pair_seen_before_july'] / JT['payments_three_banks_or_more']
types = {t['type']: t['payments'] for t in R['payment_types_whole_file']}
indirect_share = 100 * types['Indirect'] / (types['Indirect'] + types['Covered'])
HP = R['hidden_part']; chance = HP['chance_at_each_place_before_july']; fixed = 100 * HP['one_share_for_every_payment_before_july']
by_banks = [r for r in R['hidden_part_by_number_of_banks_july'] if r['july_payments'] >= 1000]; assert [r['banks'] for r in by_banks] == list(range(2, 10))
hp_actual = [100 * r['with_hidden_part'] / r['july_payments'] for r in by_banks]; hp_rule = [100 * (1 - (1 - chance) ** (r['banks'] - 1)) for r in by_banks]
assert max(abs(a - b) for a, b in zip(hp_actual, hp_rule)) < 1

C = j(SRC / 'currency/data/currency_numbers.json')
LED = {r['metric']: r for r in rows(SRC / 'currency/data/results_ledger_currency.csv')}
conv = LED['Conversion-count accuracy']; conv_right, conv_all = int(float(conv['numerator'])), int(conv['denominator'])
conv_share = 100 * conv_right / conv_all; conv_guess = 100 * float(conv['baseline'])
expl = C['simpler_explanations_right_percent']; miss = C['sender_bank_missing']; shares = C['currency_of_payment_percent']
HAB = json.loads((EXTRA / 'r018_chart_numbers.json').read_text()); assert round(HAB['correlation'], 2) == C['july_country_habit'][1] and HAB['countries'] == C['july_country_habit'][0]

AM = j(SRC2 / 'amounts/data/amount_rule_numbers.json')
import numbers_more as _NM; AMN = _NM.amounts(SRC2)                 # July groups of sender country and customer types against the rule (audit, 28 November)
ALED = {r['metric']: r for r in rows(SRC2 / 'amounts/data/results_ledger.csv')}
am_r2 = 100 * float(ALED['Log-amount R²']['value']); am_types = 100 * float(ALED['Log-amount R²']['baseline'])
am_level = 35.2                                     # R006 cell 12 (asserted there): the expected amount learned before July explains 35.2% of July amounts; 38.3% with the sender's bank
assert round(am_r2, 1) == 38.3 and round(am_types, 1) == 21.8
bf = AM['business_factor']; bf_july = AM['business_factor_july_sender_receiver']; lo_usd, hi_usd = AM['country_typical_usd_min_max']
BELL = json.loads((EXTRA / 'r006_chart_numbers.json').read_text()); sd = BELL['sd_log10']; assert round(sd, 2) == 0.90
within8 = 100 * BELL['within_one_sd']; jul_in, jul_pred = AM['within_8_times_july_and_expected_percent']
LV_ = json.loads((SRC2 / 'amounts/data/sender_country_levels.json').read_text()); euro = LV_['euro_countries']; all_usd = LV_['all_countries_typical_usd']
assert len(euro) == 23 and round(min(e['typical_usd'] for e in euro)) == 54 and round(max(e['typical_usd'] for e in euro)) == 3075

D = SRC / 'duration/data'
fair = rows(D / 'r015_fair_comparison.csv')
def pick(cohort, model): return next(r for r in fair if r['cohort'] == cohort and r['model'] == model)
ALL = 'All lengths July, known banks and count reference'; TWO = 'Two-bank July, common records'; PAIRS = 'Two-bank July, known pairs'
cnt, bsum = pick(ALL, 'Bank count only'), pick(ALL, 'Estimated bank sum with length correction')
first_only, last_only = pick(TWO, 'First bank only'), pick(TWO, 'Last bank only'); with_pair = pick(PAIRS, 'Bank sum plus pair residual')
nums = json.loads((D / 'r015_rule_numbers.json').read_text()); bins = rows(D / 'graph_02_bank_time_groups.csv')
r2 = lambda r: 100 * float(r['r_squared']); w30 = lambda r: float(r['within_30_seconds_percent'])
n_july = int(bsum['records']); n_avail = int(bsum['available_july_records'])
fast_s, slow_m = nums['typical_fast_bank_seconds'], nums['typical_slow_bank_seconds'] / 60
pair_pct = nums['pairs_with_delay_percent']; pair_med_m = nums['pair_delay_seconds_min_median_max'][1] / 60
RIV = json.loads(RIVAL.read_text())['duration']
two_slow = next(g for g in RIV['groups'] if g['July payments'] == 'Two or more slow banks')
riv_all = next(g for g in RIV['groups'] if g['July payments'].startswith('All'))
assert abs(riv_all['explained by the sum (%)'] - r2(bsum)) < 0.01

OV = {r['metric']: r for r in rows(SRC2 / 'overview/data/results_ledger.csv')}
PN = j(SRC2 / 'overview/data/page_numbers.json')

# ================================================================ ROUTING
NEW_PAIRS = {'reverse_flagged': 182, 'reverse_right': 2}      # R003, section on new pairs (July row of its table): copying the reverse direction
NAMES = ['First bank alone', 'Last bank alone', 'First and second bank', "The two customers' own banks", 'First and last bank']
def r_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  Only the first and last bank together never mix types',
                   'Share of groups with one type only. Routes of three banks or more, whole file.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule'), (BLUE, 'Actual'), (SOFT, 'Baseline: type drawn at random')])
    gs = [(nm, [100 * (1 - g['groups_with_both_types'] / g['groups_with_two_payments_or_more']), 100 * (1 - g['expected_if_random'] / g['groups_with_two_payments_or_more'])],
           'the rule' if nm == NAMES[-1] else f"{g['groups_with_two_payments_or_more']:,} groups", (ORANGE, SOFT) if nm == NAMES[-1] else None) for nm, g in zip(NAMES, groups)]
    pair_bars(p, x, y + 30, w - 36, gs, (BLUE, SOFT), pitch=50, bar=11, fmt=lambda v: '100%' if v == 100 else f'{v:.1f}%')
    caption(p, x0, y0, w, h, 'Every other grouping leaves groups with **both types**.', 1)

def r_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "02  In July, the pair's earlier type is correct every time",
                   f"{JT['on_a_pair_seen_before_july']:,} July payments on a pair seen before July: share typed correctly.")
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Baseline (simpler rule)')])
    yy = hbars(p, x, y + 34, w - 36, [("The pair's type before July", 100, '100%', ORANGE),
                                       ('Always "Indirect"', JT['always_indirect_percent'], f"{JT['always_indirect_percent']}%", SOFT, f"finds 0 of {JT['covered_payments_found']:,} Covered")],
               pitch=78, bar=30)
    yy += 34; text(p, x, yy, 'JULY PAYMENTS THE RULE CAN ANSWER', 10.5, GREY_T, True); yy += 12
    track = w - 36; seen = track * cover / 100
    p.box(x, yy, seen, 32, BLUE); p.box(x + seen, yy, track - seen, 32, SOFT)
    text(p, x + seen / 2, yy + 20.5, f'{cover:.1f}%  pair seen before July', 12, WHITE, True, 'middle')
    text(p, x + seen + (track - seen) / 2, yy + 20.5, f'{100 - cover:.1f}%', 11, NAVY, True, 'middle')
    caption(p, x0, y0, w, h, f"Of {JT['payments_three_banks_or_more']:,} July payments with three banks or more.", 1)

def r_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  A hidden part appears with a 5% chance at each place between two banks',
                   'Share of July routes with a hidden part, by number of banks on the route.', 1)
    legend(p, x, y + 12, [(BLUE, 'Actual'), (ORANGE, 'Rule: 5% at each place'), (SOFT, 'One fixed share')], 11.5)
    left, right, top, bottom = x + 34, x0 + w - 22, y + 34, y0 + h - 66
    X = lambda i: left + 12 + (right - left - 24) * i / (len(by_banks) - 1); Y = lambda v: bottom - (bottom - top) * v / 40
    axis_y(p, left, right, Y, (0, 10, 20, 30, 40), lambda t: f'{t}%')
    p.line(left, Y(fixed), right, Y(fixed), SOFT, 2, [5, 4]); text(p, right, Y(fixed) + 15, f'{fixed:.1f}% for every payment', 11, GREY_T, anchor='end')
    p.poly([(X(i), Y(v)) for i, v in enumerate(hp_rule)], ORANGE, 2.5)
    for i, (r, v) in enumerate(zip(by_banks, hp_actual)):
        p.dot(X(i), Y(v), 5, BLUE); text(p, X(i), bottom + 17, str(r['banks']), 11, GREY_T, anchor='middle')
    text(p, X(0) + 10, Y(hp_actual[0]) + 16, f'{hp_actual[0]:.1f}%', 12, NAVY, True, 'start')
    text(p, X(len(hp_actual) - 1), Y(hp_actual[-1]) - 12, f'{hp_actual[-1]:.1f}%', 12, NAVY, True, 'end')
    text(p, (left + right) / 2, bottom + 32, 'Number of banks on the route', 11, GREY_T, anchor='middle')
    err_rule, err_fixed = HP['july_error_points']['repeated_insertion_prediction'], HP['july_error_points']['constant_payment_prediction']
    caption(p, x0, y0, w, h, f'Off by {err_rule:.2f} percentage points on average, against {err_fixed:.1f} for one fixed share.', 1)

page(OUT, 'routing_v4', 'ROUTING',
     'Covered and Indirect routes with at least three visible banks',
     'Every repeated pair of endpoint banks kept the same payment type',
     'For routes with three or more banks, the pair\'s earlier type matched every July payment on a known pair. The route also determined the bank count and continuity flag throughout the file.',
     [('WHEN', 'a route has **three or more banks**; a two-bank route is always Direct'),
      ('THEN', 'the payment has the type that its **first and last bank** always have: Covered or Indirect'),
      ('JULY TEST', f"**{JT['right']:,} of {JT['right']:,} correct** on pairs seen before July"),
      ('BASELINE', f"always \"Indirect\": {JT['always_indirect_percent']}% correct, and no Covered payment found")],
     (['exact', 'holds'], f"{pair['payments_in_them']:,} payments"),
     [('routing_v4_chart_01', r_chart1), ('routing_v4_chart_02', r_chart2), ('routing_v4_chart_03', r_chart3)],
     [('ECONOMIC INTERPRETATION', 'A standing arrangement between two banks would explain why the route type repeats. Serial settlement is common in commercial payments (PMPG, 2026).'),
      ('BANKING PRACTICE', 'Cover payments are typically used when the two banks cannot settle with each other directly (Basel Committee, 2009). '
                           f"In the file, new pairs with an earlier two-bank route between the same banks are Covered **more** often: {FR.NEW_DIRECT}% against {FR.NEW_NO_DIRECT}% in July."),
      ('LIMITS', f"The rule answers {cover:.1f}% of July payments with three or more banks, not new pairs. Copying the reverse direction flags "
                 f"{NEW_PAIRS['reverse_flagged']} new July pairs as Covered; only {NEW_PAIRS['reverse_right']} are. Only the start bank's earlier Covered share ranks new pairs: "
                 f"{FR.NEW_LOW}% Covered below 2%, {FR.NEW_HIGH}% at 15% or more.")],
     '**Pair** = the first and the last bank of a route. **Hidden part** = the mark ... on a route; it is not counted as a bank. '
     f'**Real-world sources:** {FR.BASEL} ; Payments Market Practice Group. (2026, April). Cover payments: Market practice guideline (Version 4.1.1). Swift. https://swift.com/swift_resource/252248')

# ================================================================ CURRENCY
def c_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  Only a change of currency zone gives the recorded number of conversions',
                   f"Share correct, {C['payments_three_banks_or_more']:,} payments with three banks or more, whole file.", 1)
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Rivals (simpler rules)')])
    nm = {'Only the two ends of the route matter': 'Only the two ends of the route', 'Each extra bank adds one conversion': 'One per extra bank',
          'Each country border adds one conversion': 'One per country border', 'Each change of currency zone adds one conversion': 'One per change of currency zone'}
    hbars(p, x, y + 32, w - 36, [(nm[n], v, f'{v}%', ORANGE if n.startswith('Each change') else SOFT) for n, v in expl], pitch=58, bar=20)
    caption(p, x0, y0, w, h, f"July, with home currencies learned before July: **{conv_share:.4f}%** correct; number of banks alone: {conv_guess:.1f}%.", 2)

def c_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "02  The first bank on the route, not the sender's own bank, sets the currency",
                   f"{miss['payments']:,} payments whose route leaves out the sender's bank: share in each bank's home currency.")
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Expected before testing')])
    yy = hbars(p, x, y + 34, w - 36, [('Home currency of the first bank on the route', miss['first_bank_percent'], f"{miss['first_bank_percent']}%", ORANGE),
                                       ("Home currency of the sender's own bank", miss['sender_bank_percent'], f"{miss['sender_bank_percent']}%", SOFT)], pitch=66, bar=24)
    yy += 14; text(p, x, yy, 'ALL PAYMENTS', 10.5, GREY_T, True); yy += 12
    track = w - 36; at = x
    for (n, v), col in zip(shares, (BLUE, SOFT, '#BCC8D8', '#D3DCE7', RULE)):
        ln = track * v / 100; p.box(at, yy, ln, 26, col); at += ln
    text(p, x + track * shares[0][1] / 200, yy + 17.5, f"{shares[0][1]}% in the first bank's home currency", 12, WHITE, True, 'middle')
    caption(p, x0, y0, w, h, f"The rest: euro {shares[1][1]}%, US dollar {shares[2][1]}%, other {round(shares[3][1] + shares[4][1], 1)}%. July: {C['july_home_currency_percent']}%.", 1)

def c_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, f"03  Each country keeps its habit for other currencies: correlation {HAB['correlation']:.2f}",
                   f"Share of payments in another currency, by country of the first bank ({HAB['countries']} countries): before July against July.", 2)
    legend(p, x, y + 12, [(BLUE, 'One country'), (ORANGE, 'The rule: the same share in both periods')], 11.5)
    left, right, top, bottom = x + 34, x0 + w - 24, y + 34, y0 + h - 46
    lim = 30
    X = lambda v: left + (right - left) * v / lim; Y = lambda v: bottom - (bottom - top) * v / lim
    for t in (0, 10, 20, 30):
        p.line(left, Y(t), right, Y(t), RULE, 1); text(p, left - 8, Y(t) + 4, f'{t}%', 11, GREY_T, anchor='end')
        text(p, X(t), bottom + 16, f'{t}%', 11, GREY_T, anchor='middle')
    p.line(X(0), Y(0), X(lim), Y(lim), ORANGE, 2)
    for r in HAB['rows']: p.dot(X(100 * r['before']), Y(100 * r['july']), 3.2, BLUE, WHITE)
    text(p, left + 8, top + 4, 'July', 11, GREY_T, True); text(p, right, bottom + 32, 'Before July', 11, GREY_T, True, 'end')

page(OUT, 'currency_v4', 'CURRENCY',
     'Home currencies at successive banks',
     f'Currency-zone changes predict {conv_share:.4f}% of July conversion counts',
     f'The payment currency matched the first bank\'s home currency in {shares[0][1]}% of cases. Crossing a border inside the euro area added no conversion.',
     [('WHEN', 'the payment passes from one bank to the next'),
      ('THEN', "**one conversion** if the two banks' countries have **different home currencies**, none if they share one"),
      ('JULY TEST', f'**{conv_right:,} of {conv_all:,} correct** ({conv_all - conv_right} wrong)'),
      ('BASELINE', f'the number of banks alone: {conv_guess:.1f}% correct')],
     (['holds'], 'home currencies learned before July'),
     [('currency_v4_chart_01', c_chart1), ('currency_v4_chart_02', c_chart2), ('currency_v4_chart_03', c_chart3)],
     [('ECONOMIC INTERPRETATION', "The euro is legal tender in 21 of the 27 EU member states (ECB, n.d.), so a border inside the euro area needs no conversion. Counting currency-zone changes explains the file's conversions without requiring a conversion at every border."),
      ('BANKING PRACTICE', 'A real bank can pass a foreign currency on unchanged: in the workshop example, the US dollars stay in the United States (UMDAC & Swift, 2026). '
                                              f"The file always converts at a zone change: of {sum(C['country_pairs_always_never_sometimes']):,} country pairs, none converts only sometimes."),
      ('LIMITS', f"Home currencies are worked out from the payments ({C['countries_and_home_currencies'][0]} countries, {C['countries_and_home_currencies'][1]} currencies). "
                 f'Why {100 - shares[0][1]:.1f}% of payments use another currency is only **partly explained**: in July {FR.CUR_SHARE:.1f}% of them pass a bank of a country with that currency, '
                 f'against {FR.CUR_CHANCE:.1f}% by chance.')],
     '**Currency zone** = the countries that share one home currency, such as the euro area. '
     '**Real-world sources:** European Central Bank. (n.d.). Our money. https://ecb.europa.eu/euro/intro/html/index.en.html ; '
     'UMDAC & Swift. (2026, November 17). Preliminary round workshop [Online workshop, recording transcript].')

# ================================================================ AMOUNTS
def a_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, f"01  Customer types and sender country explain {am_level:.1f}%; the sender's bank adds {am_r2 - am_level:.1f} percentage points",
                   'Share of the differences between July amounts explained (log scale), with levels learned before July.')
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Baseline or comparison')])
    hbars(p, x, y + 32, w - 36, [('Customer types alone', am_types, f'{am_types:.1f}%', SOFT),
                                 ("+ the sender's country", am_level, f'{am_level:.1f}%', LIGHT_O),
                                 ("+ the level of the sender's bank", am_r2, f'{am_r2:.1f}%', ORANGE)], pitch=76, bar=30, ceiling=60)
    caption(p, x0, y0, w, h, f"No other column explains more: the receiver's country {AM['receiver_country_explains_percent']}%; payment type, banks, weekday and hour under 0.1% each.", 2)

def a_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '02  A bell curve around the expected amount',
                   f"Payments by distance from their expected amount, log scale ({BELL['payments']:,} payments, whole file).")
    legend(p, x, y + 12, [(BLUE, 'Payments in the file'), (ORANGE, 'Exact bell curve')])
    left, right, top, bottom = x + 6, x0 + w - 18, y + 34, y0 + h - 64
    zs, ns = BELL['z'], BELL['n']; tot = sum(ns)
    e_lo, e_hi = -4.2 * sd, 4.2 * sd
    X = lambda e: left + (right - left) * (e - e_lo) / (e_hi - e_lo)
    dens = [n / tot / 0.2 for n in ns]; top_v = max(dens) * 1.08
    Y = lambda v: bottom - (bottom - top) * v / top_v
    p.line(left, bottom, right, bottom, RULE, 1)
    bw = (right - left) * 0.2 * sd / (e_hi - e_lo)
    for z, d in zip(zs, dens): p.box(X(z * sd) - bw / 2 + 0.8, Y(d), bw - 1.6, bottom - Y(d), BLUE)
    pts = [(X(z * sd), Y(math.exp(-z * z / 2) / math.sqrt(2 * math.pi))) for z in [k / 20 for k in range(-84, 85)]]
    p.poly(pts, ORANGE, 2.5)
    for e, lab in ((-2, '÷100'), (-1, '÷10'), (0, 'expected'), (1, '×10'), (2, '×100')):
        p.line(X(e), bottom, X(e), bottom + 5, GREY_T, 1); text(p, X(e), bottom + 18, lab, 11, GREY_T, anchor='middle')
    caption(p, x0, y0, w, h, f"**{within8:.1f}%** lie within {10 ** sd:.0f} times of the expected amount. In July {jul_in}%, against {jul_pred}% predicted.", 2)

def a_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  The country sets the level, not the currency: the euro countries run from USD 54 to 3,075',
                   'Typical amount between two individuals, by country of the sender\'s bank (US dollars, log scale).')
    legend(p, x, y + 12, [(ORANGE, f"The rule: {len(all_usd)} country levels"), (BLUE, f"{len(euro)} euro countries")])
    left, right = x + 6, x0 + w - 24
    lo, hi = 1, 10000; X = lambda v: left + (right - left) * math.log10(v / lo) / math.log10(hi / lo)
    ya, ye = y + 76, y + 156
    text(p, x, ya - 22, 'All sender countries', 11.5, NAVY, True); text(p, x, ye - 22, 'Countries that use the euro', 11.5, NAVY, True)
    for v in all_usd: p.line(X(v), ya - 9, X(v), ya + 9, ORANGE, 1.4)
    for e in euro: p.dot(X(e['typical_usd']), ye, 5, BLUE)
    p.line(left, ye + 34, right, ye + 34, RULE, 1)
    for v, lab in ((1, '1'), (10, '10'), (100, '100'), (1000, '1,000'), (10000, '10,000')):
        p.line(X(v), ye + 34, X(v), ye + 39, GREY_T, 1); text(p, X(v), ye + 52, lab, 11, GREY_T, anchor='middle')
    emin = min(euro, key=lambda e: e['typical_usd']); emax = max(euro, key=lambda e: e['typical_usd'])
    text(p, X(emin['typical_usd']), ye - 12, f"{emin['typical_usd']:.0f}", 11.5, NAVY, True, 'middle')
    text(p, X(emax['typical_usd']), ye - 12, f"{emax['country']} {emax['typical_usd']:,.0f}", 11.5, NAVY, True, 'end')
    caption(p, x0, y0, w, h, f"All countries: USD {lo_usd} to {hi_usd:,}. One currency, a {emax['typical_usd'] / emin['typical_usd']:.0f}-fold spread.", 2)

page(OUT, 'amounts_v4', 'AMOUNTS I',
     'Payment size by customer type, country and bank',
     f'Typical payment size rises about {bf:.1f}-fold for each business party',
     f'Customer types, sender country and sending bank explained {am_r2:.1f}% of variation in July log amounts. Payments with the same profile still spanned a wide range.',
     [('WHEN', 'every payment whose sender country was **seen before July**'),
      ('THEN', f"expected amount = the **country level**, × {bf:.1f} for a **business sender** and × {bf:.1f} for a **business receiver**; the amount scatters around it"),
      ('JULY TEST', f'**{am_r2:.1f}% explained**; {jul_in}% within 8 times (predicted {jul_pred}%)'),
      ('BASELINE', f'customer types alone: {am_types:.1f}% explained')],
     (['holds'], f'levels learned before July; July factors {bf_july[0]} and {bf_july[1]}'),
     [('amounts_v4_chart_01', a_chart1), ('amounts_v4_chart_02', a_chart2), ('amounts_v4_chart_03', a_chart3)],
     [('ECONOMIC INTERPRETATION', 'Businesses tend to make larger payments. Several influences that multiply the amount can produce a bell-shaped distribution on a log scale (NIST/SEMATECH, n.d.).'),
      ('BANKING PRACTICE', 'The World Bank measures remittance costs on a standard transfer of USD 200 (World Bank, n.d.). '
                                              f"In the file one factor, about {bf:.1f}, fits both sides: the typical amount of {AMN.within_25} of {len(AMN.cells)} July groups of sender country and customer types lies within 25% of the rule."),
      ('LIMITS', f'{100 - am_r2:.1f}% of the differences stay unexplained, so a single amount cannot be predicted closely.')],
     '**Explained** = share of the differences, log scale. '
     '**Real-world sources:** NIST/SEMATECH. (n.d.). 8.1.6.4 Lognormal. https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm ; '
     'World Bank. (n.d.). Average transaction cost of sending remittances (SI.RMT.COST.OB.ZS). '
     'https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SI.RMT.COST.OB.ZS')

# ================================================================ DURATION
def d_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  The banks, not their number, explain the time',
                   f'The same {n_july:,} July payments, two measures.', 1)
    legend(p, x, y + 12, [(ORANGE, 'Bank times added'), (SOFT, 'Baseline: number of banks only')])
    pair_bars(p, x, y + 32, w - 36, [('Share of the differences explained', [r2(bsum), r2(cnt)]), ('Share within 30 seconds of the recorded time', [w30(bsum), w30(cnt)])],
              (ORANGE, SOFT), pitch=118, bar=32)
    caption(p, x0, y0, w, h, f"Two-bank routes on known pairs, with the pair's fixed delay added: **{w30(with_pair):.1f}%** within 30 seconds.", 2)

def d_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '02  The times add up: the slowest bank alone is not enough',
                   f"{two_slow['payments']:,} July payments with two or more slow banks on the route.", 1)
    legend(p, x, y + 12, [(ORANGE, 'Sum of the bank times'), (SOFT, 'Rival: slowest bank alone')])
    pair_bars(p, x, y + 32, w - 36, [('Share of the differences explained', [two_slow['explained by the sum (%)'], two_slow['explained by the largest alone (%)']]),
                                     ('Share within 30 seconds of the recorded time', [two_slow['within 30 s, sum (%)'], two_slow['within 30 s, largest alone (%)']])],
              (ORANGE, SOFT), pitch=118, bar=32)
    caption(p, x0, y0, w, h, f"Typical duration of these payments: {two_slow['typical duration (s)'] / 60:.0f} minutes. With one slow bank, the two give nearly the same result.", 2)

def d_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  Banks come in two kinds: fast or slow',
                   f"Time each bank adds ({nums['banks_with_fitted_time']:,} banks, learned before July).", 1)
    legend(p, x, y + 12, [(LIGHT_O, f"{nums['fast_banks']:,} fast banks"), (ORANGE, f"{nums['slow_banks']:,} slow banks")])
    left, right, top, bottom = x + 30, x0 + w - 20, y + 32, y0 + h - 60
    lo, hi = float(bins[0]['bin_from_seconds']), float(bins[-1]['bin_to_seconds'])
    X = lambda s: left + (right - left) * math.log10(s / lo) / math.log10(hi / lo); top_v = 800; Y = lambda v: bottom - (bottom - top) * v / top_v
    axis_y(p, left, right, Y, range(0, top_v + 1, 200), str)
    for r in bins:
        a, b = X(float(r['bin_from_seconds'])), X(float(r['bin_to_seconds']))
        for k, col in ((int(r['fast_banks']), LIGHT_O), (int(r['slow_banks']), ORANGE)):
            if k: p.box(a + 0.5, Y(k), b - a - 1, bottom - Y(k), col)
    text(p, X(fast_s) + 18, Y(740), f'typical fast bank: {fast_s:.0f} s', 11.5, NAVY, True)
    text(p, X(nums['typical_slow_bank_seconds']), Y(430), f'typical slow bank: {slow_m:.0f} min', 11.5, NAVY, True, 'middle')
    for s, lab in ((1, '1 s'), (10, '10 s'), (60, '1 min'), (600, '10 min'), (3600, '1 hour')):
        text(p, X(s), bottom + 16, lab, 11, GREY_T, anchor='start' if s == 1 else 'middle')
    caption(p, x0, y0, w, h, f"Log scale. Only {nums['banks_between_20_and_100_seconds']} banks lie between 20 and 100 seconds.", 1)

page(OUT, 'duration_v4', 'DURATION',
     'Elapsed time across the banks on a route',
     f'Bank-specific times explain {r2(bsum):.1f}% of variation in July payment duration',
     f'The number of banks alone explained {r2(cnt):.1f}%. A fast bank typically added about {fast_s:.0f} seconds and a slow bank about {slow_m:.0f} minutes.',
     [('WHEN', 'its banks were **seen before July**'),
      ('THEN', f'the **times of its banks add up**; one neighbouring pair in {round(100 / pair_pct)} adds a fixed delay, typically {pair_med_m:.0f} minutes'),
      ('JULY TEST', f'**{r2(bsum):.1f}% explained**; {w30(bsum):.1f}% within 30 seconds'),
      ('BASELINE', f'number of banks alone: {r2(cnt):.1f}% explained, {w30(cnt):.1f}% within 30 seconds')],
     (['holds'], 'times learned before July'),
     [('duration_v4_chart_01', d_chart1), ('duration_v4_chart_02', d_chart2), ('duration_v4_chart_03', d_chart3)],
     [('ECONOMIC INTERPRETATION', 'Banks can each spend time checking and forwarding a payment. Adding their estimated processing times fits the observed durations. The file records no timestamps for individual banks.'),
      ('BANKING PRACTICE', 'Swift gpi (global payments innovation) data show that long processing times come mainly from time at the beneficiary bank (Nilsson et al., 2022). In the file every bank adds its own time: '
                                              f'in two-bank July payments the first bank alone explains {r2(first_only):.1f}%, the last bank {r2(last_only):.1f}%.'),
      ('LIMITS', f'Bank times are estimated from the payments, not measured. {100 * (n_avail - n_july) / n_avail:.1f}% of July payments have a bank not seen before July, '
                 f'and {100 - w30(bsum):.1f}% are more than 30 seconds off. **Why** a bank is slow is not in the file.')],
     '**Fast bank** = adds under 60 seconds; **slow bank** = more. '
     '**Real-world source:** Nilsson, T., Bouther, R., Van Acoleyen, M., & Cohen, L. (2022, February 8). SWIFT gpi data indicate drivers of fast cross-border payments. '
     'Bank for International Settlements. https://www.bis.org/cpmi/publ/swift_gpi.pdf')

# ================================================================ OVERVIEW (the whole story on one page)
def ov(group, metric):
    f = [r for r in OV.values() if r['group'] == group and r['metric'] == metric]; assert len(f) == 1, (group, metric); return f[0]
PART = json.loads((SRC2 / 'overview/data/parties_numbers.json').read_text())['receiver_country_july']['value']
parties_guess = 100 * PART['from_the_most_common_country_of_the_bank'] / PART['payments']
rcv_hit, rcv_n = PN['party_details_receiver']; party_guess = 100 * rcv_hit / rcv_n
hour = ov('Time', 'Country hourly-profile R²'); time_r2, time_base = 100 * float(hour['value']), 100 * float(hour['baseline'])
s_miss, r_miss = ov('Institutions', 'Sender-bank omission share'), ov('Institutions', 'Receiver-bank omission share')
pool = ov('Anomalies', 'Prior scam-receiver pool recall'); pool_pct = 100 * float(pool['value'])
plain_hit, plain_n = PN['scams_no_label_paid_to_listed_account']; plain_pct = 100 * plain_hit / plain_n
dup_simple_hit, dup_simple_n = PN['payment_errors_simple_rule']; dup_simple = 100 * dup_simple_hit / dup_simple_n
dups = ov('Anomalies', 'Duplicate groups: batch label recall'); assert float(dups['value']) == 1.0 and int(float(dups['numerator'])) == 198
dup_prec = 100 * float(ov('Anomalies', 'Duplicate groups: labelled share of flags')['value'])            # 198 of 202 flags are labelled duplicates
pp = ov('Anomalies', 'Prior pool labelled-scam share'); pool_prec, scam_base = 100 * float(pp['value']), 100 * float(pp['baseline'])   # July payments to a listed account that are scams; scams among all July payments

STEPS = [  # in the order a payment is built (slide 15): group, rule, number, compared with, tags
    ('Parties', 'An account keeps its type and country', '100% correct', f'from the bank: {parties_guess:.1f}%', ['holds']),
    ('Party details', "A sender's details name its bank's country", '100% correct', f"receiver's details: {party_guess:.2f}%", ['exact']),
    ('Routing', 'First and last bank fix Covered or Indirect', '100% correct', f"always Indirect: {JT['always_indirect_percent']}%", ['exact', 'holds']),
    ('Institutions', "The customer's bank is missing at each end in 1 route in 20", f"{100 * float(s_miss['value']):.2f}% and {100 * float(r_miss['value']):.2f}%",
     f"before July: {100 * float(s_miss['baseline']):.2f}% and {100 * float(r_miss['baseline']):.2f}%", ['holds']),
    ('Currency', 'One conversion each time the route enters another currency zone', f'{conv_share:.4f}% correct', f'number of banks alone: {conv_guess:.1f}%', ['holds']),
    ('Amounts', 'Customer types and sender country set the typical amount', f'{am_r2:.1f}% explained', f'customer types alone: {am_types:.1f}%', ['holds']),
    ('Time', 'One weekly pattern, shifted by whole hours for each country', f'{time_r2:.1f}% explained', f'without the shift: {time_base:.1f}%', ['holds']),
    ('Duration', 'The times of the banks on the route add up', f'{r2(bsum):.1f}% explained', f'number of banks alone: {r2(cnt):.1f}%', ['holds']),
    ('Scams', 'Scam money returns to receiver accounts of earlier scams', f'{pool_pct:.1f}% found', f'precision {pool_prec:.1f}%, baseline {scam_base:.3f}%', ['holds']),
    ('Payment errors', 'A duplicate repeats a payment; a typing error moves the decimal point', '198 of 198 found', f'precision {dup_prec:.1f}%, baseline {dup_simple:.2f}%', ['holds']),
]

def overview():
    p = Page(OUT, 'overview_v4', 1600, 900, 'Overview', count=True)
    p.box(0, 0, 1600, 900, PAGE); p.box(0, 0, 12, 900, TEAL)
    text(p, 48, 40, f'UMDAC DATATHON 2026  ·  {TEAM}', 13, TEAL, True); text(p, 1552, 40, 'TEAM OVERVIEW', 13, GREY_T, True, 'end')
    x = text(p, 48, 72, 'BUSINESS QUESTION', 11.5, TEAL, True)
    text(p, x + 12, 72, 'Which rules build a payment, and how sure is each one?', 15, NAVY)
    text(p, 48, 112, 'From the route and the accounts, ten groups of rules rebuild most of a July payment', 30, NAVY, True, fit=1504)
    text(p, 48, 141, f'One feature group per page, each with its insight and business rules. Most rules were learned on the payments before July and checked on the {2899279:,} July payments, against a baseline.', 16, GREY_T, fit=1504)
    # the story: ten steps in the order a payment is built
    W5 = (1504 - 4 * 12) / 5; T0 = 156; CARD = 122
    SHORT = {'exact': 'EXACT', 'holds': 'HOLDS IN JULY'}
    for i, (grp, rule, num, guess, levels) in enumerate(STEPS):
        r, c = divmod(i, 5); bx = 48 + c * (W5 + 12); by = T0 + r * (CARD + 10)
        p.box(bx, by, W5, CARD, WHITE, 8)
        text(p, bx + 16, by + 25, f'{i + 1}  {grp.upper()}', 11.5, TEAL, True)
        para(p, bx + 16, by + 47, rule, W5 - 32, 12.5, 16, NAVY, max_lines=2)
        text(p, bx + 16, by + 92, num, 19, ORANGE, True, fit=W5 - 32)
        text(p, bx + 16, by + 111, guess, 11, GREY_T, fit=W5 - 32)
        xx = bx + W5 - 14
        for lv in reversed(levels):
            label, col = SHORT[lv], TAGS[lv][1]; tw = width(label, S(9), True) + 12; xx -= tw
            p.box(xx, by + 11, tw, 18, col, 8); text(p, xx + tw / 2, by + 24.5, label, 9, WHITE, True, 'middle'); xx -= 6
    # two charts: share right, share explained or found (kept apart: they are different kinds of result)
    CT = T0 + 2 * (CARD + 10) + 2; FY = 838; CH = FY - 58 - CT
    def chart(x0, w, title, note, gs, fmt):
        x, y = heading(p, x0, CT, w, title, note, 1)
        legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Baseline or comparison')])
        pair_bars(p, x, y + 26, w - 36, gs, (ORANGE, SOFT), pitch=52, bar=11, fmt=fmt)
    W2 = (1504 - 14) / 2
    p.box(48, CT, W2, CH, WHITE, 8); p.box(48 + W2 + 14, CT, W2, CH, WHITE, 8)
    pct_ = lambda v: '100%' if v == 100 else (f'{v:.4f}%' if v > 99.99 else (f'{v:.3f}%' if v < 0.1 else (f'{v:.2f}%' if v < 1 else f'{v:.1f}%')))
    chart(48, W2, 'Share right in July: the rules against the baseline', 'Same July payments for each pair of bars.',
          [('Parties: receiver country', [100, parties_guess]), ("Party details: country in the sender's details", [100, party_guess]),
           ('Routing: payment type', [100, JT['always_indirect_percent']]), ('Currency: number of conversions', [conv_share, conv_guess]),
           ('Payment errors: flagged payments that are duplicates', [dup_prec, dup_simple], 'baseline = receiver and time alone')], pct_)
    chart(48 + W2 + 14, W2, 'Share explained in July, and scam flags that are right', 'Explained = share of the differences the rule accounts for.',
          [('Time: hourly numbers of payments', [time_r2, time_base]), ('Duration', [r2(bsum), r2(cnt)]), ('Amounts (log scale)', [am_r2, am_types]),
           ('Scams: flagged payments that are scams', [pool_prec, scam_base], 'baseline = all July payments')], pct_)
    x = text(p, 48, FY - 36, 'ALSO EXACT', 11.5, TEAL, True)
    text(p, x + 14, FY - 36, 'the bank count and the continuity flag follow from the route (10,000,000 of 10,000,000); the token fields match every details text that states them. '
         'Every one of the 20 columns is used by at least one rule.', 13, NAVY, fit=1552 - x - 14)
    x = text(p, 48, FY - 12, 'NOT RECOVERED', 11.5, TEAL, True)
    text(p, x + 14, FY - 12, 'who pays whom; which round total a week gets; why a customer recalls a payment; what makes a pair of banks Covered.', 13, NAVY, fit=1552 - x - 14)
    p.line(48, FY, 1552, FY, RULE, 1)
    para(p, 48, FY + 18, 'Results are of three kinds (right, explained, found), never added into one number. July was seen while the rules were found: it tests whether a rule keeps '
         'holding, not a blind test. Time: each country\'s July total given. Rate of the day: split by sender account, July included. ' + FILE_SRC, 1504, 10, 12.6, GREY_T, max_lines=2)
    p.save(1.5)
    assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
    print(OUT / 'overview_v4.png', '| words on the page:', sum(len(s.split()) for s in WORDS)); WORDS.clear()

overview()

