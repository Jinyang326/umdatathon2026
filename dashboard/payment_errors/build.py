"""Rebuild the Payment errors dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: two columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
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


# ---------------------------------------------------------------- the two graphs
def steps_chart(p, x0, y0, w, h):
    """Duplicate payments in July: share of the marked payments that carry the label, as the parts of the rule are added."""
    x, y = heading(p, x0, y0, w, '01  The receiver and the time alone are not enough',
                   'Share of the July payments a rule marks that carry the duplicate label, as the parts of the rule are added.', 1)
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Simpler rules')])
    names = ['A payment to the same receiver account is repeated within two hours', '... with the same amount', '... and with the same currency, route and duration']
    rows = [(name, 100 * found / marked, f'{100 * found / marked:.1f}%', RULES if i == 2 else OTHER, f'{found:,} of {marked:,} marked payments')
            for i, (name, (found, marked)) in enumerate(zip(names, copy_steps))]
    bars(p, x, y + 44, w - 40, rows, 100, pitch=104, bar=24)
    others = [marked - found for found, marked in copy_steps]
    caption(p, x0, y0, w, h, f'Every step finds all {copies_found} labelled July duplicates. Payments marked without the label: {others[0]:,}, then {others[1]}, then {others[2]}. '
                             f'The typical copy arrives {copy_typical} minutes after the first payment.', 2)


def sizes_chart(p, x0, y0, w, h):
    """Size of the July typing mistakes in five ranges: actual against the mix of five moves worked out before July. The five moves are listed beside the graph."""
    x, y = heading(p, x0, y0, w, '02  Five moves of the decimal point give the July sizes',
                   f'Share of the {T["n_july"]} July typing mistakes by size, in times the expected amount, against the mix of moves worked out before July.', 2)
    legend(p, x, y + 10, [(FILE, 'Actual'), (RULES, 'Recovered rule')])
    split = x0 + w - 262                                   # the graph on the left, the recovered rule as a small table on the right
    left, right, top, bottom = x + 34, split - 26, y + 40, y0 + h - 106
    ceiling = 40
    Y = lambda v: bottom - (bottom - top) * v / ceiling
    for v in (0, 10, 20, 30, 40):
        p.line(left, Y(v), right, Y(v)); p.text(left - 8, Y(v) + 4, f'{v}%', 11, M, anchor='end')
    names = ['Below 1/10', '1/10 to 10', '10 to 100', '100 to 1,000', 'Above 1,000']
    assert len(names) == len(T['bands']) == 5
    slot = (right - left) / 5; bar = 30
    for i, name in enumerate(names):
        cx = left + slot * (i + 0.5)
        for k, (col, v) in enumerate(((FILE, 100 * T['july'][i]), (RULES, 100 * T['predicted'][i]))):
            bx = cx - bar - 2 + k * (bar + 4)
            p.box(bx, Y(v), bar, bottom - Y(v), col, 2)
            p.text(bx + bar / 2, Y(v) - 5, f'{v:.1f}', 11, INK, True, 'middle')
        p.text(cx, bottom + 17, name, 11, M, anchor='middle')
    p.text((left + right) / 2, bottom + 34, 'Size of the mistake, in times the expected amount', 11, M, anchor='middle')
    tx, tr, hy = split, x0 + w - 20, y + 44
    p.text(tx, hy, 'THE RECOVERED RULE', 11, M, True); p.text(tr, hy, 'SHARE', 11, M, True, 'end')
    p.line(tx, hy + 9, tr, hy + 9)
    for i, (name, v) in enumerate(moves):
        yy = hy + 32 + i * 29
        p.text(tx, yy, name, 12.5, INK); p.text(tr, yy, f'{100 * v:.1f}%', 12.5, INK, True, 'end')
        p.line(tx, yy + 10, tr, yy + 10)
    p.para(tx, hy + 32 + len(moves) * 29 + 6, 'Shares worked out before July. They are estimates: the amount that was meant is not in the file.', tr - tx, 11.5, 15, max_lines=3)
    caption(p, x0, y0, w, h, f'Largest difference between actual and recovered rule: **{gap:.1f} percentage points**. '
                             f'The typical typing mistake is {typical_times:.0f} times its expected amount; an ordinary payment is 1.00 times.', 2)


# ---------------------------------------------------------------- the page
dashboard(P, 'payment_errors_dashboard', 'ANOMALIES: PAYMENT ERRORS',
          'A payment error repeats a payment or moves its decimal point',
          'A duplicate is the same payment written again within two hours. A typing mistake is an ordinary amount multiplied by 10, 100, 1,000 or 10,000, or divided by 100.',
          [dict(head='1   DUPLICATE PAYMENTS',
                number=f'{copies_found} of {copies_labelled}',
                rule='July **duplicate payments** are found by one rule: a payment is written again **one to four times** within **two hours**, with the same receiver, amount, '
                     f'currency, route and duration. The rule also marks {copies_others} payments without the label. A rule on the receiver and the time alone marks '
                     f'{copy_steps[0][1]:,} payments.',
                tag=('holds', 'HOLDS IN JULY', f'rule worked out from {n_groups} groups of duplicates before July'),
                graph=('graph_01_duplicate_rule_steps', steps_chart)),
           dict(head='2   TYPING MISTAKES',
                number=f'{whole_typo}%',
                rule=f'of US dollar **typing mistakes** have no cents, against {whole_ord}% of ordinary US dollar payments. A typing mistake is an ordinary amount with its '
                     f'**decimal point moved**: multiplied by 10, 100, 1,000 or 10,000, or divided by 100. These five moves predict {whole_pred}% without cents.',
                tag=('holds', 'HOLDS IN JULY', f'shares of the five moves worked out before July; July sizes within {gap:.1f} percentage points'),
                graph=('graph_02_typing_mistake_sizes', sizes_chart))],
          f'As payments arrive, the first payment of a group cannot be marked: {copies_arrive} of {copies_labelled} July duplicates are found. '
          f'Size alone finds {limit_found}% of July typing mistakes (amounts above 1,000 times the expected amount), and {limit_precision}% of the payments it marks are typing mistakes. '
          f'A **customer recall** ({N["customer_recall"]} payments) has no rule here: the organisers describe it as a recall that the sender may request without giving a reason.',
          '**Marked** = the rule says the payment is a duplicate. **Expected amount** = the typical amount of payments without a label that have the same sender country and customer types. '
          + SOURCE)
