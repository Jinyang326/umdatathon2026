"""Rebuild the Overview dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py. It is one table: for each of the ten groups the rule, its result in July, the simpler guess it is compared with,
and the level of confidence. Above the table: how to read the pages. Below: the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import csv, json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
with (D / 'results_ledger.csv').open(encoding='utf-8') as f:          # the results table written by the final notebook
    L = list(csv.DictReader(f))
ROUTING = {k: v['value'] for k, v in json.loads((D / 'routing_numbers.json').read_text()).items() if k != 'what'}      # notebook on Covered and Indirect payments
PARTIES = json.loads((D / 'parties_numbers.json').read_text())['receiver_country_july']['value']                       # notebook on account profiles
PAGES = {k: v['value'] for k, v in json.loads((D / 'page_numbers.json').read_text()).items() if k != 'what'}           # comparison numbers copied from the other pages


def row(group, metric):
    found = [r for r in L if r['group'] == group and r['metric'] == metric]
    assert len(found) == 1, (group, metric)
    return found[0]


num = lambda r, k='value': float(r[k])
pct = lambda v, digits=1: f'{100 * v:.{digits}f}%'

ptype = row('Routing', 'Type accuracy on covered records')
conv, cur = row('Currency', 'Conversion-count accuracy'), row('Currency', 'First-bank currency accuracy')
miss_s, miss_r = row('Institutions', 'Sender-bank omission share'), row('Institutions', 'Receiver-bank omission share')
dur, dur30 = row('Duration', 'R²'), row('Duration', 'Within 30 seconds')
amt = row('Amounts', 'Log-amount R²')
hour = row('Time', 'Country hourly-profile R²')
acc_type, acc_country = row('Parties', 'Account type'), row('Parties', 'Account observable country')
sender_details = row('Party details', "Sender: country in the details = country of the sender's bank")
cut_names, cut_addresses = row('Party details', 'Structured names: 33-cut compatibility'), row('Party details', 'Structured addresses: 33-cut compatibility')
romance, copies = row('Anomalies', 'Romance series: batch label recall'), row('Anomalies', 'Duplicate groups: batch label recall')
pool = row('Anomalies', 'Prior scam-receiver pool recall')          # July scam payments whose receiver is on the list worked out before July
pool_precision = row('Anomalies', 'Prior pool labelled-scam share')
found, clean = row('Anomalies', 'Combined retrospective label recall'), row('Anomalies', 'Unlabelled payments left unmarked')

n_july = int(conv['denominator']); n_unlabelled = int(clean['denominator']); n_labelled = int(found['denominator'])
assert n_july == n_unlabelled + n_labelled
july = ROUTING['july']
assert num(ptype) == 1.0 and july['right'] == july['on_a_pair_seen_before_july'] and july['pair_not_seen_before'] == int(ptype['excluded'])
assert f"{100 * july['on_a_pair_seen_before_july'] / july['multi_bank_payments']:.1f}" == f"{july['share_percent']}"
assert num(acc_type) == num(acc_country) == 1.0 and num(sender_details) == num(cut_names) == num(cut_addresses) == 1.0
assert num(romance) == num(copies) == 1.0 and PARTIES['from_the_account_before_july'] == PARTIES['payments']
bank_guess = PARTIES['from_the_most_common_country_of_the_bank'] / PARTIES['payments']
plain_hit, plain_n = PAGES['scams_no_label_paid_to_listed_account']; assert plain_n == n_unlabelled
simple_found, simple_marked = PAGES['payment_errors_simple_rule']; assert simple_found == int(float(copies['numerator']))
r_match, r_scope = PAGES['party_details_receiver']
both, independent = PAGES['institutions_both_missing_percent_actual_and_if_independent']
assert PAGES['currency_home_currency_july_percent'] == round(100 * num(cur), 1)
conv_wrong = int(float(conv['errors']))
assert f'{100 * num(conv):.4f}' == '99.9995', 'the wording "99.9995% right" no longer fits'

# ---------------------------------------------------------------- the ten rows
# group, what the rule says, score between 0 and 1 (or None), simpler guess on the same scale (or None), the result in words, what it is compared with, confidence
ROWS = [('Routing', 'The first and the last bank of a route with three banks or more give its payment type.', num(ptype), july['always_indirect_percent'] / 100, '100% right',
         f"Always saying Indirect: {july['always_indirect_percent']}%. The rule covers the {july['share_percent']}% of these July payments whose pair of banks was seen before July.", 'holds'),
        ('Institutions', "At each end, the customer's own bank is missing from about one route in twenty.", None, None, f'{pct(num(miss_s), 2)} and {pct(num(miss_r), 2)}',
         f"Before July: {pct(num(miss_s, 'baseline'), 2)} and {pct(num(miss_r, 'baseline'), 2)}. Both ends together: {both}%; independent ends would give {independent}%.", 'holds'),
        ('Currency', 'One conversion is counted each time the route enters a country with another home currency.', num(conv), num(conv, 'baseline'), '99.9995% right',
         f"Number of banks alone: {pct(num(conv, 'baseline'))}. {conv_wrong} of {n_july:,} wrong. The currency itself follows the first bank's country: {pct(num(cur))}.", 'holds'),
        ('Duration', 'A payment takes about as long as the times of the banks on its route added together.', num(dur), num(dur, 'baseline'), f'{pct(num(dur))} explained',
         f"Number of banks alone: {pct(num(dur, 'baseline'))}. {pct(num(dur30))} of durations are within 30 seconds of the expected time.", 'holds'),
        ('Amounts', "The customer types and the sender's country set the typical amount.", num(amt), num(amt, 'baseline'), f'{pct(num(amt))} explained',
         f"Customer types alone: {pct(num(amt, 'baseline'))}. The rest is not explained by any column we tested; we read it as a random spread.", 'holds'),
        ('Time', 'A fixed weekday shape, and one daily curve that is moved by whole hours for each country.', num(hour), num(hour, 'baseline'), f'{pct(num(hour))} explained',
         f"Hourly numbers of payments, each country's July total given. One curve without the move: {pct(num(hour, 'baseline'))}. The moves are not checked against time zones.", 'holds'),
        ('Parties', 'An account keeps its customer type and its country in every payment.', num(acc_type), None, '100% right',
         f"Receiver's country guessed from its bank: {pct(bank_guess)}. Accounts seen before July: {pct(num(acc_type, 'coverage'))} of July records (type), {pct(num(acc_country, 'coverage'))} (country).", 'holds'),
        ('Party details', "Sender details name the country of the sender's bank. Long lines are cut after 33 characters.", 1.0, None, '100% right',
         f"Receiver details name the country of their own bank in {share(r_match, r_scope)}. A cut after 32, 34 or 35 characters does not fit every block.", 'exact'),
        ('Scams', 'A receiver that previously received scam money flags a payment for review.', num(pool), None, f'{pct(num(pool))} found',
         f"{int(float(pool['numerator'])):,} of {int(pool['denominator']):,} labelled scams found; {int(float(pool_precision['numerator'])):,} of {int(pool_precision['denominator']):,} flags labelled scam.", 'holds'),
        ('Payment errors', 'A duplicate repeats a payment within two hours. A typing mistake moves the decimal point.', num(copies), None,
         f"{int(float(copies['numerator']))} of {int(copies['denominator'])} duplicates",
         f"Receiver and time alone: {100 * simple_found / simple_marked:.1f}% of the marked payments are duplicates. Typing mistakes found by size alone: "
         f"{PAGES['payment_errors_typing_found_by_size_percent']}%.", 'holds')]
LABEL = {'exact': 'EXACT IN THE FILE', 'holds': 'HOLDS IN JULY', 'reading': 'OUR READING'}
MEANING = [('exact', 'true for every payment in the group that is named, over the whole file.'),
           ('holds', 'worked out from payments before 1 July 2023, then tested on July.'),
           ('reading', 'an interpretation that fits the numbers but is not proved by them.')]


# ---------------------------------------------------------------- the page
p = frame(P, 'overview_dashboard', 'OVERVIEW',
          'From the route and the accounts, the recovered rules rebuild most of a July payment',
          'Ten groups of features, one page for each group. Every result is shown next to a simpler guess, and every rule states how sure we are.')
bottom = closing(p, 'LIMITS OF THESE RULES',
                 'The rules take the **route** and the **accounts** of a payment as given: who pays whom, and by which banks, is not explained. July was seen while the rules were being '
                 'found, so it tests whether a rule keeps holding; it is not a blind test. The results are of three kinds (**right**, **explained**, **found**) and are not added into '
                 'one number. The number of banks and the gap flag are read off the route itself, so they are not counted as findings.',
                 f'**July** = {n_july:,} payments, of which {n_labelled:,} carry an anomaly label. **Explained** = share of the differences between payments that the rule accounts for. '
                 + SOURCE, 2)

# how to read the pages
TOP = 142; BAND_H = 100
p.box(48, TOP, 1504, BAND_H, BAND, 7)
p.text(67, TOP + 24, 'HOW TO READ THESE PAGES', 12, B, True)
for i, (level, meaning) in enumerate(MEANING):
    y = TOP + 47 + i * 21
    tw = width(LABEL[level], 10, True) + 16
    p.box(67, y - 12, tw, 17, TAGS[level], 8); p.text(67 + tw / 2, y, LABEL[level], 10, WHITE, True, 'middle')
    p.text(67 + 128, y + 1, meaning, 12.5, INK, fit=640)
cx = 900
p.text(cx, TOP + 24, 'COLOURS AND ORDER', 12, B, True)
for i, (col, words) in enumerate(((FILE, 'Blue: actual, counted in the provided file.'), (RULES, 'Orange: what the recovered rule gives.'), (OTHER, 'Grey: the comparison group or a simpler guess.'))):
    y = TOP + 47 + i * 21
    p.box(cx, y - 10, 11, 11, col); p.text(cx + 19, y + 1, words, 12.5, INK)
p.para(cx + 330, TOP + 48, 'Each page reads from top to bottom: the finding, the rule with its comparison, the graph that shows it, then the limits of the rule.', 290, 12.5, 18, INK, max_lines=4)

# the table of the ten groups
x0, y0, w = 48, TOP + BAND_H + 12, 1504; h = bottom - y0
p.box(x0, y0, w, h, WHITE, 9)
x = x0 + 20
gx, rx, tx, track, dx, cx = x, x + 124, x + 506, 120, x + 786, x0 + w - 20 - 118      # group, rule, bar, its length, comparison, confidence
vx = tx + track + 10
hy = y0 + 27
for hx, name in ((gx, 'GROUP'), (rx, 'WHAT THE RULE SAYS'), (tx, 'RESULT IN JULY'), (dx, 'COMPARED WITH'), (cx, 'CONFIDENCE')):
    p.text(hx, hy, name, 11, M, True)
p.box(tx + 150, hy - 12, 2.5, 16, INK); p.text(tx + 158, hy, 'simpler guess', 10.5, M)
p.line(x, hy + 10, x0 + w - 20, hy + 10)
pitch = (h - 37 - 8) / len(ROWS)
for i, (group, says, score, guess, words, compared, level) in enumerate(ROWS):
    top = y0 + 37 + pitch * i; mid = top + pitch / 2
    p.text(gx, mid + 4.5, group, 13, INK, True, fit=rx - gx - 8)
    p.para(rx, mid + 4.5 - 8 * (len(wrap(says, tx - rx - 18, 12.5)) - 1), says, tx - rx - 18, 12.5, 16, INK, max_lines=2)
    if score is None:
        p.text(tx, mid + 4.5, words, 13, INK, True, fit=dx - tx - 12)
    else:
        p.box(tx, mid - 7, track, 14, GRID, 3)
        p.box(tx, mid - 7, max(track * score, 2), 14, RULES, 3)
        if guess is not None: p.box(tx + track * guess - 1.25, mid - 10, 2.5, 20, INK)
        p.text(vx, mid + 4.5, words, 13, INK, True, fit=dx - vx - 10)
    p.para(dx, mid + 4.5 - 8 * (len(wrap(compared, cx - dx - 18, 12)) - 1), compared, cx - dx - 18, 12, 16, M, max_lines=2)
    tw = width(LABEL[level], 10, True) + 16
    p.box(cx, mid - 8, tw, 17, TAGS[level], 8); p.text(cx + tw / 2, mid + 4, LABEL[level], 10, WHITE, True, 'middle')
    if i < len(ROWS) - 1: p.line(x, top + pitch, x0 + w - 20, top + pitch)
p.save(1.5)
finish(P, 'overview_dashboard')
