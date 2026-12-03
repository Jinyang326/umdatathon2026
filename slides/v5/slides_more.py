"""Final-round slide decks, with a compact live pitch and a full evidence deck.
  python slides_more.py         20 slides: headline, expectations, method, data decisions, the ten group slides (in the order of slide 1),
                                the rebuild, limits, conclusion, implementation, tools and data use, references.
  python slides_more.py 15      15 slides for the live presentation.
  python slides_more.py backup  five topics omitted from the live pitch, followed by references.
No speaker notes: every source is on its slide. Numbers come from pages.py and pages_more.py (the dashboard data), from
outputs/generation_v10 (generator comparison) and from outputs/final_round_20261128 (final-round tests)."""
import json
from pathlib import Path
from statistics import median
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'dashboard' / 'v5'))     # in the repository: slides/v5 -> dashboard/v5
from slides import *
import slides as SL
import pages_more as PM
import final_round_numbers as FR

GEN = P.GEN
MODE = sys.argv[1] if len(sys.argv) > 1 else '20'
assert MODE in ('20', '15', 'backup', 'finale', 'finale12')
SL.COMPACT = MODE == '15'
# slide numbers named in the text
NUM = {'20': {'rebuild': 15, 'limits': 16}, '15': {'rebuild': 11, 'limits': 12}, 'backup': {'rebuild': 15, 'limits': 16}, 'finale': {}, 'finale12': {}}[MODE]
def pct(v): return PM.pct(v)

def chips_strip(items):
    def draw(s, x, y, w, h):
        bx = x
        for t, col in items:
            tw = font(10, True).getlength(t) / 7200 + 0.16
            box(s, bx, y + 0.05, tw, 0.26, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
            text(s, bx, y + 0.09, tw, t, 10, 'FFFFFF', True, align='center'); bx += tw + 0.05
        if bx - 0.05 > x + w: PROBLEMS.append(f'strip {items[0][0]} is {bx - 0.04 - x - w:.2f} in too wide')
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

def one(s, x, y, w, h, cats, vals, cols, labs, vmax, gap=55, key=True):
    bars(s, x, y, w, h, cats, [('Share', vals, cols[0], {i: c for i, c in enumerate(cols) if c != cols[0]})], [labs], vmax=vmax, legend=False, gap=gap, key=key)

# ================================================================ 1  headline
def s01():
    if MODE == '15':
        s = frame('UMDAC Datathon 2026  ·  Team PEARSEN', 'We recovered 21 business rules from 10 million synthetic payments')
        pitch_cards(s, [
            ('PAYMENT TYPE', '100%',
             f"Correct on {P.JT['right']:,} July payments with at least three banks and an endpoint pair seen before July."),
            ('CONVERSIONS', f'{P.conv_share:.4f}%',
             'Correct July conversion counts from changes in home currency along the route.'),
            ('PAYMENT DURATION', f'{P.r2(P.bsum):.1f}%',
             f'Of July duration variation explained by adding bank times. Bank count alone explained {P.r2(P.cnt):.1f}%.'),
        ])
        y = label(s, LEFT, 4.44, 'FROM RULES TO A REBUILD', w=7)
        text(s, LEFT, y, RIGHT - LEFT,
             'Most rules were fitted to earlier payments and checked on July. We used the rules to generate three new files of 10 million payments each. The remaining gaps centre on who pays whom and how new bank pairs route.', 15)
        footer(s, 'Wei Min, Jinyang and Wee Ming. Full results for the ten feature groups are in the evidence deck and dashboard set.')
        return
    s = frame('UMDAC Datathon 2026  ·  Swift payments  ·  Team PEARSEN: Wei Min, Jinyang, Wee Ming',
              'Known bank pairs identify payment type. The banks on a route explain 98.2% of variation in duration')
    text(s, LEFT, TOP, 5.6, f'We recovered 21 business rules from 10,000,000 fictitious payments. Most were learned on the payments before July 2023, then checked '
                           f'against a simpler baseline on the {2899279:,} July payments.', 12.5, MUTED, max_h=0.85)
    yy = 2.46
    for number, words in [('100%', "correct for **payment type** on known bank pairs, a **known account's country** and the **country in sender details**; "
                                   f'{P.conv_share:.4f}% for the **conversion count**.'),
                          (f'{P.r2(P.bsum):.1f}%', f'of the differences between **durations** are explained by which banks are on the route; their number alone explains {P.r2(P.cnt):.1f}%.'),
                          (f'{P.am_r2:.1f}%', f"of the differences between **amounts** (log scale) are explained by customer types, sender country and the sender's bank "
                                              f'(types and country alone: {P.am_level:.1f}%).')]:
        text(s, LEFT, yy, 1.75, number, 26, ACCENT, True)
        text(s, LEFT + 1.8, yy + 0.04, 3.85, words, 11.5, max_h=0.95); yy += 1.0
    box(s, LEFT, 5.62, 5.65, 0.88, fill=LIGHT); box(s, LEFT, 5.62, 0.05, 0.88, fill=ACCENT)
    text(s, LEFT + 0.2, 5.72, 5.35, f"Two questions remain open: who pays whom, and which new bank pairs use Covered routes (slide {NUM['limits']}).", 11, max_h=0.72)
    x2 = 6.6; text(s, x2, TOP, 6.1, 'JULY RESULTS BY GROUP, IN THE ORDER A PAYMENT IS BUILT', 10, ACCENT, True)
    n_rules = {'Parties': 1, 'Party details': 2, 'Routing': 2, 'Institutions': 1, 'Currency': 2, 'Amounts': 5, 'Time': 2, 'Duration': 2, 'Scams': 3, 'Payment errors': 3}
    yy = grid(s, x2, TOP + 0.28, [1.35, 0.6, 1.55, 2.63], [['Group', 'Rules', 'Recovered rule', 'Baseline or comparison']]
              + [[g, str(n_rules[g]), num, guess] for g, _, num, guess, _ in P.STEPS],
              size=11, head=10, pad=0.05)
    box(s, x2, yy + 0.22, RIGHT - x2, 1.08, fill=LIGHT); box(s, x2, yy + 0.22, 0.05, 1.08, fill=ACCENT)
    text(s, x2 + 0.2, yy + 0.32, RIGHT - x2 - 0.35, f"The rules cover all 20 analytical fields. All rebuilds pass 26 structural checks. The same 39 of 44 gaps stay below one percentage point (slide {NUM['rebuild']}).", 11, max_h=0.9)
    footer(s, 'Rules: two rules serve both Scams and Payment errors, so the column adds up to 23 for 21 rules. '
              'Precision: share of flagged payments that carry the label. '
              'Baseline: a simpler rule, scored on the same July payments.')

# ================================================================ 2  what we expected
def s02():
    s = frame('Task and hypotheses', 'Four early predictions changed when we tested them')
    text(s, LEFT, TOP, 12, 'HOW THE FIVE STAGES OF A PAYMENT GUIDED OUR ANALYSIS', 10, ACCENT, True)
    steps = [('Parties', 'accounts, customer types, countries', ['Parties', 'Party details']), ('Who pays whom', 'sender and receiver are paired', ['not recovered']),
             ('The payment', 'time, currency, amount', ['Currency', 'Amounts', 'Time']), ('The route', 'banks, payment type, conversions, duration', ['Routing', 'Institutions', 'Duration']),
             ('Anomalies', 'scams, errors and recall requests', ['Scams', 'Payment errors'])]
    bw = 2.26; by = TOP + 0.28
    for i, (name, what, groups) in enumerate(steps):
        bx = LEFT + i * (bw + 0.2)
        box(s, bx, by, bw, 1.4, fill=LIGHT)
        text(s, bx + 0.14, by + 0.08, bw - 0.28, name, 13, INK, True); text(s, bx + 0.14, by + 0.36, bw - 0.28, what, 11, MUTED, max_h=0.36)
        found = groups != ['not recovered']
        text(s, bx + 0.14, by + 0.78, bw - 0.28, groups, 11, ACCENT if found else MUTED, found, gap=0, max_h=0.58)
        if i < 4: line(s, bx + bw + 0.02, by + 0.7, bx + bw + 0.18, by + 0.7, ACCENT, 1.5, arrow=True)
    text(s, LEFT, by + 1.5, RIGHT - LEFT, '**How the ten groups were set:** we placed each of the 20 columns at the stage of a payment it describes, which gave eleven draft groups, '
                                         'then merged groups that one rule ties together (account and customer type became Parties) and kept apart groups whose rules differ '
                                         '(Scams and Payment errors). A column such as the route can serve several groups. We wrote **35 hypotheses** before opening the file '
                                         '(11 supported in full or in part, 10 revised, 5 rejected, 9 not tested); **12 more** came from the data.', 11.5, max_h=0.8)
    text(s, LEFT, by + 2.16, 12, 'FOUR HYPOTHESES AND HOW THE FILE CHANGED THEM', 10, ACCENT, True)
    end = grid(s, LEFT, by + 2.42, [3.6, 4.35, 4.18],
         [['What we expected', 'What the file showed', 'The rule after the change'],
          ['More banks mean a longer payment', f'The direction holds, but which banks are on the route explains far more ({P.r2(P.bsum):.1f}% against {P.r2(P.cnt):.1f}%)',
           'Add up a time for each bank on the route'],
          ['Businesses make larger payments, and the currency sets the level', 'Sender countries differ widely inside one currency: the euro countries run from USD 54 to 3,075',
           'Compare customer types inside each sender country'],
          ["The customer's bank sets the currency", f"The first bank on the route does: {P.miss['first_bank_percent']}% against {P.miss['sender_bank_percent']}% "
           "when the route leaves out the sender's bank", 'Use the home currency of the first bank on the route'],
          ['Amounts are chosen in US dollars', f"Converted back at that day's rate, {PM.same_pct:.1f}% of amounts are round in their own currency; at the previous day's rate, {PM.before_pct:.1f}%",
           'Choose a round amount in its own currency, then convert at one rate per day']],
         size=11, head=10, pad=0.05)
    if end > BOT + 0.02: PROBLEMS.append(f'slide 2 ends at {end:.2f}')
    footer(s, 'Sources: Swift (2026), pages 1 and 2; UMDAC organisers (personal communication, 16 November 2026), on feature groups. '
              'Order of the stages: Konnova et al. (2021), TMPA-2021 conference presentation.')

# ================================================================ 3  method
def s03():
    s = frame('Methodology', 'How we tested each rule against simpler explanations')
    loop = [('1', 'Hypothesis', 'what we expect, written down first'), ('2', 'Baseline', 'the simplest rule: the score to beat'), ('3', 'Add a factor', 'one at a time, with its new score'),
            ('4', 'Rule out', 'rivals and confounding factors, with numbers'), ('5', 'Second prediction', 'something else that must hold if the rule is true'),
            ('6', 'Check stability', 'test on later payments or other accounts'), ('7', 'Write the rule', 'when it applies, how much, how sure')]
    bw = 1.58; BHL = 1.62
    for i, (n, name, why) in enumerate(loop):
        bx = LEFT + i * (bw + 0.172)
        box(s, bx, TOP, bw, BHL, fill=LIGHT)
        text(s, bx + 0.12, TOP + 0.07, 0.4, n, 18, ACCENT, True); y2 = text(s, bx + 0.12, TOP + 0.43, bw - 0.24, name, 12, INK, True)
        text(s, bx + 0.12, y2 + 0.05, bw - 0.24, why, 11, MUTED, max_h=TOP + BHL - y2 - 0.1)
        if i < 6: line(s, bx + bw + 0.01, TOP + 0.75, bx + bw + 0.16, TOP + 0.75, ACCENT, 1.5, arrow=True)
    cw = 5.85; y0 = TOP + BHL + 0.2
    text(s, LEFT, y0, cw, 'LEARNED BEFORE JULY, CHECKED ON JULY', 10, ACCENT, True)
    text(s, LEFT, y0 + 0.26, 2.7, '7,100,721', 24, INK, True); text(s, LEFT, y0 + 0.7, 2.7, 'payments before July, used to fit most of the rules', 11, MUTED, max_h=0.42)
    text(s, LEFT + 3.05, y0 + 0.26, 2.7, '2,899,279', 24, ACCENT, True); text(s, LEFT + 3.05, y0 + 0.7, 2.7, 'July payments, used to check that the rules stay stable', 11, MUTED, max_h=0.42)
    text(s, LEFT, y0 + 1.28, cw, ['July was seen while the rules were found, so the July check shows that a rule **keeps holding**; it is **not a blind test**. Exact rules are checked on the whole file.',
                                  "Two checks are split differently: the rate of the day is worked out on half of the sender accounts and tested on the other half, July included; "
                                  "the hourly check is given each country's July total.",
                                  '**Mechanism or correlation:** we treat a rule as a likely step of the generator only if it beats the baseline, holds inside each group of a factor '
                                  'it could be confused with, and passes its second prediction; otherwise it is reported as a correlation and tagged as our reading.'], 11, gap=6, max_h=BOT - y0 - 1.28)
    x2 = 6.9; w2 = RIGHT - x2
    text(s, x2, y0, w2, 'HOW TO READ THE SCORES', 10, ACCENT, True)
    yy = y0 + 0.28
    for name, what in [('Correct (accuracy)', 'share of payments given exactly the recorded value'), ('Explained', 'share of the differences between payments that the rule accounts for'),
                       ('Found (recall)', 'share of labelled payments that the rule flags'), ('Precision', 'share of flagged payments that carry the label')]:
        text(s, x2, yy, 1.7, name, 11.5, INK, True); text(s, x2 + 1.75, yy, w2 - 1.75, what, 11, max_h=0.4); yy += 0.37
    text(s, x2, yy + 0.08, w2, 'HOW SURE WE ARE', 10, ACCENT, True)
    yy += 0.34
    for level, what in [('exact', 'observed in every payment of the group named, whole file'), ('holds', 'worked out before July, then tested on July'),
                        ('reading', 'interpretation: fits the numbers, not proved by them')]:
        chip(s, x2, yy, level); text(s, x2 + 1.8, yy + 0.03, w2 - 1.8, what, 11, max_h=0.4); yy += 0.36
    if yy > BOT + 0.05: PROBLEMS.append(f'slide 3 right column ends at {yy:.2f}')
    footer(s, 'Data: Swift UMDAC 2026 payment file, 10,000,000 payments, 30 April to 31 July 2023.')

# ================================================================ 4  data problems
def s04():
    s = frame('Data preparation', 'How we handled missing labels, large amounts and repeated payments')
    yy = grid(s, LEFT, TOP, [2.75, 5.3, 4.08],
              [['Problem', 'Decision and reason', 'Effect on the results'],
               ['Missing labels: payments with no anomaly label', "Kept. A blank label does not prove that a payment is normal (organisers' clarification).",
                'Unlabelled payments are compared as their own group, never as normal payments.'],
               ['Outliers and duplicates: very large amounts, repeated payments', 'Kept. They may be part of the rules we are looking for; removing them would remove the evidence.',
                'Typical (middle) values are used, and labelled groups are compared separately.'],
               ['Small groups; banks and pairs not seen before July', 'Each comparison sets a minimum group size, such as 400 payments per sender bank. A bank or pair new in July gets no prediction.',
                f'A rule applies only where its account, bank or pair is known: for example, known pairs cover {P.cover:.1f}% of July payments with three banks or more.'],
               ['Missing values: hidden parts of a route; free text', 'Gaps and the original text are kept. Only the defined formats are read.', 'A missing value is counted as missing, not as a break of a rule.'],
               ['The two halves of a comparison', 'Both sides of a comparison are scored on the same payments.',
                f'The rate-of-the-day check compares both sides on the same {PM.n_pair:,} payments.'],
               ['Columns that restate other columns', 'Checked, not modelled again: the bank count and the continuity flag follow the route; the token fields follow the details text.',
                'Exact in 10,000,000 of 10,000,000 payments, and in every text that states a token.']], size=12, head=10, pad=0.07)
    by = max(yy + 0.25, 5.7)
    box(s, LEFT, by, RIGHT - LEFT, 0.58, fill=LIGHT); box(s, LEFT, by, 0.05, 0.58, fill=ACCENT)
    text(s, LEFT + 0.2, by + 0.17, 11.7, 'No row was deleted, filled in or rewritten; each filter applies only inside its own calculation.', 12)
    if by + 0.58 > BOT + 0.02: PROBLEMS.append(f'slide 4 ends at {by + 0.58:.2f}')
    footer(s, 'Source: UMDAC organisers (personal communication, 16 November 2026).')

# ================================================================ 5 to 14  group slides not in slides.py
PA, PD, TI, IN, SC, PE = PM.PA, PM.PD, PM.TI, PM.IN, PM.SC, PM.PE
LB = '8DB4FF'

def parties_slide():
    def c1(s, x, y, w, h):
        v = [100, PA.r_bank['match_percent'], PA.r_bank_country['match_percent']]
        one(s, x, y, w, h, ["The account's earlier payments", 'Baseline: most common at its bank', "Baseline: most common in its bank's country"], v, [ORANGE, GREY, GREY],
            [pct(a) for a in v], 125)
    def c2(s, x, y, w, h):
        rows = [(RCV_, f) for RCV_, f in ((PA.RECEIVER, PA.OTHER_FORM), (PA.RECEIVER, PA.IBAN), (PA.SENDER, PA.OTHER_FORM), (PA.SENDER, PA.IBAN))]
        v = [100 * PA.form[r]['bank_conflicting_keys'] / PA.form[r]['repeated_keys'] for r in rows]
        one(s, x, y, w, h, ['Receiver, other number', 'Receiver, IBAN', 'Sender, other number', 'Sender, IBAN'], v, [BLUE, ORANGE, ORANGE, ORANGE], [pct(a) for a in v], 30)
    group_slide('Feature group  ·  Parties', f'Customer type and country stayed fixed in {PA.n_type:,} repeated account profiles',
                'What stays fixed about a customer from one payment to the next?',
                ['**1  Hypotheses.** An account keeps its customer type, its country and its bank; or these follow the bank.',
                 f"**2  Baseline.** The bank's most common country: {PA.r_bank['match_percent']:.1f}% of July receiver records correct.",
                 '**3  Stability test.** Accounts seen twice or more: changes of type, country, bank and text, by number format.',
                 '**4  July check.** Give each July record the country its account had before July.',
                 '**5  The rule.** An account number keeps its customer type and country, and its bank, except receiver numbers that are not IBANs.'],
                f"{PA.r_account['matches']:,} of {PA.r_account['eligible']:,}",
                f"July receiver records of known accounts get the correct country (the bank's usual country: {PA.r_bank['match_percent']:.1f}%).",
                ['exact', 'holds'], f'{PA.n_type:,} accounts',
                [("In July the account, not its bank, gives the receiver's country", f"{PA.r_account['eligible']:,} July receiver records of accounts seen before July.", c1),
                 ('Only receiver numbers that are not IBANs appear at more than one bank', 'Accounts seen at least twice; the rule: never at two banks.', c2)],
                chips_strip([('account', ACCENT), ('keeps type', ORANGE), ('keeps country', ORANGE)]),
                'Each account number is one customer profile, set once, and every payment copies its type and country. **Alternative ruled out:** the bank sets the country '
                f"({PA.r_bank['match_percent']:.1f}% correct).",
                f'An IBAN holds the bank identifier at a fixed place (ISO, 2007), so it cannot move bank. Yet {PA.changed:,} other receiver numbers do.',
                f"Given July volume, earlier records estimate {FR.RECEIVER_LINK_FORECAST['estimated_new_pairs']:,} new bank–receiver links "
                f"on unlabelled payments. The file has {FR.RECEIVER_LINK_FORECAST['actual_new_pairs']:,}.",
                f"Parties dashboard, page {DP['parties_v4']}. ISO 13616-2 (2007). "
                'https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf Good & Toulmin (1956) provides the count method.')

def party_details_slide():
    def c1(s, x, y, w, h):
        r_own = 100 * PD.r_match / PD.r_scope; r_snd = 100 * PD.r_sender_bank / PD.r_scope
        v = [100, r_own, PD.chance, r_snd, PD.chance_sender]
        one(s, x, y, w, h, ["Sender: its bank's country", "Receiver: its bank's country", 'Baseline: by chance', "Receiver: sender's bank country", 'Baseline: by chance'],
            v, [ORANGE, BLUE, GREY, BLUE, GREY], [pct(a) for a in v], 125, gap=45)
    def c2(s, x, y, w, h):
        cuts = (32, 33, 34, 35)
        nm = [(PD.names['checked'] - PD.names[f'fit_cut_{c}']) / 1000 for c in cuts]; ad = [(PD.addresses['checked'] - PD.addresses[f'fit_cut_{c}']) / 1000 for c in cuts]
        bars(s, x, y, w, h, [f'Cut after {c}' + (' (the rule)' if c == 33 else '') for c in cuts], [('Business names', nm, BLUE, {1: ORANGE}), ('Addresses', ad, LB, {1: ORANGE})],
             [[f'{v:.1f}k' if v else '0' for v in nm], [f'{v:.1f}k' if v else '0' for v in ad]], vmax=66, gap=45)
    group_slide('Feature group  ·  Party details', 'Every identifiable sender address names the sending bank\'s country',
                'What do the name and address of a sender and a receiver tell about them?',
                ["**1  Hypotheses.** The details name the bank's country, and no line is longer than 35 characters.",
                 f'**2  Baseline.** Countries paired by chance: {PD.chance:.1f}% match.',
                 "**3  Country and cut tests.** Each detail's country against its bank's; blocks cut after 32 to 35 characters.",
                 f"**4  Receiver pattern.** The 16 largest bank countries, Z to A, against their receivers' usual country, A to Z: correlation {PD.link:.2f}, {abs(PD.link_shuffled):.2f} after shuffling.",
                 "**5  The rule.** A sender's details name its bank's country; a receiver's country is fixed per account; long lines are cut after 33 characters."],
                '100%',
                f"of the {PD.s_scope:,} sender texts with one identified country name the sending bank's country; receivers {pct(100 * PD.r_match / PD.r_scope)}, below chance ({PD.chance:.2f}%).",
                ['exact', 'reading'], 'alphabet ladder',
                [("The sender's details name its bank's country; the receiver's do not", 'Details that name one country. Whole file.', c1),
                 ('Only a cut after 33 characters fits every name and address', 'Blocks that do not fit, in thousands, for each place of the cut.', c2)],
                chips_strip([("sender: bank's country", ORANGE), ('line cut after 33', ORANGE)]),
                "The sending bank fills in its own customer's verified record; a receiver needs only a name and an account (FATF, n.d.). "
                "Lines follow the Swift MT layout of 33 characters (PMPG, 2019). **Alternative ruled out:** receivers copy their bank's country "
                f"(only {pct(100 * PD.r_match / PD.r_scope)}, below the {PD.chance:.2f}% expected by chance).",
                'No banking reason is known for receiver countries that run from Z to A across banks; we read it as a generator ordering step.',
                f"Checkable name blocks account for {100 * PD.names['checked'] / PD.N['party_texts']:.1f}% of all party texts. Ladder correlation {PD.activity['51 or more']:.2f} for accounts with 51 payments or more, {PD.activity['1']:.2f} for one payment.",
                f"Party details dashboard, page {DP['party_details_v4']}. " 'Sources: FATF. (n.d.). Recommendation 16. '
                'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382 ; PMPG. (2019). Structured ordering and beneficiary customer data in payments. '
                'https://www.swift.com/sites/default/files/documents/pmpg_structured_customer_data_mpg.pdf')

def time_slide():
    def c1(s, x, y, w, h):
        ly = legend_row(s, x + 0.12, y, w - 0.24, [('The rule: round target', ORANGE), ('The file', BLUE)]); h -= ly - y; y = ly
        cd = CategoryChartData(); cd.categories = [str(i + 1) for i in range(13)]
        cd.add_series('The rule: round target', [v / 1000 for v in PM.WV['targets']]); cd.add_series('The file', [v / 1000 for v in PM.WV['weeks']])
        ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
        ch.has_title = False; ch.has_legend = False; ch.font.size = Pt(10); ch.font.name = 'Arial'; ch.font.color.rgb = RGBColor.from_string(INK)
        plot = ch.plots[0]; plot.gap_width = 35; plot.overlap = -5; plot.vary_by_categories = False
        for ser, col in zip(plot.series, (ORANGE, BLUE)):
            ser.format.fill.solid(); ser.format.fill.fore_color.rgb = RGBColor.from_string(col)
        for i, v in enumerate(PM.WV['targets']):                             # the round target above each orange bar
            dl = plot.series[0].points[i].data_label; dl.position = XL_LABEL_POSITION.OUTSIDE_END
            tf = dl.text_frame; tf.text = f'{v // 1000:,}'
            r = tf.paragraphs[0].runs[0]; r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = RGBColor.from_string(INK)
        va = ch.value_axis; va.maximum_scale = 1400; va.minimum_scale = 0; va.visible = False; va.has_major_gridlines = False
        ca = ch.category_axis; ca.format.line.color.rgb = RGBColor.from_string(RULE); ca.has_major_gridlines = False
        ca.tick_labels.font.size = Pt(10); ca.tick_labels.font.color.rgb = RGBColor.from_string(INK)
    def c2(s, x, y, w, h):
        C = TI.C; keys = ['Global earlier profile', 'Shared template / within-day shift', 'Shared template / whole-week shift', 'Own earlier 168-slot profile']
        v = [C[k] for k in keys]
        one(s, x, y, w, h, ['Baseline: one worldwide pattern', 'Rival: shifted inside the day', 'Shifted along the week', "Rival: each country's own"], v, [GREY, GREY, ORANGE, GREY], [f'{a:.1f}%' for a in v], 25)
    group_slide('Feature group  ·  Time', f'Local time shifts explain {TI.explained:.1f}% of variation in July hourly counts when country totals are known',
                'When in the week are payments sent?',
                ["**1  Hypotheses.** One worldwide clock, a shift inside the day or along the week, or each country's own pattern.",
                 f'**2  Baseline.** One pattern with no shift: {TI.explained_one:.1f}% explained.',
                 "**3  Fit.** Patterns, shifts and the week boundary are learned before July; each week is compared with the nearest multiple of 50,000 and with other start days.",
                 f"**4  July check.** Hourly counts for {TI.countries_of_day_check} countries, given July country totals; weekly placement error, {TI.G['groups']} countries.",
                 "**5  The rule.** One weekly pattern, shifted by whole hours per country; weekly totals sit near multiples of 50,000."],
                f'{TI.explained:.1f}%  against  {TI.explained_one:.1f}%',
                f"of the hourly differences explained, with the shift and without it. Each week lies within {PM.WV['max_pct_before_july']:.2f}% of a round total before July, {PM.WV['max_pct_july']:.2f}% in July.",
                ['holds'], 'patterns and shifts learned before July',
                [("Each week lies close to a round total", f"Thousands of payments in weeks 1 to 13 (10 to 13: July); the targets add up to {PM.WV['targets_sum']:,}.", c1),
                 ("One shared pattern, shifted along the week, fits almost as well as each country's own", 'July payments placed in another hour of the week; the file itself is 0%. Lower is better.', c2)],
                chips_strip([('round weeks', ACCENT), ('one pattern', ACCENT), ('+ country shift', ORANGE)]),
                "People and firms pay in working hours on working days, and each country's day starts at its own hour. **Alternative ruled out:** one worldwide clock "
                f"({TI.C['Global earlier profile']:.1f}% of July payments in another hour, against {TI.C['Shared template / whole-week shift']:.1f}%).",
                "Saudi banks' remittance centres work Sunday to Thursday (Saudi Central Bank, 2018). "
                "In the file every country is quiet on Saturday and Sunday. On the eight holiday dates tested, no country dips more than the others.",
                f"The shifts match January time zones for {FR.TZ_JANUARY} of {FR.TZ_COUNTRIES} countries (IANA, 2026): no summer time. The order of the weekly round totals follows no pattern we found.",
                f"Time dashboard, page {DP['time_v4']}. " f'Sources: {FR.SAMA_RULE} ; {FR.IANA}')

def institutions_slide():
    def c1(s, x, y, w, h):
        lab = {r[0]: r for r in IN.labels}
        order = ['No anomaly label', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement scam']
        v = [100 * lab[n][3] / lab[n][1] for n in order]
        one(s, x, y, w, h, ['No label', 'Typing mistake', 'Duplicate', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement'], v,
            [GREY, GREY, GREY, GREY, ORANGE, ORANGE, ORANGE], [pct(a) for a in v], 7.5, gap=40)
    def c2(s, x, y, w, h):
        a = [IN.july_s, IN.july_r, IN.N['july_both_missing_percent']]; b = [IN.before_s, IN.before_r, IN.independent]
        bars(s, x, y, w, h, ["Sender's bank", "Receiver's bank", 'Both banks'], [('July: the file', a, BLUE), ('Earlier rates and their independence benchmark', b, ORANGE)],
             [[f'{v:.2f}%' if v > 1 else f'{v:.3f}%' for v in a], [f'{v:.2f}%' if v > 1 else f'{v:.3f}%' for v in b]], vmax=6.5, gap=45)
    group_slide('Feature group  ·  Institutions', 'Each customer bank was absent from about one route in twenty',
                "Does every route start and end at the customers' own banks?",
                ['**1  Hypotheses.** A missing bank depends on the customer type, the payment type, the bank, or nothing.',
                 f"**2  Group test.** Share missing for each pair of customer types and each payment type; {IN.spread['banks']:,} sender banks against chance.",
                 f'**3  Independence test.** If the ends were independent, both banks would be missing in {IN.independent}% of payments.',
                 '**4  July check and labels.** July against before July, and each anomaly label.',
                 "**5  The rule.** At each end, on its own, the customer's bank is missing in about 1 route in 20; a scam keeps its receiver's bank."],
                f'{IN.july_s:.2f}% and {IN.july_r:.2f}%',
                f"of July payments miss the sender's and the receiver's bank (before July {IN.before_s:.2f}% and {IN.before_r:.2f}%).",
                ['holds', 'exact'], f'scams: 0 of {IN.n_scam:,}',
                [("A scam payment always reaches the receiver's bank", "Payments missing the receiver's bank, by label; the rule: never for a scam.", c1),
                 ('Both banks are missing about as often as chance gives', 'Share of payments without a label missing the bank.', c2)],
                chips_strip([('each end: 1 in 20', ACCENT), ('scam: bank always kept', ORANGE)]),
                "The record may start after the customer's bank has handed the payment on; a scam needs its receiving account, so that bank stays. **Alternative ruled out:** some banks drop out more; "
                f"the {IN.spread['banks']:,} banks spread only as chance gives ({IN.spread['actual_percent']:.2f} percentage points).",
                'The ordering institution starts the transfer and the beneficiary institution receives it (FATF, n.d.). The file leaves one of them out of about 1 route in 20.',
                f'It tells how often a bank is left out, not for which payment or why. Only the {IN.TESTED["tested"]:,} larger sender banks were compared.',
                f"Institutions dashboard, page {DP['institutions_v4']}. " 'Source: Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. '
                'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382')

def scams_slide():
    def c1(s, x, y, w, h):
        v = [SC.pool_precision, SC.scam_rate, 100 * SC.full_found / SC.full_marked, 100 * SC.simple_found / SC.simple_marked]
        one(s, x, y, w, h, ['Paid to a listed account', 'Baseline: any July payment', 'Romance series rule', 'Same pair, varying amounts, two-hour gaps'], v, [ORANGE, GREY, ORANGE, GREY],
            [f'{SC.pool_precision}%', f'{SC.scam_rate}%', pct(v[2]), pct(v[3])], 125, gap=45)
    def c2(s, x, y, w, h):
        pool = {r[0]: r for r in SC.pool}
        order = ['Romance scam', 'CEO scam', 'Account replacement scam', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'No anomaly label']
        v = [100 * pool[n][2] / pool[n][1] for n in order]
        one(s, x, y, w, h, ['Romance scam', 'CEO scam', 'Account replacement', 'Typing mistake', 'Duplicate', 'Customer recall', 'No label'], v,
            [ORANGE, ORANGE, ORANGE, GREY, GREY, GREY, GREY], [pct(a) for a in v], 85, gap=40)
    group_slide('Feature group  ·  Scams', f'Earlier scam recipients received {SC.pool_share}% of July scam payments',
                'Which payments are scams, and how can a bank spot them?',
                ['**1  Hypotheses.** Scams share payees. Romance scams form series.',
                 f'**2  Baselines.** Overall scam rate {SC.scam_rate}%. For series: the same individual and payee, varying amounts, gaps of up to two hours.',
                 f'**3  List test.** Flag payments to {SC.N["pool_accounts_before_july"]} known scam payees.',
                 f'**4  Series test.** Require a new pair and the same currency, route and duration. Before July, each amount was about 1.5 times the one before.',
                 f'**5  The rule.** Use the earlier payee list for scams and the series signature for romance.'],
                f'{SC.pool_precision}%  against  {SC.scam_rate}%',
                f'July precision against the scam base rate. The list found {SC.pool_share}% of scams; the series rule found {SC.series_found} of {SC.series_labelled} romance payments in completed groups.',
                ['holds', 'exact'], 'kind of sender',
                [('Flags from the rules are correct far more often than the baselines', 'July: share of the flagged payments that carry a scam label.', c1),
                 ('Scam payments go back to listed accounts; other payments almost never do', 'July payments paid to a listed account, by label.', c2)],
                chips_strip([('listed receiver', ORANGE), ('series × 1.5', ORANGE)]),
                'Criminals send victims\' money to mule accounts to hide who they are (FDIC OIG, n.d.). UK romance cases are almost all on personal accounts; CEO fraud mostly hits businesses (UK Finance, 2026). '
                f'**Alternative ruled out:** a new account for every scam ({SC.pool_share}% of July scams go to a listed one).',
                'A real romance scam runs longer, with 9.7 payments per case on average (UK Finance, 2026). In the file a series has 2 to 8 payments, minutes apart.',
                f'The list misses {100 - SC.pool_share:.1f}% of July scams; {100 - SC.pool_precision:.1f}% of flags are unlabelled. '
                'Account replacement victims with ordinary payments fit a draw weighted by payments; how CEO victims are chosen is unknown.',
                f"Scams dashboard, page {DP['scams_v4']}. " f'Sources: {FR.FDIC} ; UK Finance. (2026). Annual fraud report 2026. '
                'https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf')

def payment_errors_slide():
    def c1(s, x, y, w, h):
        v = [100 * f / m for f, m in PE.copy_steps]
        one(s, x, y, w, h, ['Same account pair, two-hour gaps', '+ the same amount', '+ currency, route and duration'], v, [GREY, GREY, ORANGE], [pct(a) for a in v], 125, gap=55)
    def c2(s, x, y, w, h):
        nm = {'Moves by whole decimal places (our rule)': 'Moves by whole decimal places', 'Any factor, bell-shaped spread (rival)': 'Rival: any factor, bell-shaped',
              'Any factor, even spread (rival)': 'Rival: any factor, even spread', 'No change (an ordinary amount)': 'Baseline: no change'}
        rows = PM.TYP['sizes']; v = [r['largest gap to the actual July size ranges (points)'] for r in rows]
        one(s, x, y, w, h, [nm[r['explanation']] for r in rows], v, [ORANGE if 'our rule' in r['explanation'] else GREY for r in rows], [f'{a:.1f}' for a in v], 70, gap=50)
    prec = 100 * PE.copies_found / (PE.copies_found + PE.copies_others)
    group_slide('Feature group  ·  Payment errors', f'Repeated payment details found all {PE.copies_labelled} July duplicates in completed groups',
                'How can a bank tell a payment error from an ordinary payment?',
                ['**1  Hypotheses.** A duplicate repeats a payment; a typing mistake moves the decimal point of the amount.',
                 '**2  Baselines.** Same account pair, gaps of up to two hours. For sizes, no change or any factor.',
                 f'**3  Tests.** {PE.n_groups} groups before July: the account pair, then amount, currency, route and duration; five size moves.',
                 '**4  July check.** Duplicates in completed groups and against earlier records only; July sizes.',
                 '**5  The rule.** Duplicates match on both accounts, amount, currency, route and duration, with gaps of up to two hours. Typing mistakes shift the decimal point.'],
                f'{PE.copies_found} of {PE.copies_labelled}',
                f'July duplicates found, precision {pct(prec)}; account pair and timing alone: precision {pct(100 * PE.copy_steps[0][0] / PE.copy_steps[0][1])}. '
                f"The five-move model's largest size-band gap is {PE.gap:.1f} percentage points against the expected mix.",
                ['holds'], 'rules learned before July',
                [('The account pair and timing alone are not enough to find a duplicate', 'July: share of flagged payments labelled duplicate.', c1),
                 ('Moves by whole decimal places fit July better than any rival', 'Largest gap to the July size ranges, in percentage points, one simulated draw; the file itself is 0. Lower is better.', c2)],
                chips_strip([('copy within 2 hours', ORANGE), ('amount × 10, 100, 1,000', ORANGE)]),
                'Someone sends a payment twice, or adds or drops zeros. Swift Payment Controls can alert on or block repeats of the same amount and currency within 1 or 24 hours (Swift, 2025). **Alternative ruled out:** a mistake multiplies by any factor '
                f"({PM.TYP['sizes'][1]['largest gap to the actual July size ranges (points)']:.1f} percentage points off in one simulated draw, against {PM.TYP['sizes'][0]['largest gap to the actual July size ranges (points)']:.1f}).",
                'Payments totalling USD 280 were credited as USD 81 trillion after 15 pre-filled zeros were left in (The Irish Times, 2025). In the file no move exceeds 10,000 times the amount.',
                f'Matching each completed route and duration to earlier records finds {PE.copies_arrive} of {PE.copies_labelled}. No reason or outcome is recorded for the {PE.N["customer_recall"]} recall requests.',
                f"Payment errors dashboard, page {DP['payment_errors_v4']}. " 'Sources: Swift. (2025, January). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download ; '
                'The Irish Times. (2025, February 28). https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss')

# ================================================================ 15  the rules together
def s15():
    s = frame('The rules together', 'One payment, step by step: ten groups of rules rebuild most of a July payment')
    text(s, LEFT, TOP, RIGHT - LEFT, '**Taken as given:** the accounts (who pays whom) and the route (the banks, in order). The ten groups below rebuild the rest, each as far as its result shows.', 12, max_h=0.42)
    CW = (RIGHT - LEFT - 4 * 0.12) / 5; CH = 1.55; y0 = TOP + 0.3
    for i, (grp, rule, num, guess, levels) in enumerate(P.STEPS):
        r, c = divmod(i, 5); x = LEFT + c * (CW + 0.12); y = y0 + r * (CH + 0.1)
        box(s, x, y, CW, CH, line=RULE)
        text(s, x + 0.12, y + 0.08, CW - 0.24, f'{i + 1}  {grp.upper()}', 10, ACCENT, True)
        text(s, x + 0.12, y + 0.3, CW - 0.24, rule, 11, INK, lead=1.12, max_h=0.56)
        text(s, x + 0.12, y + 0.88, CW - 0.24, num, 14, ORANGE, True, max_h=0.26)
        text(s, x + 0.12, y + 1.14, CW - 0.24, guess, 10, MUTED, lead=1.1, max_h=0.34)
    y = y0 + 2 * CH + 0.1 + 0.14
    text(s, LEFT, y, 8, 'WHAT THE TESTS CHANGED IN WHAT WE EXPECTED', 10, ACCENT, True)
    changes = [f"**Expected:** the customer's bank sets the currency. **Found:** the first bank does: {P.miss['first_bank_percent']}% against {P.miss['sender_bank_percent']}%.",
               f'**Expected:** each extra bank adds time. **Found:** which banks, not how many: {P.r2(P.bsum):.1f}% against {P.r2(P.cnt):.1f}%.',
               f'**Expected:** amounts are chosen in US dollars. **Found:** round in their own currency, at one rate per day: {PM.same_pct:.1f}% round, {PM.before_pct:.1f}% with the day before\'s rate.']
    cw = (RIGHT - LEFT - 2 * 0.15) / 3; yy = y + 0.26
    hh = max(height(c, 11, cw - 0.28) for c in changes) + 0.22
    for k, ch in enumerate(changes):
        x = LEFT + k * (cw + 0.15); box(s, x, yy, cw, hh, fill=LIGHT); text(s, x + 0.14, yy + 0.11, cw - 0.28, ch, 11, INK)
    end = text(s, LEFT, yy + hh + 0.12, RIGHT - LEFT, '**Not recovered:** who pays whom; how many payments are made in a week; why a customer recalls a payment; what makes a pair of banks Covered.', 11)
    if end > BOT + 0.02: PROBLEMS.append(f'slide 15 ends at {end:.2f}')
    footer(s, 'Results are of three kinds (right, explained, found) and are not added into one number. July was seen while the rules were found, so it tests whether a rule keeps '
              'holding. Source: Overview dashboard.')

# ================================================================ 16  the generated file
def pitch_cards(s, cards, y=TOP, h=2.55):
    width = (RIGHT - LEFT - 0.36) / 3
    for i, (heading, metric, detail) in enumerate(cards):
        x = LEFT + i * (width + 0.18)
        box(s, x, y, width, h, fill=LIGHT if i == 0 else None, line=RULE)
        content = label(s, x + 0.18, y + 0.18, heading, w=width - 0.36)
        content = text(s, x + 0.18, content + 0.07, width - 0.36, metric, 23, ACCENT, True) + 0.13
        end = text(s, x + 0.18, content, width - 0.36, detail, 14, INK)
        if end > y + h - 0.12: PROBLEMS.append(f'Pitch card {heading} ends at {end:.2f}')


def s16():
    reports = [json.loads((GEN.parent / 'generation_v10' / f'final-{seed}.json').read_text()) for seed in (2026, 7, 42)]
    assert all(all(r['gates'].values()) and r['rows'] == 10_000_000 for r in reports)
    july = [r['metrics']['july'] for r in reports]
    source = july[0]['source']
    gaps = {}
    for r in reports:
        for g in r['distribution_gaps']: gaps.setdefault((g['period'], g['feature']), []).append(g['v10_pp'])
    worst = sorted(((max(v), k) for k, v in gaps.items()), reverse=True)
    typical = median(max(v) for v in gaps.values())
    under1 = sum(max(v) < 1 for v in gaps.values())
    s = frame('Rebuilding the file from the rules', f'The rebuild stays within one percentage point in {under1} of {len(gaps)} distribution comparisons')
    assert worst[0][1] == ('July', 'sender_country x receiver_country') and worst[1][1] == ('July', 'sender_country x receiver_bank_country') and worst[2][0] < 2
    n_checks = len(reports[0]['structural_checks'])
    if MODE == '15':
        pitch_cards(s, [
            ('STRUCTURE', f'{n_checks} of {n_checks}',
             'Checks passed in each of three rebuilds of 10 million payments, including a consistent profile for each account.'),
            ('DISTRIBUTIONS', f'{under1} of {len(gaps)}',
             f'Comparisons below one percentage point across all three seeds. The median gap, using the worst seed per comparison, is {typical:.2f} points.'),
            ('LARGEST ACCOUNT-LEVEL MISS', f'{FR.TOP1_FILE:.1f}% vs {min(FR.TOP1_V10):.1f}%',
             "The busiest receiver's July share at its bank, in the file and in V10."),
        ])
        y = label(s, LEFT, 4.44, 'WHAT WE TRIED AFTER PRELIM', w=7)
        text(s, LEFT, y, RIGHT - LEFT,
             f'Using earlier addresses raised the busiest-receiver share to {min(FR.TOP1_RH):.1f}–{max(FR.TOP1_RH):.1f}% and made some receiver-country gaps up to {FR.RH_WORSE:.2f} percentage points larger. We retained V10.', 15)
        footer(s, 'The rebuild draws new payments from recovered rules. The full deck gives the generation steps and distribution gap definitions.')
        return
    text(s, LEFT, TOP, 7.0, 'HOW THE RULES BUILD A PAYMENT, IN ORDER', 11, ACCENT, True)
    gend = grid(s, LEFT, TOP + 0.3, [1.25, 3.85, 2.0], [['Step', 'Rule and number', 'Random part'],
         ['Parties', 'Each account has one type and country, set once', 'synthetic accounts and bank links drawn from earlier patterns'],
         ['Time', 'One weekly pattern, shifted by whole hours per country; weekly totals near multiples of 50,000', 'the hour of each payment'],
         ['Route', 'Known endpoint pairs fix the type on routes with at least three banks', 'a hidden part: 5% chance at each place'],
         ['Currency', "First bank's home currency; one conversion per currency-zone change", 'another currency for 6.6%'],
         ['Amount', 'Sender country level × 7.4 for each business side', 'bell curve on a log scale'],
         ['Duration', "Sum of each bank's own time; some bank pairs add a fixed delay", 'small noise'],
         ['Details', "Sender details use bank country. Fixed layouts break after 33 characters.", 'Faker writes names and addresses'],
         ['Anomalies', 'Romance series about 1.5 times per step; duplicates within two hours; decimal moves', 'which payments are hit']],
         size=10.5, head=9.5, pad=0.05)
    x2 = 8.75
    yy = text(s, x2, TOP, RIGHT - x2, 'HOW CLOSE THE REBUILD IS', 11, ACCENT, True) + .13
    yy = text(s, x2, yy, RIGHT - x2, f"Three rebuilds of 10 million payments, one per random seed, all pass **{n_checks} of {n_checks}** structural checks, including one profile per account.", 13) + .2
    yy = text(s, x2, yy, RIGHT - x2, f"Across **{len(gaps)} distribution comparisons**, {under1} stay below one percentage point in every run; the median gap, taking the worst seed, is **{typical:.2f} percentage points**.", 13) + .2
    yy = text(s, x2, yy, RIGHT - x2, f"The largest July gaps (sender against receiver country, {worst[0][0]:.2f} percentage points; against receiver-bank country, {worst[1][0]:.2f}) "
                                     f"are {worst[0][0] - FR.CHANCE_RC:.2f} and {worst[1][0] - FR.CHANCE_BC:.2f} above the simulated average ({FR.CHANCE_RC:.2f} and {FR.CHANCE_BC:.2f}).", 13) + .2
    words = {4: 'four'}
    yy = text(s, x2, yy, RIGHT - x2, f"**Clearest miss:** a bank's busiest receiver gets {FR.TOP1_FILE:.1f}% of its July payments in the file, {min(FR.TOP1_V10):.1f}% in the rebuild. "
                                     f"Choosing the receiver before its address shows a country gives {min(FR.TOP1_P5):.1f}%, but {words[FR.P5_WORSE_COUNT]} receiver-country gaps "
                                     f"grow by up to {FR.P5_WORSE:.2f} percentage points, so the change is not adopted.", 13) + .2
    rtext = (f"Romance scams in July: first payment median USD {min(q['v10']['median_usd'] for q in july):.0f} to {max(q['v10']['median_usd'] for q in july):.0f} "
                                                 f"against {source['median_usd']:.2f} in the file; each payment {min(q['v10']['median_growth'] for q in july):.2f} to "
                                                 f"{max(q['v10']['median_growth'] for q in july):.2f} times the one before, against {source['median_growth']:.2f}.")
    if yy - .2 > BOT + 0.02: PROBLEMS.append(f'slide 15 right column ends at {yy - .2:.2f}')
    rw = 7.1; rh = height(rtext, 11.5, rw - .28) + 0.24; ry = gend + 0.2
    if ry + rh > BOT + 0.02: PROBLEMS.append(f'slide 15 romance box ends at {ry + rh:.2f}')
    box(s, LEFT, ry, rw, rh, fill=LIGHT)
    text(s, LEFT + .14, ry + .12, rw - .28, rtext, 11.5)
    footer(s, 'Each rebuild generates new rows from patterns fitted before July. Gaps use total variation for categorical shares and the largest cumulative-share difference for amounts and durations.')

def s17():
    title = ('Receiver choice and new routes are the hardest rules to recover' if MODE == '15'
             else 'Four in five July payments from known senders went to payees outside their pre-July history')
    s = frame('Limits of reconstruction', title)
    p = PM._payee
    pairs, receiver_links = FR.PAIR_FORECAST, FR.RECEIVER_LINK_FORECAST
    covered, route_score = FR.COVERED_FOLLOWUP, FR.COVERED_AFTER
    if MODE == '15':
        pitch_cards(s, [
            ('NEW BANK–RECEIVER LINKS', f'{receiver_links["estimated_new_pairs"]:,}',
             f'Estimated at July volume, against {receiver_links["actual_new_pairs"]:,} in the file. '
             f'{FR.NEW_TO_BANK_PCT:.1f}% of unlabelled July payments went to a receiver new to its bank.'),
            ('COVERED ON NEW PAIRS', f'{route_score["auc_july"]:.3f} AUC',
             f'Using the observed first route, {route_score["top_group_precision"]:.1%} of the top '
             f'{covered["july_covered"]:,} ranked pairs were Covered.'),
            ('NEW-PAIR VOLUME', f'{pairs["estimated_new_pairs"]:,}',
             f'Estimated new July bank pairs from earlier frequencies, given July volume. The file has {pairs["actual_new_pairs"]:,}.'),
        ])
        y = label(s, LEFT, 4.44, 'WHAT STILL HAS NO RULE', w=7)
        text(s, LEFT, y, RIGHT - LEFT,
             'Individual currency switches, the order of weekly volume targets and the choice of CEO scam victims remain open. Recall reasons and outcomes are absent from the file.', 15)
        footer(s, 'Pairs use routes of at least three banks. Covered ranking supplies the route. Count estimates use Good & Toulmin (1956).')
        return
    w = 6.03
    text(s, LEFT, TOP, w, 'PAYEE CHOICE  ·  JULY', 11, ACCENT, True)
    yy = text(s, LEFT, TOP+.34, w, f"{p['known']:,} unlabelled July payments came from senders with an unlabelled payment before July.", 13) + .18
    yy = grid(s, LEFT, yy, [4.52,1.48],
              [['Prediction from pre-July records','Share correct'],
               ['The sender\'s most recent payee', f"{100*p['recent']/p['known']:.2f}%"],
               ['The sender\'s most frequent payee', f"{100*p['top1']/p['known']:.2f}%"],
               ['The bank\'s most frequent payee', f"{100*p['bank1']/p['known']:.2f}%"],
               ['Any payee this sender had paid before', f"{100*p['known_edge']/p['known']:.2f}%"]], size=12, head=10, pad=.095)
    text(s, LEFT, yy+.22, w, f"At July volume, earlier frequencies estimate {receiver_links['estimated_new_pairs']:,} new bank–receiver links "
                            f"on unlabelled payments. The file has {receiver_links['actual_new_pairs']:,}. Which receiver is chosen remains open.", 12)
    x = 7.05
    text(s, x, TOP, RIGHT-x, 'OTHER OPEN QUESTIONS', 11, ACCENT, True)
    y = TOP+.34
    for heading, body in [
        ('New bank pairs and Covered routes', f"Of {pairs['actual_new_pairs']:,} new July pairs, {covered['july_covered']:,} were Covered. "
                                             f"Copying the reverse route flagged {P.NEW_PAIRS['reverse_flagged']} and got {P.NEW_PAIRS['reverse_right']} right. "
                                             f"Using the first observed route raises AUC to {route_score['auc_july']:.3f}. "
                                             f"Earlier frequencies estimate {pairs['estimated_new_pairs']:,} new pairs at July volume."),
        ('Weekly volume and scam victims', 'Weekly totals cluster near round targets; their order is unresolved. Account replacement victims with an ordinary '
                                           'payment look drawn in proportion to their payments, but the business result depends on including all victims. '
                                           'How CEO victims are chosen is not known.'),
        ('Details the file never recorded', 'Only total duration is observed. There are no per-bank timestamps, recall reasons or recall outcomes. Banking arrangements and customer motives are interpretations.')]:
        y = text(s, x, y, RIGHT-x, heading, 13, INK, True) + .055
        y = text(s, x, y, RIGHT-x, body, 12, INK) + .20
    footer(s, 'Payee history uses earlier months. Count estimates use Good & Toulmin (1956). Pairs use routes of at least three banks. See the Parties and Routing dashboards.')

def s18():
    s = frame('Conclusion and proposed solutions', 'Three uses: expected values, consistency checks and a scam review list')
    cw = (RIGHT - LEFT - 0.5) / 3
    cols = [('Explain', 'what a payment should look like',
             [f'**Duration** from the banks on the route, once the route is known ({P.r2(P.bsum):.1f}% of the differences).',
              f'**Amount** from customer types, sender country and the sender\'s bank ({P.am_r2:.1f}%): judge an amount against its own expected amount, not one limit for everyone.'],
             'Both give an expected value to compare each payment with.'),
            ('Check', 'where the rules apply',
             ['**Payment type** from known endpoint pairs on routes with three or more banks.', '**Conversions** from currency-zone changes.', '**Account type and country** from an earlier profile when available.'],
             'Once the route is known, check any mismatch.'),
            ('Prioritise', 'where to look first',
             [f'**Receiver on the list** of earlier scam accounts: {SC.pool_precision}% of flagged July payments are scams, against {SC.scam_rate}% of all; it finds {SC.pool_share}% of them.',
              f'**Duplicates:** {PE.copies_found} of {PE.copies_labelled} in completed groups. Matching a completed payment to earlier records finds {PE.copies_arrive}.'],
             'A match can prioritise a payment for review.')]
    for i, (name, sub, items, clock) in enumerate(cols):
        x = LEFT + i * (cw + 0.25)
        box(s, x, TOP, cw, 3.5, fill=LIGHT); box(s, x, TOP, cw, 0.06, fill=ACCENT)
        text(s, x + 0.2, TOP + 0.2, cw - 0.4, name, 20, ACCENT, True); text(s, x + 0.2, TOP + 0.6, cw - 0.4, sub, 12, MUTED)
        text(s, x + 0.2, TOP + 1.02, cw - 0.4, items, 12.5, gap=8, max_h=1.85)
        text(s, x + 0.2, TOP + 2.95, cw - 0.4, clock, 11, MUTED, max_h=0.5)
    text(s, LEFT, TOP + 3.75, RIGHT - LEFT, 'With 7,006 labelled payments in 10,000,000 (0.07%), a flag is useful only if it is precise.', 12.5, max_h=0.65)
    footer(s, '')

# ================================================================ implementation and expected impact
def s_impl():
    I = FR.IMPACT
    s = frame('Implementation and expected impact', f"Reviewing {I['flagged_july_payments']:,} flagged July payments finds {I['scam_payments_flagged']} scam payments; "
                                                     'as many random reviews would find about one')
    if MODE == '15':
        pitch_cards(s, [
            ('REVIEW YIELD', f"{I['precision_pct']}%",
             f"{I['scam_payments_flagged']:,} scams among {I['flagged_july_payments']:,} flags. The overall July scam rate was {I['scam_rate_pct']}%."),
            ('SCAM PAYMENTS FOUND', f"{I['share_found_pct']}%",
             f"The flags cover USD {FR.IMPACT_USD_FOUND:.1f} million of the USD {FR.IMPACT_USD_ALL:.1f} million in July scam payments."),
            ('REVIEW WORKLOAD', f'{FR.IMPACT_NOT_SCAM:,}',
             'Flagged July payments without a scam label. Reviewers still need to assess each flag.'),
        ])
        y = label(s, LEFT, 4.44, 'HOW TO PILOT IT', w=7)
        text(s, LEFT, y, RIGHT - LEFT,
             'Start with historical payments. Put flags into a review queue and track the share confirmed as scams, the share found and the time spent reviewing.', 15)
        footer(s, 'Results are from the July payment file. The full deck also gives the duplicate, duration and consistency checks.')
        return
    med, p90, base = (float(P.bsum['median_abs_error_seconds']), float(P.bsum['p90_abs_error_seconds']), float(P.cnt['median_abs_error_seconds']))
    end = grid(s, LEFT, TOP, [1.75, 2.8, 5.45, 2.133], [['Use', 'What it does', 'July result on the file', 'Workload in July'],
         ['Scam review list', 'Flags a payment whose receiver got scam money before July',
          f"{I['scam_payments_flagged']} of the {I['flagged_july_payments']:,} flags are scams ({I['precision_pct']}%; all payments: {I['scam_rate_pct']}%). "
          f"The flags cover {I['share_found_pct']}% of July scam payments and USD {FR.IMPACT_USD_FOUND:.1f} million of the USD {FR.IMPACT_USD_ALL:.1f} million paid in July scams.",
          f"{I['flagged_per_million_july_payments']:,.0f} per million payments; {FR.IMPACT_NOT_SCAM:,} flags are not scams"],
         ['Duplicate check', 'Matches a payment to an earlier one with the same details within two hours',
          f"{PE.copies_found} of {PE.copies_labelled} duplicates in completed groups, {PE.copies_others} other flags (precision "
          f"{pct(100 * PE.copies_found / (PE.copies_found + PE.copies_others))}); checking each payment as it arrives finds {PE.copies_arrive} of them.",
          f"{PE.copies_found + PE.copies_others} flags"],
         ['Expected duration', 'Gives the expected time from the banks on the route',
          f"{P.w30(P.bsum):.1f}% within 30 seconds of the recorded time, 90% within {p90:.0f} seconds; number of banks alone: {P.w30(P.cnt):.1f}% within 30 seconds.",
          f'One payment in ten is more than {p90:.0f} seconds off'],
         ['Consistency checks', 'Payment type on known bank pairs; conversions from currency zones; account type and country',
          f"Payment type: {P.JT['right']:,} of {P.JT['right']:,} correct (always Indirect: {P.JT['always_indirect_percent']}%); conversion count: {P.conv_share:.4f}% "
          f"(number of banks alone: {P.conv_guess:.1f}%).",
          'A list of mismatches']],
         size=11, head=9.5, pad=0.06)
    y = end + 0.2
    box(s, LEFT, y, RIGHT - LEFT, 0.5, fill=LIGHT); box(s, LEFT, y, 0.05, 0.5, fill=ACCENT)
    text(s, LEFT + 0.2, y + 0.12, RIGHT - LEFT - 0.35, f"**A reviewer's time is the cost.** About one flagged payment in four is a scam; without the list, one payment in "
                                                       f"{round(FR.IMPACT_ONE_IN, -2):,.0f} is.", 12.5, max_h=0.36)
    y += 0.62
    text(s, LEFT, y, 8, 'ROLLOUT IN THREE STEPS', 10, ACCENT, True)
    steps = [('1  Check stored payments', 'Run the consistency checks and expected durations on past payments; processing does not change.', 'Payment operations'),
             ('2  Add a review queue', 'Review flagged payments before release; add each newly confirmed scam receiver to the list.', 'Fraud team'),
             ('3  Measure each month', "The list's precision and share found, duplicates caught, payments beyond their expected time; refit the bank times.", 'Risk and compliance')]
    cw = (RIGHT - LEFT - 2 * 0.15) / 3; yy = y + 0.24
    bh = max(height(b, 11, cw - 0.28) for _, b, _ in steps); hh = 0.4 + bh + 0.1 + 0.3
    for k, (head, body, who) in enumerate(steps):
        x = LEFT + k * (cw + 0.15); box(s, x, yy, cw, hh, line=RULE)
        text(s, x + 0.14, yy + 0.1, cw - 0.28, head, 12, INK, True)
        text(s, x + 0.14, yy + 0.4, cw - 0.28, body, 11, INK)
        text(s, x + 0.14, yy + 0.4 + bh + 0.1, cw - 0.28, f'**Owner:** {who}', 10.5, MUTED)
    if yy + hh > BOT + 0.02: PROBLEMS.append(f'implementation slide ends at {yy + hh:.2f}')
    footer(s, f"July results in the payment file; a bank would first measure precision and workload on its own payments. Scams, Payment errors, Duration, Routing and "
              f"Currency dashboards, pages {DP['scams_v4']}, {DP['payment_errors_v4']}, {DP['duration_v4']}, {DP['routing_v4']} and {DP['currency_v4']}.")

# ================================================================ 19  tools and limits
def s19():
    s = frame('Tools, data use and limits', 'How we used the data and where the results apply')
    cw = (RIGHT - LEFT - 0.5) / 2
    text(s, LEFT, TOP, cw, 'TOOLS AND CODE', 10, ACCENT, True)
    e1 = text(s, LEFT, TOP + 0.3, cw, ['Python and Jupyter notebooks; DuckDB, pandas and NumPy for counting; SciPy and scikit-learn for the fits; Matplotlib for working graphs.',
                                       'ReportLab and python-pptx for graphics, LibreOffice for PDF export, and pypdf for PDF links. Faker supplies synthetic names and addresses. Git tracks the code.',
                                       '**AI assistants** were used for code, checks, wording and layout.',
                                       '**Code.** All code was written during the datathon; the only outside code is these open-source libraries.'], 13, gap=10)
    x2 = LEFT + cw + 0.5
    text(s, x2, TOP, cw, 'RESPONSIBLE DATA USE AND LIMITS', 10, ACCENT, True)
    e2 = text(s, x2, TOP + 0.3, cw, ['**Representativeness.** Country volumes and levels in the file need not match real ones.',
                                     '**Privacy.** Accounts, bank codes and names enter the results only as counts and shares. '
                                     'The IANA time zone database was used only to read the hour shifts.',
                                     '**Coverage.** Earlier records give the type of 73.0% of July receiver records and the country of 58.6%. The route-type test used payments with at least three visible banks.',
                                     'A reading names a real-world mechanism that would produce a rule; the file may have been generated that way.',
                                     '**Outside sources** explain rules or show where the file differs from reality; every payment figure comes from the file.'],
              13, gap=10)
    if max(e1, e2) > BOT + 0.02: PROBLEMS.append(f'slide 19 ends at {max(e1, e2):.2f}')
    footer(s, 'Data: Swift UMDAC 2026 payment file, 10,000,000 payments, 30 April to 31 July 2023.')

# ================================================================ 20  references
CITE = {  # how each reference is cited on the slides; '& Swift, 2026' is the workshop, not the case study
    'Swift. (2026)': ('Swift (2026)', '(Swift, 2026'), 'UMDAC & Swift': ('UMDAC & Swift',), 'Basel Committee': ('Basel Committee',), 'Board of Governors': ('Board of Governors',),
    'European Central Bank': ('ECB, n.d.', 'European Central Bank'), 'FDIC': ('FDIC',), 'Financial Action Task Force': ('FATF', 'Financial Action Task Force'),
    'Good, I. J.': ('Good & Toulmin (1956)',),
    'International Organization for Standardization': ('ISO, 2007', 'ISO 13616-2', 'International Organization for Standardization'), 'Internet Assigned Numbers Authority': ('IANA',),
    'Konnova': ('Konnova',), 'Nilsson': ('Nilsson',), 'NIST/SEMATECH': ('NIST',), 'Payments Market Practice Group. (2019': ('PMPG, 2019', 'Payments Market Practice Group'),
    'Saudi Central Bank': ('Saudi Central Bank',), 'Swift. (2025': ('Swift, 2025', 'Swift. (2025'), 'The Irish Times': ('Irish Times',), 'UK Finance': ('UK Finance',)}

def deck_text():
    return ' '.join(sh.text_frame.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame)

def s20():
    cited = deck_text()
    s = frame('References', 'References')
    refs = ['Swift. (2026). UMDAC Datathon 2026: Swift payments [Case study]. https://drive.google.com/file/d/15xjre50-Pa7RU_eOH5JCGj6HOy9inJeE/view',
            'UMDAC & Swift. (2026, November 17). Preliminary round workshop [Online workshop, recording transcript]. Slides: Jacobs, T. Correspondent banking for dummies (and data scientists). Swift.',
            FR.BASEL,
            FR.FED_FRPS,
            'European Central Bank. (n.d.). Our money. https://ecb.europa.eu/euro/intro/html/index.en.html ; Euro foreign exchange reference rates. '
            'https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html',
            FR.FDIC,
            FR.GOOD_TOULMIN,
            'Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382',
            'International Organization for Standardization. (2007). ISO 13616-2:2007 Financial services: International bank account number (IBAN), Part 2 [Preview]. https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf',
            FR.IANA,
            'Konnova, L., Silenok, Y., Fomin, D., Novikov, A., Kolesnikov, E., Vorontsova, K., & Degtyarenko, D. (2021). TMPA-2021: An approach to create a synthetic financial transactions '
            'dataset based on NDA-protected dataset. https://speakerdeck.com/exactpro/tmpa-2021-an-approach-to-create-a-synthetic-financial-transactions-dataset-based-on-nda-protected-dataset',
            'Nilsson, T., Bouther, R., Van Acoleyen, M., & Cohen, L. (2022, February 8). SWIFT gpi data indicate drivers of fast cross-border payments. Bank for International Settlements. https://www.bis.org/cpmi/publ/swift_gpi.pdf',
            'NIST/SEMATECH. (n.d.). 8.1.6.4 Lognormal. https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm',
            'Payments Market Practice Group. (2019, November). Structured ordering and beneficiary customer data in payments (Version 1.0). https://www.swift.com/sites/default/files/documents/pmpg_structured_customer_data_mpg.pdf',
            FR.SAMA_RULE,
            'Swift. (2025, January). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download',
            'The Irish Times. (2025, February 28). Citigroup erroneously credited client account with $81tn in "near miss". '
            'https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss',
            'UK Finance. (2026). Annual fraud report 2026. https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf',
            ]
    def keys(ref):
        found = [v for k, v in CITE.items() if ref.startswith(k)]
        assert len(found) == 1, f'no citation key for: {ref[:60]}'
        return found[0]
    refs = [r for r in refs if any(k in cited for k in keys(r))]
    if MODE != 'backup': assert len(refs) == {'20': 18, '15': 13}[MODE], len(refs)
    half = (len(refs) + 1) // 2; cw = (RIGHT - LEFT - 0.4) / 2
    for k, part in enumerate((refs[:half], refs[half:])):
        end = text(s, LEFT + k * (cw + 0.4), TOP, cw, part, 10, INK, gap=5, lead=1.12)
        if end > BOT + 0.05: PROBLEMS.append(f'slide 20 column {k + 1} ends at {end:.2f}')
    footer(s, '')

DECKS = {'20': [s01, s02, s03, s04, parties_slide, party_details_slide, SL.routing_slide, institutions_slide, SL.currency_slide, SL.amounts_slide, time_slide,
                SL.duration_slide, scams_slide, payment_errors_slide, s16, s17, s18, s_impl, s19, s20],
         '15': [s01, s03, s04, SL.routing_slide, SL.currency_slide, SL.amounts_slide, time_slide, SL.duration_slide, scams_slide, payment_errors_slide,
                s16, s17, s_impl, s19, s20],
         'backup': [s02, parties_slide, party_details_slide, institutions_slide, s18, s20]}
if MODE in ('finale', 'finale12'):
    import finale
    # 'finale12' is the talk alone: no backup slides and no speaker notes.
    finale.WITH_NOTES = MODE == 'finale'
    DECKS[MODE] = finale.SLIDES if MODE == 'finale' else finale.TALK
ORDER = DECKS[MODE]
assert set(DECKS['20']) == set(DECKS['15']) | set(DECKS['backup']), 'the short deck and the backup slides must hold every slide of the long deck'
for name, nums in (('20', NUM), ('15', NUM)):
    if MODE == name:
        assert ORDER.index(s16) + 1 == nums['rebuild'] and ORDER.index(s17) + 1 == nums['limits']
if MODE == 'backup': SL.LABEL = 'B{n}'
for fn in ORDER: fn()
if MODE == 'finale':
    assert finale.CLOCK[0] <= finale.TALK_LIMIT, f'the script runs {finale.CLOCK[0]} seconds at {finale.PACE} words a minute; the limit is {finale.TALK_LIMIT}'
    print(f'script: {finale.CLOCK[0] // 60}:{finale.CLOCK[0] % 60:02d} at {finale.PACE} words a minute')
assert len(prs.slides) == len(ORDER)
cp = prs.core_properties; cp.title = 'UMDAC Datathon 2026, Swift payments: slides of Team PEARSEN'; cp.author = 'Team PEARSEN: Wei Min, Jinyang, Wee Ming'
cp.subject = 'Reconstructed business rules of the provided payment file'; cp.keywords = ''; cp.comments = ''; cp.last_modified_by = 'Team PEARSEN'
if PROBLEMS: print('PROBLEMS:', *PROBLEMS, sep='\n  ')
OUT = Path(__file__).resolve().parent / 'out'; OUT.mkdir(exist_ok=True)
dest = OUT / {'20': 'UMDAC_2026_PEARSEN_slides_v5.pptx', '15': 'UMDAC_2026_PEARSEN_slides_v5_15.pptx', 'backup': 'UMDAC_2026_PEARSEN_slides_v5_backup.pptx', 'finale': 'UMDAC_2026_PEARSEN_final_pitch.pptx', 'finale12': 'UMDAC_2026_PEARSEN_final_pitch_talk.pptx'}[MODE]
prs.save(dest); print(dest, len(prs.slides), 'slides')
