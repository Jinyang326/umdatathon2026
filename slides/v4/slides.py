"""Version 4 slides: the story slide (the rules together) and four group slides (Routing, Currency, Amounts, Duration); slides_more.py builds the full deck.
No speaker notes: everything a judge needs is on the slide. Two native evidence charts per group slide (methodology is 65% of the slide score);
the business picture is one small strip inside "Our reading". Frame colours of slides/build.py; data colours as on the dashboards.
pages.py is imported for the numbers (and rebuilds its dashboard pages)."""
import math
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_MARKER_STYLE
from slide_kit import *
import pages as P

LIGHT_O = 'F3C08A'

def frame(kicker, title):
    s = prs.slides.add_slide(BLANK); n = len(prs.slides)
    box(s, 0, 0, 0.14, H, fill=ACCENT)
    text(s, LEFT, 0.3, 8, kicker.upper(), 10, ACCENT, True)
    text(s, RIGHT - 4, 0.3, 4, 'TEAM PEARSEN', 10, MUTED, True, align='right')
    text(s, LEFT, 0.56, RIGHT - LEFT, title, 25, INK, True, lead=1.1, max_h=0.78)
    text(s, RIGHT - 0.5, 6.98, 0.5, f'{n:02d}', 10, ACCENT, True, align='right')
    return s

def footer(s, foot):
    line(s, LEFT, 6.92, RIGHT, 6.92)
    text(s, LEFT, 6.98, RIGHT - LEFT - 0.6, foot, 9, MUTED, max_h=0.34)

def _axis_font(ax, size=9):
    ax.tick_labels.font.size = Pt(size); ax.tick_labels.font.color.rgb = RGBColor.from_string(MUTED)

def scatter(s, x, y, w, h, pts, lim):
    cd = XyChartData(); a = cd.add_series('One country')
    for px, py in pts: a.add_data_point(px, py)
    b = cd.add_series('The same share in both periods'); b.add_data_point(0, 0); b.add_data_point(lim, lim)
    ch = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.size = Pt(9); ch.font.name = 'Arial'
    sa, sb = ch.plots[0].series
    sa.format.line.fill.background(); sa.marker.style = XL_MARKER_STYLE.CIRCLE; sa.marker.size = 5
    sa.marker.format.fill.solid(); sa.marker.format.fill.fore_color.rgb = RGBColor.from_string(BLUE); sa.marker.format.line.fill.background()
    sb.marker.style = XL_MARKER_STYLE.NONE; sb.format.line.color.rgb = RGBColor.from_string(GREY); sb.format.line.width = Pt(1.25)
    for ax in (ch.value_axis, ch.category_axis):
        ax.minimum_scale, ax.maximum_scale, ax.major_unit = 0, lim, 10; ax.has_major_gridlines = True
        ax.major_gridlines.format.line.color.rgb = RGBColor.from_string(RULE); ax.tick_labels.number_format = '0"%"'; ax.tick_labels.number_format_is_linked = False
        ax.format.line.fill.background(); _axis_font(ax)
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(9)
    return ch

def bell(s, x, y, w, h):
    zs, ns = P.BELL['z'], P.BELL['n']; tot = sum(ns)
    names = {-2.0: '÷64', -1.0: '÷8', 0.0: 'expected', 1.0: '×8', 2.0: '×64'}
    cats = [names.get(round(z, 1), '') for z in zs]
    cd = CategoryChartData(); cd.categories = cats
    cd.add_series('Payments in the file', [n / tot / 0.2 for n in ns])
    cd.add_series('Exact bell curve', [math.exp(-z * z / 2) / math.sqrt(2 * math.pi) for z in zs])
    ch = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.size = Pt(9); ch.font.name = 'Arial'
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
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(9)
    return ch

def evidence(s, x, y, w, title, note, draw, bottom):
    yy = text(s, x, y, w, title, 12, INK, True, lead=1.15, max_h=0.42) + 0.03
    yy = text(s, x, yy, w, note, 9, MUTED, max_h=0.3) + 0.02
    draw(s, x - 0.05, yy, w + 0.1, bottom - yy)

def group_slide(kicker, title, question, steps, result, result_note, levels, reason, charts, strip, reading, departs, limits, foot):
    s = frame(kicker, title)
    TOP, BOT = 1.48, 6.8
    A, AW = LEFT, 3.95
    y = label(s, A, TOP, 'BUSINESS QUESTION')
    y = text(s, A, y, AW, question, 13, INK, True, max_h=0.5) + 0.14
    y = label(s, A, y, 'HOW WE FOUND AND TESTED IT')
    y = text(s, A, y, AW, steps, 10.5, INK, gap=5, lead=1.17) + 0.14
    chips_w = sum(font(9, True).getlength({'exact': 'EXACT IN THE FILE', 'holds': 'HOLDS IN JULY', 'reading': 'OUR READING'}[lv]) / 7200 + 0.32 for lv in levels)
    beside = height(reason, 9, AW - 0.36 - chips_w - 0.04) <= 9 * 1.2 / 72 + 0.01
    rh = 0.12 + 0.4 + height(result_note, 10.5, AW - 0.36) + 0.1 + 0.24 + (0 if beside else 0.05 + height(reason, 9, AW - 0.36)) + 0.13
    ry = BOT - rh
    if ry < y: PROBLEMS.append(f'{kicker}: column A is {y - ry:.2f} in too tall')
    box(s, A, ry, AW, rh, fill=LIGHT)
    yy = text(s, A + 0.18, ry + 0.12, AW - 0.36, result, 21, ACCENT, True, max_h=0.4) + 0.04
    yy = text(s, A + 0.18, yy, AW - 0.36, result_note, 10.5, INK) + 0.1
    x = A + 0.18
    for lv in levels: x = chip(s, x, yy, lv) + 0.08
    if beside: text(s, x + 0.02, yy + 0.04, AW - 0.36 - chips_w, reason, 9, MUTED)
    else: text(s, A + 0.18, yy + 0.29, AW - 0.36, reason, 9, MUTED)
    # two evidence charts
    RX = 4.8; RW = RIGHT - RX; CW = (RW - 0.25) / 2; CB = 4.55
    label(s, RX, TOP, 'EVIDENCE: HOW THE RULE WAS FOUND AND TESTED', w=RW)
    for (t, nte, draw), cx in zip(charts, (RX, RX + CW + 0.25)):
        evidence(s, cx, TOP + 0.27, CW, t, nte, draw, CB)
    line(s, RX + CW + 0.125, TOP + 0.3, RX + CW + 0.125, CB, RULE)
    # our reading (with a one-line picture), where the file differs, limits
    BY = CB + 0.14; BH = BOT - BY; ws = (3.45, 2.2, RW - 3.45 - 2.2 - 0.2)
    bx = RX
    for (head, body, fill), bw in zip((('OUR READING  ·  BUSINESS RATIONALE', reading, LIGHT), ('DIFFERS FROM REALITY', departs, None),
                                        ('LIMITS', limits, None)), ws):
        box(s, bx, BY, bw, BH, fill=fill, line=None if fill else RULE)
        text(s, bx + 0.13, BY + 0.11, bw - 0.26, head, 9, ORANGE if head.startswith('OUR') else ACCENT, True)
        ty = BY + 0.33
        if head.startswith('OUR'): strip(s, bx + 0.13, ty, bw - 0.26, 0.38); ty += 0.46
        need = height(body, 10, bw - 0.26)
        if ty + need > BY + BH - 0.06: PROBLEMS.append(f'{kicker}: box "{head[:20]}" is {ty + need - BY - BH + 0.06:.2f} in too tall')
        text(s, bx + 0.13, ty, bw - 0.26, body, 10, INK)
        bx += bw + 0.1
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
    text(s, xs[3] + 0.22, y + 0.02, w - (xs[3] + 0.22 - x), ['Covered: message direct,', 'money via the chain'], 9, MUTED, lead=1.1)

def c_strip(s, x, y, w, h):
    xs = [x + 0.12 + i * 0.45 for i in range(4)]; cy = y + 0.1
    for cx, cur in zip(xs, ('MYR', 'SGD', 'EUR', 'EUR')):
        mini_bank(s, cx, cy, 0.2, ACCENT); text(s, cx - 0.25, cy + 0.11, 0.5, cur, 8.5, INK, True, align='center')
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        line(s, a + 0.13, cy + 0.02, b - 0.13, cy + 0.02, INK, 1.25, arrow=True)
        if i < 2: box(s, (a + b) / 2 - 0.05, cy + 0.12, 0.1, 0.1, ORANGE, shape=MSO_SHAPE.OVAL)
    text(s, xs[3] + 0.22, y, w - (xs[3] + 0.22 - x), ['3 borders,', '2 conversions'], 9, MUTED, lead=1.1)

def a_strip(s, x, y, w, h):
    items = [('country level', ACCENT), ('× 7.4 per business', ACCENT), ('× random', ORANGE)]
    bx = x
    for t, col in items:
        tw = font(8.5, True).getlength(t) / 7200 + 0.14
        box(s, bx, y + 0.07, tw, 0.22, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
        text(s, bx, y + 0.11, tw, t, 8.5, 'FFFFFF', True, align='center'); bx += tw + 0.04
    if bx - 0.04 > x + w: PROBLEMS.append(f'amounts strip is {bx - 0.04 - x - w:.2f} in too wide')

def d_strip(s, x, y, w, h):
    cy = y + 0.12
    mini_bank(s, x + 0.12, cy, 0.2, ACCENT); text(s, x + 0.26, cy - 0.07, 0.4, '5 s', 9.5, INK, True)
    text(s, x + 0.62, cy - 0.09, 0.2, '+', 11, MUTED, True)
    mini_bank(s, x + 0.92, cy, 0.2, ORANGE); text(s, x + 1.06, cy - 0.07, 0.6, '22 min', 9.5, ORANGE, True)
    text(s, x + 1.62, cy - 0.09, 0.2, '=', 11, MUTED, True); text(s, x + 1.82, cy - 0.07, 1.2, 'about 22 min', 9.5, ORANGE, True)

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
G = P.groups; NAMES = ['First bank alone', 'Last bank alone', 'First + second bank', "Customers' banks", 'First + last bank']
f1 = lambda v: '100%' if v == 100 else f'{v:.1f}%'
def r_c1(s, x, y, w, h):
    act = [100 * (1 - g['groups_with_both_types'] / g['groups_with_two_payments_or_more']) for g in G]
    rnd = [100 * (1 - g['expected_if_random'] / g['groups_with_two_payments_or_more']) for g in G]
    bars(s, x, y, w, h, NAMES, [('Actual', act, BLUE), ('Type drawn at random', rnd, GREY)], [[f1(v) for v in act], [f1(v) for v in rnd]], vmax=122, gap=40)
def r_c2(s, x, y, w, h):
    bars(s, x, y, w, h, ["The pair's type before July", 'Always "Indirect"'], [('Share right', [100, P.JT['always_indirect_percent']], GREY, {0: ORANGE})],
         [['100%', f"{P.JT['always_indirect_percent']}%"]], vmax=122, legend=False, gap=70)

def routing_slide():
    group_slide('Routing  ·  rules R003, R011',
                f"The first and the last bank fix the payment type: 0 of {P.pair['groups_with_two_payments_or_more']:,} pairs ever mix Covered and Indirect",
                'Who decides whether a payment travels Indirect or Covered?',
                ["**1  Hypotheses.** The type follows the first bank, the last bank, the two customers' banks, or the pair of first and last bank.",
                 '**2  Grouping test.** Group payments with three banks or more each way; count groups holding both types, against a random draw of the type.',
                 "**3  July check.** Learn each pair's type before July; predict every July payment on a known pair.",
                 '**4  Baseline.** Always answer "Indirect", the most common type.'],
                f"{P.JT['right']:,} of {P.JT['right']:,}",
                f"July payments on a known pair get the right type. Always \"Indirect\": {P.JT['always_indirect_percent']}%, finding no Covered payment.",
                ['exact', 'holds'], f"{P.pair['payments_in_them']:,} payments",
                [('Only the pair of first and last bank never mixes the two types', 'Share of groups holding one type only. Three banks or more, whole file.', r_c1),
                 ("In July, the pair's earlier type is right every time", f"{P.JT['on_a_pair_seen_before_july']:,} July payments on a pair seen before July "
                                                                         f"({P.cover:.1f}% of those with three banks or more).", r_c2)],
                r_strip,
                f'Two banks keep one standing arrangement: a serial chain or the cover method. Indirect is {P.indirect_share:.0f}% of multi-bank payments, as most real '
                'commercial payments go serial (PMPG, 2026). **Another explanation:** the generator drew one type per pair.',
                'In practice the sending bank makes the choice, weighing the transaction and the cover chain (PMPG, 2026). In the file a pair never changes method.',
                f"A new pair ({100 - P.cover:.1f}% of July multi-bank payments) gets no answer. What makes a pair Covered is not in the file. "
                'A hidden part appears with a 5% chance at each place between two banks (R011).',
                'Data: provided file of 10,000,000 fictitious payments, 30 Apr to 31 Jul 2023; notebooks R003, R011; Routing dashboard. Source: Payments Market Practice Group. (2026, April). '
                'Cover payments: Market practice guideline (Version 4.1.1). Swift. https://swift.com/swift_resource/252248')

C = P.C
def c_c1(s, x, y, w, h):
    nm = {'Only the two ends of the route matter': 'Two ends only', 'Each extra bank adds one conversion': 'One per extra bank',
          'Each country border adds one conversion': 'One per border', 'Each change of currency zone adds one conversion': 'One per zone change'}
    vals = [v for _, v in P.expl]
    bars(s, x, y, w, h, [nm[n] for n, _ in P.expl], [('Share right', vals, GREY, {3: ORANGE})], [[f'{v}%' for v in vals]], vmax=128, legend=False, gap=55)
def c_c2(s, x, y, w, h):
    scatter(s, x, y, w, h, [(100 * r['before'], 100 * r['july']) for r in P.HAB['rows']], 30)

def currency_slide():
    group_slide('Currency  ·  rules R004, R018',
                f'A conversion happens each time the route enters another currency zone: {P.conv_share:.4f}% right in July',
                'When does a payment change currency, and in which currency is it sent?',
                ['**1  Hypotheses.** Conversions follow the two ends, each extra bank, each border, or each change of home currency.',
                 f"**2  Home currencies.** Each country's most common payment currency, learned before July ({C['countries_and_home_currencies'][0]} countries).",
                 '**3  Count test.** Compare each prediction with the recorded count; then predict every July payment.',
                 f"**4  Currency test.** On {P.miss['payments']:,} routes without the sender's bank: first bank {P.miss['first_bank_percent']}%, sender's bank {P.miss['sender_bank_percent']}%."],
                f'{P.conv_right:,} of {P.conv_all:,}',
                f"July payments get the recorded count; the number of banks alone gets {P.conv_guess:.1f}%.",
                ['holds'], 'home currencies learned before July',
                [('Only a change of currency zone gives the recorded number', f"Share right, {C['payments_three_banks_or_more']:,} payments with three banks or more.", c_c1),
                 (f"Each country keeps its habit for other currencies: correlation {P.HAB['correlation']:.2f}",
                  f"Share in another currency by country of the first bank, before July (across) and July (up); {P.HAB['countries']} countries.", c_c2)],
                c_strip,
                'Each bank holds money in its home currency, so the money changes currency only when it enters a bank of another zone; inside the euro area a border '
                'needs none (ECB, n.d.). **Another explanation:** a generator rule with no market behind it.',
                'A real bank can pass a foreign currency on unchanged; in the Swift workshop example the dollars stay in the US. The file always converts at a zone change.',
                f"Home currencies are worked out from the payments. Why {100 - P.shares[0][1]:.1f}% of payments use another currency is not yet explained.",
                'Data: provided file of 10,000,000 fictitious payments, 30 Apr to 31 Jul 2023; notebooks R004, R018; Currency dashboard; Swift workshop of 17 Nov 2026. '
                'Source: European Central Bank. (n.d.). Our money. https://ecb.europa.eu/euro/intro/html/index.en.html')

def a_c1(s, x, y, w, h):
    vals = [P.am_types, P.am_level, P.am_r2]
    bars(s, x, y, w, h, ['Customer types alone', '+ sender country', "+ sender's bank"], [('Explained', vals, GREY, {1: LIGHT_O, 2: ORANGE})],
         [[f'{v:.1f}%' for v in vals]], vmax=62, legend=False, gap=60)

def amounts_slide():
    group_slide('Amounts  ·  rules R001, R005 to R008',
                f"A business on either side makes a payment {P.bf:.1f} times larger; the sender's country sets the level",
                'What sets the size of a payment?',
                [f'**1  Hypotheses.** The currency sets the level; or the customer types and the sender\'s country do. Rivals: receiver, route, weekday, hour.',
                 '**2  Fit.** Typical amount of each group of sender country and customer types, on a log scale, learned before July.',
                 f'**3  July check.** Share of the differences explained; share within 8 times of the expected amount ({P.jul_in}%, predicted {P.jul_pred}%).',
                 f"**4  Rival test.** The 23 euro countries share one currency but run from 54 to 3,075 US dollars: the currency does not set the level."],
                f'{P.am_r2:.1f}%  against  {P.am_types:.1f}%',
                "of the differences between July amounts explained, with the sender's bank, against customer types alone.",
                ['holds'], f'July factors {P.bf_july[0]} and {P.bf_july[1]}',
                [(f"Customer types and sender country explain {P.am_level:.1f}%", 'Share of the differences between July amounts explained (log scale).', a_c1),
                 ('Around the expected amount, payments scatter in a bell curve', f"{P.within8:.1f}% lie within 8 times of the expected amount. Whole file.", bell)],
                a_strip,
                'Businesses pay and receive larger sums than individuals, and countries differ in their usual payment size. A bell curve on a log scale is what many '
                'small multiplying effects give (NIST/SEMATECH, n.d.). **Another explanation:** a random factor drawn by the generator.',
                'An amount is chosen round in its own currency (13.0% round with the same-day rate, 0.5% with the day before), then converted at one rate per day, weekends too. '
            'Real reference rates are published on working days only (ECB, n.d.).',
                f'{100 - P.am_r2:.1f}% of the differences stay unexplained: a single amount cannot be predicted closely. Country levels say nothing about real wealth.',
                'Data: provided file; notebooks R001, R005 to R008; Amounts I and II dashboards. Sources: NIST/SEMATECH. (n.d.). 8.1.6.4 Lognormal. https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm ; '
                'European Central Bank. (n.d.). Euro foreign exchange reference rates. https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html')

def d_c1(s, x, y, w, h):
    a, b = [P.r2(P.bsum), P.w30(P.bsum)], [P.r2(P.cnt), P.w30(P.cnt)]
    bars(s, x, y, w, h, ['Explained', 'Within 30 s'], [('Bank times added', a, ORANGE), ('Number of banks only', b, GREY)],
         [[f'{v:.1f}%' for v in a], [f'{v:.1f}%' for v in b]], vmax=122, gap=45)
def d_c2(s, x, y, w, h):
    t = P.two_slow; a = [t['explained by the sum (%)'], t['within 30 s, sum (%)']]; b = [t['explained by the largest alone (%)'], t['within 30 s, largest alone (%)']]
    bars(s, x, y, w, h, ['Explained', 'Within 30 s'], [('Sum of bank times', a, ORANGE), ('Slowest bank alone', b, GREY)],
         [[f'{v:.1f}%' for v in a], [f'{v:.1f}%' for v in b]], vmax=122, gap=45)

def duration_slide():
    group_slide('Duration  ·  rules R002, R015',
                f'The banks on the route, not their number, explain {P.r2(P.bsum):.1f}% of July durations',
                'Why does one payment take seconds and another half an hour?',
                ['**1  Hypotheses.** Duration grows with the number of banks; or depends on which banks are on the route; or on the slowest bank only.',
                 f"**2  Bank times.** One time per bank, fitted before July ({P.nums['banks_with_fitted_time']:,} banks), with a route-length correction and a fixed delay for some pairs.",
                 "**3  July check.** Add up each July payment's bank times; compare with the recorded duration.",
                 '**4  Rivals.** Number of banks alone; slowest bank alone. On two-bank July payments, conversions and hour explain under 0.1%.'],
                f'{P.r2(P.bsum):.1f}%  against  {P.r2(P.cnt):.1f}%',
                f'of the differences in July duration explained: bank times against number of banks. Within 30 seconds: {P.w30(P.bsum):.1f}% against {P.w30(P.cnt):.1f}%.',
                ['holds'], 'bank times learned before July',
                [('Which banks explain the time; how many banks does not', f'The same {P.n_july:,} July payments.', d_c1),
                 ('The times add up: the slowest bank alone is not enough', f"{P.two_slow['payments']:,} July payments with two or more slow banks.", d_c2)],
                d_strip,
                'Each bank takes its own time to check and pass a payment on, and the times add up. A slow bank may batch payments or run longer checks, '
                'drivers named by Nilsson et al. (2022). **Another explanation:** a delay drawn per bank by the generator.',
                f'Real delays sit mostly at the beneficiary bank (Nilsson et al., 2022). In the file the first bank alone explains {P.r2(P.first_only):.1f}% of two-bank '
                f'July durations, the last {P.r2(P.last_only):.1f}%.',
                f'Bank times are estimated, not measured. {100 - P.w30(P.bsum):.1f}% of July payments are more than 30 seconds off. Why a bank is slow is not in the file.',
                'Data: provided file of 10,000,000 fictitious payments; notebooks R002, R015, rival tests; Duration dashboard. Source: Nilsson, T., Bouther, R., '
                'Van Acoleyen, M., & Cohen, L. (2022). SWIFT gpi data indicate drivers of fast cross-border payments. BIS. https://www.bis.org/cpmi/publ/swift_gpi.pdf')

