"""Feature slides and chart functions shared by the full deck and compact pitch."""
import math
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_MARKER_STYLE
from slide_kit import *
import pages as P
import final_round_numbers as FR        # version 5: results of the final-round tests (28 November 2026)
DP = P.LV.PAGE_NO                       # dashboard page numbers, as printed on the dashboards

LIGHT_O = 'F3C08A'

# Sizes and margins (18 November, "moderate"): body text at least 11 pt, chart labels and footer 10 pt; at least 0.45 in above the kicker and below the footer.
TOP, BOT, FOOT = 1.52, 6.5, 6.62          # content from TOP to BOT; footer rule at FOOT, footer text ends by 7.05

LABEL = '{n:02d}'        # slide number in the corner; backup slides use 'B{n}'
COMPACT = False

PITCH_FEATURES = {
    'Routing': (1, 'For routes of three or more banks, reuse the type previously seen for the first and last bank together.',
                'We compared grouping by either bank alone with grouping by both, then tested known pairs in July.',
                'A standing arrangement saves banks from choosing a settlement method for each payment. New pairs remain uncertain.'),
    'Currency': (0, "Count one conversion whenever the route changes home currency. The first bank's home currency is the usual payment currency.",
                 'We learned home currencies before July and compared zone changes with bank counts, borders and route endpoints.',
                 f'Among July payments in another currency, {FR.CUR_SHARE:.1f}% match a country on the route, versus {FR.CUR_CHANCE:.1f}% on shuffled routes.'),
    'Amounts': (0, f"Start with the sender country's typical amount and multiply by {P.bf:.1f} for each business party.",
                "We measured how much July log-amount variation customer types, sender country and sender bank explain.",
                'Business transfers tend to be larger. Wide variation around the typical size limits individual predictions.'),
    'Time': (1, 'Use one weekly payment pattern and shift it by whole hours for each sender-bank country.',
             'We fitted the shifts before July and compared the resulting hourly counts with one global clock, given July country totals.',
             f'Work hours vary by country. The shifts match January time zones in {FR.TZ_JANUARY} of {FR.TZ_COUNTRIES} countries.'),
    'Duration': (0, 'Add up the typical processing time of each bank on the route.',
                 'We fitted bank times before July and compared their sum with a prediction based on bank count in July.',
                 'A slow bank can dominate the wait. The file records only total time, so individual bank delays are inferred.'),
    'Scams': (0, 'Flag July payments to recipients that received scam payments before July.',
              'We built the list from earlier payments, then compared July flag precision with the overall scam rate.',
              'Scammers can reuse recipients. A review queue still has a cost because most flagged payments are ordinary.'),
    'Payment errors': (0, 'Flag repeated accounts, amount, currency, route and duration within two hours.',
                       'We added details one by one and tested the match against July duplicate labels in completed groups.',
                       'Matching more fields reduces false alarms. Checking only earlier records finds fewer duplicates.'),
}

UNNUMBERED = [0]   # cover and closing slides carry no number and are not counted

def frame(kicker, title):
    s = prs.slides.add_slide(BLANK); n = len(prs.slides) - UNNUMBERED[0]
    box(s, 0, 0, 0.14, H, fill=ACCENT)
    text(s, LEFT, 0.45, 8, kicker.upper(), 10, ACCENT, True)
    text(s, RIGHT - 4, 0.45, 4, 'TEAM PEARSEN', 10, MUTED, True, align='right')
    text(s, LEFT, 0.7, RIGHT - LEFT, title, 23, INK, True, lead=1.08, max_h=0.72)
    text(s, RIGHT - 0.5, FOOT + 0.07, 0.5, LABEL.format(n=n), 10, ACCENT, True, align='right')
    return s

def footer(s, foot):
    line(s, LEFT, FOOT, RIGHT, FOOT)
    text(s, LEFT, FOOT + 0.07, RIGHT - LEFT - 0.6, foot, 10, MUTED, lead=1.15, max_h=0.36)

def _axis_font(ax, size=10):
    ax.tick_labels.font.size = Pt(size); ax.tick_labels.font.color.rgb = RGBColor.from_string(MUTED)

def scatter(s, x, y, w, h, pts, lim):
    cd = XyChartData(); a = cd.add_series('One country')
    for px, py in pts: a.add_data_point(px, py)
    b = cd.add_series('The same share in both periods'); b.add_data_point(0, 0); b.add_data_point(lim, lim)
    ch = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.size = Pt(10); ch.font.name = 'Arial'
    sa, sb = ch.plots[0].series
    sa.format.line.fill.background(); sa.marker.style = XL_MARKER_STYLE.CIRCLE; sa.marker.size = 5
    sa.marker.format.fill.solid(); sa.marker.format.fill.fore_color.rgb = RGBColor.from_string(BLUE); sa.marker.format.line.fill.background()
    sb.marker.style = XL_MARKER_STYLE.NONE; sb.format.line.color.rgb = RGBColor.from_string(ORANGE); sb.format.line.width = Pt(1.75)
    for ax in (ch.value_axis, ch.category_axis):
        ax.minimum_scale, ax.maximum_scale, ax.major_unit = 0, lim, 10; ax.has_major_gridlines = True
        ax.major_gridlines.format.line.color.rgb = RGBColor.from_string(RULE); ax.tick_labels.number_format = '0"%"'; ax.tick_labels.number_format_is_linked = False
        ax.format.line.fill.background(); _axis_font(ax)
    for ax, name in ((ch.category_axis, 'Before July'), (ch.value_axis, 'July')):
        ax.has_title = True; tf = ax.axis_title.text_frame; tf.text = name; r = tf.paragraphs[0].runs[0]
        r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = RGBColor.from_string(MUTED)
    ch.has_legend = False
    return ch

def bell(s, x, y, w, h):
    zs, ns = P.BELL['z'], P.BELL['n']; tot = sum(ns)
    names = {-2.0: '÷64', -1.0: '÷8', 0.0: 'expected', 1.0: '×8', 2.0: '×64'}
    cats = [names.get(round(z, 1), '') for z in zs]
    cd = CategoryChartData(); cd.categories = cats
    cd.add_series('Payments in the file', [n / tot / 0.2 for n in ns])
    cd.add_series('Exact bell curve', [math.exp(-z * z / 2) / math.sqrt(2 * math.pi) for z in zs])
    ch = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.size = Pt(10); ch.font.name = 'Arial'
    sa, sb = ch.plots[0].series
    sa.format.line.fill.background(); sa.marker.style = XL_MARKER_STYLE.CIRCLE; sa.marker.size = 5
    sa.marker.format.fill.solid(); sa.marker.format.fill.fore_color.rgb = RGBColor.from_string(BLUE); sa.marker.format.line.fill.background()
    sb.marker.style = XL_MARKER_STYLE.NONE; sb.smooth = True; sb.format.line.color.rgb = RGBColor.from_string(ORANGE); sb.format.line.width = Pt(2)
    va = ch.value_axis; va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0
    ca = ch.category_axis; ca.format.line.color.rgb = RGBColor.from_string(RULE); _axis_font(ca)
    ax = ca._element
    for tag in ('c:tickLblSkip', 'c:tickMarkSkip'):
        el = ax.find(qn(tag))
        if el is None: el = etree.SubElement(ax, qn(tag))
        el.set('val', '1')
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(10)
    return ch

def evidence(s, x, y, w, title, note, draw, bottom):
    yy = text(s, x, y, w, title, 12.5, INK, True, lead=1.12, max_h=0.44) + 0.03
    yy = text(s, x, yy, w, note, 10, MUTED, max_h=0.34) + 0.02
    if bottom - yy < 1.6: PROBLEMS.append(f'chart "{title[:40]}" has only {bottom - yy:.2f} in')
    draw(s, x - 0.05, yy, w + 0.1, bottom - yy)

def group_slide(kicker, title, question, steps, result, result_note, levels, reason, charts, strip, reading, departs, limits, foot):
    if COMPACT:
        index, rule, test, implication = PITCH_FEATURES[kicker.rsplit('·', 1)[-1].strip()]
        s = frame(kicker, title)
        x, w = LEFT, 4.75
        y = TOP
        for heading, body in (('THE RULE', rule), ('HOW WE FOUND AND TESTED IT', test), ('WHY IT MATTERS', implication)):
            y = label(s, x, y, heading, w=w)
            y = text(s, x, y, w, body, 15, INK, lead=1.15) + 0.27
        if y > BOT: PROBLEMS.append(f'{kicker}: pitch text ends at {y:.2f}')
        rx = LEFT + 5.2
        line(s, rx - 0.22, TOP, rx - 0.22, BOT, RULE)
        chart_title, chart_note, draw = charts[index]
        evidence(s, rx, TOP, RIGHT - rx, chart_title, chart_note, draw, BOT - 0.15)
        footer(s, foot)
        return s

    s = frame(kicker, title)
    A, AW = LEFT, 3.95
    y = label(s, A, TOP, 'BUSINESS QUESTION')
    y = text(s, A, y, AW, question, 14, INK, True, max_h=0.5) + 0.12
    y = label(s, A, y, 'HOW WE FOUND AND TESTED IT')
    y = text(s, A, y, AW, steps, 11, INK, gap=2.5, lead=1.12) + 0.1
    chips_w = sum(font(10, True).getlength({'exact': 'EXACT IN THE FILE', 'holds': 'HOLDS IN JULY', 'reading': 'OUR READING'}[lv]) / 7200 + 0.32 for lv in levels)
    beside = height(reason, 10, AW - 0.36 - chips_w - 0.04) <= 10 * 1.2 / 72 + 0.01
    rh = 0.1 + 0.4 + height(result_note, 11, AW - 0.36) + 0.1 + 0.26 + (0 if beside else 0.05 + height(reason, 10, AW - 0.36)) + 0.1
    ry = BOT - rh
    if ry < y: PROBLEMS.append(f'{kicker}: column A is {y - ry:.2f} in too tall')
    box(s, A, ry, AW, rh, fill=LIGHT)
    yy = text(s, A + 0.18, ry + 0.1, AW - 0.36, result, 21, ACCENT, True, max_h=0.4) + 0.04
    yy = text(s, A + 0.18, yy, AW - 0.36, result_note, 11, INK) + 0.1
    x = A + 0.18
    for lv in levels: x = chip(s, x, yy, lv) + 0.08
    if beside: text(s, x + 0.02, yy + 0.04, AW - 0.36 - chips_w, reason, 10, MUTED)
    else: text(s, A + 0.18, yy + 0.31, AW - 0.36, reason, 10, MUTED)
    # our reading (with a one-line picture), where the file differs, limits: as tall as the longest needs
    RX = 4.8; RW = RIGHT - RX; CW = (RW - 0.25) / 2
    ws = (3.55, 2.2, RW - 3.55 - 2.2 - 0.2)
    items = (('OUR READING  ·  BUSINESS RATIONALE', reading, LIGHT), ('DIFFERS FROM REALITY', departs, None), ('LIMITS', limits, None))
    BH = max(0.34 + (0.44 if head.startswith('OUR') else 0) + height(body, 11, bw - 0.26) + 0.1 for (head, body, _), bw in zip(items, ws))
    BY = BOT - BH; CB = BY - 0.14
    bx = RX
    for (head, body, fill), bw in zip(items, ws):
        box(s, bx, BY, bw, BH, fill=fill, line=None if fill else RULE)
        text(s, bx + 0.13, BY + 0.1, bw - 0.26, head, 10, ORANGE if head.startswith('OUR') else ACCENT, True)
        ty = BY + 0.34
        if head.startswith('OUR'): strip(s, bx + 0.13, ty - 0.02, bw - 0.26, 0.38); ty += 0.44
        text(s, bx + 0.13, ty, bw - 0.26, body, 11, INK)
        bx += bw + 0.1
    # two evidence charts in the space left
    label(s, RX, TOP, 'EVIDENCE: HOW THE RULE WAS FOUND AND TESTED', w=RW)
    for (t, nte, draw), cx in zip(charts, (RX, RX + CW + 0.25)):
        evidence(s, cx, TOP + 0.27, CW, t, nte, draw, CB)
    line(s, RX + CW + 0.125, TOP + 0.3, RX + CW + 0.125, CB, RULE)
    footer(s, foot)
    return s

# ---------------------------------------------------------------- one-line pictures (minimal: they only support the business reading)
def mini_bank(s, cx, cy, size, fill): bank(s, cx, cy, size, fill)

def r_strip(s, x, y, w, h):
    xs = [x + 0.12 + i * 0.36 for i in range(4)]; cy = y + h - 0.12
    for i, cx in enumerate(xs): mini_bank(s, cx, cy, 0.2, ORANGE if i in (0, 3) else ACCENT)
    for a, b in zip(xs, xs[1:]): line(s, a + 0.13, cy + 0.03, b - 0.13, cy + 0.03, INK, 1.25, arrow=True)
    line(s, xs[0], cy - 0.13, xs[0], cy - 0.22, INK, 0.75, dash=True); line(s, xs[0], cy - 0.22, xs[3], cy - 0.22, INK, 0.75, dash=True)
    line(s, xs[3], cy - 0.22, xs[3], cy - 0.12, INK, 0.75, arrow=True, dash=True)
    text(s, xs[3] + 0.22, y + 0.02, w - (xs[3] + 0.22 - x), ['Covered: message direct,', 'money via the chain'], 10, MUTED, lead=1.05)

def c_strip(s, x, y, w, h):
    xs = [x + 0.12 + i * 0.45 for i in range(4)]; cy = y + 0.1
    for cx, cur in zip(xs, ('MYR', 'SGD', 'EUR', 'EUR')):
        mini_bank(s, cx, cy, 0.2, ACCENT); text(s, cx - 0.25, cy + 0.11, 0.5, cur, 10, INK, True, align='center')
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        line(s, a + 0.13, cy + 0.02, b - 0.13, cy + 0.02, INK, 1.25, arrow=True)
        if i < 2: box(s, (a + b) / 2 - 0.05, cy + 0.12, 0.1, 0.1, ORANGE, shape=MSO_SHAPE.OVAL)
    text(s, xs[3] + 0.22, y, w - (xs[3] + 0.22 - x), ['3 borders,', '2 conversions'], 10, MUTED, lead=1.05)

def a_strip(s, x, y, w, h):
    items = [('country level', ACCENT), ('× 7.4 per business', ACCENT), ('× random', ORANGE)]
    bx = x
    for t, col in items:
        tw = font(10, True).getlength(t) / 7200 + 0.16
        box(s, bx, y + 0.05, tw, 0.26, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
        text(s, bx, y + 0.09, tw, t, 10, 'FFFFFF', True, align='center'); bx += tw + 0.05
    if bx - 0.05 > x + w: PROBLEMS.append(f'amounts strip is {bx - 0.05 - x - w:.2f} in too wide')

def d_strip(s, x, y, w, h):
    cy = y + 0.12
    mini_bank(s, x + 0.12, cy, 0.2, ACCENT); text(s, x + 0.26, cy - 0.07, 0.4, '5 s', 10, INK, True)
    text(s, x + 0.62, cy - 0.09, 0.2, '+', 11, MUTED, True)
    mini_bank(s, x + 0.92, cy, 0.2, ORANGE); text(s, x + 1.06, cy - 0.07, 0.6, '22 min', 10, ORANGE, True)
    text(s, x + 1.62, cy - 0.09, 0.2, '=', 11, MUTED, True); text(s, x + 1.82, cy - 0.07, 1.2, 'about 22 min', 10, ORANGE, True)

# ================================================================ THE STORY (replaces slide 15)
def story():
    s = frame('The rules together', 'One payment, step by step: ten groups of rules rebuild most of a July payment')
    TOP = 1.48
    box(s, LEFT, TOP, 1.85, 3.3, fill=LIGHT)
    text(s, LEFT + 0.14, TOP + 0.14, 1.6, 'TAKEN AS GIVEN', 9.5, ACCENT, True)
    text(s, LEFT + 0.14, TOP + 0.42, 1.6, ['**The accounts:** who pays whom.', '**The route:** the banks, in order.',
                                         'Everything else in a payment is rebuilt from these two by the rules on the right.'], 10, INK, gap=6)
    line(s, LEFT + 1.85, TOP + 1.65, LEFT + 2.05, TOP + 1.65, INK, 1.5, arrow=True)
    CX = LEFT + 2.12; CW = (RIGHT - CX - 4 * 0.1) / 5; CH = 1.6
    for i, (grp, rule, num, guess, levels) in enumerate(P.STEPS):
        r, c = divmod(i, 5); x = CX + c * (CW + 0.1); y = TOP + r * (CH + 0.1)
        box(s, x, y, CW, CH, line=RULE)
        text(s, x + 0.1, y + 0.08, CW - 0.2, f'{i + 1}  {grp.upper()}', 9, ACCENT, True)
        text(s, x + 0.1, y + 0.28, CW - 0.2, rule, 9.5, INK, max_h=0.5, lead=1.12)
        text(s, x + 0.1, y + 0.78, CW - 0.2, num, 13, ORANGE, True, max_h=0.25)
        text(s, x + 0.1, y + 1.0, CW - 0.2, guess, 8.5, MUTED, max_h=0.3, lead=1.1)
        cx = x + 0.1
        for lv in levels:
            lab, col = {'exact': ('EXACT', '10243E'), 'holds': ('HOLDS IN JULY', BLUE)}[lv]
            tw = font(7.5, True).getlength(lab) / 7200 + 0.14
            sh = box(s, cx, y + 1.38, tw, 0.17, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
            text(s, cx, y + 1.395, tw, lab, 7.5, 'FFFFFF', True, align='center'); cx += tw + 0.05
    # what changed, what is not recovered
    y = TOP + 2 * (CH + 0.1) + 0.14
    text(s, LEFT, y, 8, 'WHAT THE TESTS CHANGED IN WHAT WE EXPECTED', 10, ACCENT, True)
    changes = [("The customer's bank decides the currency.", f"The first bank on the route does: {P.miss['first_bank_percent']}% against {P.miss['sender_bank_percent']}% "
                                                          "when the route leaves out the sender's bank."),
               ('Each extra bank adds time.', f'Which banks, not how many: {P.r2(P.bsum):.1f}% explained against {P.r2(P.cnt):.1f}%; '
                                             f"the slowest bank alone gives {P.two_slow['explained by the largest alone (%)']:.1f}% on routes with two slow banks."),
               ('The amount is chosen in US dollars.', 'It is chosen round in its own currency and converted at one rate per day: converted back with the same-day rate, '
                                                       '13.0% of amounts are round; with the day before, 0.5%.')]
    cw = (RIGHT - LEFT - 2 * 0.15) / 3; yy = y + 0.27
    for k, (exp, found) in enumerate(changes):
        x = LEFT + k * (cw + 0.15)
        box(s, x, yy, cw, 1.22, fill=LIGHT)
        text(s, x + 0.14, yy + 0.12, cw - 0.28, f'**Expected:** {exp}', 10.5, MUTED)
        text(s, x + 0.14, yy + 0.44, cw - 0.28, f'**Found:** {found}', 10.5, INK, max_h=0.72)
    text(s, LEFT, yy + 1.34, RIGHT - LEFT, '**Not recovered:** who pays whom; how many payments are made in a week; why a customer recalls a payment; what makes a pair of banks Covered.',
         10.5, INK)
    footer(s, 'Results are of three kinds (right, explained, found) and are not added into one number. July was seen while the rules were found, so it tests whether a rule keeps '
              'holding. Data: provided file of 10,000,000 fictitious payments; results ledger of the final notebook; Overview dashboard.')


# ================================================================ group slides
G = P.groups; NAMES = ['First bank alone', 'Last bank alone', 'First and second bank', "Customers' banks", 'First and last bank']
f1 = lambda v: '100%' if v == 100 else f'{v:.1f}%'
def r_c1(s, x, y, w, h):
    act = [100 * (1 - g['groups_with_both_types'] / g['groups_with_two_payments_or_more']) for g in G]
    rnd = [100 * (1 - g['expected_if_random'] / g['groups_with_two_payments_or_more']) for g in G]
    bars(s, x, y, w, h, NAMES[:-1] + ['First and last bank (rule)'], [('Actual', act, BLUE, {4: ORANGE}), ('Baseline: type drawn at random', rnd, GREY)], [[f1(v) for v in act], [f1(v) for v in rnd]], vmax=122, gap=40)
def r_c2(s, x, y, w, h):
    bars(s, x, y, w, h, ["The pair's type before July", 'Baseline: always "Indirect"'], [('Share correct', [100, P.JT['always_indirect_percent']], GREY, {0: ORANGE})],
         [['100%', f"{P.JT['always_indirect_percent']}%"]], vmax=122, legend=False, gap=70, key=True)

def routing_slide():
    group_slide('Feature group  ·  Routing',
                'Every repeated pair of endpoint banks kept the same payment type',
                'What decides whether a payment is Covered or Indirect?',
                ["**1  Hypotheses.** The type follows the first bank, the last bank, the customers' banks, or the pair of first and last.",
                 f"**2  Baseline.** Always \"Indirect\", the most common type: {P.JT['always_indirect_percent']}% correct.",
                 '**3  Grouping test.** Group payments with three banks or more under each grouping, and count the groups holding both types, against a random draw.',
                 "**4  July check.** Learn each pair's type before July; predict every July payment on a known pair.",
                 '**5  The rule.** With three banks or more, the first and last bank fix the type; a new pair gets no exact answer.'],
                f"{P.JT['right']:,} of {P.JT['right']:,}",
                f"July payments on a known pair get the correct type. Baseline, always \"Indirect\": {P.JT['always_indirect_percent']}%, which finds no Covered payment.",
                ['exact', 'holds'], f"{P.pair['payments_in_them']:,} payments",
                [('Only the pair of first and last bank never mixes the two types', 'Share of groups holding one type only. Three banks or more, whole file.', r_c1),
                 ("In July, the pair's earlier type is always correct", f"{P.JT['on_a_pair_seen_before_july']:,} July payments on a pair seen before July "
                                                                         f"({P.cover:.1f}% of those with three banks or more).", r_c2)],
                r_strip,
                'A standing arrangement, serial or cover, saves the two banks choosing a method for each payment. **Alternative ruled out:** the first bank alone decides; only '
                f"{100 * (1 - G[0]['groups_with_both_types'] / G[0]['groups_with_two_payments_or_more']):.1f}% of its groups hold one type.",
                'Cover is typically used when the two banks cannot settle directly (Basel Committee, 2009). '
                f'In the file, new pairs with an earlier two-bank route between the same banks are Covered more often ({FR.NEW_DIRECT}% against {FR.NEW_NO_DIRECT}%).',
                f"On new pairs, the first observed route raises July AUC from {FR.COVERED_BEFORE['auc_july']:.3f} to {FR.COVERED_AFTER['auc_july']:.3f}. "
                'The result ranks pairs by likelihood.',
                f"Routing dashboard, page {DP['routing_v4']}. " f'Source: {FR.BASEL}')

C = P.C
def c_c1(s, x, y, w, h):
    nm = {'Only the two ends of the route matter': 'Rival: two ends only', 'Each extra bank adds one conversion': 'Baseline: one per extra bank',
          'Each country border adds one conversion': 'Rival: one per border', 'Each change of currency zone adds one conversion': 'One per zone change'}
    vals = [v for _, v in P.expl]
    bars(s, x, y, w, h, [nm[n] for n, _ in P.expl], [('Share correct', vals, GREY, {3: ORANGE})], [[f'{v}%' for v in vals]], vmax=150, legend=False, gap=55, key=True)
def c_c2(s, x, y, w, h):
    ly = legend_row(s, x + 0.12, y, w - 0.24, [('The file: one country', BLUE), ('Our rule: the same share in both periods', ORANGE)]); h -= ly - y; y = ly
    scatter(s, x, y, w, h, [(100 * r['before'], 100 * r['july']) for r in P.HAB['rows']], 30)

def currency_slide():
    group_slide('Feature group  ·  Currency',
                f'Currency-zone changes predict {P.conv_share:.4f}% of July conversion counts',
                'When does a payment change currency, and in which currency is it sent?',
                ['**1  Hypotheses.** Conversions follow the ends, each extra bank, each border, or each home-currency change.',
                 f'**2  Baseline.** The number of banks alone gives the count: {P.conv_guess:.1f}% of July payments correct.',
                 f"**3  Count test.** Each country's usual currency before July ({C['countries_and_home_currencies'][0]} countries); count each change on the route.",
                 f"**4  July check.** Each July count against the prediction; sender's bank off the route: currency of the first bank {P.miss['first_bank_percent']}%, of the sender's bank {P.miss['sender_bank_percent']}%.",
                 f"**5  The rule.** One conversion each time the route enters another home currency; the payment is usually in the first bank's home currency ({P.shares[0][1]:.1f}%)."],
                f'{P.conv_right:,} of {P.conv_all:,}',
                "July payments get the recorded conversion count.",
                ['holds'], 'home currencies learned before July',
                [('Only a change of currency zone gives the recorded number', f"Share correct, {C['payments_three_banks_or_more']:,} payments with three banks or more. Whole file.", c_c1),
                 (f"Each country keeps its habit for other currencies: correlation {P.HAB['correlation']:.2f}",
                  f"Share in another currency; {P.HAB['countries']} first-bank countries.", c_c2)],
                c_strip,
                'Each bank holds its home currency, so money converts only when it enters another zone. The euro is legal tender in 21 of the 27 EU member states (ECB, n.d.), so a border inside the euro area needs no conversion. **Alternative ruled out:** a conversion at every border '
                f"({dict(P.expl)['Each country border adds one conversion']}% correct).",
                'A real bank can pass a foreign currency on unchanged (UMDAC & Swift, 2026). The file always converts at a zone change.',
                f'In July, {FR.CUR_SHARE:.1f}% of payments in another currency match a country on their route (shuffled: {FR.CUR_CHANCE:.1f}%). '
                f'Route composition improves switch log loss from {FR.CURRENCY_SWITCH["country and bank count"]:.4f} to '
                f'{FR.CURRENCY_SWITCH["country and route composition"]:.4f}.',
                f"Currency dashboard, page {DP['currency_v4']}. " 'Sources: European Central Bank. (n.d.). Our money. https://ecb.europa.eu/euro/intro/html/index.en.html ; '
                'UMDAC & Swift. (2026, November 17). Preliminary round workshop [Online workshop, recording transcript].')

def a_c1(s, x, y, w, h):
    vals = [P.am_types, P.am_level, P.am_r2]
    bars(s, x, y, w, h, ['Baseline: customer types alone', '+ sender country', "+ sender's bank"], [('Explained', vals, GREY, {1: LIGHT_O, 2: ORANGE})],
         [[f'{v:.1f}%' for v in vals]], vmax=62, legend=False, gap=60, key=True)

def amounts_slide():
    group_slide('Feature group  ·  Amounts',
                f'Typical payment size rises about {P.bf:.1f}-fold for each business party',
                'What sets the size of a payment?',
                [f"**1  Hypotheses.** The currency sets the level; or the customer types and the sender's country do.",
                 f'**2  Baseline.** Customer types alone: {P.am_types:.1f}% of the differences explained.',
                 '**3  Fit and rivals.** Typical amount of each sender country and customer types, log scale, before July; the 23 euro countries run from USD 54 to 3,075.',
                 f'**4  July check.** Share explained; share within 8 times of the expected amount: {P.jul_in}%, predicted {P.jul_pred}%.',
                 f"**5  The rule.** Expected amount = the sender country's level, × {P.bf:.1f} for each business side; the amount scatters around it in a bell curve (log scale)."],
                f'{P.am_r2:.1f}%  against  {P.am_types:.1f}%',
                "of the differences between July amounts explained (log scale): the rule with the sender's bank, against customer types alone.",
                ['holds'], f'July business factor: sender {P.bf_july[0]}, receiver {P.bf_july[1]}',
                [(f"Types and sender country explain {P.am_level:.1f}%", 'Share of the differences in July amounts explained, log scale.', a_c1),
                 ('Around the expected amount, payments scatter in a bell curve', f"{P.within8:.1f}% lie within 8 times of the expected amount. Whole file.", bell)],
                a_strip,
                'Businesses move larger sums, and countries differ in their usual size; many small effects that multiply give a bell curve on a log scale (NIST/SEMATECH, n.d.). '
                '**Alternative ruled out:** the currency sets the level (one currency, yet euro countries span USD 54 to 3,075).',
                f'US business cheques averaged 2.9 times consumer cheques in 2021 (Board of Governors of the Federal Reserve System, n.d.); the file multiplies the amount by about {P.bf:.1f} for each business side.',
                f'{100 - P.am_r2:.1f}% of the differences stay unexplained, so a single amount cannot be predicted closely.',
                f"Amounts I and II dashboards, pages {DP['amounts_v4']} and {DP['amounts2_v4']}. " 'Sources: NIST/SEMATECH. (n.d.). Lognormal. https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm ; ' f'{FR.FED_FRPS}')

def d_c1(s, x, y, w, h):
    a, b = [P.r2(P.bsum), P.w30(P.bsum)], [P.r2(P.cnt), P.w30(P.cnt)]
    bars(s, x, y, w, h, ['Explained', 'Within 30 s'], [('Bank times added', a, ORANGE), ('Baseline: number of banks only', b, GREY)],
         [[f'{v:.1f}%' for v in a], [f'{v:.1f}%' for v in b]], vmax=122, gap=45)
def d_c2(s, x, y, w, h):
    t = P.two_slow; a = [t['explained by the sum (%)'], t['within 30 s, sum (%)']]; b = [t['explained by the largest alone (%)'], t['within 30 s, largest alone (%)']]
    bars(s, x, y, w, h, ['Explained', 'Within 30 s'], [('Sum of bank times', a, ORANGE), ('Rival: slowest bank alone', b, GREY)],
         [[f'{v:.1f}%' for v in a], [f'{v:.1f}%' for v in b]], vmax=122, gap=45)

def duration_slide():
    group_slide('Feature group  ·  Duration',
                f'Bank-specific times explain {P.r2(P.bsum):.1f}% of variation in July payment duration',
                'Why does one payment take seconds and another half an hour?',
                ['**1  Hypotheses.** Duration grows with the number of banks, depends on which banks are on the route, or follows the slowest bank.',
                 f'**2  Baseline.** The number of banks alone: {P.r2(P.cnt):.1f}% of the differences explained.',
                 f"**3  Bank times.** One time per bank, fitted before July ({P.nums['banks_with_fitted_time']:,} banks); rivals: slowest bank, conversions, hour.",
                 "**4  July check.** Add up each July payment's bank times; compare with the recorded duration.",
                 f"**5  The rule.** Duration = the sum of its banks' times, plus a fixed delay for one neighbouring pair in {round(100 / P.pair_pct)}."],
                f'{P.r2(P.bsum):.1f}%  against  {P.r2(P.cnt):.1f}%',
                f'of the differences in July duration explained, bank times against the number of banks. Within 30 seconds: {P.w30(P.bsum):.1f}% against {P.w30(P.cnt):.1f}%.',
                ['holds'], 'bank times learned before July',
                [('The banks on the route explain the time; their number does not', f'The same {P.n_july:,} July payments.', d_c1),
                 ('The times add up: the slowest bank alone is not enough', f"{P.two_slow['payments']:,} July payments with two or more slow banks.", d_c2)],
                d_strip,
                'Each bank takes its own time to check a payment and pass it on, and the times add up. **Alternative ruled out:** the slowest bank holds up the payment '
                f"({P.two_slow['explained by the largest alone (%)']:.1f}% against {P.two_slow['explained by the sum (%)']:.1f}%).",
                f'Swift gpi (global payments innovation) data show that long processing times come mainly from time at the beneficiary bank (Nilsson et al., 2022); in the file the first bank alone explains {P.r2(P.first_only):.1f}% of two-bank durations.',
                f'Bank times are estimated, not measured, and {100 - P.w30(P.bsum):.1f}% of July payments are more than 30 seconds off. Why a bank is slow is not in the file.',
                f"Duration dashboard, page {DP['duration_v4']}. " 'Source: Nilsson, T., Bouther, R., '
                'Van Acoleyen, M., & Cohen, L. (2022, February 8). SWIFT gpi data indicate drivers of fast cross-border payments. Bank for International Settlements. https://www.bis.org/cpmi/publ/swift_gpi.pdf')

