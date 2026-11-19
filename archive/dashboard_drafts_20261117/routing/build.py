"""Rebuild the Routing dashboard from the aggregate file in data/. No raw payment data is read.

The page keeps the findings and the numbers of Jinyang's Routing draft (dashboard/by jinyang/routing_dashboard.png) and puts them in the shared layout
of ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
N = {k: v['value'] for k, v in json.loads((D / 'routing_numbers.json').read_text()).items() if k != 'what'}     # copied by script from the two routing notebooks
NAMES = {'Start bank alone': 'First bank alone', 'End bank alone': 'Last bank alone', 'Start bank and second bank': 'First bank and second bank',
         "The two customers' own banks": "The two customers' own banks", 'Start bank and end bank': 'First bank and last bank'}
groupings = N['groupings']; assert [g['grouped_by'] for g in groupings] == list(NAMES)
pair = groupings[-1]; assert pair['groups_with_both_types'] == 0, 'a pair of first and last bank has payments of both types'
J = N['july_test']; assert J['right'] == J['on_a_pair_seen_before_july'] and J['on_a_pair_seen_before_july'] + J['pair_not_seen_before'] == J['payments_three_banks_or_more']
covered = 100 * J['on_a_pair_seen_before_july'] / J['payments_three_banks_or_more']
types = {t['type']: t for t in N['payment_types_whole_file']}
assert types['Direct']['fewest_banks'] == types['Direct']['most_banks'] == 2 and types['Covered']['fewest_banks'] == types['Indirect']['fewest_banks'] == 3
H = N['hidden_part']; assert H['flag_agrees'] == H['count_agrees'] == H['payments'] == 10_000_000
chance = H['chance_at_each_place_before_july']; fixed = 100 * H['one_share_for_every_payment_before_july']
assert 0.045 < chance < 0.055, 'the wording "about 5%" no longer fits'
err_rule, err_fixed = H['july_error_points']['repeated_insertion_prediction'], H['july_error_points']['constant_payment_prediction']
by_banks = [r for r in N['hidden_part_by_number_of_banks_july'] if r['july_payments'] >= 1000]          # route lengths with at least 1,000 July payments
assert [r['banks'] for r in by_banks] == list(range(2, 10)), 'the wording "two banks to nine" no longer fits'
actual = [100 * r['with_hidden_part'] / r['july_payments'] for r in by_banks]
rule = [100 * (1 - (1 - chance) ** (r['banks'] - 1)) for r in by_banks]                                  # no hidden part at any of the places between the banks
assert max(abs(a - b) for a, b in zip(actual, rule)) < 1, 'the rule is more than one percentage point from the actual share'
left_out = sum(r['july_payments'] for r in N['hidden_part_by_number_of_banks_july'] if r['july_payments'] < 1000)


# ---------------------------------------------------------------- the three graphs
def groupings_chart(p, x0, y0, w, h):
    """Five ways of grouping the payments with three banks or more: share of the groups that hold one type only, actual and if the type were drawn at random."""
    x, y = heading(p, x0, y0, w, '01  One type for every pair of first and last bank',
                   'Share of groups of payments that hold one type only. Routes with three banks or more, whole file.')
    legend(p, x, y + 10, [(FILE, 'Actual'), (OTHER, 'If the type were drawn at random')])
    track = w - 40 - 58; yy = y + 30
    for g in groupings:
        n = g['groups_with_two_payments_or_more']
        end = p.text(x, yy + 11, NAMES[g['grouped_by']], 12.5, INK, True); p.text(end + 8, yy + 11, f'{n:,} groups', 11.5, M)
        for k, (v, col) in enumerate(((100 * (1 - g['groups_with_both_types'] / n), FILE), (100 * (1 - g['expected_if_random'] / n), OTHER))):
            by = yy + 17 + k * 15
            length = max(track * v / 100, 2)
            p.box(x, by, length, 13, col, 3)
            p.text(x + length + 8, by + 11, '100%' if v == 100 else f'{v:.1f}%', 12, INK, True)
        yy += 55
    caption(p, x0, y0, w, h, 'A group is counted when it has two payments or more. One bank alone, or the two customers\' own banks, still leave groups with **both types**.', 2)


def july_chart(p, x0, y0, w, h):
    """July payments with three banks or more: how often each way of giving the type is right, and how many payments the rule covers."""
    x, y = heading(p, x0, y0, w, '02  The earlier type of the pair is right every time',
                   f"Share of the {J['on_a_pair_seen_before_july']:,} July payments on a pair seen before July that get the right type.")
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Simpler guess')])
    rows = [('The type of the earlier payments of the pair', 100, '100%', RULES), ('Always saying Indirect', J['always_indirect_percent'], f"{J['always_indirect_percent']}%", OTHER)]
    yy = bars(p, x, y + 36, w - 40, rows, 100, pitch=58, bar=18)
    p.line(x, yy + 6, x0 + w - 20, yy + 6); yy += 30
    p.text(x, yy, 'HOW MANY JULY PAYMENTS THE RULE COVERS', 10.5, M, True); yy += 14
    track = w - 40; seen = track * covered / 100
    p.box(x, yy, seen, 22, FILE, 0); p.box(x + seen, yy, track - seen, 22, OTHER, 0)
    p.text(x + seen / 2, yy + 15.5, f'{covered:.1f}%', 12, WHITE, True, 'middle'); p.text(x + seen + (track - seen) / 2, yy + 15.5, f'{100 - covered:.1f}%', 11.5, INK, True, 'middle')
    legend(p, x, yy + 42, [(FILE, f"Pair seen before July: {J['on_a_pair_seen_before_july']:,}")]); legend(p, x, yy + 60, [(OTHER, f"Pair not seen before: {J['pair_not_seen_before']:,}")])
    caption(p, x0, y0, w, h, f"All {J['payments_three_banks_or_more']:,} July payments with three banks or more. A payment with two banks is always **Direct**, so it needs no rule.", 2)


def hidden_chart(p, x0, y0, w, h):
    """Share of July routes with a hidden part by number of banks: actual, the rule of one chance at each place between two banks, and one fixed share."""
    x, y = heading(p, x0, y0, w, '03  More banks, more places for a hidden part',
                   'Share of July routes with a hidden part, by number of banks on the route.', 1)
    legend(p, x, y + 10, [(FILE, 'Actual'), (RULES, 'Recovered rule')]); legend(p, x, y + 28, [(OTHER, 'One fixed share for every payment')])
    left, right, top, bottom = x + 38, x0 + w - 30, y + 52, y0 + h - 92
    X = lambda i: left + 14 + (right - left - 28) * i / (len(by_banks) - 1)
    Y = lambda v: bottom - (bottom - top) * v / 40
    for tick in (0, 10, 20, 30, 40):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, f'{tick}%', 11, M, anchor='end')
    p.line(left, Y(fixed), right, Y(fixed), OTHER, 2, [5, 4])
    p.text(right, Y(fixed) + 15, f'{fixed:.1f}% for every payment', 11, M, anchor='end')
    p.poly([(X(i), Y(v)) for i, v in enumerate(rule)], RULES, 2.5)
    for i, (r, v) in enumerate(zip(by_banks, actual)):
        p.dot(X(i), Y(v), 5, FILE); p.text(X(i), bottom + 18, str(r['banks']), 11, M, anchor='middle')
    p.text(X(0), Y(actual[0]) + 21, f'{actual[0]:.1f}%', 12.5, INK, True, 'middle')
    p.text(X(len(actual) - 1), Y(actual[-1]) - 12, f'{actual[-1]:.1f}%', 12.5, INK, True, 'end')
    p.text((left + right) / 2, bottom + 35, 'Number of banks on the route', 11, M, anchor='middle')
    caption(p, x0, y0, w, h, f'Route lengths with fewer than 1,000 July payments ({left_out:,} payments, ten banks or more) are not drawn. '
                             'A hidden part is not counted as a bank.', 2)


# ---------------------------------------------------------------- the page
dashboard(P, 'routing_dashboard', 'ROUTING',
          'The first and the last bank of a route give its payment type',
          'No pair of end banks has payments of both types. A hidden part of a route appears with a chance of about 5% at each place between two banks.',
          [dict(head='1   THE PAIR OF END BANKS',
                number=f"0 of {pair['groups_with_two_payments_or_more']:,}",
                rule='pairs of **first bank** and **last bank** used more than once have payments of both types: a pair is always **Covered** or always '
                     f"**Indirect**. With the type drawn at random, about {pair['expected_if_random']:,} pairs would have both.",
                tag=('exact', 'EXACT IN THE FILE', f"all {pair['payments_in_them']:,} payments on these pairs"),
                graph=('graph_01_ways_of_grouping', groupings_chart)),
           dict(head='2   THE JULY TEST',
                number='100%',
                rule='of July routes with **three or more banks** and a **pair seen before July** get the right type from that pair\'s history. Always saying **Indirect** gets '
                     f"{J['always_indirect_percent']}% right and finds none of the {J['covered_payments_found']:,} Covered payments.",
                tag=('holds', 'HOLDS IN JULY', 'the type of each pair taken from payments before July'),
                graph=('graph_02_july_test', july_chart)),
           dict(head='3   HIDDEN PARTS OF A ROUTE',
                number=f'{actual[0]:.1f}% to {actual[-1]:.1f}%',
                rule='of July routes have a **hidden part**, from two banks to nine. One rule fits: a chance of about **5%** at each place between two banks. '
                     f'**One fixed share** for every payment is off by {err_fixed:.1f} percentage points, the rule by {err_rule:.2f}.',
                tag=('holds', 'HOLDS IN JULY', f'chance of {100 * chance:.2f}% worked out before July'),
                graph=('graph_03_hidden_part_by_number_of_banks', hidden_chart))],
          f"The rule on the type covers {covered:.1f}% of July payments with three banks or more; for a pair not seen before July it says nothing. **Why** a pair is Covered or "
          'Indirect is not in the file. The chance of 5% gives how often a hidden part appears; it does not tell which banks are hidden. The gap flag and the number of banks are read '
          'off the route itself in all 10,000,000 payments, so they are not counted as findings.',
          '**Pair** = the first and the last bank of a route, whatever lies between them. **Hidden part** = the mark ... on a route, where the route is not fully visible. ' + SOURCE)
