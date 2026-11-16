"""Rebuild the Duration dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import csv, json, math, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'


# ---------------------------------------------------------------- numbers, all from data/
def rows(name):
    with (D / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def pick(table, cohort, model):
    found = [r for r in table if r['cohort'] == cohort and r['model'] == model]
    assert len(found) == 1, (cohort, model)
    return found[0]


fair = rows('r015_fair_comparison.csv')
ALL = 'All lengths July, known banks and count reference'; PAIRS = 'Two-bank July, known pairs'
count_only = pick(fair, ALL, 'Bank count only'); bank_sum = pick(fair, ALL, 'Estimated bank sum with length correction')
assert count_only['records'] == bank_sum['records'] == '2884030' and bank_sum['available_july_records'] == '2897152'
n_all = int(bank_sum['records'])
ladder = [(name, pick(fair, PAIRS, model)) for name, model in (('Number of banks only', 'Bank count only'), ('Time of the first bank only', 'First bank only'),
                                                                 ('Time of the last bank only', 'Last bank only'), ('Times of both banks added together', 'Estimated bank sum'),
                                                                 ('Both bank times and the delay of the pair', 'Bank sum plus pair residual'))]
assert len({r['records'] for _, r in ladder}) == 1
n_pair = int(ladder[0][1]['records']); pair_coverage = float(ladder[0][1]['coverage_percent'])
by_length = {r['model']: float(r['within_30_seconds_percent']) for r in rows('r015_type_length_checks.csv') if r['cohort'] == 'Long-route bank count'}
r002 = json.loads((D / 'r002_validation.json').read_text())
assert (r002['core_comparisons'], r002['core_positive_comparisons']) == (417, 394)
nums = json.loads((D / 'r015_rule_numbers.json').read_text())
same = nums['same_payments_comparison']          # the notebook's own comparison: it must agree with the review file used above
assert same['payments'] == n_all and abs(same['explained_by_bank_times_percent'] - 100 * float(bank_sum['r_squared'])) < 1e-6
route = rows('graph_01_slow_bank_by_route_length.csv'); route_all = route[-1]; route = route[:-1]
assert route_all['banks_on_route'] == 'all' and int(route_all['july_payments']) == sum(int(r['july_payments']) for r in route) == nums['july_payments_in_graph_01']
bins = rows('graph_02_bank_time_groups.csv')
assert sum(int(r['fast_banks']) for r in bins) == nums['fast_banks'] and sum(int(r['slow_banks']) for r in bins) == nums['slow_banks']
assert nums['fast_banks'] + nums['slow_banks'] == nums['banks_with_fitted_time']

r2 = lambda r: 100 * float(r['r_squared'])
within = lambda r: float(r['within_30_seconds_percent'])
fast_seconds = nums['typical_fast_bank_seconds']; slow_minutes = nums['typical_slow_bank_seconds'] / 60
with_slow, without_slow = float(route_all['slow_payments_percent_with_slow_bank']), float(route_all['slow_payments_percent_without_slow_bank'])
assert 11.5 < nums['pairs_with_delay_percent'] < 13.5, 'the wording "one pair in eight" no longer fits'
delay_low, delay_typical, delay_high = nums['pair_delay_seconds_min_median_max']
limit = nums['slow_bank_limit_seconds']; assert limit == 60 and nums['slow_payment_limit_seconds'] == 100


# ---------------------------------------------------------------- the three graphs
def slow_bank_chart(p, x0, y0, w, h):
    """Share of July payments of 100 seconds or more, with and without a slow bank on the route, by number of banks on the route."""
    x, y = heading(p, x0, y0, w, '01  With a slow bank on the route, almost every payment is slow',
                   'Share of July payments that take 100 seconds or more, by number of banks on the route.')
    legend(p, x, y + 10, [(FILE, 'A slow bank is on the route'), (OTHER, 'No slow bank on the route')])
    left, right, top, bottom = x + 40, x0 + w - 24, y + 40, y0 + h - 132
    X = lambda i: left + 30 + (right - left - 60) * i / (len(route) - 1)
    Y = lambda v: bottom - (bottom - top) * v / 100
    for tick in (0, 25, 50, 75, 100):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, f'{tick}%', 11, M, anchor='end')
    for key, col, dy in (('slow_payments_percent_with_slow_bank', FILE, 21), ('slow_payments_percent_without_slow_bank', OTHER, -12)):
        values = [float(r[key]) for r in route]
        p.poly([(X(i), Y(v)) for i, v in enumerate(values)], col)
        for i, v in enumerate(values):
            p.dot(X(i), Y(v), 5, col)
            if i in (0, len(values) - 1): p.text(X(i), Y(v) + dy, f'{v:.1f}%', 12.5, INK, True, 'middle')      # only the two ends carry a number
    for i, r in enumerate(route):
        name = r['banks_on_route']
        p.text(X(i), bottom + 18, name, 11, M, anchor='middle')
        p.text(X(i), bottom + 54, f"{float(r['share_with_slow_bank_percent']):.0f}%", 11.5, INK, True, 'middle')
    p.text((left + right) / 2, bottom + 34, 'Number of banks on the route', 11, M, anchor='middle')
    p.line(left, bottom + 40, right, bottom + 40)
    p.text(x, bottom + 70, 'Bottom row: share of routes of that length that include a slow bank.', 11, M)
    caption(p, x0, y0, w, h, f"Longer routes are slower in {r002['core_positive_comparisons']} of {r002['core_comparisons']} comparisons of similar payments, "
                             'mostly because more of them include a **slow bank**.', 2)


def bank_groups_chart(p, x0, y0, w, h):
    """Number of banks by bank time (logarithmic axis), fast banks and slow banks."""
    x, y = heading(p, x0, y0, w, '02  Banks are either fast or slow',
                   f"Number of banks by the time a bank adds to a payment ({nums['banks_with_fitted_time']:,} banks).", 1)
    legend(p, x, y + 10, [(LIGHT_B, f"{nums['fast_banks']:,} fast banks"), (FILE, f"{nums['slow_banks']:,} slow banks")])
    left, right, top, bottom = x + 36, x0 + w - 28, y + 40, y0 + h - 100
    lo, hi = float(bins[0]['bin_from_seconds']), float(bins[-1]['bin_to_seconds'])
    X = lambda seconds: left + (right - left) * math.log10(seconds / lo) / math.log10(hi / lo)
    tallest = max(max(int(r['fast_banks']), int(r['slow_banks'])) for r in bins); top_value = 200 * math.ceil(tallest / 200)
    Y = lambda v: bottom - (bottom - top) * v / top_value
    for tick in range(0, top_value + 1, 200):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, f'{tick}', 11, M, anchor='end')
    for r in bins:
        a, b = X(float(r['bin_from_seconds'])), X(float(r['bin_to_seconds']))
        for count, col in ((int(r['fast_banks']), LIGHT_B), (int(r['slow_banks']), FILE)):
            if count: p.box(a + 0.5, Y(count), b - a - 1, bottom - Y(count), col)
    p.line(X(limit), top - 4, X(limit), bottom, M, 1, [4, 3])
    for seconds, name in ((1, '1 second'), (10, '10 seconds'), (60, '1 minute'), (600, '10 minutes'), (3600, '1 hour')):
        p.text(X(seconds), bottom + 18, name, 11, M, anchor='start' if seconds == 1 else 'middle')
    p.text((left + right) / 2, bottom + 36, 'Time a bank adds to a payment', 11, M, anchor='middle')
    caption(p, x0, y0, w, h, f"Dashed line: {limit:.0f} seconds, the limit between a **fast bank** and a **slow bank**. "
                             f"A slow bank is on {float(route[0]['share_with_slow_bank_percent']):.0f}% of two-bank routes.", 2)


def pair_chart(p, x0, y0, w, h):
    """July two-bank payments between pairs of banks seen before July: share within 30 seconds of the expected time, as the parts of the rule are added."""
    x, y = heading(p, x0, y0, w, '03  The delay of a pair of banks closes most of the gap',
                   f'Share of {n_pair:,} July two-bank payments within 30 seconds of the expected time, as the parts of the rule are added.')
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Simpler explanations')])
    rows_ = [(name, within(r), f'{within(r):.2f}%' if within(r) > 50 else f'{within(r):.1f}%', RULES if i == len(ladder) - 1 else OTHER) for i, (name, r) in enumerate(ladder)]
    bars(p, x, y + 36, w - 40, rows_, 100, pitch=50, bar=17)
    caption(p, x0, y0, w, h, f"{nums['pairs_with_delay']:,} of {nums['known_pairs']:,} pairs of neighbouring banks add a delay. It runs from {delay_low:.0f} seconds to "
                             f"{delay_high / 60:.0f} minutes; the typical delay is about {delay_typical / 60:.0f} minutes.", 2)


# ---------------------------------------------------------------- the page
dashboard(P, 'duration_dashboard', 'DURATION',
          'Which banks are on the route, not how many, explains how long a payment takes',
          'A fast bank adds seconds and a slow bank adds minutes, so the speed of a route is set by its banks and not by their number.',
          [dict(head='1   WHICH BANKS, NOT HOW MANY',
                number=f'{r2(bank_sum):.2f}%',
                rule='of the differences between July durations are explained by **which banks** are on the route: a payment takes about as long as the times of its banks '
                     f'added together. The **number of banks** alone explains {r2(count_only):.2f}%.',
                tag=('holds', 'HOLDS IN JULY', f'bank times from before July; {within(bank_sum):.1f}% within 30 seconds'),
                graph=('graph_01_slow_bank_by_route_length', slow_bank_chart)),
           dict(head='2   FAST BANKS AND SLOW BANKS',
                number=f'{fast_seconds:.0f} seconds or {slow_minutes:.0f} minutes',
                rule=f"is what a typical **fast bank** or a typical **slow bank** adds to a payment. With a slow bank on the route, {with_slow:.1f}% of July payments "
                     f'take 100 seconds or more. Without one, {without_slow:.1f}% do.',
                tag=('holds', 'HOLDS IN JULY', 'bank times from before July, payments counted in July'),
                graph=('graph_02_bank_time_groups', bank_groups_chart)),
           dict(head='3   PAIRS OF BANKS',
                number=f'{within(ladder[-1][1]):.2f}%',
                rule='of July two-bank payments are within 30 seconds of the expected time once the **delay of the pair** is added. The two bank times alone give '
                     f'{within(ladder[-2][1]):.2f}%. One pair of neighbouring banks in eight adds a fixed delay.',
                tag=('holds', 'HOLDS IN JULY', 'delays from before July; pairs seen before July'),
                graph=('graph_03_pair_delay', pair_chart))],
          f"**Bank times** and **pair delays** are worked out from the durations; they are not given in the file. Longer routes are less exact: {by_length['3']:.1f}% of three-bank "
          f"payments are within 30 seconds, and {by_length['6']:.1f}% of six-bank payments. The pair delay is tested on two-bank payments between pairs seen before July, which are "
          f'{pair_coverage:.1f}% of the July two-bank payments.',
          '**Bank time** = the time one bank adds to a payment. **Expected time** = the bank times of the route added together. **Explained** = share of the differences between '
          'durations that the rule accounts for. ' + SOURCE)
