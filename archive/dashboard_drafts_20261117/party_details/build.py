"""Rebuild the Party details dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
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


# ---------------------------------------------------------------- the three graphs
def country_chart(p, x0, y0, w, h):
    """Details that name one country: how often it is the country of the customer's own bank, for senders and for receivers."""
    x, y = heading(p, x0, y0, w, "01  The sender's country is the bank's country, the receiver's is not",
                   'Share of the details that name one country, by which country they name. Whole file.', 1)
    legend(p, x, y + 10, [(FILE, 'Actual'), (OTHER, 'If countries were paired by chance')])
    rows = [("Sender details name the country of the sender's bank", 100, '100%', FILE),
            ("Receiver details name the country of the receiver's bank", 100 * r_match / r_scope, share(r_match, r_scope), FILE),
            ('The same, if countries were paired by chance', chance, f'{chance:.2f}%', OTHER),
            ("Receiver details name the country of the sender's bank", 100 * r_sender_bank / r_scope, f'{100 * r_sender_bank / r_scope:.2f}%', FILE),
            ('The same, if countries were paired by chance', chance_sender, f'{chance_sender:.2f}%', OTHER)]
    bars(p, x, y + 36, w - 40, rows, 100, pitch=50, bar=17)
    caption(p, x0, y0, w, h, f"{s_match:,} of {s_scope:,} sender details and {r_match:,} of {r_scope:,} receiver details. Each of the {accounts['groups']:,} receiver accounts "
                             'names **one country** in all its payments.', 3)


def pairs_chart(p, x0, y0, w, h):
    """The 16 largest bank countries from Z to A, each with the most common country in the details of its receivers."""
    x, y = heading(p, x0, y0, w, '02  Bank countries from Z to A meet receiver countries from A to Z',
                   'The 16 largest bank countries and the most common country in the details of their receivers.')
    c2, c3 = x + 176, x0 + w - 20
    hy = y + 12
    p.text(x, hy, "RECEIVER'S BANK IS IN", 9.5, M, True); p.text(c2, hy, 'MOST COMMON RECEIVER COUNTRY', 9.5, M, True); p.text(c3, hy, 'SHARE', 9.5, M, True, 'end')
    p.line(x, hy + 7, c3, hy + 7)
    pitch = 17.6
    for i, row in enumerate(ladder):
        yy = hy + 22 + pitch * i
        code, tag_ = row['bank_country'], row['most_common_tag']
        end = p.text(x, yy, code, 11.5, FILE, True); p.text(end + 6, yy, COUNTRY[code], 11.5, INK, fit=c2 - end - 12)
        end = p.text(c2, yy, tag_, 11.5, RULES, True); p.text(end + 6, yy, COUNTRY[tag_], 11.5, INK)
        p.text(c3, yy, f'{partner[code]["share_percent"]:.0f}%', 11.5, M, anchor='end')
    caption(p, x0, y0, w, h, f'**Link** between the two places in the alphabet, over all receiver details that name one country: {link:.2f}. '
                             f'After shuffling the countries: {abs(link_shuffled):.2f}.', 2)


def cut_chart(p, x0, y0, w, h):
    """Checked name and address blocks whose visible length does not fit, by the place of the cut."""
    x, y = heading(p, x0, y0, w, '03  Only a cut after 33 characters fits every name and address',
                   'Checked blocks that do not fit, by the place where a long line is cut.', 1)
    legend(p, x, y + 10, [(RULES, 'Recovered rule: cut after 33'), (OTHER, 'Other places')])
    ceiling = max(b['checked'] - b[f'fit_cut_{c}'] for b in (names, addresses) for c in (32, 33, 34, 35))
    yy = y + 40; bar_x = x + 86; track = w - 40 - 86 - 118
    for title, b in (('Business names', names), ('Addresses', addresses)):
        end = p.text(x, yy, title, 12.5, INK, True); p.text(end + 8, yy, f'{b["checked"]:,} blocks checked', 11.5, M)
        p.line(x, yy + 8, x0 + w - 20, yy + 8)
        for i, c in enumerate((32, 33, 34, 35)):
            by = yy + 28 + i * 26
            miss = b['checked'] - b[f'fit_cut_{c}']
            p.text(x, by + 4, f'Cut after {c}', 12, INK, c == 33)
            length = max(track * miss / ceiling, 3)
            p.box(bar_x, by - 8, length, 16, RULES if c == 33 else OTHER, 3)
            end = p.text(bar_x + length + 8, by + 4, f'{miss:,}', 12, INK, True)
            p.text(end + 6, by + 4, 'all blocks fit' if miss == 0 else f'({share(miss, b["checked"])})', 11, M)
        yy += 28 + 4 * 26 + 12
    caption(p, x0, y0, w, h, 'Example: a line states 40 characters and character 33 is a space. The line is cut there and the space is dropped, so 39 characters are visible.', 3)


# ---------------------------------------------------------------- the page
dashboard(P, 'party_details_dashboard', 'PARTY DETAILS',
          "A sender's details always name the country of its bank",
          "A receiver's details name another country, in an order that follows the alphabet, and long lines are cut after 33 characters.",
          [dict(head="1   THE SENDER'S COUNTRY",
                number='100%',
                rule=f"of sender details that name one country name the country of the **sender's bank**. **Receiver** details do so in only {share(r_match, r_scope)}, "
                     f'which is less than the {chance:.2f}% that pairing by chance would give.',
                tag=('exact', 'EXACT IN THE FILE', f'all {s_scope:,} sender details that name one country'),
                graph=('graph_01_country_in_the_details', country_chart)),
           dict(head="2   THE RECEIVER'S COUNTRY",
                number='16 of 16',
                rule='largest bank countries, read from **Z to A**, have a most common receiver country that runs from **A to Z**. Receivers at banks in the '
                     'United States are most often in Brazil, and receivers at banks in Australia in Vietnam.',
                tag=('reading', 'OUR READING', f'the order holds in July (link {link_july:.2f}); its cause is our reading'),
                graph=('graph_02_receiver_countries', pairs_chart)),
           dict(head='3   LONG LINES',
                number='33 characters',
                rule='is where a long line of a name or an address is **cut**. Only this place fits every checked block: a cut after 32, 34 or 35 characters leaves '
                     f'{misses[0]:,}, {misses[1]:,} or {misses[2]:,} name blocks that do not fit.',
                tag=('exact', 'EXACT IN THE FILE', f'{names["checked"]:,} name and {addresses["checked"]:,} address blocks'),
                graph=('graph_03_cut_after_33', cut_chart))],
          f"The cut is checked only where the details have a fixed layout: {100 * names['checked'] / N['party_texts']:.1f}% of all party details for names and "
          f"{100 * addresses['checked'] / N['party_texts']:.1f}% for addresses. For the receiver's country, the order by alphabet is strong for accounts with 51 payments or more "
          f"(link {activity['51 or more']:.2f}) and weak for accounts with one payment (link {activity['1']:.2f}). Free text in the details is not re-created.",
          '**Details** = the name and address text of a sender or receiver. **Link** = correlation between two places in the alphabet (0 = none, 1 = perfect). '
          '**Block** = one name or one address inside the details. ' + SOURCE)
