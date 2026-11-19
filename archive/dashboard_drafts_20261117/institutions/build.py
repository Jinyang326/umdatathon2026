"""Rebuild the Institutions dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: two columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import csv, json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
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

LIGHT = LIGHT_B                        # the second actual series (the receiver's end)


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


# ---------------------------------------------------------------- the two graphs
def groups_chart(p, x0, y0, w, h):
    """Share of payments whose customer bank is missing from the route, for every pair of customer types and every payment type."""
    x, y = heading(p, x0, y0, w, '01  Customer types and payment types miss their bank equally often',
                   'Share of payments without a label whose customer bank is missing from the route. Whole file.', 1)
    legend(p, x, y + 10, [(FILE, "Sender's bank missing"), (LIGHT, "Receiver's bank missing"), (RULES, 'Recovered rule: about 1 in 20')])
    rows = [(name, a, b, None, None) for name, _, a, b in N['groups']]
    paired_rows(p, x, y + 30, 38, rows, 180, x0 + w - 20 - 60, 6, (0, 2, 4, 6), rule=miss_s)
    caption(p, x0, y0, w, h, f"**Banks** differ no more than chance gives: among the {spread['banks']:,} sender banks with 400 payments or more the shares lie {spread['actual_percent']:.2f} percentage points apart, "
                             f"and one equal share for all banks would also give {spread['by_chance_percent']:.2f}.", 2)


def labels_chart(p, x0, y0, w, h):
    """The same share for payments with an anomaly label: the three scam labels never miss the receiver's bank."""
    x, y = heading(p, x0, y0, w, "02  A scam payment always reaches the receiver's bank",
                   'The same share for payments with an anomaly label, against payments without one. Whole file.', 1)
    legend(p, x, y + 10, [(FILE, "Sender's bank missing"), (LIGHT, "Receiver's bank missing"), (RULES, 'Never missing')])
    rows = [(name, 100 * s / n, 100 * r / n, None if n > 100_000 else (f'{s:,} of {n:,}', f'{r:,} of {n:,}'), (f'0 of {n:,}', f'0 of {n:,}')) for name, n, s, r in labels]
    paired_rows(p, x, y + 30, 38, rows, 180, x0 + w - 20 - 150, 7, (0, 2, 4, 6))
    caption(p, x0, y0, w, h, '**Typing mistakes**, **duplicates** and **customer recalls** miss a bank about as often as payments without a label. '
                             'In July, no scam payment misses the receiver\'s bank either.', 2)


# ---------------------------------------------------------------- the page
dashboard(P, 'institutions_dashboard', 'INSTITUTIONS',
          "At each end, the customer's own bank is missing from one route in twenty",
          f"The share is about the same for every customer type and payment type and among the {spread['banks']:,} sender banks large enough to compare. Scam payments are the exception.",
          [dict(head='1   HOW OFTEN',
                number='1 in 20',
                rule=f"payments has a route that leaves out the **sender's bank** ({miss_s}%), and 1 in 20 a route that leaves out the **receiver's bank** ({miss_r}%). "
                     f'The two ends behave as **independent**: both banks are missing in {both}% of payments, and independent ends would give {independent}%.',
                tag=('holds', 'HOLDS IN JULY', f"July: {july_s:.2f}% and {july_r:.2f}%; both banks: {N['july_both_missing_percent']}%"),
                graph=('graph_01_customer_and_payment_types', groups_chart)),
           dict(head='2   THE EXCEPTION',
                number=f'0 of {n_scam:,}',
                rule=f"**scam payments** have a route that leaves out the **receiver's bank**. At the share of payments without a label ({100 * plain[3] / plain[1]:.2f}%), "
                     f"about {expected_scam} would. A **romance scam** never misses the sender's bank either (0 of {romance[1]:,}).",
                tag=('exact', 'EXACT IN THE FILE', 'every payment with a scam label, whole file'),
                graph=('graph_02_anomaly_labels', labels_chart))],
          f"The rule gives **how often** a bank is left out; it does not say for which payment. When the sender's bank is missing, the route starts at a bank in another country in "
          f"{N['route_starts_in_another_country_percent']}% of payments, and {CUR['first_bank_percent']}% of these payments are in the home currency of that first bank's country "
          f"(see the Currency page). Why a route leaves out the customer's bank is not in the file. Banks were compared among the {TESTED['tested']:,} sender banks with 400 payments or more "
          f"({TESTED['percent_of_payments']}% of payments without a label); the {TESTED['not_tested']:,} smaller sender banks and the receiver's banks were not compared.",
          "**Missing** = the bank's code appears nowhere on the route. **Scam payment** = a payment labelled romance scam, CEO scam or account replacement scam. "
          "**Independent** = one end tells nothing about the other. " + SOURCE, limit_lines=3)
