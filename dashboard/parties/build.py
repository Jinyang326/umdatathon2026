"""Rebuild the Parties dashboard from the aggregate file in data/. No raw payment data is read.

The page keeps the findings and the numbers of Jinyang's Parties draft (dashboard/by jinyang/parties_dashboard.png) and puts them in the shared layout
of ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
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


# ---------------------------------------------------------------- the three graphs
def same_chart(p, x0, y0, w, h):
    """Share of the accounts seen at least twice in which nothing changes: customer type, country, bank and the exact text of the details."""
    x, y = heading(p, x0, y0, w, '01  Type and country stay the same, the bank and the text do not',
                   'Share of accounts seen at least twice with no change, counted as a sender and as a receiver. Whole file.')
    legend(p, x, y + 10, [(FILE, 'Sender accounts'), (LIGHT_B, 'Receiver accounts')])
    track = w - 40 - 64; yy = y + 32
    for name, attribute in (('Customer type', 'type'), ('Country named in the details', 'country'), ('Bank of the customer', 'bank'), ('Exact text of the details', 'details')):
        p.text(x, yy + 11, name, 12.5, INK, True)
        for k, (role, col) in enumerate(((SENDER, FILE), (RECEIVER, LIGHT_B))):
            r = same[role, attribute]; v = r['stable_key_percent']
            by = yy + 17 + k * 16
            length = max(track * v / 100, 2)
            p.box(x, by, length, 13, col, 3)
            p.text(x + length + 8, by + 11, '100%' if r['conflicting_keys'] == 0 else f'{v:.1f}%', 12, INK, True)
        yy += 62
    caption(p, x0, y0, w, h, f'{n_sender:,} sender accounts and {n_receiver:,} receiver accounts were seen at least twice. '
                             'For most accounts the **text** of the details changes from one payment to the next.', 2)


def country_chart(p, x0, y0, w, h):
    """The country in the details of a July record, given in three ways on the same records, for receivers and for senders."""
    x, y = heading(p, x0, y0, w, "02  The account, not the bank, gives the receiver's country",
                   'Share of July records with the right country, for three ways of giving it. Each way uses payments before July only.')
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Simpler guesses')])
    yy = y + 32; track_w = w - 40
    for title, rows in ((f"Receiver ({r_account['eligible']:,} July records)", (r_account, r_bank, r_bank_country)), (f"Sender ({s_account['eligible']:,} July records)", (s_account, s_bank, s_bank_country))):
        p.text(x, yy + 11, title, 12.5, INK, True); p.line(x, yy + 18, x0 + w - 20, yy + 18)
        for i, (name, r) in enumerate(zip(('The earlier payments of the account', 'The most common country at its bank', "The most common country in its bank's country"), rows)):
            by = yy + 40 + i * 29
            v = r['match_percent']
            p.text(x, by, name, 11.5, INK)
            length = max((track_w - 262 - 50) * v / 100, 2)
            p.box(x + 262, by - 11, length, 14, RULES if i == 0 else OTHER, 3)
            p.text(x + 262 + length + 7, by, '100%' if r['matches'] == r['eligible'] else f'{v:.1f}%', 12, INK, True)
        yy += 40 + 3 * 29 + 4
    caption(p, x0, y0, w, h, "For a sender all three ways are right, because a sender's details name the country of its bank (see the Party details page).", 2)


def bank_chart(p, x0, y0, w, h):
    """Share of the accounts seen at least twice that appear with more than one bank, by role and by the form of the account number."""
    x, y = heading(p, x0, y0, w, '03  Only receiver accounts without an international account number change bank',
                   'Share of accounts seen at least twice that appear with more than one bank. Whole file.')
    rows = []
    for name, role, kind in (('Receiver, other account number', RECEIVER, OTHER_FORM), ('Receiver, international account number', RECEIVER, IBAN),
                             ('Sender, other account number', SENDER, OTHER_FORM), ('Sender, international account number', SENDER, IBAN)):
        r = form[role, kind]
        rows.append((name, 100 * r['bank_conflicting_keys'] / r['repeated_keys'], share(r['bank_conflicting_keys'], r['repeated_keys']), FILE,
                     f"{r['bank_conflicting_keys']:,} of {r['repeated_keys']:,}"))
    bars(p, x, y + 26, w - 40, rows, 30, pitch=64, bar=18)
    caption(p, x0, y0, w, h, f"In July, the bank of the account's earlier payments is right for {share(bank_july['matches'], bank_july['eligible_predictions'])} of receiver records "
                             f"({bank_july['matches']:,} of {bank_july['eligible_predictions']:,}) and for every sender record.", 2)


# ---------------------------------------------------------------- the page
dashboard(P, 'parties_dashboard', 'PARTIES',
          'An account keeps its customer type and its country in every payment',
          "The receiver's country follows the account and not the bank, and one receiver account in nine appears with more than one bank.",
          [dict(head='1   WHAT AN ACCOUNT KEEPS',
                number='0 changes',
                rule=f'of **customer type** in {n_type:,} accounts seen at least twice, and 0 changes of **country** in {n_country:,}. The **exact text** of the details '
                     f'stays the same for only {text_sender:.1f}% of sender accounts and {text_receiver:.1f}% of receiver accounts.',
                tag=('exact', 'EXACT IN THE FILE', 'every account seen at least twice, whole file'),
                graph=('graph_01_what_stays_the_same', same_chart)),
           dict(head="2   THE RECEIVER'S COUNTRY IN JULY",
                number='100%',
                rule='of July receiver records get the right **country** from the **earlier payments of the account**. The most common country at the receiver\'s '
                     f"**bank** is right for {r_bank['match_percent']:.1f}%, and the most common country in the bank's country for {r_bank_country['match_percent']:.1f}%.",
                tag=('holds', 'HOLDS IN JULY', 'account histories taken from payments before July'),
                graph=('graph_02_country_three_ways', country_chart)),
           dict(head='3   THE BANK OF A RECEIVER ACCOUNT',
                number=f'{changed:,}',
                rule=f'receiver accounts appear with **more than one bank**: {100 * changed / n_receiver:.1f}% of the {n_receiver:,} seen at least twice. No **sender account** '
                     f'does (0 of {n_sender:,}). None of them has an account number in the international format (IBAN).',
                tag=('exact', 'EXACT IN THE FILE', 'every account seen at least twice, whole file'),
                graph=('graph_03_more_than_one_bank', bank_chart))],
          f"The rules need an account that was seen before. In July that holds for {cover(SENDER, 'type'):.1f}% of sender records and {cover(RECEIVER, 'type'):.1f}% of receiver records "
          f"(customer type), and for {cover(SENDER, 'country'):.1f}% and {cover(RECEIVER, 'country'):.1f}% (country). An **account** is the account number as written: it is not checked "
          'to be one real customer. The **country** is the one named in the details, which for a receiver is often not the country of the bank.',
          '**Account** = an account number as written, counted separately as a sender and as a receiver. **Record** = one sender or one receiver of one payment. '
          '**IBAN** = the international format of an account number. ' + SOURCE)
