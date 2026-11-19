"""Helpers for the version 4 slides: measured text, plain shapes, chips, native bar charts. Frame colours of the version 3 deck (archive/slides_v3_20261117/build.py)."""
from pathlib import Path
import re
from PIL import ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.chart.data import CategoryChartData
from pptx.oxml.ns import qn
from lxml import etree


INK, MUTED, ACCENT, LIGHT, RULE = '142D4E', '536675', '008FA4', 'E9F4F6', 'D9E3E7'
BLUE, ORANGE, GREY, PALE = '0866FF', 'E8780A', 'A3B1C6', 'F4F7F9'
W, H, LEFT, RIGHT = 13.333, 7.5, 0.6, 12.733
_FONTS = [('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),   # Arial metrics (Linux)
          ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),                                    # macOS
          ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf')]
REG, BOLD = next(p for p in _FONTS if Path(p[0]).is_file())
_f = {}
def font(size, bold): return _f.setdefault((size, bold), ImageFont.truetype(BOLD if bold else REG, int(size * 100)))
PROBLEMS = []
SAFE = 0.96                                   # measure text against 96% of the box width, so the rendered wrap never runs longer than measured

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(W), Inches(H); BLANK = prs.slide_layouts[6]
from pptx.enum.chart import XL_MARKER_STYLE

# ---------------------------------------------------------------- text
def runs_of(t, bold=False):
    out = []
    for seg in re.split(r'(\*\*.+?\*\*)', t):
        if seg: out.append((seg[2:-2], True) if seg.startswith('**') and seg.endswith('**') else (seg, bold))
    return out

def n_lines(t, size, w_in, bold=False):
    w_in *= SAFE; lines, used = 1, 0.0; sp = font(size, False).getlength(' ') / 7200
    for tx, b in runs_of(t, bold):
        for wd in tx.split():
            ww = font(size, b).getlength(wd) / 7200
            if used and used + sp + ww > w_in: lines += 1; used = ww
            else: used = ww if not used else used + sp + ww
    return lines

def height(paras, size, w_in, bold=False, gap=4, lead=1.2):
    paras = [paras] if isinstance(paras, str) else paras
    return sum(n_lines(p, size, w_in, bold) * size * lead / 72 for p in paras) + gap / 72 * (len(paras) - 1)

def text(s, x, y, w, paras, size, color=INK, bold=False, align=None, gap=4, lead=1.2, max_h=None):
    paras = [paras] if isinstance(paras, str) else paras
    need = height(paras, size, w, bold, gap, lead)
    if max_h is not None and need > max_h + 0.01: PROBLEMS.append(f'{need:.2f} in tall, room {max_h:.2f}: {paras[0][:70]}')
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(need + 0.02)); tf = b.text_frame
    tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, ptxt in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = Pt(size * lead); p.space_after = Pt(gap if i < len(paras) - 1 else 0)
        if align: p.alignment = {'right': PP_ALIGN.RIGHT, 'center': PP_ALIGN.CENTER}[align]
        for part, bb in runs_of(ptxt, bold):
            r = p.add_run(); r.text = part; r.font.size = Pt(size); r.font.bold = bb; r.font.name = 'Arial'; r.font.color.rgb = RGBColor.from_string(color)
    return y + need

# ---------------------------------------------------------------- shapes (no theme style, so no shadow)
def _plain(sh):
    st = sh._element.find(qn('p:style'))
    if st is not None: sh._element.remove(st)
    return sh

def box(s, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, radius=None, lw=0.75):
    sh = _plain(s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h)))
    if fill: sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor.from_string(fill)
    else: sh.fill.background()
    if line: sh.line.color.rgb = RGBColor.from_string(line); sh.line.width = Pt(lw)
    else: sh.line.fill.background()
    if radius is not None: sh.adjustments[0] = radius
    return sh

def line(s, x1, y1, x2, y2, color=RULE, width=0.75, arrow=False, dash=False):
    c = _plain(s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)))
    c.line.color.rgb = RGBColor.from_string(color); c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    if dash: d = etree.SubElement(ln, qn('a:prstDash')); d.set('val', 'dash')
    if arrow: t = etree.SubElement(ln, qn('a:tailEnd')); t.set('type', 'triangle'); t.set('w', 'med'); t.set('len', 'med')
    return c

def bank(s, cx, cy, size, fill=ACCENT):
    """Flat bank icon from native shapes: roof, three columns, base. Teal = a bank; orange = the bank the rule is about."""
    h = size * 0.9; top = cy - h / 2
    box(s, cx - size / 2, top, size, h * 0.34, fill, shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
    for k in (-1, 0, 1): box(s, cx + k * size * 0.3 - size * 0.07, top + h * 0.40, size * 0.14, h * 0.42, fill)
    box(s, cx - size / 2, top + h * 0.86, size, h * 0.14, fill)

def chip(s, x, y, level):
    label, fill = {'exact': ('EXACT IN THE FILE', '10243E'), 'holds': ('HOLDS IN JULY', BLUE), 'reading': ('OUR READING', ORANGE)}[level]
    w = font(10, True).getlength(label) / 7200 + 0.26
    sh = box(s, x, y, w, 0.26, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    tf = sh.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = label
    r.font.size = Pt(10); r.font.bold = True; r.font.name = 'Arial'; r.font.color.rgb = RGBColor.from_string('FFFFFF')
    return x + w

def label(s, x, y, t, color=ACCENT, w=4.5): return text(s, x, y, w, t, 10, color, True) + 0.07

def small(s, cx, y, w, t, size=10, color=INK, bold=False):
    return text(s, cx - w / 2, y, w, t, size, color, bold, align='center')

# ---------------------------------------------------------------- legend row and native bar chart
def legend_row(s, x, y, w, items, size=10):
    """Coloured squares with names, left to right in the order given; wraps to a second row when needed. Returns the y below it."""
    cx, cy = x, y
    for name, col in items:
        tw = font(size, False).getlength(name) / 7200; need = 0.16 + tw + 0.2
        if cx > x and cx + need - 0.2 > x + w: cx, cy = x, cy + 0.21
        box(s, cx, cy + 0.035, 0.11, 0.11, fill=col)
        text(s, cx + 0.16, cy, tw + 0.08, name, size, INK); cx += need
    return cy + 0.24

ROLE_COLOURS = [('Our rule', ORANGE, (ORANGE, 'F3C08A')), ('Baseline, rival or comparison', GREY, (GREY,)), ('The file', BLUE, (BLUE, '8DB4FF'))]

def role_key(cols):
    """The colour key of one chart: only the roles whose colours the chart draws."""
    return [(name, col) for name, col, shades in ROLE_COLOURS if any(c in shades for c in cols)]

def bars(s, x, y, w, h, cats, series, labels, vmax=100, legend=True, gap=55, key=False):
    """series: [(name, values, colour, {point index: colour})]; labels: per series, the shown text of each bar.
    key: for a one-series chart, a colour key above the chart naming only the roles it draws."""
    cd = CategoryChartData(); cd.categories = cats
    for name, vals, *_ in series: cd.add_series(name, vals)
    if legend and len(series) > 1:
        ly = legend_row(s, x + 0.12, y, w - 0.24, [(name, col) for name, _, col, *_ in series]); h -= ly - y; y = ly
    elif key:
        cols = [c for _, _, col, *extra in series for c in [col] + list((extra[0] if extra else {}).values())]
        ly = legend_row(s, x + 0.12, y, w - 0.24, role_key(cols)); h -= ly - y; y = ly
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.size = Pt(10); ch.font.name = 'Arial'; ch.font.color.rgb = RGBColor.from_string(INK)
    plot = ch.plots[0]; plot.gap_width = gap; plot.overlap = -8 if len(series) > 1 else 0; plot.vary_by_categories = False
    for (name, vals, col, *extra), ser, labs in zip(series, plot.series, labels):
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb = RGBColor.from_string(col)
        for i, pc in (extra[0] if extra else {}).items():
            pt = ser.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = RGBColor.from_string(pc)
        over = extra[0] if extra else {}
        for i, lab in enumerate(labs):
            if not lab: continue
            dl = ser.points[i].data_label; dl.position = XL_LABEL_POSITION.OUTSIDE_END
            tf = dl.text_frame; tf.text = lab; tf.word_wrap = False; r = tf.paragraphs[0].runs[0]   # a label never wraps (99.9996% stays on one line)
            zero_rule = vals[i] == 0 and over.get(i, col) == ORANGE          # a rule value of 0 has no bar: show it by its label
            r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = RGBColor.from_string(ORANGE if zero_rule else INK)
    va = ch.value_axis; va.maximum_scale = vmax; va.minimum_scale = 0; va.visible = False; va.has_major_gridlines = False
    ca = ch.category_axis; ca.reverse_order = True; ca.format.line.fill.background(); ca.has_major_gridlines = False
    ca.tick_labels.font.size = Pt(10); ca.tick_labels.font.color.rgb = RGBColor.from_string(INK)
    ch.has_legend = False
    return ch

# ---------------------------------------------------------------- the slide
