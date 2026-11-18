"""Version 4 slide deck, all 19 slides: headline, expectations, method, data decisions, the ten group slides, the rules together,
the generated file, rejected and unexplained, conclusion, tools and sources. No speaker notes: every source is on its slide.
Numbers come from pages.py and pages_more.py (the dashboard data) and from outputs/generation_v4 (generator comparison).
Run: python slides_more.py -> out/UMDAC_2026_PEARSEN_slides.pptx"""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'dashboard' / 'v4'))     # in the repository: slides/v4 -> dashboard/v4
from slides import *
import slides as SL
import pages_more as PM

GEN = P.GEN
def pct(v): return PM.pct(v)

def chips_strip(items):
    def draw(s, x, y, w, h):
        bx = x
        for t, col in items:
            tw = font(8.5, True).getlength(t) / 7200 + 0.14
            box(s, bx, y + 0.07, tw, 0.22, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
            text(s, bx, y + 0.11, tw, t, 8.5, 'FFFFFF', True, align='center'); bx += tw + 0.04
        if bx - 0.04 > x + w: PROBLEMS.append(f'strip {items[0][0]} is {bx - 0.04 - x - w:.2f} in too wide')
    return draw

def grid(s, x, y, widths, rows, size=11.5, head=9.5, pad=0.07, first_bold=True, colors=None):
    xs = [x]
    for wd in widths: xs.append(xs[-1] + wd)
    for j, cell in enumerate(rows[0]): text(s, xs[j], y, widths[j] - 0.12, cell.upper(), head, MUTED, True)
    y += head * 1.2 / 72 + 0.06; line(s, x, y, xs[-1], y, GREY, 1)
    for row in rows[1:]:
        hh = max(height([c], size, widths[j] - 0.12, bold=(j == 0 and first_bold)) for j, c in enumerate(row))
        for j, cell in enumerate(row):
            col = (colors or {}).get(cell, INK) if j == len(row) - 1 else INK
            text(s, xs[j], y + pad, widths[j] - 0.12, cell, size, col, bold=(j == 0 and first_bold) or (colors is not None and j == len(row) - 1))
        y += hh + 2 * pad; line(s, x, y, xs[-1], y)
    return y

def one(s, x, y, w, h, cats, vals, cols, labs, vmax, gap=55):
    bars(s, x, y, w, h, cats, [('Share', vals, cols[0], {i: c for i, c in enumerate(cols) if c != cols[0]})], [labs], vmax=vmax, legend=False, gap=gap)

# ================================================================ 1  headline
def s01():
    s = frame('UMDAC Datathon 2026  ·  Swift payments  ·  Team PEARSEN: Eugene, Jinyang, Wee Ming',
              'From the route and the accounts, twenty recovered rules rebuild most of a July payment')
    text(s, LEFT, 1.5, 5.6, f'We reverse-engineered the rules behind 10,000,000 fictitious payments. Each rule was worked out on the payments before July 2023 and then '
                            f'checked on the {2899279:,} July payments, next to a simpler guess.', 12.5, MUTED)
    yy = 2.5
    for number, words in [('100%', "right for the **payment type**, the **country of an account** and the **country in the sender's details**, wherever the rule applies; "
                                   f'{P.conv_share:.4f}% for the number of **conversions**.'),
                          (f'{P.r2(P.bsum):.1f}%', f'of the differences between **durations** are explained by which banks are on the route. Their number alone explains {P.r2(P.cnt):.1f}%.'),
                          (f'{P.am_r2:.1f}%', f"of the differences between **amounts** (log scale) are explained by customer types, sender country and the sender's bank "
                                              f'(types and country: {P.am_level:.1f}%; types alone: {P.am_types:.1f}%).')]:
        text(s, LEFT, yy, 1.75, number, 28, ACCENT, True)
        text(s, LEFT + 1.8, yy + 0.05, 3.85, words, 11.5, max_h=1.0); yy += 1.12
    box(s, LEFT, 5.95, 5.65, 0.82, fill=LIGHT); box(s, LEFT, 5.95, 0.05, 0.82, fill=ACCENT)
    text(s, LEFT + 0.2, 6.03, 5.35, 'July was seen while the rules were found, so July tests whether a rule keeps holding; it is not a blind test. The rate check splits by '
                                    "sender account and the hourly check is given each country's July total.", 10.5, max_h=0.7)
    x2 = 6.6; text(s, x2, 1.5, 6, 'RESULT IN JULY, GROUP BY GROUP, IN THE ORDER A PAYMENT IS BUILT', 9.5, ACCENT, True)
    yy = grid(s, x2, 1.76, [1.45, 2.15, 2.53], [['Group', 'Recovered rule', 'Simpler guess']] + [[g, num, guess] for g, _, num, guess, _ in P.STEPS], size=10.5, pad=0.055)
    box(s, x2, yy + 0.3, RIGHT - x2, 0.82, fill=LIGHT); box(s, x2, yy + 0.3, 0.05, 0.82, fill=ACCENT)
    text(s, x2 + 0.2, yy + 0.38, RIGHT - x2 - 0.35, 'A file generated from models fitted before July repeats most patterns of the original, and its misses show what is still open '
                                                   '(slide 16). What is not recovered: who pays whom, and what makes a pair of banks Covered (slide 17).', 10.5, max_h=0.7)
    footer(s, 'Source: Overview dashboard; results ledger of the final notebook. Results of three kinds (right, explained, found) are not added into one number. '
              'Scams and payment errors: share of flags that are right, against the share in all July payments or a simpler rule.')

# ================================================================ 2  what we expected
def s02():
    s = frame('Task and hypotheses', 'What we expected before opening the file, and what the file changed')
    text(s, LEFT, 1.5, 12, 'THE ORDER IN WHICH WE EXPECTED A PAYMENT TO BE GENERATED', 9.5, ACCENT, True)
    steps = [('Parties', 'accounts, customer types, countries'), ('Who pays whom', 'sender and receiver are paired'), ('The payment', 'time, currency, amount'),
             ('The route', 'banks, payment type, conversions, duration'), ('Anomalies', 'scams and errors are added')]
    bw = 2.26
    for i, (name, what) in enumerate(steps):
        bx = LEFT + i * (bw + 0.2)
        box(s, bx, 1.78, bw, 0.86, fill=LIGHT)
        text(s, bx + 0.14, 1.86, bw - 0.28, name, 13, INK, True); text(s, bx + 0.14, 2.16, bw - 0.28, what, 10.5, MUTED, max_h=0.42)
        if i < 4: line(s, bx + bw + 0.02, 2.21, bx + bw + 0.18, 2.21, ACCENT, 1.5, arrow=True)
    text(s, LEFT, 2.84, RIGHT - LEFT, '**35 hypotheses** were written before the file was opened: 11 were supported in full or in part, 10 were revised, 5 were rejected and 9 were not tested. '
                                      '**12 more** were added from the data. The expected order comes from outside reading on how such files are built; it is not evidence for any rule.', 11.5)
    text(s, LEFT, 3.62, 12, 'THREE HYPOTHESES AND HOW THE FILE CHANGED THEM', 9.5, ACCENT, True)
    grid(s, LEFT, 3.9, [3.6, 4.35, 4.18],
         [['What we expected', 'What the file showed', 'The rule after the change'],
          ['More banks on the route mean a longer payment', f'The direction holds, but which banks are on the route explains far more ({P.r2(P.bsum):.1f}% against {P.r2(P.cnt):.1f}%)',
           'Add up a time for each bank on the route'],
          ['Businesses make larger payments, and the currency sets the level', 'Sender countries differ widely inside one currency: the euro countries run from 54 to 3,075 US dollars',
           'Compare customer types inside each sender country'],
          ['No line of a name or an address is longer than 35 characters', '10,371 party texts have a longer line', 'Long lines are cut after 33 characters in the formats we could check']],
         size=11.5)
    footer(s, 'Sources: Swift case study, pages 1 and 2; our hypothesis list (team repository). Expected order only: Konnova et al. (2021), TMPA-2021 conference presentation '
              '(reference on slide 19).')

# ================================================================ 3  method
def s03():
    s = frame('Method', 'One loop for every rule: guess simply, add, rule out, then check on July')
    loop = [('1', 'Hypothesis', 'what we expect, written down first'), ('2', 'Simplest guess', 'the score a rule has to beat'), ('3', 'Add a factor', 'one at a time, with its new score'),
            ('4', 'Rule out', 'other explanations, with numbers'), ('5', 'Second prediction', 'something else that must hold if the rule is true'),
            ('6', 'Check on July', 'rule from before July, tested on July'), ('7', 'Write the rule', 'when it applies, how much, how sure')]
    bw = 1.58
    for i, (n, name, why) in enumerate(loop):
        bx = LEFT + i * (bw + 0.172)
        box(s, bx, 1.5, bw, 1.42, fill=LIGHT)
        text(s, bx + 0.12, 1.58, 0.4, n, 18, ACCENT, True); y2 = text(s, bx + 0.12, 1.94, bw - 0.24, name, 11.5, INK, True)
        text(s, bx + 0.12, y2 + 0.05, bw - 0.24, why, 10, MUTED, max_h=2.88 - y2 - 0.05)
        if i < 6: line(s, bx + bw + 0.01, 2.21, bx + bw + 0.16, 2.21, ACCENT, 1.5, arrow=True)
    cw = 5.85
    text(s, LEFT, 3.2, cw, 'WORKED OUT BEFORE JULY, CHECKED ON JULY', 9.5, ACCENT, True)
    text(s, LEFT, 3.46, 2.7, '7,100,721', 24, INK, True); text(s, LEFT, 3.9, 2.7, 'payments before 1 July 2023: the rules are worked out on these', 11, MUTED, max_h=0.62)
    text(s, LEFT + 3.05, 3.46, 2.7, '2,899,279', 24, ACCENT, True); text(s, LEFT + 3.05, 3.9, 2.7, 'July payments: each rule is applied to them without change', 11, MUTED, max_h=0.62)
    text(s, LEFT, 4.66, cw, ['July was seen while the rules were being found: the check shows that a rule **keeps holding**; it is **not a blind test**. Exact rules are checked on the whole file.',
                             "Two checks are split differently: the exchange rate of the day is worked out on half of the sender accounts and tested on the other half, July included; "
                             "the hourly check is given each country's July total."], 11, gap=6, max_h=1.5)
    text(s, LEFT, 6.3, cw, 'Methods stay as simple as the question allows: counts, shares, typical values and sums of bank times.', 11, MUTED, max_h=0.45)
    x2 = 6.9; w2 = RIGHT - x2
    text(s, x2, 3.2, w2, 'THREE KINDS OF RESULT, NEVER ADDED TOGETHER', 9.5, ACCENT, True)
    yy = 3.48
    for name, what in [('Right', 'share of payments that get exactly the recorded value'), ('Explained', 'share of the differences between payments that the rule accounts for'),
                       ('Found', 'share of labelled payments that the rule marks'), ('Flags right', 'share of the payments a rule marks that carry the label')]:
        text(s, x2, yy, 1.25, name, 11.5, INK, True); text(s, x2 + 1.3, yy, w2 - 1.3, what, 11, max_h=0.4); yy += 0.4
    text(s, x2, 5.2, w2, 'HOW SURE WE ARE, STATED FOR EVERY RULE', 9.5, ACCENT, True)
    yy = 5.48
    for level, what in [('exact', 'true for every payment in the group named, over the whole file'), ('holds', 'worked out before July, then tested on July'),
                        ('reading', 'fits the numbers but is not proved by them')]:
        chip(s, x2, yy, level); text(s, x2 + 1.75, yy + 0.02, w2 - 1.75, what, 11, max_h=0.42); yy += 0.42
    footer(s, 'Sources: the rule notebooks R001 to R020 and the final notebook (final_rules_rebuild) of the team repository. The split date and the counts come from the final notebook; '
              'the three tags are those of the dashboards.')

# ================================================================ 4  data problems
def s04():
    s = frame('Data preparation', 'Data problems and the decisions we took')
    grid(s, LEFT, 1.5, [2.75, 5.3, 4.08],
         [['Problem', 'Decision and reason', 'Effect on the results'],
          ['Payments with no anomaly label', "Kept. A blank label does not prove that a payment is normal (organisers' clarification).",
           'Results say "payments without a label", never "normal payments".'],
          ['Very large amounts and repeated payments', 'Kept. They may be part of the rules we are looking for, so removing them would remove the evidence.',
           'Typical (middle) values are used, and labelled groups are compared separately.'],
          ['Small groups; banks and pairs not seen before July', 'A smallest group size is set and stated. No guess is made for a bank or a pair never seen.',
           f'Each result names what it covers, for example {P.cover:.1f}% of July routes with three or more banks.'],
          ['Hidden parts of a route and free text', 'Gaps and the original text are kept. Only the defined formats are read.', 'A missing value is counted as missing, not as a break of a rule.'],
          ['The two halves of a comparison', 'Both sides of a comparison are scored on the same payments.',
           f'Where an earlier version did not, the numbers were counted again (exchange rate of the day: {PM.n_pair:,} payments).']], size=12, pad=0.09)
    box(s, LEFT, 6.2, RIGHT - LEFT, 0.55, fill=LIGHT); box(s, LEFT, 6.2, 0.05, 0.55, fill=ACCENT)
    text(s, LEFT + 0.2, 6.35, 11.7, 'The provided file was never changed: no row was deleted, filled in or rewritten. A filter defines a calculation, not a cleaned copy of the data.', 12)
    footer(s, "Sources: data reading notebook (read_data); rule notebooks; the organisers' clarifications of 16 November 2026; review of 17 November 2026 (rate check counted again "
              'on the same payments), shown on the Amounts II dashboard.')

# ================================================================ 5 to 14  group slides not in slides.py
PA, PD, TI, IN, SC, PE = PM.PA, PM.PD, PM.TI, PM.IN, PM.SC, PM.PE
LB = '8DB4FF'

def parties_slide():
    def c1(s, x, y, w, h):
        v = [100, PA.r_bank['match_percent'], PA.r_bank_country['match_percent']]
        one(s, x, y, w, h, ["The account's earlier payments", 'Most common at its bank', "Most common in its bank's country"], v, [ORANGE, GREY, GREY],
            [pct(a) for a in v], 125)
    def c2(s, x, y, w, h):
        rows = [(RCV_, f) for RCV_, f in ((PA.RECEIVER, PA.OTHER_FORM), (PA.RECEIVER, PA.IBAN), (PA.SENDER, PA.OTHER_FORM), (PA.SENDER, PA.IBAN))]
        v = [100 * PA.form[r]['bank_conflicting_keys'] / PA.form[r]['repeated_keys'] for r in rows]
        one(s, x, y, w, h, ['Receiver, other number', 'Receiver, IBAN', 'Sender, other number', 'Sender, IBAN'], v, [BLUE] * 4, [pct(a) for a in v], 30)
    group_slide('Parties  ·  rule R012', f'An account keeps its customer type and its country: 0 changes in {PA.n_type:,} accounts',
                'What stays fixed about a customer from one payment to the next?',
                ['**1  Hypotheses.** An account keeps its customer type, its country and its bank; or these follow the bank.',
                 '**2  Stability test.** For every account seen at least twice, count changes of type, country, bank and text. Whole file.',
                 "**3  July check.** Give each July record the country its account had before July; compare with its bank's most common country.",
                 '**4  Form test.** Split accounts by the form of the number, IBAN or other, and count those that appear at more than one bank.'],
                f"{PA.r_account['matches']:,} of {PA.r_account['eligible']:,}",
                f"July receiver records of known accounts get the right country. The bank's most common country gets {PA.r_bank['match_percent']:.1f}%.",
                ['exact', 'holds'], f'{PA.n_type:,} accounts',
                [("In July the account, not its bank, gives the receiver's country", f"{PA.r_account['eligible']:,} July receiver records of accounts seen before July.", c1),
                 ('Only receiver numbers that are not IBANs appear at more than one bank', 'Share of accounts seen at least twice. Whole file.', c2)],
                chips_strip([('account', ACCENT), ('keeps type', ORANGE), ('keeps country', ORANGE)]),
                'Each account number is one customer profile, made once: its type and its country are fixed, and every payment copies them. '
                '**Another explanation:** the generator draws one profile per account number and reuses it.',
                f'An IBAN carries the bank identifier at a fixed place (ISO, 2007), so it cannot move bank; in the file none does. Yet {PA.changed:,} other receiver numbers do.',
                f"The rules need an account seen before: {PA.cover(PA.SENDER, 'type'):.1f}% of July sender and {PA.cover(PA.RECEIVER, 'type'):.1f}% of receiver records. "
                'An account number is not checked to be one real customer.',
                'Data: provided file of 10,000,000 fictitious payments, 30 Apr to 31 Jul 2023; notebook R012; Parties dashboard. Source: International Organization for Standardization. '
                '(2007). ISO 13616-2:2007 Financial services: IBAN, Part 2 [Preview]. https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf')

def party_details_slide():
    def c1(s, x, y, w, h):
        r_own = 100 * PD.r_match / PD.r_scope; r_snd = 100 * PD.r_sender_bank / PD.r_scope
        v = [100, r_own, PD.chance, r_snd, PD.chance_sender]
        one(s, x, y, w, h, ["Sender: its bank's country", "Receiver: its bank's country", 'Receiver: by chance', "Receiver: sender's bank country", 'Receiver: by chance'],
            v, [BLUE, BLUE, GREY, BLUE, GREY], [pct(a) for a in v], 125, gap=45)
    def c2(s, x, y, w, h):
        cuts = (32, 33, 34, 35)
        nm = [(PD.names['checked'] - PD.names[f'fit_cut_{c}']) / 1000 for c in cuts]; ad = [(PD.addresses['checked'] - PD.addresses[f'fit_cut_{c}']) / 1000 for c in cuts]
        bars(s, x, y, w, h, [f'Cut after {c}' for c in cuts], [('Business names', nm, GREY, {1: ORANGE}), ('Addresses', ad, LB, {1: ORANGE})],
             [[f'{v:.1f}k' if v else '0' for v in nm], [f'{v:.1f}k' if v else '0' for v in ad]], vmax=66, gap=45)
    group_slide('Party details  ·  rules R009, R010', f"A sender's details always name the country of its bank: {PD.s_match:,} of {PD.s_scope:,}",
                'What do the name and address of a sender and a receiver tell about them?',
                ["**1  Hypotheses.** A party's details name the country of its bank; no line of a name or an address is longer than 35 characters.",
                 "**2  Country test.** For every detail that names one country, compare it with the bank's country, against pairing by chance.",
                 '**3  Cut test.** Cut each checked name and address block after 32, 33, 34 or 35 characters; count the blocks that do not fit.',
                 '**4  Receiver pattern.** For the 16 largest bank countries, the most common receiver country, and the link of their places in the alphabet.'],
                '100%',
                f"of sender details name the sender's bank country; receiver details {pct(100 * PD.r_match / PD.r_scope)}, below the {PD.chance:.2f}% of chance. "
                f"A cut after 33 fits all {PD.names['checked']:,} name blocks.",
                ['exact', 'reading'], 'alphabet order: our reading',
                [("The sender's details name its bank's country; the receiver's do not", 'Details that name one country. Whole file.', c1),
                 ('Only a cut after 33 characters fits every name and address', 'Checked blocks that do not fit (thousands), by the place of the cut.', c2)],
                chips_strip([("sender: bank's country", ORANGE), ('line cut after 33', ORANGE)]),
                "The sending bank fills in its own customer's verified record; the receiver only has to be named, with an account (FATF, n.d.). "
                "**Another explanation:** the generator writes the bank's country into every sender address.",
                'The cut matches the Swift numbered line: a number, a slash and up to 33 characters (Deutsche Bank, 2022). No real address follows the alphabet.',
                f"Checked only where the layout is fixed ({100 * PD.names['checked'] / PD.N['party_texts']:.1f}% of details for names). The alphabet link is strong for active "
                f"accounts ({PD.activity['51 or more']:.2f}), weak for one payment ({PD.activity['1']:.2f}).",
                'Data: provided file; notebooks R009, R010; Party details dashboard. Sources: Financial Action Task Force. (n.d.). Recommendation 16. '
                'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382 ; Deutsche Bank AG. (2022). Payments formatting guide. '
                'https://corporate-bank.db.com/files/documents/corporate-bank-institutional-cash-payments-formatting-guide.pdf')

def time_slide():
    def c1(s, x, y, w, h):
        days = [d[:3] for d in TI.DAYS]
        bars(s, x, y, w, h, days, [('Before July', TI.before, LB), ('July', TI.july, BLUE)], [[''] * 7, [f'{v:.2f}' for v in TI.july]], vmax=4.3, gap=35)
    def c2(s, x, y, w, h):
        C = TI.C; keys = ['Global earlier profile', 'Shared template / within-day shift', 'Shared template / whole-week shift', 'Own earlier 168-slot profile']
        v = [C[k] for k in keys]
        one(s, x, y, w, h, ['One worldwide pattern', 'Moved inside the day', 'Moved along the week', "Each country's own"], v, [GREY, GREY, ORANGE, BLUE], [f'{a:.1f}%' for a in v], 25)
    group_slide('Time  ·  rule R013', f'One weekly pattern, moved by whole hours for each sender country, explains {TI.explained:.1f}%',
                'When in the week are payments sent?',
                ["**1  Hypotheses.** One worldwide pattern; one pattern moved inside the day; one moved along the week; each country its own.",
                 "**2  Fit.** Learn each pattern and each country's move from the 8 full weeks before July.",
                 f"**3  July check.** Share of each country's July payments that a pattern places in another hour of the week ({TI.G['groups']} countries).",
                 f"**4  Hourly test.** With each country's July total given, the share of the differences between hourly counts explained ({TI.countries_of_day_check} countries)."],
                f'{TI.explained:.1f}%  against  {TI.explained_one:.1f}%',
                f"of the hourly differences explained, with the move and without it. A weekday has {TI.W['july']:.2f} times the payments of a weekend day.",
                ['holds'], 'patterns and moves learned before July',
                [(f"Every weekday is about {TI.W['july']:.1f} times a weekend day", 'Payments per day; 1 = an average weekend day of the same period. Full weeks.', c1),
                 ('One shared pattern, moved along the week, fits almost as well as each own', 'July payments placed in another hour of the week. Lower is better.', c2)],
                chips_strip([('one weekly pattern', ACCENT), ('+ move per country', ORANGE)]),
                "People and firms pay in working hours on working days, and each country's working day starts at its own hour. "
                '**Another explanation:** the generator draws a time from one weekly template, moved per country.',
                f"Fedwire does not run on Saturdays or Sundays (Federal Reserve Financial Services, n.d.). The file still has one weekend payment for every {TI.W['july']:.1f} on a weekday.",
                f"Moves are not checked against time zones. For {TI.G['noon_window_does_not_lead']} of {TI.G['groups']} countries 12:00 to 18:00 is not the busier window. "
                'How many payments come in a week is not explained.',
                'Data: provided file; notebook R013; Time dashboard. Source: Federal Reserve Financial Services. (n.d.). Fedwire Funds Service and National Settlement Service operating hours. '
                'https://frbservices.org/resources/financial-services/wires/operating-hours.html')

def institutions_slide():
    def c1(s, x, y, w, h):
        lab = {r[0]: r for r in IN.labels}
        order = ['No anomaly label', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement scam']
        v = [100 * lab[n][3] / lab[n][1] for n in order]
        one(s, x, y, w, h, ['No label', 'Typing mistake', 'Duplicate', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement'], v,
            [GREY, GREY, GREY, GREY, BLUE, BLUE, BLUE], [pct(a) for a in v], 7.5, gap=40)
    def c2(s, x, y, w, h):
        a = [IN.july_s, IN.july_r, IN.N['july_both_missing_percent']]; b = [IN.before_s, IN.before_r, IN.independent]
        bars(s, x, y, w, h, ["Sender's bank", "Receiver's bank", 'Both banks'], [('July', a, BLUE), ('Before July; both: if independent', b, GREY)],
             [[f'{v:.2f}%' if v > 1 else f'{v:.3f}%' for v in a], [f'{v:.2f}%' if v > 1 else f'{v:.3f}%' for v in b]], vmax=6.5, gap=45)
    group_slide('Institutions  ·  rule R017', "At each end, the customer's own bank is missing from 1 route in 20, at random, except for scams",
                "Does every route start and end at the customers' own banks?",
                ['**1  Hypotheses.** A missing bank depends on the customer type, the payment type, the bank, or on nothing.',
                 f"**2  Group test.** The share missing in every pair of customer types and payment type; the spread of {IN.spread['banks']:,} sender banks against chance.",
                 f'**3  Independence test.** If the two ends are independent, both banks are missing in {IN.independent}% of payments.',
                 '**4  July check and labels.** July shares against before July; the same share for each anomaly label.'],
                f'{IN.july_s:.2f}% and {IN.july_r:.2f}%',
                f"of July payments miss the sender's and the receiver's bank (before July {IN.before_s:.2f}% and {IN.before_r:.2f}%). No scam payment misses the receiver's bank.",
                ['holds', 'exact'], f'scams: 0 of {IN.n_scam:,}',
                [("A scam payment always reaches the receiver's bank", "Share of payments whose route leaves out the receiver's bank, by label. Whole file.", c1),
                 ('The two ends are independent, and July repeats the share', 'Share of payments without a label missing the bank.', c2)],
                chips_strip([('each end: 1 in 20', ACCENT), ('scam receiver bank: always', ORANGE)]),
                "The record starts after the customer's bank has handed the payment on, in a random 1 in 20; a scam needs the receiving account, so its bank stays. "
                '**Another explanation:** the generator drops a bank by a fixed chance.',
                "The ordering institution starts the transfer and the beneficiary institution receives it (FATF, n.d.). The file leaves one of them out of 1 route in 20.",
                f'The rule tells how often a bank is left out, not for which payment, and not why. Only the {IN.TESTED["tested"]:,} larger sender banks were compared.',
                'Data: provided file; notebook R017; Institutions dashboard. Source: Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers, with interpretive note. '
                'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382')

def scams_slide():
    def c1(s, x, y, w, h):
        v = [SC.pool_precision, SC.scam_rate, 100 * SC.full_found / SC.full_marked, 100 * SC.simple_found / SC.simple_marked]
        one(s, x, y, w, h, ['Paid to a listed account', 'Any July payment', 'Romance series rule', 'Same receiver within 2 hours'], v, [ORANGE, GREY, ORANGE, GREY],
            [f'{SC.pool_precision}%', f'{SC.scam_rate}%', pct(v[2]), pct(v[3])], 125, gap=45)
    def c2(s, x, y, w, h):
        pool = {r[0]: r for r in SC.pool}
        order = ['Romance scam', 'CEO scam', 'Account replacement scam', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'No anomaly label']
        v = [100 * pool[n][2] / pool[n][1] for n in order]
        one(s, x, y, w, h, ['Romance scam', 'CEO scam', 'Account replacement', 'Typing mistake', 'Duplicate', 'Customer recall', 'No label'], v,
            [BLUE, BLUE, BLUE, GREY, GREY, GREY, GREY], [pct(a) for a in v], 85, gap=40)
    group_slide('Scams  ·  rules R014, R016, R019', f'Scam money goes back to the same receiver accounts: {SC.pool_precision}% of July payments to them are scams',
                'Which payments are scams, and how can a bank spot them?',
                ['**1  Hypotheses.** Scams share receiver accounts; each scam type has its own kind of sender; a romance scam is a series.',
                 f'**2  List test.** List the receivers of scam money before July ({SC.N["pool_accounts_before_july"]} accounts); mark July payments to them.',
                 f'**3  Series test.** Learn from {SC.series_before} romance series before July: a new receiver, minutes apart, each payment about 1.5 times the one before.',
                 f'**4  Baselines.** All July payments ({SC.scam_rate}% are scams); a simpler series rule, the same receiver again within two hours.'],
                f'{SC.pool_precision}%  against  {SC.scam_rate}%',
                f'of flagged July payments are scams, against all July payments. The list finds {SC.pool_share}% of July scams; the series rule {SC.series_found} of {SC.series_labelled} romance payments.',
                ['holds', 'exact'], 'kind of sender: exact',
                [('Flags from the rules are right far more often than simpler flags', 'July: share of the flagged payments that carry a scam label.', c1),
                 ('Scam payments go back to listed accounts; other payments almost never do', 'Share of July payments paid to a listed account, by label.', c2)],
                chips_strip([('listed receiver', ORANGE), ('series × 1.5', ORANGE)]),
                'A few mule accounts collect money from many victims. Romance scams hit individuals and CEO fraud mostly businesses (UK Finance, 2026). '
                '**Another explanation:** the generator draws scam receivers from one fixed list.',
                'A real romance scam is built up over a longer period, 9.7 payments per case on average (UK Finance, 2026). In the file: 2 to 8 payments, minutes apart.',
                f'The list misses {100 - SC.pool_share:.1f}% of July scams, and {100 - SC.pool_precision:.1f}% of its flags carry no scam label. '
                'Nothing else we tested marks a CEO or account replacement scam.',
                'Data: provided file; notebooks R014, R016, R019; Scams dashboard. Source: UK Finance. (2026). Annual fraud report 2026. '
                'https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf')

def payment_errors_slide():
    def c1(s, x, y, w, h):
        v = [100 * f / m for f, m in PE.copy_steps]
        one(s, x, y, w, h, ['Same receiver within two hours', '+ the same amount', '+ currency, route and duration'], v, [GREY, GREY, ORANGE], [pct(a) for a in v], 125, gap=55)
    def c2(s, x, y, w, h):
        nm = {'Moves by whole decimal places (our rule)': 'Moves by whole decimal places', 'Any factor, bell-shaped spread (rival)': 'Any factor, bell-shaped',
              'Any factor, even spread (rival)': 'Any factor, even spread', 'No change (an ordinary amount)': 'No change'}
        rows = PM.TYP['sizes']; v = [r['largest gap to the actual July size ranges (points)'] for r in rows]
        one(s, x, y, w, h, [nm[r['explanation']] for r in rows], v, [ORANGE if 'our rule' in r['explanation'] else GREY for r in rows], [f'{a:.1f}' for a in v], 70, gap=50)
    prec = 100 * PE.copies_found / (PE.copies_found + PE.copies_others)
    group_slide('Payment errors  ·  rules R014, R016, R020', f'A payment error repeats a payment or moves its decimal point: {PE.copies_found} of {PE.copies_labelled} duplicates found',
                'How can a bank tell a payment error from an ordinary payment?',
                ['**1  Hypotheses.** A duplicate repeats a payment; a typing mistake is a very large amount, or an amount with its decimal point moved.',
                 f'**2  Duplicate rule.** From {PE.n_groups} groups before July: the same receiver within two hours, then the same amount, then currency, route and duration.',
                 '**3  Size rule.** Shares of five moves (times 10 to 10,000, or divided by 100) learned before July; July sizes compared.',
                 '**4  Rivals.** Any factor with a bell-shaped or an even spread; no change; size alone.'],
                f'{PE.copies_found} of {PE.copies_labelled}',
                f'July duplicates found, {pct(prec)} of flags right; the receiver and time alone: {pct(100 * PE.copy_steps[0][0] / PE.copy_steps[0][1])}. '
                f'Typing mistake sizes within {PE.gap:.1f} points.',
                ['holds'], 'rules learned before July',
                [('The receiver and the time alone are not enough to find a duplicate', 'July: share of the flagged payments that carry the duplicate label.', c1),
                 ('Moves by whole decimal places fit July better than any rival', 'Largest gap to the July size ranges, in points, one simulated draw. Lower is better.', c2)],
                chips_strip([('copy within 2 hours', ORANGE), ('amount × 10, 100, 1,000', ORANGE)]),
                'Someone sends the same payment twice, or adds or drops zeros. Banks flag repeats of the same amount and currency within 1 or 24 hours (Swift, 2025). '
                '**Another explanation:** the generator copies a payment or scales its amount.',
                'Real mistakes can be far larger: 15 pre-filled zeros turned 280 dollars into 81 trillion (The Irish Times, 2025). In the file the largest move is 10,000 times.',
                f'As payments arrive, the first of a group cannot be marked: {PE.copies_arrive} of {PE.copies_labelled} found. A customer recall ({PE.N["customer_recall"]}) has no rule.',
                'Data: provided file; notebooks R014, R016, R020; Payment errors dashboard. Sources: Swift. (2025). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download ; '
                'The Irish Times. (2025, February 28). https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss')

# ================================================================ 16  the generated file
def s16():
    s = frame('The rules together', 'A file generated from models fitted before July repeats most patterns, and its misses show what is open')
    seeds = {k: json.loads((GEN / f'seed-{k}.json').read_text()) for k in ('2026', '7', '42')}
    G0 = seeds['2026']; M = G0['metrics']; assert all(d['all_gates_passed'] for d in seeds.values())
    prov = json.loads((GEN / 'benchmark_provenance.json').read_text())
    def rng(key):
        vals = [d['metrics'][key]['v4'] for d in seeds.values()]; return min(vals), max(vals)
    lo, hi = rng('foreign_with_visible_currency_match_pct')
    gaps = {(r['period'], r['feature']): r for r in G0['existing_validation_gaps']}
    amt, dur = gaps['July', 'amount_cdf'], gaps['July', 'duration_cdf']
    acc3, acc4 = G0['v3']['accounts']['beneficiary'], G0['v4']['accounts']['beneficiary']
    text(s, LEFT, 1.5, 3.7, 'WHY THIS CHECK', 9.5, ACCENT, True)
    text(s, LEFT, 1.76, 3.7, ['If the rules are right, a file generated from them should show the same patterns as the original.',
                              'The generator is fitted on the payments before July; it never resamples a row of the file. Version 2 is the default; versions 3 and 4 are '
                              'opt-in refinements. Version 4 adds route-aware currency, weighted middle banks and an account repair.',
                              f"Version 4 ran on 3 seeds of 10,000,000 payments; every structural check and comparison gate passed on each run.",
                              "This is a **consistency check**, not a blind test, and not the organisers' generator."], 10.5, gap=7, max_h=3.6)
    box(s, LEFT, 5.62, 3.7, 1.16, fill=LIGHT); box(s, LEFT, 5.62, 0.05, 1.16, fill=ACCENT)
    text(s, LEFT + 0.2, 5.71, 3.4, '**Reading.** What is close is what the rules cover. Each miss points to something not recovered: who pays whom, how a scam victim '
                                   'is chosen, and why some payments use another currency.', 10.5, max_h=1.0)
    x2 = 4.65
    f2 = lambda v: f'{v:.2f}%'
    yy = grid(s, x2, 1.5, [3.95, 1.1, 1.1, 1.1, 0.83],
              [['Seed 2026, 10,000,000 payments each', 'Original', 'Version 3', 'Version 4', ''],
               ['Sender accounts', '391,132', '393,125', '393,125', 'close'],
               ['Receiver accounts', '2,590,877', '2,669,606', '2,669,606', 'close'],
               ['Payments on a sender-receiver pair seen before', '23.67%', '22.60%', '22.60%', 'close'],
               ['July amounts: largest gap between the two curves', '', f"{amt['v3_gap_pp']:.2f} points", f"{amt['v4_gap_pp']:.2f} points", 'close'],
               ['Busiest 1% of banks: share of the middle steps', f2(M['hub_share_of_middle_steps_pct']['source']), f2(M['hub_share_of_middle_steps_pct']['v3']),
                f2(M['hub_share_of_middle_steps_pct']['v4']), 'close'],
               ['IBAN-shaped receiver accounts whose country differs from the bank', '0', f"{acc3['wrong_country']:,}", f"{acc4['wrong_country']:,}", 'close'],
               ['Typical duration of a payment (July)', f"{M['median_duration_seconds']['source']:.0f} s", f"{M['median_duration_seconds']['v3']:.0f} s",
                f"{M['median_duration_seconds']['v4']:.0f} s", 'open'],
               ['Foreign-currency payments with a bank of that currency on the route', f2(M['foreign_with_visible_currency_match_pct']['source']),
                f2(M['foreign_with_visible_currency_match_pct']['v3']), f2(M['foreign_with_visible_currency_match_pct']['v4']), 'open'],
               ['July scam payments to an earlier scam account', '57.15%', '63.00%', '63.00%', 'open']], size=10.5, pad=0.06, colors={'close': BLUE, 'open': ORANGE})
    text(s, x2, yy + 0.12, RIGHT - x2, f"Version 4 range over the 3 seeds for the currency row: {lo:.2f}% to {hi:.2f}%. Its July duration curve gap falls from {dur['v3_gap_pp']:.2f} to "
                                       f"{dur['v4_gap_pp']:.2f} points. Rows that version 4 leaves unchanged repeat the version 3 value.", 10, MUTED, max_h=6.86 - yy - 0.12)
    footer(s, 'Sources: reviews/population_upgrade_20261117.md (version 3, seed 2026); reviews/route_candidate_20261118.md and outputs/generation_v4/seed-2026.json, seed-7.json, '
              'seed-42.json (version 4); R021 notebook for the original route and currency counts.')

# ================================================================ 17  rejected and unexplained
def s17():
    s = frame('Rejected and unexplained', 'What we rejected, and what we cannot explain')
    yy = grid(s, LEFT, 1.5, [4.0, 8.13],
              [['Claim we tested', 'What the file shows'],
               ['Each extra bank adds a fixed delay', f'Rejected as the cause. The direction holds, but the number of banks explains {P.r2(P.cnt):.1f}% of the differences between durations, '
                                                      f'against {P.r2(P.bsum):.1f}% for which banks are on the route.'],
               ['A payment is as slow as its slowest bank', f"Rejected. On {P.two_slow['payments']:,} July payments with two or more slow banks, the slowest bank alone explains "
                                                            f"{P.two_slow['explained by the largest alone (%)']:.1f}%; the sum of the bank times {P.two_slow['explained by the sum (%)']:.1f}%."],
               ['The currency sets the level of an amount', 'Rejected. The 23 euro countries share one currency, but their typical amount runs from 54 to 3,075 US dollars.'],
               ['No line of a name or an address is longer than 35 characters', '10,371 party texts have a longer line; a cut after 33 characters fits every block we could check.'],
               ['The number of conversions follows the number of banks', f'Rejected. It is right for {P.conv_guess:.1f}% of July payments; counting the changes of home currency is right for {P.conv_share:.4f}%.'],
               ['A typing mistake is any very large amount', f'Rejected. Size alone finds {PE.limit_found}% of July typing mistakes; any factor with a spread fits their sizes 11.2 points off, '
                                                             'five moves of the decimal point 3.3 points off.'],
               ["A sender's account has its own level of amounts", 'Not found. Adding a level for each account makes the July result 0.5% worse. This is not proof that there is none.']],
              size=11, pad=0.065)
    text(s, LEFT, yy + 0.16, 12, 'STILL OPEN', 9.5, ACCENT, True)
    text(s, LEFT, yy + 0.4, RIGHT - LEFT, "What makes a pair of end banks Covered. Who pays whom. The number of payments in a week. Why a bank is slow. Why a route leaves out the customer's bank. "
                                          'Which payments use another currency. How the victim of a scam is chosen. Why a customer asks for a recall. The random part of the amount.', 11.5,
         max_h=6.86 - yy - 0.4)
    footer(s, 'Sources: notebooks R002, R015, R009, R010, R004, R005, R006, R020; rival tests and column sweep (outputs/rival_tests_and_column_sweep/summary.json); Duration, Amounts I, '
              'Party details, Currency and Payment errors dashboards.')

# ================================================================ 18  conclusion
def s18():
    s = frame('Conclusion and proposed uses', 'From its route and its accounts, most of a July payment can be rebuilt, and each rule says how sure it is')
    cw = (RIGHT - LEFT - 0.5) / 3
    cols = [('Explain', 'what a payment should look like',
             [f'**Duration** from the banks on the route ({P.r2(P.bsum):.1f}% of the differences).',
              f'**Amount** from customer types, sender country and the sender\'s bank ({P.am_r2:.1f}%): judge an amount against its own expected amount, not one limit for everyone.'],
             'Can be used as each payment arrives.'),
            ('Check', 'what must always be true',
             ['**Payment type** from the pair of first and last bank.', '**Conversions** from the home currencies along the route.', '**An account** keeps its customer type and its country.'],
             'Can be used as each payment arrives. A break is a data error or something new, worth a look.'),
            ('Prioritise', 'where to look first',
             [f'**Receiver on the list** of earlier scam accounts: {SC.pool_precision}% of flagged July payments are scams, against {SC.scam_rate}% of all; it finds {SC.pool_share}% of them.',
              f'**Duplicates:** {PE.copies_found} of {PE.copies_labelled} once the group is complete, {PE.copies_arrive} as payments arrive.'],
             'A match is a reason to look, not a verdict.')]
    for i, (name, sub, items, clock) in enumerate(cols):
        x = LEFT + i * (cw + 0.25)
        box(s, x, 1.55, cw, 4.05, fill=LIGHT); box(s, x, 1.55, cw, 0.06, fill=ACCENT)
        text(s, x + 0.2, 1.75, cw - 0.4, name, 20, ACCENT, True); text(s, x + 0.2, 2.15, cw - 0.4, sub, 12, MUTED)
        text(s, x + 0.2, 2.57, cw - 0.4, items, 12.5, gap=8, max_h=2.3)
        text(s, x + 0.2, 4.95, cw - 0.4, clock, 11, MUTED, max_h=0.6)
    text(s, LEFT, 5.85, RIGHT - LEFT, '**What we would do next:** find what pairs a sender with a receiver, and what makes a pair of banks Covered. These are the two largest gaps in the '
                                      'recovered path.', 12.5, max_h=0.9)
    footer(s, 'Findings come from a fictitious file; the uses are proposals, not measured benefits. Each use says when it can be applied: as payments arrive, or once a group of '
              'payments is complete. Numbers: Overview dashboard (the same as slide 1).')

# ================================================================ 19  tools, sources, limits
def s19():
    s = frame('Tools, sources and limits', 'Tools, sources and limits')
    cw = 3.55
    text(s, LEFT, 1.45, cw, 'TOOLS', 9.5, ACCENT, True)
    text(s, LEFT, 1.7, cw, ['Python and Jupyter notebooks; DuckDB, pandas and NumPy for counting; SciPy and scikit-learn for the fits; Matplotlib for notebook graphs.',
                            'ReportLab for the dashboards and python-pptx for these slides, both built from saved results. Git for the shared repository.',
                            '**AI assistants** were used for code, checks, wording and layout. Every number was computed from the provided file by our notebooks and scripts.',
                            '**No pre-existing code** was used: all code was written during the datathon.'], 10, gap=5, max_h=2.75)
    text(s, LEFT, 4.55, cw, 'LIMITS', 9.5, ACCENT, True)
    text(s, LEFT, 4.8, cw, ['Only the provided fictitious file is data. Country volumes and levels need not reflect reality.',
                            'July was seen while the rules were found: a check on July is not a blind test.',
                            'No payment row, bank code or account number is shown on any slide or dashboard.',
                            'Outside sources only explain a rule or say where the file differs from reality; no outside number is evidence for a rule.'], 10, gap=5, max_h=2.0)
    x2 = 4.4; w2 = RIGHT - x2
    text(s, x2, 1.45, w2, 'REFERENCES', 9.5, ACCENT, True)
    refs = ['Swift. (2026). UMDAC Datathon 2026: Swift payments [Case study]. https://drive.google.com/file/d/15xjre50-Pa7RU_eOH5JCGj6HOy9inJeE/view',
            'UMDAC. (2026). Datathon 2026 rules and regulations; submission format; judging criteria: preliminary round. https://drive.google.com/file/d/1gk9q5sMdaRmpmG2NRQSiXuEY1cISFIF2/view ; '
            'https://drive.google.com/file/d/1vND9QC6FdYoG2gWCAK7Id2witoPlC4oK/view ; https://drive.google.com/file/d/1bXsQ4-xK-iu28FSegopMvLBhmO-h4aJx/view',
            'UMDAC & Swift. (2026, November 17). Preliminary round workshop [Online workshop, recording transcript].',
            'Deutsche Bank AG. (2022). Payments formatting guide. https://corporate-bank.db.com/files/documents/corporate-bank-institutional-cash-payments-formatting-guide.pdf',
            'European Central Bank. (n.d.). Our money. https://ecb.europa.eu/euro/intro/html/index.en.html ; Euro foreign exchange reference rates. '
            'https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html',
            'Federal Financial Institutions Examination Council. (n.d.). Appendix F: Money laundering and terrorist financing "red flags". https://bsaaml.ffiec.gov/manual/Appendices/07',
            'Federal Reserve Financial Services. (n.d.). Fedwire Funds Service and National Settlement Service operating hours. https://frbservices.org/resources/financial-services/wires/operating-hours.html',
            'Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382',
            'International Organization for Standardization. (2007). ISO 13616-2:2007 [Preview]. https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf',
            'Konnova, L., Silenok, Y., Fomin, D., Novikov, A., Kolesnikov, E., Vorontsova, K., & Degtyarenko, D. (2021). TMPA-2021: An approach to create a synthetic financial transactions '
            'dataset based on NDA-protected dataset. https://speakerdeck.com/exactpro/tmpa-2021-an-approach-to-create-a-synthetic-financial-transactions-dataset-based-on-nda-protected-dataset',
            'Nilsson, T., Bouther, R., Van Acoleyen, M., & Cohen, L. (2022). SWIFT gpi data indicate drivers of fast cross-border payments. BIS. https://www.bis.org/cpmi/publ/swift_gpi.pdf',
            'NIST/SEMATECH. (n.d.). 8.1.6.4 Lognormal. https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm',
            'Payments Market Practice Group. (2026, April). Cover payments: Market practice guideline (Version 4.1.1). https://swift.com/swift_resource/252248',
            'Swift. (2025, January). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download',
            'The Irish Times. (2025, February 28). Citigroup erroneously credited client account with $81tn in "near miss". '
            'https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss',
            'UK Finance. (2026). Annual fraud report 2026. https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf',
            'World Bank. (n.d.). SI.RMT.COST.OB.ZS [Metadata]. https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SI.RMT.COST.OB.ZS']
    text(s, x2, 1.7, w2, refs, 8, gap=3, lead=1.12, max_h=5.1)
    footer(s, 'Team repository (private): github.com/Jinyang326/umdatathon2026. Each slide names the dashboard and the notebooks its numbers come from. '
              'The outside sources were read again on 18 November 2026.')

ORDER = [s01, s02, s03, s04, parties_slide, party_details_slide, time_slide, SL.routing_slide, institutions_slide, SL.currency_slide, SL.amounts_slide,
         SL.duration_slide, scams_slide, payment_errors_slide, SL.story, s16, s17, s18, s19]
for fn in ORDER: fn()
assert len(prs.slides) == 19
if PROBLEMS: print('PROBLEMS:', *PROBLEMS, sep='\n  ')
OUT = Path(__file__).resolve().parent / 'out'; OUT.mkdir(exist_ok=True)
dest = OUT / 'UMDAC_2026_PEARSEN_slides.pptx'; prs.save(dest); print(dest, len(prs.slides), 'slides')
