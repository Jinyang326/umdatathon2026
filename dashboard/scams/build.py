"""Rebuild the Scams dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import json, math, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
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


# ---------------------------------------------------------------- the three graphs
def receivers_chart(p, x0, y0, w, h):
    """July payments that go to an account which received scam money before July: by label, with the payments without a label as comparison."""
    x, y = heading(p, x0, y0, w, '01  Scam money returns to the same accounts', 'Share of July payments that were paid to a listed account, by label.')
    name_room = max(width(r[0], 12, True) for r in pool); bar_x = x + name_room + 12
    track = x0 + w - 20 - bar_x - 128; top = max(100 * r[2] / r[1] for r in pool)
    assert track >= 100, 'no room for the bars of graph 01'
    y += 14; first = y
    for i, (name, n, hit) in enumerate(pool):
        if i == 3:
            p.line(bar_x, first - 4, bar_x, y - 4)
            p.line(x, y + 2, x0 + w - 20, y + 2); p.text(x, y + 19, 'FOR COMPARISON', 10.5, M, True, fit=w - 40); y += 38; first = y
        col = FILE if name in SCAMS else OTHER
        p.text(bar_x - 12, y + 12, name, 12, INK, True, 'end')
        length = max(track * (100 * hit / n) / top, 2)
        p.box(bar_x, y, length, 15, col, 3)
        end = p.text(bar_x + length + 8, y + 12, share(hit, n), 12.5, INK, True)
        p.text(end + 7, y + 12, f'{hit:,} of {n:,}', 11.5, M, fit=x0 + w - 16 - end - 7)
        y += 37
    p.line(bar_x, first - 4, bar_x, y - 4)
    caption(p, x0, y0, w, h, f'{accounts_shared} of the {accounts_all:,} accounts that ever received scam money were used by **two or three scam types**.')


def types_chart(p, x0, y0, w, h):
    """All payments of a label, split by who sends and who is paid: the three scam types against payments without a label (whole file)."""
    x, y = heading(p, x0, y0, w, '02  The sender is fixed for two scam types, the receiver is not',
                   'All payments of each label, split by who sends and who is paid. Whole file.')
    parts = [('Individual to individual', B, WHITE), ('Individual to business', LIGHT_B, INK), ('Business to individual', M, WHITE), ('Business to business', SOFT, INK)]
    legend(p, x, y + 10, [(c, n) for n, c, _ in parts[:2]]); legend(p, x, y + 28, [(c, n) for n, c, _ in parts[2:]])
    y += 54; track = w - 40
    for name in SCAMS + ('No anomaly label',):
        n, *counts = types[name]
        p.text(x, y + 12, name, 12.5, INK, True); p.text(x + width(name, 12.5, True) + 8, y + 12, f'{n:,} payments', 11.5, M)
        at = x
        for (_, col, ink), k in zip(parts, counts):
            if k == 0: continue
            length = track * k / n
            p.box(at, y + 19, length, 20, col, 0)
            shown = f'{100 * k / n:.1f}%'
            if width(shown, 11.5, True) + 8 <= length:
                p.text(at + length / 2, y + 33.5, shown, 11.5, ink, True, 'middle')
            else:
                p.text(at + length / 2, y + 52, shown, 10.5, M, False, 'middle')
            at += length
        y += 70
    caption(p, x0, y0, w, h, 'An **account replacement scam** has the same mix as **payments without a label**.', 1)


def series_chart(p, x0, y0, w, h):
    """Typical amount of each payment of a romance series against its expected amount (logarithmic axis), with the rule of 1.5 times."""
    x, y = heading(p, x0, y0, w, '03  A romance scam starts small and grows',
                   'Typical amount of each payment in a series. 1 = an ordinary payment with the same sender country and customer types.')
    legend(p, x, y + 10, [(FILE, 'Actual'), (RULES, 'Recovered rule: 1.5 times each payment')])
    left, right, top, bottom = x + 34, x0 + w - 34, y + 36, y0 + h - 110
    lo, hi = math.log2(0.25), math.log2(16)
    X = lambda k: left + (right - left) * (k - 1) / 7
    Y = lambda v: bottom - (bottom - top) * (math.log2(v) - lo) / (hi - lo)
    for v, name in ((0.25, '1/4'), (0.5, '1/2'), (1, '1'), (2, '2'), (4, '4'), (8, '8'), (16, '16')):
        p.line(left, Y(v), right, Y(v)); p.text(left - 8, Y(v) + 4, name, 11, M, anchor='end')
    p.line(left, Y(1), right, Y(1), M, 1.2, [4, 3])
    p.text(right, Y(1) + 15, '1 = an ordinary payment', 11, M, anchor='end')
    p.poly([(X(k), Y(against[1] * 1.5 ** (k - 1))) for k in range(1, 9)], RULES, 2.5)
    for k in range(1, 9):
        p.dot(X(k), Y(against[k]), 5, FILE); p.text(X(k), bottom + 18, str(k), 11, M, anchor='middle')
    p.text(X(1) + 9, Y(against[1]) + 16, f'{against[1]:.2f}', 12.5, INK, True)
    p.text(X(3), Y(against[3]) - 12, f'{against[3]:.2f}', 12.5, INK, True, 'middle')
    p.text(X(8) - 10, Y(against[8]) - 8, f'{against[8]:.1f} times', 12.5, INK, True, 'end')
    p.text((left + right) / 2, bottom + 34, 'Payment number in the series', 11, M, anchor='middle')
    caption(p, x0, y0, w, h, f'A **simpler rule** (an individual pays the same receiver again within two hours) marks {simple_marked:,} July payments, and '
                             f'{share(simple_found, simple_marked)} of them are romance scams. The **full rule** marks {full_marked}, and {share(full_found, full_marked)} of them are.', 3)


# ---------------------------------------------------------------- the page
dashboard(P, 'scams_dashboard', 'ANOMALIES: SCAMS',
          'Scam money goes to the same receiver accounts again and again',
          'Two scam types also have a fixed kind of sender, and a romance scam is a series of payments that grow.',
          [dict(head='1   WHO RECEIVES',
                number=f'{pool_share}%',
                rule=f'of July **scam payments** went to an account that had already received scam money. For **payments without a label** the share is {no_label_share:.2f}%. '
                     'All three scam types pay into this **one list** of accounts.',
                tag=('holds', 'HOLDS IN JULY', f'the list of {N["pool_accounts_before_july"]} accounts was built before July'),
                graph=('graph_01_receiver_accounts', receivers_chart)),
           dict(head='2   WHO SENDS AND WHO IS PAID',
                number='0 exceptions',
                rule='in who sends: a **romance scam** always comes from an **individual** and a **CEO scam** from a **business**. Who is paid varies: '
                     f'{share(scam_to_business, n_scam)} of scam payments go to a business account, against {share(plain_to_business, types["No anomaly label"][0])} without a label.',
                tag=('exact', 'EXACT IN THE FILE', f'the sender, in all {fixed_senders:,} payments of the two types'),
                graph=('graph_02_customer_types', types_chart)),
           dict(head='3   HOW THE PAYMENTS FOLLOW',
                number=f'{series_found} of {series_labelled}',
                rule='July **romance scam** payments are found by one rule: a **series** of 2 to 8 payments to a new receiver, minutes apart, each about **1.5 times** the one before. '
                     f'As payments arrive, {arrive_found} are found.',
                tag=('holds', 'HOLDS IN JULY', f'rule worked out from {series_before} series before July'),
                graph=('graph_03_romance_series', series_chart))],
          f'The list of accounts misses {100 - pool_share:.1f}% of July scam payments, and {100 - pool_precision:.1f}% of the {pool_marked:,} July payments it marks carry no scam label. '
          'A **CEO scam** and an **account replacement scam** are single payments: apart from the receiver account, nothing we tested marks them.',
          f'**Scam payment** = a payment labelled romance scam, CEO scam or account replacement scam ({n_scam:,} in the file, {pool_scams:,} in July). '
          '**Listed account** = a receiver account that received a scam payment before 1 July 2023. ' + SOURCE)
