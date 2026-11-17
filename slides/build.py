"""Builds the slide deck, version 3: 19 slides, in the flow the team agreed on 16 November 2026.

Run:  python slides/build.py        (needs python-pptx and Pillow; writes the .pptx next to this file)

Every group slide shows a graph of that group's dashboard: the picture the dashboard build writes into ../dashboard/<group>/, or, for the two dashboards
whose graphs are too wide for a slide (Institutions, Payment errors), the same numbers read from that dashboard's data files and drawn again.
So the numbers on a slide and on its dashboard are the same. Build the dashboards first when a dashboard has changed.
Text sizes are checked while building: a text that does not fit its box stops the build.
The PDF is made from the .pptx (LibreOffice: soffice --headless --convert-to pdf).
"""
import pathlib, re, sys
from PIL import ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from lxml import etree

HERE = pathlib.Path(__file__).resolve().parent
DASH = HERE.parent / 'dashboard'
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'UMDAC_2026_Presentation_v3.pptx'
# a font with the letter widths of Arial, to measure the texts: Liberation Sans, or Arial itself
FONTS = [('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
         ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
         ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf')]
REG, BOLD = next((r, b) for r, b in FONTS if pathlib.Path(r).exists() and pathlib.Path(b).exists())

# The frame of the slides uses the colours of the draft deck (navy, teal, grey). Graphs and confidence tags are copies of the dashboards and keep their colours.
INK, MUTED, ACCENT, LIGHT, RULE = '142D4E', '536675', '008FA4', 'E9F4F6', 'D9E3E7'
BLUE, ORANGE, GREY = '0866FF', 'E8780A', 'A3B1C6'
W, H = 13.333, 7.5
LEFT, RIGHT = 0.6, 12.733

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
_fonts = {}


def font(size, bold):
    key = (round(size * 4), bold)
    if key not in _fonts: _fonts[key] = ImageFont.truetype(BOLD if bold else REG, 100)
    return _fonts[key]


def runs_of(text, bold=False):
    """Splits a text with **bold** marks into (words, bold) runs."""
    return [(part, bold or i % 2 == 1) for i, part in enumerate(text.split('**')) if part]


def lines_of(text, size, width_in, bold=False):
    """Number of lines the text takes at this size and width (Liberation Sans has the metrics of Arial)."""
    limit, used, lines = width_in * 72 * 0.985, 0.0, 1
    for part, b in runs_of(text, bold):
        f = font(size, b)
        for word in re.findall(r'\S+\s*', part):
            wd = f.getlength(word.rstrip()) * size / 100; sp = f.getlength(' ') * size / 100 if word.endswith(' ') else 0
            if used + wd > limit and used > 0: lines += 1; used = 0.0
            used += wd + sp
    return lines


def height_of(paras, size, width_in, bold=False, gap=4, lead=1.2):
    """Height in inches of a list of paragraphs."""
    n = sum(lines_of(t, size, width_in, bold) for t in paras)
    return (n * size * lead + (len(paras) - 1) * gap) / 72


def text(slide, x, y, w, paras, size, color=INK, bold=False, align=None, h=None, gap=4, lead=1.2, anchor=None):
    """Writes paragraphs into a box; returns the y under the text. Stops the build when the text is taller than h."""
    if isinstance(paras, str): paras = [paras]
    need = height_of(paras, size, w, bold, gap, lead)
    if h is not None: assert need <= h + 0.02, f'text does not fit ({need:.2f} in, room {h:.2f}): {paras[0][:70]}'
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h if h is not None else need))
    tf = box.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if anchor == 'middle': tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, t in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = Pt(size * lead); p.space_after = Pt(gap if i < len(paras) - 1 else 0)
        if align: p.alignment = {'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[align]
        for part, b in runs_of(t, bold):
            r = p.add_run(); r.text = part; r.font.size = Pt(size); r.font.bold = b; r.font.name = 'Arial'; r.font.color.rgb = RGBColor.from_string(color)
    return y + need


def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, radius=None, width=0.75):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill: s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = RGBColor.from_string(line); s.line.width = Pt(width)
    else: s.line.fill.background()
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = radius
    st = s._element.find(qn('p:style'))
    if st is not None: s._element.remove(st)
    return s


def rule_line(slide, x1, y1, x2, y2, color=RULE, width=0.75, arrow=False, dash=None):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = RGBColor.from_string(color); c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    if dash: d = etree.SubElement(ln, qn('a:prstDash')); d.set('val', dash)
    if arrow: t = etree.SubElement(ln, qn('a:tailEnd')); t.set('type', 'triangle'); t.set('w', 'med'); t.set('len', 'med')
    st = c._element.find(qn('p:style'))
    if st is not None: c._element.remove(st)
    return c


def chip(slide, x, y, level):
    """The confidence tag of the dashboards."""
    label, fill = {'exact': ('EXACT IN THE FILE', '10243E'), 'holds': ('HOLDS IN JULY', BLUE), 'unused': ('HOLDS ON UNUSED PAYMENTS', BLUE), 'reading': ('OUR READING', ORANGE)}[level]
    w = font(9, True).getlength(label) * 9 / 100 / 72 + 0.24
    s = box(slide, x, y, w, 0.24, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    tf = s.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = label
    r.font.size = Pt(9); r.font.bold = True; r.font.name = 'Arial'; r.font.color.rgb = RGBColor.from_string('FFFFFF')
    return x + w


def frame(kicker, title, foot, title_size=26):
    """A new slide with the kicker, the title, the footer and the slide number; returns the slide and the y under the title."""
    s = prs.slides.add_slide(BLANK); n = len(prs.slides)
    box(s, 0, 0, 0.14, H, fill=ACCENT)
    text(s, LEFT, 0.32, 10, kicker.upper(), 10, ACCENT, True)
    y = text(s, LEFT, 0.62, RIGHT - LEFT, title, title_size, INK, True, h=2 * title_size * 1.12 / 72 + 0.02, lead=1.12)
    rule_line(s, LEFT, 6.98, RIGHT, 6.98)
    text(s, LEFT, 7.06, 11.4, foot, 10, MUTED, h=0.2)
    text(s, RIGHT - 0.5, 7.06, 0.5, f'{n:02d}', 10, ACCENT, True, align='right')
    return s, y


def grid(slide, x, y, widths, rows, size=12, head_size=10, pad=0.09, first_bold=True):
    """A table drawn as text and thin lines: the first row is the header. Returns the y under the table."""
    xs = [x]
    for wd in widths: xs.append(xs[-1] + wd)
    for j, cell in enumerate(rows[0]): text(slide, xs[j], y, widths[j] - 0.15, cell.upper(), head_size, MUTED, True)
    y += head_size * 1.2 / 72 + 0.06; rule_line(slide, x, y, xs[-1], y, color=GREY, width=1)
    for row in rows[1:]:
        hh = max(height_of([c], size, widths[j] - 0.15, bold=(j == 0 and first_bold)) for j, c in enumerate(row))
        for j, cell in enumerate(row): text(slide, xs[j], y + pad, widths[j] - 0.15, cell, size, INK, bold=(j == 0 and first_bold))
        y += hh + 2 * pad; rule_line(slide, x, y, xs[-1], y)
    return y


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def group_slide(kicker, title, rule, steps, level, reason, reading, graph, foot, source):
    """One slide for one feature group: the rule, how we got there, the confidence, the reading, and the graph of the dashboard."""
    s, y = frame(kicker, title, foot)
    gw = 5.2; gx = RIGHT - gw; gy = 1.62; gh = gw * 472 / 486
    cw = gx - LEFT - 0.4
    box(s, gx - 0.04, gy - 0.04, gw + 0.08, gh + 0.08, line=RULE)
    if callable(graph): graph(s, gx, gy, gw, gh)
    else: s.shapes.add_picture(str(DASH / graph), Inches(gx), Inches(gy), width=Inches(gw))
    y = 1.62
    text(s, LEFT, y, cw, 'THE RULE', 10, ACCENT, True); y += 0.24
    y = text(s, LEFT, y, cw, rule, 14.5) + 0.2
    text(s, LEFT, y, cw, 'HOW WE GOT THERE', 10, ACCENT, True); y += 0.24
    y = text(s, LEFT, y, cw, steps, 12, gap=5) + 0.16
    x = chip(s, LEFT, y, level); text(s, x + 0.12, y + 0.035, cw - (x - LEFT) - 0.12, reason, 10.5, MUTED, h=0.2); y += 0.4
    rh = height_of([reading], 12, cw - 0.36) + 0.24
    assert y + rh <= 6.86, f'{kicker}: the left column is {y + rh - 6.86:.2f} in too tall'
    ry = 6.86 - rh
    box(s, LEFT, ry, cw, rh, fill=LIGHT); box(s, LEFT, ry, 0.05, rh, fill=ACCENT)
    text(s, LEFT + 0.2, ry + 0.12, cw - 0.36, reading, 12)
    notes(s, source)
    return s



def panel(s, gx, gy, gw, gh, title, note, legend, rows, caption, vmax, name_above=False, mark=None):
    """A graph drawn from the numbers of a dashboard graph, for the two dashboards whose graphs are too wide to copy as a picture."""
    pad = 0.18; x = gx + pad; w = gw - 2 * pad
    y = text(s, x, gy + pad, w, title, 12.5, INK, True) + 0.05
    y = text(s, x, y, w, note, 9, MUTED) + 0.12
    lx = x
    for colour, name in legend:
        box(s, lx, y + 0.02, 0.11, 0.11, fill=colour); lx = lx + 0.16
        text(s, lx, y, 2.4, name, 9, INK); lx += font(9, False).getlength(name) * 9 / 100 / 72 + 0.22
    y += 0.3
    cap_h = height_of([caption], 9, w); bottom = gy + gh - pad - cap_h - 0.1
    namew = 0 if name_above else 1.62; labw = 0.62 if not name_above else 2.3
    bx = x + namew; bw_ = w - namew - labw; pitch = (bottom - y) / len(rows)
    if mark:
        mx = bx + bw_ * mark / vmax; rule_line(s, mx, y, mx, bottom - 0.04, color=ORANGE, width=1.25, dash='dash')
    for name, bars_ in rows:
        n = len(bars_); bh = 0.13 if not name_above else 0.2
        if name_above:
            text(s, x, y + 0.02, w, name, 10, INK, True); by = y + 0.26
        else:
            text(s, x, y + (pitch - 0.2) / 2 - 0.03, namew - 0.08, name, 9.5, INK, True); by = y + (pitch - n * bh - (n - 1) * 0.03) / 2 - 0.03
        for value, label, colour, extra in bars_:
            box(s, bx, by, max(bw_ * value / vmax, 0.02), bh, fill=colour)
            ex = text(s, bx + max(bw_ * value / vmax, 0.02) + 0.06, by - 0.025, 0.6, label, 9.5, INK, True, h=0.2)
            if extra: text(s, bx + max(bw_ * value / vmax, 0.02) + 0.06 + font(9.5, True).getlength(label) * 9.5 / 100 / 72 + 0.08, by - 0.02, 2.2, extra, 8.5, MUTED, h=0.2)
            by += bh + 0.03
        y += pitch
    text(s, x, gy + gh - pad - cap_h, w, caption, 9, MUTED)


import json
_inst = json.loads((DASH / 'institutions/data/institution_numbers.json').read_text())
_steps = json.loads((DASH / 'payment_errors/data/duplicate_rule_steps.json').read_text())['copy_steps']
LIGHT_B = '8FB8FF'


def institutions_graph(s, gx, gy, gw, gh):
    rows = [(name, [(a, f'{a:.2f}%', BLUE, None), (b, f'{b:.2f}%', LIGHT_B, None)]) for name, _, a, b in _inst['groups']['value']]
    spread = _inst['spread_between_sender_banks']['value']
    panel(s, gx, gy, gw, gh, '01 Customer types and payment types miss their bank equally often',
          'Share of payments without a label whose customer bank is missing from the route. Whole file.',
          [(BLUE, "Sender's bank missing"), (LIGHT_B, "Receiver's bank missing"), (ORANGE, 'About 1 in 20')], rows,
          f"Banks differ no more than chance gives: among the {spread['banks']:,} sender banks with 400 payments or more the shares lie {spread['actual_percent']:.2f} percentage "
          f"points apart, and one equal share for all banks would also give {spread['by_chance_percent']:.2f}.", 6.4, mark=_inst['missing_percent_sender_receiver']['value'][0])


def duplicates_graph(s, gx, gy, gw, gh):
    names = ['A payment to the same receiver account is repeated within two hours', '... with the same amount', '... and with the same currency, route and duration']
    rows = [(name, [(100 * found / marked, f'{100 * found / marked:.1f}%', ORANGE if i == 2 else GREY, f'{found:,} of {marked:,} marked payments')])
            for i, (name, (_, found, marked)) in enumerate(zip(names, _steps))]
    others = [marked - found for _, found, marked in _steps]
    panel(s, gx, gy, gw, gh, '01 The receiver and the time alone are not enough',
          'Share of the July payments a rule marks that carry the duplicate label, as the parts of the rule are added.',
          [(ORANGE, 'Recovered rule'), (GREY, 'Simpler rules')], rows,
          f'Every step finds all {_steps[0][1]} labelled July duplicates. Payments marked without the label: {others[0]:,}, then {others[1]}, then {others[2]}.', 100, name_above=True)

# ------------------------------------------------------------------ 1  headline
s, y = frame('UMDAC Datathon 2026  |  Swift payments  |  Team PEARSEN: Eugene, Jinyang, Wee Ming',
             'From the route and the accounts, twenty recovered rules rebuild most of a July payment',
             'Source: Overview dashboard. Results of three kinds (right, explained, found) are not added into one number.')
text(s, LEFT, 1.72, 5.6, 'Reverse-engineering the rules behind 10,000,000 fictitious payments. Each rule was worked out on the payments before July 2023 and '
                         'then checked on the 2,899,279 July payments, next to a simpler guess.', 13, MUTED)
yy = 2.75
for number, words in [('100%', 'right for the **payment type**, the **country of an account** and the **country in the sender\'s details**, wherever the rule applies; '
                               '99.9995% for the number of **conversions**.'),
                      ('98.2%', 'of the differences between **durations** are explained by which banks are on the route. The number of banks alone explains 2.2%.'),
                      ('38.3%', 'of the differences between **amounts** are explained by customer types and sender country (customer types alone: 21.8%). '
                                'The rest is a random spread.')]:
    text(s, LEFT, yy, 1.9, number, 30, ACCENT, True)
    text(s, LEFT + 1.95, yy + 0.06, 3.75, words, 12, h=1.1); yy += 1.22
box(s, LEFT, 6.3, 5.7, 0.5, fill=LIGHT); box(s, LEFT, 6.3, 0.05, 0.5, fill=ACCENT)
text(s, LEFT + 0.2, 6.36, 5.4, 'A file generated from these rules alone repeats most patterns of the original, and its misses show what is still open (slide 16).', 11.5, h=0.42)
text(s, 6.75, 1.72, 5.9, 'RESULT IN JULY, GROUP BY GROUP', 10, ACCENT, True)
grid(s, 6.75, 2.0, [1.55, 2.0, 2.43],
     [['Group', 'Recovered rule', 'Simpler guess'],
      ['Parties', '100% right', 'from the bank: 68.2%'],
      ['Party details', '100% right', "receiver's details: 0.98%"],
      ['Time', '99.9% explained *', 'one curve without the move: 77.0%'],
      ['Routing', '100% right', 'always Indirect: 87.7%'],
      ['Institutions', '4.97% and 4.96% missing', 'before July: 4.96% and 4.97%'],
      ['Currency', '99.9995% right', 'number of banks alone: 77.8%'],
      ['Amounts', '38.3% explained', 'customer types alone: 21.8%'],
      ['Duration', '98.2% explained', 'number of banks alone: 2.2%'],
      ['Scams', '57.2% found', 'payments without a label: 0.07%'],
      ['Payment errors', '198 of 198 duplicates', 'receiver and time alone: 0.6%']], size=11, pad=0.055)
text(s, 6.75, 6.56, 5.9, "* Hourly numbers of payments, with each country's July total given.", 9.5, MUTED)
notes(s, 'Numbers: dashboard/overview (results ledger of the final notebook). The count of twenty rules: tracker and reviews/RULE_NUMBERS.md.')

# ------------------------------------------------------------------ 2  what we expected
s, y = frame('Task and hypotheses', 'What we expected before opening the file, and what the file changed',
             'Sources: Swift case study, pages 1 and 2; our hypothesis list; Novikov et al. (2021) for the expected order only.')
text(s, LEFT, 1.62, 12, 'THE ORDER IN WHICH WE EXPECTED A PAYMENT TO BE GENERATED', 10, ACCENT, True)
steps = [('Parties', 'accounts, customer types, countries'), ('Who pays whom', 'sender and receiver are paired'), ('The payment', 'time, currency, amount'),
         ('The route', 'banks, payment type, conversions, duration'), ('Anomalies', 'scams and errors are added')]
bw = 2.26
for i, (name, what) in enumerate(steps):
    bx = LEFT + i * (bw + 0.2)
    box(s, bx, 1.92, bw, 0.86, fill=LIGHT)
    text(s, bx + 0.14, 2.0, bw - 0.28, name, 13, INK, True); text(s, bx + 0.14, 2.3, bw - 0.28, what, 10.5, MUTED, h=0.42)
    if i < 4: rule_line(s, bx + bw + 0.02, 2.35, bx + bw + 0.18, 2.35, color=ACCENT, width=1.5, arrow=True)
text(s, LEFT, 2.98, 12.1, '**35 hypotheses** were written before the file was opened: 11 were supported in full or in part, 10 were revised, 5 were rejected and 9 were not tested. '
                           '**12 more** were added from the data. The expected order comes from outside reading on how such files are built; it is not evidence for any rule.', 12, h=0.5)
text(s, LEFT, 3.72, 12, 'THREE HYPOTHESES AND HOW THE FILE CHANGED THEM', 10, ACCENT, True)
grid(s, LEFT, 4.0, [3.6, 4.35, 4.18],
     [['What we expected', 'What the file showed', 'The rule after the change'],
      ['More banks on the route mean a longer payment', 'The direction holds, but which banks are on the route explains far more (98.16% against 2.19%)',
       'Add up a time for each bank on the route'],
      ['Businesses make larger payments, and the currency sets the level', 'Sender countries differ widely inside one currency: the euro countries run from 54 to 3,075 US dollars',
       'Compare customer types inside each sender country'],
      ['No line of a name or an address is longer than 35 characters', '10,371 party texts have a longer line',
       'Long lines are cut after 33 characters in the formats we could check']], size=11.5)
notes(s, 'Counts of hypotheses: project note of 16 November (standalone generator push and proposed tests). Expected order: official brief review, section 5.')

# ------------------------------------------------------------------ 3  method
s, y = frame('Method', 'One loop for every rule: guess simply, add, rule out, then check on July',
             'Sources: the rule notebooks and the final notebook of the team repository.')
loop = [('1', 'Hypothesis', 'what we expect, written down first'), ('2', 'Simplest guess', 'the score a rule has to beat'), ('3', 'Add a factor', 'one at a time, with its new score'),
        ('4', 'Rule out', 'other explanations, with numbers'), ('5', 'Second prediction', 'something else that must hold if the rule is true'),
        ('6', 'Check on July', 'rule from before July, tested on July'), ('7', 'Write the rule', 'when it applies, how much, how sure')]
bw = 1.58
for i, (n, name, why) in enumerate(loop):
    bx = LEFT + i * (bw + 0.172)
    box(s, bx, 1.66, bw, 1.42, fill=LIGHT)
    text(s, bx + 0.12, 1.74, 0.4, n, 18, ACCENT, True); y2 = text(s, bx + 0.12, 2.1, bw - 0.24, name, 11.5, INK, True)
    text(s, bx + 0.12, y2 + 0.05, bw - 0.24, why, 10, MUTED, h=3.04 - y2 - 0.05)
    if i < 6: rule_line(s, bx + bw + 0.01, 2.37, bx + bw + 0.16, 2.37, color=ACCENT, width=1.5, arrow=True)
cw = 5.85
text(s, LEFT, 3.36, cw, 'WORKED OUT BEFORE JULY, CHECKED ON JULY', 10, ACCENT, True)
text(s, LEFT, 3.62, 2.7, '7,100,721', 24, INK, True); text(s, LEFT, 4.06, 2.7, 'payments before 1 July 2023: every rule and every number in a rule comes from these', 11, MUTED, h=0.62)
text(s, LEFT + 3.05, 3.62, 2.7, '2,899,279', 24, ACCENT, True); text(s, LEFT + 3.05, 4.06, 2.7, 'July payments: the rule is applied to them without change', 11, MUTED, h=0.62)
text(s, LEFT, 4.92, cw, 'July was seen while the rules were being found. The check shows that a rule **keeps holding**; it is **not a blind test**. '
                        'Rules that are exact are checked on the whole file.', 12, h=0.9)
text(s, LEFT, 5.95, cw, 'Methods are kept as simple as the question allows: counts, shares, typical values and sums of bank times.', 12, MUTED, h=0.7)
x2 = 6.9; w2 = RIGHT - x2
text(s, x2, 3.36, w2, 'THREE KINDS OF RESULT, NEVER ADDED TOGETHER', 10, ACCENT, True)
yy = 3.64
for name, what in [('Right', 'share of payments that get exactly the recorded value'), ('Explained', 'share of the differences between payments that the rule accounts for'),
                   ('Found', 'share of labelled payments that the rule marks')]:
    text(s, x2, yy, 1.25, name, 12, INK, True); text(s, x2 + 1.3, yy, w2 - 1.3, what, 11.5, h=0.4); yy += 0.44
text(s, x2, 5.06, w2, 'HOW SURE WE ARE, STATED FOR EVERY RULE', 10, ACCENT, True)
yy = 5.34
for level, what in [('exact', 'true for every payment in the group that is named, over the whole file'), ('holds', 'worked out before July, then tested on July'),
                    ('reading', 'fits the numbers but is not proved by them')]:
    chip(s, x2, yy, level); text(s, x2 + 1.75, yy + 0.02, w2 - 1.75, what, 11, h=0.42); yy += 0.47
notes(s, 'Split date and counts: final notebook. The three tags are the tags of the dashboards.')

# ------------------------------------------------------------------ 4  data problems
s, y = frame('Data preparation', 'Data problems and the decisions we took',
             'Sources: data reading notebook; rule notebooks; the organisers\' clarifications of 16 November 2026.')
yy = grid(s, LEFT, 1.66, [2.75, 5.3, 4.08],
          [['Problem', 'Decision and reason', 'Effect on the results'],
           ['Payments with no anomaly label', 'Kept. A blank label does not prove that a payment is normal (organisers\' clarification).',
            'Results say "payments without a label", never "normal payments".'],
           ['Very large amounts and repeated payments', 'Kept. They may be part of the rules we are looking for, so removing them would remove the evidence.',
            'Typical (middle) values are used, and labelled groups are compared separately.'],
           ['Small groups; banks and pairs not seen before July', 'A smallest group size is set and stated. No guess is made for a bank or a pair that was never seen.',
            'Each result names what it covers, for example 89.9% of July routes with three or more banks.'],
           ['Hidden parts of a route and free text', 'Gaps and the original text are kept. Only the defined formats are read.',
            'A missing value is counted as missing, not as a break of a rule.'],
           ['The two halves of a comparison', 'Both sides of a comparison are scored on the same payments.',
            'Where an earlier version did not, the numbers were counted again (exchange rate of the day: 3,607,321 payments).']], size=12.5, pad=0.1)
box(s, LEFT, 6.28, RIGHT - LEFT, 0.5, fill=LIGHT); box(s, LEFT, 6.28, 0.05, 0.5, fill=ACCENT)
text(s, LEFT + 0.2, 6.41, 11.7, 'The provided file was never changed: no row was deleted, filled in or rewritten. A filter defines a calculation, not a cleaned copy of the data.', 12, h=0.3)
notes(s, 'Issues log. The last row: review of 17 November 2026 (rate_cohort_audit.json), shown on the Currency dashboard.')

# ------------------------------------------------------------------ 5 to 14  the ten groups, in the order of the recovered path
group_slide('Parties', 'An account keeps its customer type and its country in every payment',
            'An account seen at least twice never changes its **customer type** (0 changes in 828,456 accounts) or its **country** (0 changes in 692,039). '
            'The bank and the written details can change.',
            ["**Simplest guess:** the most common country of the receiver's bank is right for 68.2% of July receiver records; of the bank's country, 66.4%.",
             "**Recovered rule:** the country the account had before July is right for 100% of the 1,640,094 July receiver records with such a history.",
             '**Also found:** 61,606 receiver accounts appear with more than one bank (10.9% of those seen at least twice). No sender account does.'],
            'exact', 'every account seen at least twice, whole file',
            '**Interpretation.** An account behaves like one customer record that can be reached through several banks. It does not show that an account is one real person, '
            'and an account seen only once cannot be checked.',
            'parties/graph_02_country_three_ways.png', 'Source: Parties dashboard, graph 02. July receiver records with an earlier account history.',
            'dashboard/parties; notebook on account profiles (R012).')

group_slide('Party details', "A sender's details always name the country of its bank",
            "Sender details that name one country always name the country of the **sender's largest bank** (all 6,084,595). Receiver details do so in only 0.98%. "
            'Long lines of a name or an address are cut after **33 characters**.',
            ['**Expected:** no line is longer than 35 characters. Rejected: 10,371 party texts have a longer line.',
             '**By chance:** pairing receivers and banks at random would give 1.74%; the file gives 0.98%, so the other country is not an accident.',
             '**Ruled out:** a cut after 32, 34 or 35 characters leaves 47,726, 13,387 or 51,434 name blocks that do not fit. A cut after 33 leaves none.',
             "**Our reading only:** the receiver's country follows the alphabet, in the opposite direction to the country of its bank (16 of 16 countries)."],
            'exact', 'all 6,084,595 sender details that name one country',
            "**Interpretation.** The sender is written as a customer in its own bank's country, and the receiver is placed in another country. "
            'The file does not say why. The cut after 33 characters describes how the text was written, not the customers.',
            'party_details/graph_01_country_in_the_details.png', 'Source: Party details dashboard, graph 01. Details that name one country, whole file.',
            'dashboard/party_details; notebook on party text patterns (R009, R010).')

group_slide('Time', 'Payments follow one weekly pattern, moved by whole hours for each sender country',
            'A weekday has **3.21 times** the payments of a weekend day in July (3.17 before July). Every sender country follows the **same weekly pattern, moved by whole hours**.',
            ['**Simplest guess:** one worldwide pattern places 20.5% of the July payments of a country in another hour of the week.',
             '**Recovered rule:** one shared pattern, moved along the week for each country, places 2.8%.',
             "**Best possible:** each country's own earlier pattern places 2.7%. All 97 sender countries are closer to their own pattern than to the worldwide one.",
             '**Not checked:** the moves against time zones. The largest countries lie 5, 6 and 13 hours earlier than the United States.'],
            'holds', 'patterns and moves worked out before July',
            "**Interpretation.** Payments follow working hours in the sender's own part of the world. The rule gives when payments arrive, not how many: "
            'the number of payments in a week is not explained.',
            'time/graph_03_sender_countries.png', 'Source: Time dashboard, graph 03. 97 sender countries, full weeks only.',
            'dashboard/time; notebook on arrival timing (R013), section 6c.')

group_slide('Routing', 'The first and the last bank of a route give its payment type',
            'A route with two banks is Direct. With three or more banks, the **pair of first and last bank** is always Covered or always Indirect: '
            '**0 of 322,631** pairs used more than once have both types.',
            ['**By chance:** with the type drawn at random, about 144,643 of these pairs would have both types.',
             '**Simplest guess in July:** always saying Indirect is right for 87.7% and finds none of the 117,889 Covered payments.',
             '**Recovered rule in July:** 100% right for the 957,725 routes whose pair was seen before July (89.9% of July routes with three or more banks).',
             '**Separate finding:** a hidden part of a route appears with a chance of about 5% at each place between two banks.'],
            'exact', 'all 3,380,397 payments on these pairs',
            '**Interpretation.** The type looks like a standing arrangement between two banks, not a choice made for each payment. '
            'The rule does not say what makes a pair Covered, and it gives nothing for a pair that is new.',
            'routing/graph_01_ways_of_grouping.png', 'Source: Routing dashboard, graph 01. Routes with three or more banks, whole file.',
            'dashboard/routing; notebooks on Covered or Indirect (R003) and route gaps (R011).')

group_slide('Institutions', "At each end, the customer's own bank is missing from one route in twenty",
            "The route leaves out the **sender's bank** in 4.96% of payments and the **receiver's bank** in 4.97%. The two ends behave as independent.",
            ['**Second prediction:** if one end tells nothing about the other, both banks are missing in 0.247% of payments. The file shows 0.245%.',
             '**Across groups:** every pair of customer types and every payment type lies between 4.90% and 4.99%.',
             '**Across banks:** the 2,450 sender banks with 400 payments or more differ no more than chance gives. Smaller banks were not compared.',
             "**The exception:** 0 of 4,070 scam payments miss the receiver's bank; about 202 would at the usual share."],
            'holds', 'July: 4.97% and 4.96%; both banks: 0.245%',
            "**Interpretation.** The customer's bank and the banks that carry the payment are two separate facts, as when a bank sends through a partner bank. "
            'Why a route leaves out a bank is not in the file.',
            institutions_graph, 'Source: Institutions dashboard, graph 01 (drawn again from the same numbers). Payments without a label, whole file.',
            'dashboard/institutions; notebook on the missing customer bank (R017).')

group_slide('Currency', 'The route explains both the conversions and the currency of a payment',
            'One conversion is counted each time the route **enters a country with another home currency**: 99.9995% of July payments get the recorded number. '
            "The payment is in the home currency of the **first bank's country** in 93.4%.",
            ["**Expected:** the customer's bank decides the currency. Found: when the route leaves out the sender's bank, the first bank still gives 93.5% and the sender's bank 13.8%.",
             '**Simplest guess:** the number of banks alone gives the right number of conversions for 77.8%.',
             '**Exchange rate:** 13.0% of amounts are round with the rate of the same day and 0.5% with the rate of the day before, on the same 3,607,321 payments.'],
            'holds', 'home currencies from before July; 14 of 2,899,279 wrong',
            '**Interpretation.** A bank in a country with the same home currency passes the money on unchanged; entering another currency adds a conversion. '
            'Home currencies and rates are worked out from the payments, and which payments use another currency is not explained.',
            'currency/graph_01_explanations_for_conversions.png', 'Source: Currency dashboard, graph 01. All 2,899,279 July payments.',
            'dashboard/currency; notebooks R004, R007 and R018; review of 17 November for the same-payments comparison.')

group_slide('Amounts', 'Customer types and sender country explain the typical amount of a payment',
            'A business on either side makes the typical payment about **7.4 times** larger than a payment between two individuals in the same sender country; '
            'on both sides, 55.5 times. The sender\'s country moves the typical amount from **3 to 3,075** US dollars.',
            ['**Expected:** the currency sets the level. Found: the 23 euro countries alone run from 54 to 3,075 US dollars.',
             '**Simplest guess:** customer types alone explain 21.8% of the differences between July amounts.',
             '**Recovered rule:** customer types and sender country explain 38.3%. No other column we tested explains the rest; we read it as a random spread.',
             '**Round amounts:** 13% of payments of 100 US dollars or more are round in their own currency; 0.2% would be if amounts were not chosen round.'],
            'holds', 'worked out before July: 7.41; July alone: 7.45 and 7.38',
            '**Interpretation.** A business pays and receives larger sums than an individual, and countries differ in their usual payment size. '
            'The country levels belong to this fictitious file and say nothing about real wealth. A single amount cannot be predicted closely.',
            'amounts/graph_01_customer_types.png', 'Source: Amounts dashboard, graph 01. 65 sender countries, 2,639,151 July payments without a label.',
            'dashboard/amounts; notebooks R001, R005, R006 and R008.')

group_slide('Duration', 'Which banks are on the route, not how many, explains how long a payment takes',
            'A payment takes about as long as the **times of its banks added together**. This explains **98.16%** of the differences between July durations; '
            'the number of banks alone explains 2.19%, on the same 2,884,030 payments.',
            ['**Expected:** each extra bank adds time. Found: the direction holds, but which bank it is matters far more.',
             '**Fast and slow banks:** a typical fast bank adds 5 seconds and a typical slow bank 22 minutes. With a slow bank on the route, 97.3% of July payments '
             'take 100 seconds or more; without one, 14.6%.',
             '**Ruled out:** the number of conversions (0.02%) and the hour of the day (0.00%) explain nothing more.',
             '**Pairs of banks:** one pair of neighbouring banks in eight adds a fixed delay.'],
            'holds', 'bank times from before July; 83.9% within 30 seconds',
            '**Interpretation.** Some banks pass a payment on in seconds and others hold it for minutes, so a route is as slow as its slowest bank. '
            'Bank times are worked out from the payments, not measured, and the file does not say why a bank is slow.',
            'duration/graph_01_slow_bank_by_route_length.png', 'Source: Duration dashboard, graph 01. July payments without a label.',
            'dashboard/duration; notebooks on duration (R002, R015).')

group_slide('Scams', 'Scam money goes to the same receiver accounts again and again',
            '**57.2%** of July scam payments went to an account that had already received scam money before July (a list of 855 accounts). '
            'For payments without a label the share is **0.07%**. All three scam types pay into this one list.',
            ['**Who sends:** a romance scam always comes from an individual and a CEO scam from a business (0 exceptions in 3,421 payments).',
             '**Romance scam:** a series of 2 to 8 payments to a new receiver, minutes apart, each about 1.5 times the one before. '
             '785 of 785 July payments are found once the series is complete; 624 as payments arrive.',
             '**Caution:** of the 2,622 July payments to a listed account, 72.7% carry no scam label. Whether these are ordinary payments or scams without a label is not in the file.'],
            'holds', 'the list of 855 accounts was built before July',
            '**Interpretation.** Scam money is collected in a small set of accounts that are used again, so the history of a receiver is a strong warning sign. '
            'A match is a reason to look, not proof, and 42.8% of July scam payments go to accounts that are not on the list.',
            'scams/graph_01_receiver_accounts.png', 'Source: Scams dashboard, graph 01. 1,251 July scam payments and 2,897,152 July payments without a label.',
            'dashboard/scams; notebooks R014, R016 and R019, and the review of R019 by Wee Ming.')

group_slide('Payment errors', 'A payment error repeats a payment or moves its decimal point',
            'A **duplicate** is a payment written again one to four times within two hours, with the same receiver, amount, currency, route and duration. '
            'A **typing mistake** is an ordinary amount multiplied by 10, 100, 1,000 or 10,000, or divided by 100.',
            ['**Simplest guess:** the same receiver within two hours marks 31,629 July payments; 0.6% of them are duplicates.',
             '**Recovered rule:** finds 198 of 198 July duplicates and marks 4 payments without the label. As payments arrive, 147 of 198.',
             '**Typing mistakes:** 77.5% of US dollar typing mistakes have no cents, against 38.6% of ordinary payments. Size alone finds 31.1% of them.',
             '**No rule:** customer recall (317 payments). The organisers describe it as a request the sender may make without giving a reason.'],
            'holds', 'rule worked out from 134 groups of duplicates before July',
            '**Interpretation.** A duplicate looks like the same instruction sent twice, and a typing mistake like a slipped decimal point. '
            'The duplicate rule needs the whole group, so it cannot stop the first payment, and the amount that was meant is never in the file.',
            duplicates_graph, 'Source: Payment errors dashboard, graph 01 (drawn again from the same numbers). 198 labelled July duplicates.',
            'dashboard/payment_errors; notebooks R016 and R020.')

# ------------------------------------------------------------------ 15  the recovered path
s, y = frame('The rules together', 'The recovered path: what each rule needs as its input',
             'An arrow means "the rule needs this field as its input". It is not proof of the order in which the organisers\' generator works.')
cx = [LEFT, 3.62, 6.72]; bws = [2.45, 2.55, 2.4]
text(s, cx[0], 1.62, 2.4, 'TAKEN AS GIVEN', 10, MUTED, True); text(s, cx[1], 1.62, 2.5, 'REBUILT FROM IT', 10, ACCENT, True); text(s, cx[2], 1.62, 2.4, 'ANOMALY MARKS', 10, ACCENT, True)


def node(col, yy, hh, name, what, given=False):
    x, bw = cx[col], bws[col]
    box(s, x, yy, bw, hh, fill='F3F5F8' if given else LIGHT, line=GREY if given else ACCENT, width=0.75)
    y2 = text(s, x + 0.12, yy + 0.08, bw - 0.24, name, 12, INK, True)
    text(s, x + 0.12, y2 + 0.03, bw - 0.24, what, 9.5, MUTED, h=yy + hh - y2 - 0.05)


node(0, 1.95, 1.2, 'The route', 'the banks, in order, with the hidden parts', True)
node(0, 3.75, 1.2, 'Accounts and customer types', 'who pays whom is not explained', True)
node(0, 5.4, 1.0, 'Day and hour', 'the weekly pattern is recovered, the number of payments in a week is not', True)
node(1, 1.92, 0.72, 'Payment type', 'exact: pair of first and last bank')
node(1, 2.74, 0.72, 'Conversions and currency', '99.9995% and 93.4% right in July')
node(1, 3.56, 0.72, 'Duration', '98.2% explained: sum of bank times')
node(1, 4.38, 0.72, 'Party details', "exact: the sender's country is its bank's country")
node(1, 5.2, 1.2, 'Amount', '38.3% explained by customer types and sender country; round in its own currency, one rate per day; the rest is random')
node(2, 2.9, 1.3, 'Scams', "57.2% found in July from the receiver's earlier payments; romance series from expected amounts and timing")
node(2, 4.6, 1.3, 'Payment errors', '198 of 198 July duplicates from receiver, amount, currency, route, duration and timing')
x1, x2_ = cx[0] + bws[0] + 0.03, cx[1] - 0.03
for y1, y2 in [(2.45, 2.28), (2.55, 3.1), (2.65, 3.92), (4.3, 4.74), (4.45, 5.55), (5.95, 5.95)]:
    rule_line(s, x1, y1, x2_, y2, color=ACCENT, width=1.25, arrow=True)
x1, x2_ = cx[1] + bws[1] + 0.03, cx[2] - 0.03
for y1, y2 in [(5.6, 3.9), (5.8, 5.4)]:
    rule_line(s, x1, y1, x2_, y2, color=ACCENT, width=1.0, arrow=True, dash='dash')
text(s, cx[2], 6.1, 2.5, '**Not recovered:** who pays whom; the number of payments in a week; customer recall.', 10.5, MUTED, h=0.75)
x3 = 9.5; w3 = RIGHT - x3
yy = text(s, x3, 1.62, w3, 'WHAT CHANGED FROM THE EXPECTED PATH', 10, ACCENT, True) + 0.12
for exp, found in [("The customer's bank decides the currency.", "The **first bank on the route** does: its country's home currency in 93.4% of payments."),
                   ('Each extra bank adds time.', '**Which banks** are on the route decides the time: 98.16% explained against 2.19%.'),
                   ('The amount is chosen in US dollars.', 'The amount is chosen **round in its own currency** and then converted with one rate per day.')]:
    exp = 'Expected: ' + exp
    hh = height_of([exp], 10.5, w3 - 0.34) + height_of([found], 11.5, w3 - 0.34) + 0.3
    box(s, x3, yy, w3, hh, fill='F3F5F8'); box(s, x3, yy, 0.05, hh, fill=ORANGE)
    y2 = text(s, x3 + 0.2, yy + 0.1, w3 - 0.34, exp, 10.5, MUTED)
    text(s, x3 + 0.2, y2 + 0.08, w3 - 0.34, found, 11.5); yy += hh + 0.14
text(s, x3, yy + 0.04, w3, 'Solid arrows: the rule reads the field directly. Dashed arrows: the anomaly rule compares a payment with what the amount rule expects.', 10, MUTED, h=0.8)
notes(s, 'Inputs of each rule: the rule notebooks; the business-rule map of 17 November lists all 17 links between the ten groups. The three changes: hypothesis list.')

# ------------------------------------------------------------------ 16  the generated file
s, y = frame('The rules together', 'A file generated from the rules alone repeats the original, and its misses show what is open',
             'Source: generator benchmark of 17 November 2026 (latest version, 10,000,000 payments, seed 2026); account check: review of 17 November.')
text(s, LEFT, 1.66, 3.75, 'WHY THIS CHECK', 10, ACCENT, True)
text(s, LEFT, 1.92, 3.75, ['If the rules are right, a file made **only from the rules** should show the same patterns as the original.',
                           'The generator is fitted on the payments before July. It produced 60,000,000 payments in six runs, and **all 22 structural checks pass in every run**.',
                           'This is a **consistency check**. It is not a blind test, and it is not the organisers\' generator.'], 12, gap=8)
box(s, LEFT, 5.62, 3.75, 1.16, fill=LIGHT); box(s, LEFT, 5.62, 0.05, 1.16, fill=ACCENT)
text(s, LEFT + 0.2, 5.72, 3.4, '**Reading.** What is close is what the rules cover. Each miss points to something we have not recovered yet: who pays whom, how long a whole route takes, '
                                'and how an account number is tied to its bank.', 11, h=1.0)
x2 = 4.75
yy = grid(s, x2, 1.66, [4.05, 1.55, 1.55, 0.83],
          [['Measured on 10,000,000 payments', 'Original', 'Generated', ''],
           ['Sender accounts', '391,132', '393,125', 'close'],
           ['Receiver accounts', '2,590,877', '2,669,606', 'close'],
           ['Payments on a pair of sender and receiver seen before', '23.67%', '22.60%', 'close'],
           ['July amounts: largest gap between the two curves', '', '0.79 to 0.88 points', 'close'],
           ['Typical duration of a payment', '56 seconds', '86 seconds', 'open'],
           ['Receiver accounts seen at more than one bank', '61,606', '23,699', 'open'],
           ['July scam payments to an earlier scam account', '57.15%', '63.00%', 'open'],
           ["Account numbers in the international format whose country differs from the bank's", '0', '154,763 (10.8%)', 'open']], size=12.5, pad=0.09)
text(s, x2, yy + 0.16, RIGHT - x2, 'The table shows the newest version of the generator. The version before it is closer on scam payments (56.09%) but creates too many accounts: '
                                   '523,909 sender accounts and 3,237,074 receiver accounts.', 11, MUTED, h=6.86 - yy - 0.16)
notes(s, 'reviews/population_upgrade_20261117.md (version 3 candidate, primary seed 2026; amount gap is the range over three seeds). '
         'Last row: reviews/refutation_20261117.md, finding F02 (not yet pushed when this deck was built).')

# ------------------------------------------------------------------ 17  rejected and unexplained
s, y = frame('Rejected and unexplained', 'What we rejected, and what we cannot explain',
             'Sources: notebooks on duration, party text, conversions, typing mistakes and the random part of the amount; review of 17 November 2026.')
yy = grid(s, LEFT, 1.62, [4.3, 7.83],
          [['Claim we tested', 'What the file shows'],
           ['Each extra bank adds a fixed delay', 'Rejected as the cause. The direction holds in 394 of 417 matched comparisons, but the number of banks explains 2.19% of the '
                                                  'differences between durations, against 98.16% for which banks are on the route.'],
           ['No line of a name or an address is longer than 35 characters', 'Rejected. 10,371 party texts have a longer line; a cut after 33 characters fits every block we could check.'],
           ['The number of conversions follows the number of banks', 'Rejected. It is right for 77.8% of July payments; counting the changes of home currency along the route is right for 99.9995%.'],
           ['A very large amount is a typing mistake', 'Rejected. Size alone finds 31.1% of the July typing mistakes; five moves of the decimal point fit their sizes within 3.2 percentage points.'],
           ["A sender's account has its own level of amounts", 'Not found. Adding a level for each account makes the July result 0.5% worse, and no setting we tried improved it. '
                                                               'This is not proof that there is none.']], size=12.5, pad=0.09)
text(s, LEFT, yy + 0.2, 12, 'STILL OPEN', 10, ACCENT, True)
text(s, LEFT, yy + 0.46, RIGHT - LEFT, 'What makes a pair of end banks Covered. Who pays whom. The number of payments in a week. Why a bank is slow. Why a route leaves out the customer\'s bank. '
                                       'Which payments use another currency. How the victim of a scam is chosen. Why a customer asked for a recall. The random part of the amount.', 13,
     h=6.9 - yy - 0.46)
notes(s, 'The last row answers the review of the notebook on the random part of the amount: the tested account levels did not improve July; a claim of exactly zero is not supported.')

# ------------------------------------------------------------------ 18  conclusion
s, y = frame('Conclusion and proposed uses', 'From its route and its accounts, most of a July payment can be rebuilt, and each rule says how sure it is',
             'Findings come from a fictitious file. The uses are proposals, not measured benefits.')
cw = (RIGHT - LEFT - 0.5) / 3
cols = [('Explain', 'what a payment should look like',
         ['**Duration** from the banks on the route (98.2% of the differences).', '**Amount** from customer types and sender country: judge an amount against its own expected amount, not one limit for everyone.'],
         'Can be used as each payment arrives.'),
        ('Check', 'what must always be true',
         ['**Payment type** from the pair of first and last bank.', '**Conversions** from the home currencies along the route.', '**An account** keeps its customer type and its country.'],
         'Can be used as each payment arrives. A break is a data error or something new, worth a look.'),
        ('Prioritise', 'where to look first',
         ['**Receiver on the list** of earlier scam accounts: 57.2% of July scam payments, but 72.7% of matches carry no scam label.',
          '**Duplicates:** 198 of 198 once the group is complete, 147 as payments arrive.'],
         'A match is a reason to look, not a verdict.')]
for i, (name, sub, items, clock) in enumerate(cols):
    x = LEFT + i * (cw + 0.25)
    box(s, x, 1.72, cw, 3.95, fill=LIGHT); box(s, x, 1.72, cw, 0.06, fill=ACCENT)
    text(s, x + 0.2, 1.92, cw - 0.4, name, 20, ACCENT, True); text(s, x + 0.2, 2.32, cw - 0.4, sub, 12, MUTED)
    y2 = text(s, x + 0.2, 2.74, cw - 0.4, items, 13, gap=8, h=2.2)
    text(s, x + 0.2, 5.0, cw - 0.4, clock, 11.5, MUTED, h=0.6)
text(s, LEFT, 5.9, RIGHT - LEFT, '**What we would do next:** find what pairs a sender with a receiver, and what makes a pair of banks Covered. These are the two largest gaps in the '
                                 'recovered path.', 13, h=0.9)
notes(s, 'Each use names when it can be applied: as payments arrive, or once a group of payments is complete.')

# ------------------------------------------------------------------ 19  tools, sources, limits
s, y = frame('Tools, sources and limits', 'Tools, sources and limits', 'References in APA form, with the address of each source.')
cw = 3.75
text(s, LEFT, 1.4, cw, 'TOOLS', 10, ACCENT, True)
text(s, LEFT, 1.66, cw, ['Python and Jupyter notebooks; DuckDB, pandas and NumPy for counting; SciPy and scikit-learn for the fits; Matplotlib for notebook graphs.',
                         'ReportLab for the dashboards and python-pptx for these slides, both built from saved results. Git for the shared repository.',
                         '**AI assistants** were used for code, checks, wording and layout. Every number was computed from the provided file by our notebooks and scripts.',
                         '**No pre-existing code** was used: all code was written during the datathon.'], 11, gap=6)
text(s, LEFT, 4.42, cw, 'LIMITS', 10, ACCENT, True)
text(s, LEFT, 4.68, cw, ['Only the provided fictitious file is data. Country volumes and levels need not reflect reality.',
                         'July was seen while the rules were found: a check on July is not a blind test.',
                         'No payment row, bank code or account number is shown on any slide or dashboard.',
                         'Outside reading was used only for the expected order of generation (slide 2).'], 11, gap=6, h=2.2)
x2 = 4.75; w2 = RIGHT - x2
text(s, x2, 1.4, w2, 'REFERENCES', 10, ACCENT, True)
refs = ['Swift. (2026). *UMDAC Datathon 2026: Swift payments* [Case study]. https://drive.google.com/file/d/15xjre50-Pa7RU_eOH5JCGj6HOy9inJeE/view',
        'UMDAC. (2026). *Datathon 2026 rules and regulations*. https://drive.google.com/file/d/1gk9q5sMdaRmpmG2NRQSiXuEY1cISFIF2/view',
        'UMDAC. (2026). *Datathon 2026 submission format*. https://drive.google.com/file/d/1vND9QC6FdYoG2gWCAK7Id2witoPlC4oK/view',
        'UMDAC. (2026). *Datathon 2026 judging criteria: Preliminary round*. https://drive.google.com/file/d/1bXsQ4-xK-iu28FSegopMvLBhmO-h4aJx/view',
        'Novikov, A., Kolesnikov, E., Konnova, L., Silenok, Y., Fomin, D., Vorontsova, K., & Degtyarenko, D. (2021). *An approach for creating a synthetic financial transactions '
        'dataset based on NDA-protected dataset* [Conference presentation]. TMPA 2021. https://speakerdeck.com/exactpro/tmpa-2021-an-approach-to-create-a-synthetic-financial-'
        'transactions-dataset-based-on-nda-protected-dataset']
text(s, x2, 1.66, w2, [r.replace('*', '') for r in refs], 10.5, gap=9, h=4.4)
text(s, x2, 6.2, w2, 'Team repository (private): github.com/Jinyang326/umdatathon2026. Each slide names the dashboard and the graph its numbers come from.', 10.5, MUTED, h=0.5)
notes(s, 'The four official documents and the outside reading are the references of the draft of 17 November.')

prs.save(OUT); print('saved', OUT, 'slides', len(prs.slides))
