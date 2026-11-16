"""Rebuild the Amounts dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import csv, json, math, statistics, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'


# ---------------------------------------------------------------- numbers, all from data/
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


# ---------------------------------------------------------------- the three graphs
def types_chart(p, x0, y0, w, h):
    """Typical amount of each pair of customer types against a payment between two individuals in the same sender country: actual and from the recovered rules."""
    x, y = heading(p, x0, y0, w, '01  A business on each side multiplies the amount',
                   f'Typical amount against a payment between two individuals in the same sender country (= 1). Middle value of {len(full)} countries, July.')
    legend(p, x, y + 10, [(FILE, 'Actual'), (RULES, 'Recovered rules')])
    track = w - 40 - 80; top = max(max(a, b) for _, a, b in ratios); yy = y + 40
    for name, actual, recovered in ratios:
        p.text(x, yy + 11, name, 12.5, INK, True)
        for k, (v, col) in enumerate(((actual, FILE), (recovered, RULES))):
            by = yy + 18 + k * 17
            length = max(track * v / top, 2)
            p.box(x, by, length, 14, col, 3)
            p.text(x + length + 8, by + 11.5, '1' if v == 1 else f'{v:.1f} times', 12, INK, True)
        yy += 76
    caption(p, x0, y0, w, h, f'Worked out before July: 7.41 times for a business sender and 7.41 for a business receiver. July alone: {july_sender} and {july_receiver}.', 2)


def countries_chart(p, x0, y0, w, h):
    """Typical amount between two individuals for every sender country (grey) and for the countries that use the euro (blue), on one logarithmic axis."""
    x, y = heading(p, x0, y0, w, '02  The country sets the level, not the currency',
                   "Typical amount of a payment between two individuals, by country of the sender's bank. One point for each country. Whole file.")
    left, right = x + 14, x0 + w - 34
    X = lambda v: left + (right - left) * math.log10(v) / 4                       # 1 to 10,000 US dollars
    axis = y0 + h - 116; top = y + 12
    for e in range(5):
        v = 10 ** e
        p.line(X(v), top, X(v), axis); p.text(X(v), axis + 16, f'{v:,}', 11, M, anchor='middle')
    p.text((left + right) / 2, axis + 33, 'US dollars (each step is ten times larger)', 11, M, anchor='middle')
    row_all = top + 70; row_euro = top + 196

    def label(yy, words):                                                         # a row label on a white patch, so no grid line runs through it
        p.box(x - 2, yy - 13, width(words, 12.5, True) + 8, 18, WHITE); p.text(x, yy, words, 12.5, INK, True)
    label(row_all - 24, f'All {len(levels)} sender countries')
    for v in levels: p.dot(X(v), row_all, 3.4, OTHER)
    q1, q3 = countries['middle_half']
    p.line(X(q1), row_all + 14, X(q3), row_all + 14, M, 1.5); p.line(X(q1), row_all + 9, X(q1), row_all + 19, M, 1.5); p.line(X(q3), row_all + 9, X(q3), row_all + 19, M, 1.5)
    p.text((X(q1) + X(q3)) / 2, row_all + 32, f'half of the countries: {q1:,.0f} to {q3:,.0f}', 11, M, anchor='middle')
    label(row_euro - 36, f'The {len(euro)} countries that use the euro')
    for e in euro: p.dot(X(e['typical_usd']), row_euro, 4.4, FILE)
    named = {e['country']: e['typical_usd'] for e in euro}
    for name, above in (('Martinique', False), ('Portugal', True), ('Germany', False), ('Monaco', True)):
        v = named[name]; ty = row_euro - 12 if above else row_euro + 22
        p.text(X(v), ty, f'{name} {v:,.0f}', 11, INK, True, 'end' if name == 'Monaco' else 'middle')
    caption(p, x0, y0, w, h, f'If the **currency** set the level, the {len(euro)} blue points would sit in one place. In July, the recovered rules give the typical amount of '
                             f'{within_25} of {len(cells)} groups of country and customer types within 25%.', 3)


def round_chart(p, x0, y0, w, h):
    """Share of round amounts in July: actual, from the recovered rules, and the share if amounts were not chosen round."""
    x, y = heading(p, x0, y0, w, '03  Round amounts are chosen, not an accident',
                   'Share of July payments of 100 US dollars or more that are round amounts in the currency of the payment.')
    legend(p, x, y + 10, [(FILE, 'Actual'), (RULES, 'Recovered rules'), (OTHER, 'Not chosen round')])
    track = w - 40 - 60; top = 20; yy = y + 38
    for name, r in (('US dollar payments', round_usd), ('Payments in other currencies', round_other)):
        p.text(x, yy + 11, name, 12.5, INK, True)
        for k, (v, col) in enumerate(((100 * float(r['real']), FILE), (100 * float(r['generated']), RULES), (accident, OTHER))):
            by = yy + 18 + k * 17
            length = max(track * v / top, 2)
            p.box(x, by, length, 14, col, 3)
            p.text(x + length + 8, by + 11.5, f'{v:.1f}%', 12, INK, True)
        yy += 92
    whole = shape['Whole USD amounts']
    p.text(x, yy + 11, 'US dollar payments with no cents', 12.5, INK, True)
    for k, (v, col) in enumerate(((100 * float(whole['real']), FILE), (100 * float(whole['generated']), RULES))):
        by = yy + 18 + k * 17
        length = max(track * v / 60, 2)
        p.box(x, by, length, 14, col, 3)
        p.text(x + length + 8, by + 11.5, f'{v:.1f}%', 12, INK, True)
    caption(p, x0, y0, w, h, 'In other currencies the amount is round only after it is converted back with the **exchange rate of the day** (see the Currency page).', 2)


# ---------------------------------------------------------------- the page
dashboard(P, 'amounts_dashboard', 'AMOUNTS',
          'Customer types and sender country explain the typical amount of a payment',
          f"A business on either side makes a payment about {N['business_factor']:.1f} times larger, and the sender's country moves the typical amount from {lo_c} to {hi_c:,} US dollars.",
          [dict(head='1   CUSTOMER TYPES',
                number=f"{N['business_factor']:.1f} times",
                rule='larger than a payment between two **individuals** in the same sender country, for each side that is a **business**. With a business on both sides '
                     f'the two multiply: {ratios[3][1]:.1f} times larger.',
                tag=('holds', 'HOLDS IN JULY', f'worked out before July: 7.41; July alone: {july_sender} and {july_receiver}'),
                graph=('graph_01_customer_types', types_chart)),
           dict(head='2   SENDER COUNTRY',
                number=f'{lo_c} to {hi_c:,}',
                rule='US dollars is the typical payment between two individuals, from the smallest **sender country** to the largest. '
                     f'The {len(euro)} euro countries alone run from {lo_e} to {hi_e:,}, so the **currency** does not set the level.',
                tag=('holds', 'HOLDS IN JULY', f"{stable['share_percent']}% of {stable['countries']} countries stay within 25% of their level"),
                graph=('graph_02_sender_countries', countries_chart)),
           dict(head='3   ROUND AMOUNTS',
                number=f"{100 * float(round_usd['real']):.0f}%",
                rule='of payments of 100 US dollars or more are **round amounts** in their own currency, such as 1,000 or 5,000. If amounts were not chosen round, '
                     f"{accident}% would be. About {N['no_cents_percent']}% of amounts have **no cents**.",
                tag=('holds', 'HOLDS IN JULY', 'amounts built from the rules give the same shares'),
                graph=('graph_03_round_amounts', round_chart))],
          f"The rules explain {explained:.1f}% of the differences between single July payments (customer types alone: {types_alone:.1f}%). No column we tested explains the rest: the receiver's country "
          f"explains {N['receiver_country_explains_percent']}%, and payment type, number of banks, weekday and hour each less than {N['other_features_explain_less_than_percent']}%. **Our reading:** the rest is a random spread, in which "
          f'{N["within_8_times_share"]} payments are within 8 times of their expected amount (July: {july_8}%; expected from before July: {expected_8}%).',
          '**Typical amount** = the middle amount of a group. **Round amount** = one digit followed only by zeros. **Recovered rules** = amounts built only from the rules, in one random draw. '
          + SOURCE)
