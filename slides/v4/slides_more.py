"""Version 4 slide deck, 19 slides: headline, expectations, method, data decisions, the ten group slides (in the order of slide 1),
the generated file, rejected and unexplained, conclusion, tools and limits, references. No speaker notes: every source is on its slide.
Numbers come from pages.py and pages_more.py (the dashboard data) and from outputs/generation_v4 to generation_v7 (generator comparison).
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
    s = frame('UMDAC Datathon 2026  ·  Swift payments  ·  Team PEARSEN: Eugene, Jinyang, Wee Ming',
              'From the route and the accounts, twenty-one recovered rules rebuild most of a July payment')
    text(s, LEFT, TOP, 5.6, f'We recovered 21 business rules from 10,000,000 fictitious payments. Most were learned on the payments before July 2023, then checked '
                           f'against a simpler baseline on the {2899279:,} July payments.', 12.5, MUTED, max_h=0.85)
    yy = 2.46
    for number, words in [('100%', "correct for the **payment type** on known bank pairs, the **country of a known account** and the **country in a sender's details**; "
                                   f'{P.conv_share:.4f}% for the number of **conversions**.'),
                          (f'{P.r2(P.bsum):.1f}%', f'of the differences between **durations** are explained by which banks are on the route; their number alone explains {P.r2(P.cnt):.1f}%.'),
                          (f'{P.am_r2:.1f}%', f"of the differences between **amounts** (log scale) are explained by customer types, sender country and the sender's bank "
                                              f'(types and country alone: {P.am_level:.1f}%).')]:
        text(s, LEFT, yy, 1.75, number, 26, ACCENT, True)
        text(s, LEFT + 1.8, yy + 0.04, 3.85, words, 11.5, max_h=0.95); yy += 1.0
    box(s, LEFT, 5.62, 5.65, 0.88, fill=LIGHT); box(s, LEFT, 5.62, 0.05, 0.88, fill=ACCENT)
    text(s, LEFT + 0.2, 5.72, 5.35, 'July was seen while the rules were found, so the July check shows that a rule keeps holding; it is not a blind test.', 11, max_h=0.72)
    x2 = 6.6; text(s, x2, TOP, 6.1, 'JULY RESULTS BY GROUP, IN THE ORDER A PAYMENT IS BUILT', 10, ACCENT, True)
    yy = grid(s, x2, TOP + 0.28, [1.35, 2.05, 2.73], [['Group', 'Recovered rule', 'Baseline or comparison']] + [[g, num, guess] for g, _, num, guess, _ in P.STEPS],
              size=11, head=10, pad=0.05)
    box(s, x2, yy + 0.22, RIGHT - x2, 1.08, fill=LIGHT); box(s, x2, yy + 0.22, 0.05, 1.08, fill=ACCENT)
    text(s, x2 + 0.2, yy + 0.32, RIGHT - x2 - 0.35, 'Every one of the 20 columns is used by at least one rule. A file generated from models fitted before July reproduces most patterns '
                                                   'of the original, and its misses show what is still open (slide 15). Not recovered: who pays whom, and what makes a new pair of banks Covered (slide 16).', 11, max_h=0.9)
    footer(s, 'Correct, explained and found are different kinds of result and are never added into one number. Precision: share of flagged payments that carry the label. '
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
          ['Businesses make larger payments, and the currency sets the level', 'Sender countries differ widely inside one currency: the euro countries run from 54 to 3,075 US dollars',
           'Compare customer types inside each sender country'],
          ["The customer's bank sets the currency", f"The first bank on the route does: {P.miss['first_bank_percent']}% against {P.miss['sender_bank_percent']}% "
           "when the route leaves out the sender's bank", 'Use the home currency of the first bank on the route'],
          ['Amounts are chosen in US dollars', f"Converted back at that day's rate, {PM.same_pct:.1f}% of amounts are round in their own currency; at the previous day's rate, {PM.before_pct:.1f}%",
           'Choose a round amount in its own currency, then convert at one rate per day']],
         size=11, head=10, pad=0.05)
    if end > BOT + 0.02: PROBLEMS.append(f'slide 2 ends at {end:.2f}')
    footer(s, 'Source: Swift case study, pages 1 and 2; the organisers\' answer on feature groups (16 November 2026). Expected order only: Konnova et al. (2021), '
              'TMPA-2021 conference presentation (reference on slide 19); it is not evidence for any rule.')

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
    text(s, LEFT, y0 + 0.26, 2.7, '7,100,721', 24, INK, True); text(s, LEFT, y0 + 0.7, 2.7, 'payments before 1 July 2023: the rules are learned on these', 11, MUTED, max_h=0.42)
    text(s, LEFT + 3.05, y0 + 0.26, 2.7, '2,899,279', 24, ACCENT, True); text(s, LEFT + 3.05, y0 + 0.7, 2.7, 'July payments: each rule is applied to them unchanged', 11, MUTED, max_h=0.42)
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
    text(s, x2, yy + 0.08, w2, 'HOW SURE WE ARE: THE SAME THREE TAGS ON EVERY RULE', 10, ACCENT, True)
    yy += 0.34
    for level, what in [('exact', 'observed in every payment of the group named, whole file'), ('holds', 'worked out before July, then tested on July'),
                        ('reading', 'interpretation: fits the numbers, not proved by them')]:
        chip(s, x2, yy, level); text(s, x2 + 1.8, yy + 0.03, w2 - 1.8, what, 11, max_h=0.4); yy += 0.36
    if yy > BOT + 0.05: PROBLEMS.append(f'slide 3 right column ends at {yy:.2f}')
    footer(s, 'Data: the provided file of 10,000,000 fictitious payments, 30 Apr to 31 Jul 2023. The same loop was used for every rule.')

# ================================================================ 4  data problems
def s04():
    s = frame('Data preparation', 'How we handled missing labels, large amounts and repeated payments')
    yy = grid(s, LEFT, TOP, [2.75, 5.3, 4.08],
              [['Problem', 'Decision and reason', 'Effect on the results'],
               ['Missing labels: payments with no anomaly label', "Kept. A blank label does not prove that a payment is normal (organisers' clarification).",
                'Results say "payments without a label", never "normal payments".'],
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
    text(s, LEFT + 0.2, by + 0.17, 11.7, 'The provided file was never changed: no row was deleted, filled in or rewritten. A filter defines a calculation, not a cleaned copy.', 12)
    if by + 0.58 > BOT + 0.02: PROBLEMS.append(f'slide 4 ends at {by + 0.58:.2f}')
    footer(s, "Source: the organisers' answers to our questions (personal communication, 16 November 2026).")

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
    group_slide('Feature group  ·  Parties', f'An account keeps its customer type and country: no change in {PA.n_type:,} accounts seen twice or more',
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
                f"It needs an account seen before: {PA.cover(PA.SENDER, 'type'):.1f}% of July sender and {PA.cover(PA.RECEIVER, 'type'):.1f}% of receiver records.",
                f"Parties dashboard, page {DP['parties_v4']}. " 'Source: International Organization for Standardization. '
                '(2007). ISO 13616-2:2007 Financial services: IBAN, Part 2 [Preview]. https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf')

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
    group_slide('Feature group  ·  Party details', f"A sender's details always name the country of its bank: {PD.s_match:,} of {PD.s_scope:,}",
                'What do the name and address of a sender and a receiver tell about them?',
                ["**1  Hypotheses.** The details name the bank's country, and no line is longer than 35 characters.",
                 f'**2  Baseline.** Countries paired by chance: {PD.chance:.1f}% match.',
                 "**3  Country and cut tests.** Each detail's country against its bank's; blocks cut after 32 to 35 characters.",
                 f"**4  Receiver pattern.** The 16 largest bank countries, Z to A, against their receivers' usual country, A to Z: link {PD.link:.2f}, shuffled {abs(PD.link_shuffled):.2f}.",
                 "**5  The rule.** A sender's details name its bank's country; a receiver's country is fixed per account; long lines are cut after 33 characters."],
                '100%',
                f"of sender details name the sender's bank country; receivers {pct(100 * PD.r_match / PD.r_scope)}, below chance ({PD.chance:.2f}%).",
                ['exact', 'reading'], 'alphabet ladder: our reading',
                [("The sender's details name its bank's country; the receiver's do not", 'Details that name one country. Whole file.', c1),
                 ('Only a cut after 33 characters fits every name and address', 'Blocks that do not fit, in thousands, for each place of the cut.', c2)],
                chips_strip([("sender: bank's country", ORANGE), ('line cut after 33', ORANGE)]),
                "The sending bank fills in its own customer's verified record; the receiver only has to be named, with an account (FATF, n.d.). **Alternative ruled out:** both sides copy their bank's country: "
                f"in receivers' details only {pct(100 * PD.r_match / PD.r_scope)}, below chance.",
                'The cut matches the Swift numbered line of 33 characters (Deutsche Bank, 2022). No real customer list follows a Z-to-A ladder of countries.',
                f"The cut is checked only in fixed layouts ({100 * PD.names['checked'] / PD.N['party_texts']:.1f}% of names). Ladder link {PD.activity['51 or more']:.2f} for active accounts, {PD.activity['1']:.2f} for one payment.",
                f"Party details dashboard, page {DP['party_details_v4']}. " 'Sources: Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. '
                'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382 ; Deutsche Bank AG. (2022). Payments formatting guide. '
                'https://corporate-bank.db.com/files/documents/corporate-bank-institutional-cash-payments-formatting-guide.pdf')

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
    group_slide('Feature group  ·  Time', f'One weekly pattern, shifted by whole hours for each country, explains {TI.explained:.1f}%',
                'When in the week are payments sent?',
                ["**1  Hypotheses.** We compared one worldwide clock, shifts inside the day and along the week, and each country's own pattern.",
                 f'**2  Baseline.** One pattern with no shift: {TI.explained_one:.1f}% explained.',
                 "**3  Fit.** Patterns, shifts and the week boundary are learned before July; each week is compared with the nearest multiple of 50,000 and with other start days.",
                 f"**4  July check.** July payments placed in another hour of the week ({TI.G['groups']} countries); July totals given.",
                 "**5  The rule.** One weekly pattern, shifted by whole hours per country; weekly totals sit near multiples of 50,000."],
                f'{TI.explained:.1f}%  against  {TI.explained_one:.1f}%',
                f"of the hourly differences explained, with the shift and without it. Each week lies within {PM.WV['max_pct_before_july']:.2f}% of a round total before July, {PM.WV['max_pct_july']:.2f}% in July.",
                ['holds'], 'patterns and shifts learned before July',
                [("Each week lies close to a round total", f"Thousands of payments in weeks 1 to 13 (10 to 13: July); the targets add up to {PM.WV['targets_sum']:,}.", c1),
                 ("One shared pattern, shifted along the week, fits almost as well as each country's own", 'July payments placed in another hour of the week; the file itself is 0%. Lower is better.', c2)],
                chips_strip([('round weeks', ACCENT), ('one pattern', ACCENT), ('+ country shift', ORANGE)]),
                "People and firms pay in working hours on working days, and each country's day starts at its own hour. **Alternative ruled out:** one worldwide clock "
                f"({TI.C['Global earlier profile']:.1f}% of July payments in another hour, against {TI.C['Shared template / whole-week shift']:.1f}%).",
                f"Fedwire runs no business day on Saturday or Sunday (Federal Reserve Financial Services, n.d.). The file still has one weekend-day payment for every {TI.W['july']:.1f} on a weekday.",
                f"The shifts are not checked against time zones. Which round total a week gets follows no order we found.",
                f"Time dashboard, page {DP['time_v4']}. " 'Source: Federal Reserve Financial Services. (n.d.). Fedwire Funds Service and National Settlement Service operating hours. '
                'https://frbservices.org/resources/financial-services/wires/operating-hours.html')

def institutions_slide():
    def c1(s, x, y, w, h):
        lab = {r[0]: r for r in IN.labels}
        order = ['No anomaly label', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement scam']
        v = [100 * lab[n][3] / lab[n][1] for n in order]
        one(s, x, y, w, h, ['No label', 'Typing mistake', 'Duplicate', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement'], v,
            [GREY, GREY, GREY, GREY, ORANGE, ORANGE, ORANGE], [pct(a) for a in v], 7.5, gap=40)
    def c2(s, x, y, w, h):
        a = [IN.july_s, IN.july_r, IN.N['july_both_missing_percent']]; b = [IN.before_s, IN.before_r, IN.independent]
        bars(s, x, y, w, h, ["Sender's bank", "Receiver's bank", 'Both banks'], [('July: the file', a, BLUE), ('The rule: before July; both: independent ends', b, ORANGE)],
             [[f'{v:.2f}%' if v > 1 else f'{v:.3f}%' for v in a], [f'{v:.2f}%' if v > 1 else f'{v:.3f}%' for v in b]], vmax=6.5, gap=45)
    group_slide('Feature group  ·  Institutions', "At each end, the customer's bank is missing from about 1 route in 20; scams keep the receiver's bank",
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
                 ('The two ends are independent, and July repeats the share', 'Share of payments without a label missing the bank.', c2)],
                chips_strip([('each end: 1 in 20', ACCENT), ('scam: bank always kept', ORANGE)]),
                "The record may start after the customer's bank has handed the payment on; a scam needs its receiving account, so that bank stays. **Alternative ruled out:** some banks drop out more; "
                f"the {IN.spread['banks']:,} banks spread only as chance gives ({IN.spread['actual_percent']:.2f} points).",
                'The ordering institution starts the transfer and the beneficiary institution receives it (FATF, n.d.). The file leaves one of them out of about 1 route in 20.',
                f'It tells how often a bank is left out, not for which payment or why. Only the {IN.TESTED["tested"]:,} larger sender banks were compared.',
                f"Institutions dashboard, page {DP['institutions_v4']}. " 'Source: Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. '
                'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382')

def scams_slide():
    def c1(s, x, y, w, h):
        v = [SC.pool_precision, SC.scam_rate, 100 * SC.full_found / SC.full_marked, 100 * SC.simple_found / SC.simple_marked]
        one(s, x, y, w, h, ['Paid to a listed account', 'Baseline: any July payment', 'Romance series rule', 'Simpler rule: same receiver, 2 hours'], v, [ORANGE, GREY, ORANGE, GREY],
            [f'{SC.pool_precision}%', f'{SC.scam_rate}%', pct(v[2]), pct(v[3])], 125, gap=45)
    def c2(s, x, y, w, h):
        pool = {r[0]: r for r in SC.pool}
        order = ['Romance scam', 'CEO scam', 'Account replacement scam', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'No anomaly label']
        v = [100 * pool[n][2] / pool[n][1] for n in order]
        one(s, x, y, w, h, ['Romance scam', 'CEO scam', 'Account replacement', 'Typing mistake', 'Duplicate', 'Customer recall', 'No label'], v,
            [ORANGE, ORANGE, ORANGE, GREY, GREY, GREY, GREY], [pct(a) for a in v], 85, gap=40)
    group_slide('Feature group  ·  Scams', f'Scam money returns to the same receiver accounts: {SC.pool_precision}% of July payments to them are scams',
                'Which payments are scams, and how can a bank spot them?',
                ['**1  Hypotheses.** Scams share receivers; each type has its own kind of sender; a romance scam is a series.',
                 f'**2  Baselines.** All July payments ({SC.scam_rate}% scams); the same receiver within two hours.',
                 f'**3  List test.** List the receivers of scam money before July ({SC.N["pool_accounts_before_july"]} accounts); flag July payments to them.',
                 f'**4  Series test.** {SC.series_before} romance series before July: a new receiver, minutes apart, each about 1.5 times the last.',
                 f'**5  The rule.** A payment to a listed account is a scam in {SC.pool_precision}% of cases, against {SC.scam_rate}% of all; romance scams come in series.'],
                f'{SC.pool_precision}%  against  {SC.scam_rate}%',
                f'of flagged July payments are scams, against all July payments. The list finds {SC.pool_share}% of July scams, and the series rule {SC.series_found} of {SC.series_labelled} romance payments.',
                ['holds', 'exact'], 'kind of sender: exact',
                [('Flags from the rules are correct far more often than the baselines', 'July: share of the flagged payments that carry a scam label.', c1),
                 ('Scam payments go back to listed accounts; other payments almost never do', 'July payments paid to a listed account, by label.', c2)],
                chips_strip([('listed receiver', ORANGE), ('series × 1.5', ORANGE)]),
                'A few collecting accounts receive money from many victims and several scam types; romance scams target individuals and CEO fraud mostly businesses (UK Finance, 2026). '
                f'**Alternative ruled out:** a new account for every scam ({SC.pool_share}% of July scams go to a listed one).',
                'A real romance scam runs longer, with 9.7 payments per case on average (UK Finance, 2026). In the file a series has 2 to 8 payments, minutes apart.',
                f'The list misses {100 - SC.pool_share:.1f}% of July scams; {100 - SC.pool_precision:.1f}% of its flags have no scam label.',
                f"Scams dashboard, page {DP['scams_v4']}. " 'Source: UK Finance. (2026). Annual fraud report 2026. '
                'https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf')

def payment_errors_slide():
    def c1(s, x, y, w, h):
        v = [100 * f / m for f, m in PE.copy_steps]
        one(s, x, y, w, h, ['Simpler rule: same receiver, 2 hours', '+ the same amount', '+ currency, route and duration'], v, [GREY, GREY, ORANGE], [pct(a) for a in v], 125, gap=55)
    def c2(s, x, y, w, h):
        nm = {'Moves by whole decimal places (our rule)': 'Moves by whole decimal places', 'Any factor, bell-shaped spread (rival)': 'Rival: any factor, bell-shaped',
              'Any factor, even spread (rival)': 'Rival: any factor, even spread', 'No change (an ordinary amount)': 'Baseline: no change'}
        rows = PM.TYP['sizes']; v = [r['largest gap to the actual July size ranges (points)'] for r in rows]
        one(s, x, y, w, h, [nm[r['explanation']] for r in rows], v, [ORANGE if 'our rule' in r['explanation'] else GREY for r in rows], [f'{a:.1f}' for a in v], 70, gap=50)
    prec = 100 * PE.copies_found / (PE.copies_found + PE.copies_others)
    group_slide('Feature group  ·  Payment errors', f'A payment error repeats a payment or moves its decimal point: all {PE.copies_labelled} July duplicates found',
                'How can a bank tell a payment error from an ordinary payment?',
                ['**1  Hypotheses.** A duplicate repeats a payment; a typing mistake moves the decimal point of the amount.',
                 '**2  Baselines.** The same receiver within two hours; for sizes, no change or any factor.',
                 f'**3  Tests.** {PE.n_groups} groups before July: receiver in two hours, then amount, currency, route, duration; five size moves.',
                 '**4  July check.** Duplicates as groups complete and as payments arrive; July sizes.',
                 '**5  The rule.** A duplicate repeats receiver, amount, currency, route and duration within two hours; a typing mistake moves the decimal point.'],
                f'{PE.copies_found} of {PE.copies_labelled}',
                f'July duplicates found, precision {pct(prec)}; simpler rule, receiver and time alone: precision {pct(100 * PE.copy_steps[0][0] / PE.copy_steps[0][1])}. '
                f'Typing mistake sizes within {PE.gap:.1f} points of the five moves.',
                ['holds'], 'rules learned before July',
                [('The receiver and the time alone are not enough to find a duplicate', 'July: share of flagged payments labelled duplicate.', c1),
                 ('Moves by whole decimal places fit July better than any rival', 'Largest gap to the July size ranges, in points, one simulated draw; the file itself is 0. Lower is better.', c2)],
                chips_strip([('copy within 2 hours', ORANGE), ('amount × 10, 100, 1,000', ORANGE)]),
                'Someone sends a payment twice, or adds or drops zeros; banks flag repeats within 1 or 24 hours (Swift, 2025). **Alternative ruled out:** a mistake multiplies by any factor '
                f"({PM.TYP['sizes'][1]['largest gap to the actual July size ranges (points)']:.1f} points off, against {PM.TYP['sizes'][0]['largest gap to the actual July size ranges (points)']:.1f}).",
                'Real mistakes can be far larger: 280 dollars was credited as 81 trillion, and 15 pre-filled zeros were left in (The Irish Times, 2025).',
                f'As payments arrive, using only earlier payments, the rule finds {PE.copies_arrive} of {PE.copies_labelled}. The {PE.N["customer_recall"]} recall requests record no reason or outcome.',
                f"Payment errors dashboard, page {DP['payment_errors_v4']}. " 'Sources: Swift. (2025, January). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download ; '
                'The Irish Times. (2025). https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss')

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
def s16():
    s = frame('The rules together', 'A file generated from models fitted before July reproduces most patterns, and its misses show what is open')
    ROOT = GEN.parent                                    # outputs/: generation_v4 to generation_v7
    def seeds(v): return {k: json.loads((ROOT / f'generation_v{v}' / f'seed-{k}.json').read_text()) for k in ('2026', '7', '42')}
    S4, S5, S6 = seeds(4), seeds(5), seeds(6)
    assert all(d['all_gates_passed'] for S in (S4, S5, S6) for d in S.values())
    M4, M5, M6 = S4['2026']['metrics'], S5['2026']['metrics'], S6['2026']['metrics']
    S7 = {k: json.loads((ROOT / 'generation_v7' / f'city-{k}.json').read_text()) for k in ('2026', '7', '42')}   # version 7: the matched release runs
    assert all(all(d['gates'].values()) and d['rows'] == 10_000_000 and d['structural_checks']['beneficiary_iban_country_errors'] == 0 for d in S7.values())
    M7 = S7['2026']['metrics']; G7 = {(r['period'], r['feature']): r for r in S7['2026']['distribution_gaps']}
    S8 = {k: json.loads((ROOT / 'generation_v8' / f'report-final-{k}.json').read_text()) for k in ('2026', '7', '42')}   # version 8: weekly totals and scam routes
    assert all(all(d['gates'].values()) and d['rows'] == 10_000_000 and d['parent_sha256'] == S7[k]['model_sha256'] for k, d in S8.items())
    M8 = S8['2026']['metrics']; G8 = {(r['period'], r['feature']): r for r in S8['2026']['distribution_gaps']}
    A8 = S8['2026']['paired_amount_groups']
    S9 = {k: json.loads((ROOT / 'generation_v9' / f'final-{k}.json').read_text()) for k in ('2026', '7', '42')}   # version 9 (step 7): scam senders from the existing accounts
    assert all(all(d['gates'].values()) and d['rows'] == 10_000_000 for d in S9.values())
    H9 = {k: S9['2026']['history'][k]['july'] for k in ('source', 'v8', 'v9')}
    h9 = lambda k, lab: f"{H9[k][lab]['percent']:.1f}%"                                    # same groups for steps 5 and 6
    K8 = json.loads((ROOT / 'generation_v8' / 'report-final-known-total.json').read_text())['metrics']   # steps 5 and 6 given the same file size
    assert abs(M8['all_match_pct']['v7'] - M7['all_match_pct']['v7']) < 1e-9
    G4 = {(r['period'], r['feature']): r for r in S4['2026']['existing_validation_gaps']}
    G5 = {(r['period'], r['feature']): r for r in S5['2026']['distribution_gaps']}
    G6 = {(r['period'], r['feature']): r for r in S6['2026']['distribution_gaps']}
    assert S6['2026']['protected_row_differences'] == [0, 0]          # version 6 changes only currency (and the USD amount) on two-bank payments
    for S in (S5, S6):
        for d in S.values(): assert d['candidate_structural_checks']['beneficiary_iban_country_errors'] == 0
    acc3, acc4 = S4['2026']['v3']['accounts']['beneficiary'], S4['2026']['v4']['accounts']['beneficiary']
    cur = M4['foreign_with_visible_currency_match_pct']
    assert abs(M5['foreign_with_visible_currency_match_pct']['v4'] - cur['v4']) < 1e-9 and abs(M6['all_currency_match_pct']['v5'] - M5['foreign_with_visible_currency_match_pct']['candidate']) < 1e-9
    cur_v = [cur['source'], cur['v3'], cur['v4'], M5['foreign_with_visible_currency_match_pct']['candidate'], M6['all_currency_match_pct']['v6'], M7['all_match_pct']['v7'], M8['all_match_pct']['v8']]
    assert abs(M7['all_match_pct']['v6'] - cur_v[4]) < 1e-9 and abs(M7['all_match_pct']['source'] - cur_v[0]) < 1e-9   # version 7 compares against the same version 6 run
    assert abs(G7['July', 'amount_cdf']['v6_gap_pp'] - G6['July', 'amount_cdf']['v6_gap_pp']) < 1e-9 and abs(G7['July', 'duration_cdf']['v6_gap_pp'] - G6['July', 'duration_cdf']['v6_gap_pp']) < 1e-9
    assert M7['overall_duration_p50']['source'] == M4['median_duration_seconds']['source'] and M7['sender_accounts']['v7'] == 393125
    v7_lo, v7_hi = min(d['metrics']['all_match_pct']['v7'] for d in S7.values()), max(d['metrics']['all_match_pct']['v7'] for d in S7.values())
    v8_lo, v8_hi = min(d['metrics']['all_match_pct']['v8'] for d in S8.values()), max(d['metrics']['all_match_pct']['v8'] for d in S8.values())
    wk8 = [d['metrics']['july_weekday_gap_pp']['v8'] for d in S8.values()]; sh8 = [d['metrics']['july_share_pct']['v8'] for d in S8.values()]
    amt = S7['2026']['paired_amount_groups']
    v6_lo, v6_hi = min(d['metrics']['all_currency_match_pct']['v6'] for d in S6.values()), max(d['metrics']['all_currency_match_pct']['v6'] for d in S6.values())
    hub, med = M4['hub_share_of_middle_steps_pct'], M4['median_duration_seconds']
    f2 = lambda v: f'{v:.2f}%'
    # left: why, and the currency match across versions
    text(s, LEFT, TOP, 3.9, 'WHY THIS CHECK', 10, ACCENT, True)
    e = text(s, LEFT, TOP + 0.28, 3.9, ['If the rules are right, a file generated from them reproduces the patterns of the original. The generator is fitted on the payments '
                                        'before July and never resamples a row. This is a **consistency check**, not a blind test.',
                                        'Seven steps, each built on the one before. Each step generated 3 files of 10,000,000 payments; on every run all structural checks '
                                        'passed and all 44 distribution comparisons stayed within their limits.'], 11, gap=6, max_h=2.0)
    evidence(s, LEFT, e + 0.12, 3.9, 'Each step closes more of the currency gap',
             'Share of foreign-currency July payments whose route passes a bank of that currency.',
             lambda s_, x, y, w, h: one(s_, x, y, w, h, ['Original', 'Step 1', 'Step 2', 'Step 3', 'Step 4', 'Step 5', 'Step 6'], cur_v, [BLUE, GREY, GREY, GREY, GREY, GREY, ORANGE],
                                        [f'{v:.1f}%' for v in cur_v], 100, gap=40, key=False), BOT)
    # right: the comparison table
    x2 = 4.85
    pct = lambda k: f2(M7[k]['v7'])
    g8 = lambda feature: f"{G8['July', feature]['v8_gap_pp']:.2f}"
    yy = grid(s, x2, TOP, [2.4] + [0.77] * 6 + [0.86],
              [['One generated file', 'Original', 'Step 1', 'Step 2', 'Step 3', 'Step 4', 'Step 5', 'Step 6'],
               ['Receiver accounts', '2,590,877', '2,669,606', '', '', '', f"{M7['receiver_accounts']['v7']:,.0f}", f"{M8['receiver_accounts']['v8']:,.0f}"],
               ['Payments on a recurring pair', '23.67%', '22.60%', '', '', '', pct('pair_repeated_pct'), f2(M8['pair_repeated_pct']['v8'])],
               ['July scams to an earlier scam account', '57.15%', '63.00%', '', '', '', pct('scam_prior_pct'), f2(M8['scam_prior_pct']['v8'])],
               ['Busiest 1% as middle bank', f2(hub['source']), f2(hub['v3']), f2(hub['v4']), f2(M5['hub_share_of_middle_steps_pct']['candidate']),
                '', '–', '–'],
               ['Typical July duration', f"{med['source']:.0f} s", f"{med['v3']:.0f} s", f"{med['v4']:.0f} s", f"{M5['median_duration_seconds']['candidate']:.0f} s",
                '', f"{M7['overall_duration_p50']['v7']:.0f} s", f"{M8['overall_duration_p50']['v8']:.0f} s"],
               ['July amounts: largest gap', '0', f"{G4['July', 'amount_cdf']['v3_gap_pp']:.2f}", f"{G4['July', 'amount_cdf']['v4_gap_pp']:.2f}",
                f"{G5['July', 'amount_cdf']['candidate_gap_pp']:.2f}", f"{G6['July', 'amount_cdf']['v6_gap_pp']:.2f}", f"{G7['July', 'amount_cdf']['v7_gap_pp']:.2f}", g8('amount_cdf')],
               ['July durations: largest gap', '0', f"{G4['July', 'duration_cdf']['v3_gap_pp']:.2f}", f"{G4['July', 'duration_cdf']['v4_gap_pp']:.2f}",
                f"{G5['July', 'duration_cdf']['candidate_gap_pp']:.2f}", f"{G6['July', 'duration_cdf']['v6_gap_pp']:.2f}", f"{G7['July', 'duration_cdf']['v7_gap_pp']:.2f}", g8('duration_cdf')],
               ['July weekdays: total variation', '0', '–', '–', '–', f"{G6['July', 'weekday']['v6_gap_pp']:.2f}", f"{G7['July', 'weekday']['v7_gap_pp']:.2f}", g8('weekday')],
               ['July share of payments', f"{M7['july_share_pct']['source']:.1f}%", '–', '–', '–', f"{M7['july_share_pct']['v6']:.1f}%", f"{M7['july_share_pct']['v7']:.1f}%",
                f"{M8['july_share_pct']['v8']:.1f}%"],
               ['Amount groups within 25%', f"{amt['eligible_groups']}", '–', '–', '–',
                f"{amt['v6_within_25pct']}", f"{amt['v7_within_25pct']}", f"{A8['v8_within_25pct']} of {A8['eligible_groups']}"]],
              size=10.5, head=9.5, pad=0.045)
    yy = text(s, x2, yy + 0.08, RIGHT - x2, 'Steps: 1 accounts; 2 routes, currency and account numbers; 3 three-bank routes; 4 two-bank currency; '
                                           '5 currency on all routes, delays by bank pair, second banks, amounts and text; 6 round weekly totals and fewer Covered scam routes; '
                                           '7 scam senders partly drawn from existing accounts. '
                                           'Empty: unchanged; –: not measured. '
                                           f'Currency over the 3 files: step 5 {v7_lo:.2f}% to {v7_hi:.2f}%; step 6 {v8_lo:.2f}% to {v8_hi:.2f}%. '
                                           f"Amount groups at step 6 on the {A8['eligible_groups']} groups both steps share: {A8['v8_within_25pct']}, against {A8['v7_within_25pct']} at step 5.", 10, MUTED)
    box(s, x2, yy + 0.1, RIGHT - x2, BOT - yy - 0.1, fill=LIGHT); box(s, x2, yy + 0.1, 0.05, BOT - yy - 0.1, fill=ACCENT)
    text(s, x2 + 0.2, yy + 0.15, RIGHT - x2 - 0.35, f"**Reading.** Given the same file size, step 5 also puts {K8['july_share_pct']['v7']:.1f}% of payments in July, but its weekday "
                                                   f"distance stays at {K8['july_weekday_gap_pp']['v7']:.1f} points; the weekly rule of step 6 brings it to {K8['july_weekday_gap_pp']['v8']:.2f}. "
                                                   f"Step 7 gives scam senders an earlier payment: {h9('v9', 'CEO_SCAM')} of July CEO and {h9('v9', 'ROMANCE_SCAM')} of romance scam senders "
                                                   f"(original {h9('source', 'CEO_SCAM')} and {h9('source', 'ROMANCE_SCAM')}; step 6: 0%). "
                                                   'Still open: amounts by country and type, the busiest receivers, how a scam victim is chosen.', 10.5,
         max_h=BOT - yy - 0.2)
    footer(s, 'Source: generated files (models fitted before July) and the provided file. Amount groups: July median by country and party type within 25% of the original. '
              'Largest gap: largest difference between cumulative shares; total variation: half the summed differences of shares (points). Step 6 splits July equally after a random split did worse on July.')

# ================================================================ 17  rejected and unexplained
def s17():
    s = frame('Negative and partial results', 'What we rejected, what holds only in part, and what stays open')
    yy = grid(s, LEFT, TOP, [4.0, 8.13],
              [['Claim we tested', 'What the file shows'],
               ['Each extra bank adds a fixed delay', f'Rejected as the cause. The direction holds, but the number of banks explains {P.r2(P.cnt):.1f}% of the differences between durations, '
                                                      f'against {P.r2(P.bsum):.1f}% for which banks are on the route.'],
               ['A payment is as slow as its slowest bank', f"Rejected. On {P.two_slow['payments']:,} July payments with two or more slow banks, the slowest bank alone explains "
                                                            f"{P.two_slow['explained by the largest alone (%)']:.1f}%; the sum of the bank times {P.two_slow['explained by the sum (%)']:.1f}%."],
               ['The currency sets the level of an amount', 'Rejected. The 23 euro countries share one currency, but their typical amount runs from 54 to 3,075 US dollars.'],
               ['No name or address line exceeds 35 characters', 'Revised. 10,371 party texts have a longer line; a cut after 33 characters fits every block we could check.'],
               ['Conversions follow the number of banks', f'Rejected. It is right for {P.conv_guess:.1f}% of July payments; counting the changes of home currency is right for {P.conv_share:.4f}%.'],
               ['A typing mistake is any very large amount', f'Rejected. Size alone finds {PE.limit_found}% of July typing mistakes; any factor with a spread fits their sizes 11.2 points off, '
                                                             'five moves of the decimal point 3.3 points off.'],
               ["A sender's account has its own level of amounts", 'Not found beyond its bank. Once the sender\'s bank has its level, a level for each account makes the July fit 0.5% worse. This is not proof that there is none.']],
              size=11, head=10, pad=0.06)
    text(s, LEFT, yy + 0.16, 12, 'STILL OPEN', 10, ACCENT, True)
    text(s, LEFT, yy + 0.4, RIGHT - LEFT, "What makes a new pair of banks Covered. Who pays whom. Why a bank is slow. How a scam victim is chosen. Why a customer recalls a payment: the organisers confirm "
                                          'that the reason is not recorded. The random part of each amount, and which round total a week gets. None of these is held in a column of the file.', 11.5,
         max_h=BOT - yy - 0.4)
    footer(s, f"Sources: Duration dashboard, page {DP['duration_v4']}; Amounts I, page {DP['amounts_v4']}; Party details, page {DP['party_details_v4']}; "
              f"Currency, page {DP['currency_v4']}; Payment errors, page {DP['payment_errors_v4']}.")

# ================================================================ 18  conclusion
def s18():
    s = frame('Conclusion and proposed solutions', 'The rules can explain a payment, check it, and show where to look first')
    cw = (RIGHT - LEFT - 0.5) / 3
    cols = [('Explain', 'what a payment should look like',
             [f'**Duration** from the banks on the route ({P.r2(P.bsum):.1f}% of the differences).',
              f'**Amount** from customer types, sender country and the sender\'s bank ({P.am_r2:.1f}%): judge an amount against its own expected amount, not one limit for everyone.'],
             'Can be used as each payment arrives.'),
            ('Check', 'what must always be true',
             ['**Payment type** from the two end banks.', '**Conversions** from the home currencies along the route.', '**An account** keeps its type and country.'],
             'Can be used as each payment arrives. A break is a data error or something new, worth a look.'),
            ('Prioritise', 'where to look first',
             [f'**Receiver on the list** of earlier scam accounts: {SC.pool_precision}% of flagged July payments are scams, against {SC.scam_rate}% of all; it finds {SC.pool_share}% of them.',
              f'**Duplicates:** {PE.copies_found} of {PE.copies_labelled} once the group is complete, {PE.copies_arrive} as payments arrive.'],
             'A match is a reason to look, not a verdict.')]
    for i, (name, sub, items, clock) in enumerate(cols):
        x = LEFT + i * (cw + 0.25)
        box(s, x, TOP, cw, 3.5, fill=LIGHT); box(s, x, TOP, cw, 0.06, fill=ACCENT)
        text(s, x + 0.2, TOP + 0.2, cw - 0.4, name, 20, ACCENT, True); text(s, x + 0.2, TOP + 0.6, cw - 0.4, sub, 12, MUTED)
        text(s, x + 0.2, TOP + 1.02, cw - 0.4, items, 12.5, gap=8, max_h=1.85)
        text(s, x + 0.2, TOP + 2.95, cw - 0.4, clock, 11, MUTED, max_h=0.5)
    text(s, LEFT, TOP + 3.7, RIGHT - LEFT, '**What we would do next:** find what pairs a sender with a receiver, and what makes a new pair of banks Covered, the two largest gaps left.', 12.5, max_h=0.5)
    text(s, LEFT, TOP + 4.2, RIGHT - LEFT, '**Priority by importance:** first the rules that fix a column for every payment (payment type, conversions, bank count, an account\'s type and country), '
                                      f'then those that explain part of a column (duration {P.r2(P.bsum):.1f}%, amounts {P.am_r2:.1f}%), and last the label rules: only 7,006 payments (0.07%), '
                                      'but they are where a bank acts.', 12.5, max_h=0.65)
    footer(s, 'Findings come from a fictitious file; the uses are proposals, not measured benefits.')

# ================================================================ 19  tools and limits
def s19():
    s = frame('Tools, data use and limits', 'How we used the data and where the results apply')
    cw = (RIGHT - LEFT - 0.5) / 2
    text(s, LEFT, TOP, cw, 'TOOLS AND CODE', 10, ACCENT, True)
    e1 = text(s, LEFT, TOP + 0.3, cw, ['Python and Jupyter notebooks; DuckDB, pandas and NumPy for counting; SciPy and scikit-learn for the fits; Matplotlib for working graphs.',
                                       'ReportLab for the dashboards and python-pptx for these slides, both built from saved results. Faker for the names and addresses of the generated file. Git for the shared repository.',
                                       '**AI assistants** were used for code, checks, wording and layout. Every result about the payments was computed from the provided file by our own code; outside figures are cited to their sources.',
                                       '**No pre-existing code** apart from these open-source libraries: all our code was written during the datathon.'], 13, gap=10)
    x2 = LEFT + cw + 0.5
    text(s, x2, TOP, cw, 'RESPONSIBLE DATA USE AND LIMITS', 10, ACCENT, True)
    e2 = text(s, x2, TOP + 0.3, cw, ['**Representativeness.** Only the provided fictitious file is payment data. Its country volumes and levels need not reflect reality.',
                                     'July was seen while the rules were found, so the July check is not blind; a new period would be a stronger test.',
                                     '**Privacy.** No payment row, bank code or account number is shown on any slide or dashboard.',
                                     '**Bias and coverage.** A rule learned before July needs an account, bank or pair seen before: true for 73.0% of July receiver records.',
                                     'A reading names a real-world mechanism that would produce a rule; the file may simply have been generated that way.',
                                     'Outside sources only explain a rule or say where the file differs from reality; no outside number is evidence for a rule (references on slide 19).'],
              13, gap=10)
    if max(e1, e2) > BOT + 0.02: PROBLEMS.append(f'slide 19 ends at {max(e1, e2):.2f}')
    footer(s, 'Data: the provided file of 10,000,000 fictitious payments, 30 Apr to 31 Jul 2023.')

# ================================================================ 20  references
def s20():
    s = frame('References', 'References')
    refs = ['Swift. (2026). UMDAC Datathon 2026: Swift payments [Case study]. https://drive.google.com/file/d/15xjre50-Pa7RU_eOH5JCGj6HOy9inJeE/view',
            'UMDAC. (2026). Datathon 2026 rules and regulations; submission format; judging criteria: preliminary round. https://drive.google.com/file/d/1gk9q5sMdaRmpmG2NRQSiXuEY1cISFIF2/view ; '
            'https://drive.google.com/file/d/1vND9QC6FdYoG2gWCAK7Id2witoPlC4oK/view ; https://drive.google.com/file/d/1bXsQ4-xK-iu28FSegopMvLBhmO-h4aJx/view',
            'UMDAC & Swift. (2026, November 17). Preliminary round workshop [Online workshop, recording transcript]. Slides: Jacobs, T. Correspondent banking for dummies (and data scientists). Swift.',
            'Deutsche Bank AG. (2022). Payments formatting guide. https://corporate-bank.db.com/files/documents/corporate-bank-institutional-cash-payments-formatting-guide.pdf',
            'European Central Bank. (n.d.). Our money. https://ecb.europa.eu/euro/intro/html/index.en.html ; Euro foreign exchange reference rates. '
            'https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html',
            'Federal Financial Institutions Examination Council. (n.d.). Appendix F: Money laundering and terrorist financing "red flags". https://bsaaml.ffiec.gov/manual/Appendices/07',
            'Federal Reserve Financial Services. (n.d.). Fedwire Funds Service and National Settlement Service operating hours. https://frbservices.org/resources/financial-services/wires/operating-hours.html',
            'Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382',
            'International Organization for Standardization. (2007). ISO 13616-2:2007 Financial services: International bank account number (IBAN), Part 2 [Preview]. https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf',
            'Konnova, L., Silenok, Y., Fomin, D., Novikov, A., Kolesnikov, E., Vorontsova, K., & Degtyarenko, D. (2021). TMPA-2021: An approach to create a synthetic financial transactions '
            'dataset based on NDA-protected dataset. https://speakerdeck.com/exactpro/tmpa-2021-an-approach-to-create-a-synthetic-financial-transactions-dataset-based-on-nda-protected-dataset',
            'Nilsson, T., Bouther, R., Van Acoleyen, M., & Cohen, L. (2022, February 8). SWIFT gpi data indicate drivers of fast cross-border payments. Bank for International Settlements. https://www.bis.org/cpmi/publ/swift_gpi.pdf',
            'NIST/SEMATECH. (n.d.). 8.1.6.4 Lognormal. https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm',
            'Payments Market Practice Group. (2026, April). Cover payments: Market practice guideline (Version 4.1.1). https://swift.com/swift_resource/252248',
            'Swift. (2025, January). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download',
            'The Irish Times. (2025, February 28). Citigroup erroneously credited client account with $81tn in "near miss". '
            'https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss',
            'UK Finance. (2026). Annual fraud report 2026. https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf',
            'World Bank. (n.d.). Average transaction cost of sending remittances (SI.RMT.COST.OB.ZS) [Metadata]. https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SI.RMT.COST.OB.ZS']
    half = (len(refs) + 1) // 2; cw = (RIGHT - LEFT - 0.4) / 2
    for k, part in enumerate((refs[:half], refs[half:])):
        end = text(s, LEFT + k * (cw + 0.4), TOP, cw, part, 10, INK, gap=5, lead=1.12)
        if end > BOT + 0.05: PROBLEMS.append(f'slide 20 column {k + 1} ends at {end:.2f}')
    footer(s, 'The provided file is the only source of payment data.')

ORDER = [s01, s02, s03, s04, parties_slide, party_details_slide, SL.routing_slide, institutions_slide, SL.currency_slide, SL.amounts_slide, time_slide,
         SL.duration_slide, scams_slide, payment_errors_slide, s16, s17, s18, s19, s20]
for fn in ORDER: fn()
assert len(prs.slides) == 19
cp = prs.core_properties; cp.title = 'UMDAC Datathon 2026, Swift payments: slides of Team PEARSEN'; cp.author = 'Team PEARSEN: Eugene, Jinyang, Wee Ming'
cp.subject = 'Reconstructed business rules of the provided payment file'; cp.keywords = ''; cp.comments = ''; cp.last_modified_by = 'Team PEARSEN'
if PROBLEMS: print('PROBLEMS:', *PROBLEMS, sep='\n  ')
OUT = Path(__file__).resolve().parent / 'out'; OUT.mkdir(exist_ok=True)
dest = OUT / 'UMDAC_2026_PEARSEN_slides.pptx'; prs.save(dest); print(dest, len(prs.slides), 'slides')
