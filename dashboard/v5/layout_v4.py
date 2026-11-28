"""Version 4 of the dashboard page, in the colours of the slide deck (navy, teal, grey). One feature group per page:

  business question -> the finding as the title -> the rule band (when, then, July test, baseline, confidence)
  -> three evidence charts, each against a baseline, a rival or a random draw
  -> our reading / where the file differs from reality / limits -> definitions, data, source, team.

No icon graphics on the dashboards: rubric 4.3 scores "purely decorative" visuals lowest, and the dashboard is judged on its charts.
Builds on ../layout.py (Page, wrap, width, PROBLEMS, WORDS).
"""
from pathlib import Path
import sys, math, os
_UP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_UP if (_UP / 'layout.py').is_file() else _UP / 'src'))      # the repository: dashboard/layout.py
import layout as L
from layout import Page, width, PROBLEMS, WORDS

TEAM = 'TEAM PEARSEN'
ORDER = ['parties_v4', 'party_details_v4', 'routing_v4', 'institutions_v4', 'currency_v4', 'amounts_v4', 'amounts2_v4', 'time_v4',
         'duration_v4', 'scams_v4', 'payment_errors_v4']          # page order of the dashboard set
PAGE_NO = {name: k + 1 for k, name in enumerate(ORDER)}
# frame: the colours of the slide deck
NAVY, TEAL, GREY_T, LIGHT, RULE, PAGE, WHITE = '#142D4E', '#008FA4', '#536675', '#E9F4F6', '#D9E3E7', '#F4F7F9', '#FFFFFF'
# data: the same meaning on every page and slide
BLUE, ORANGE, SOFT, LIGHT_O, LIGHT_B = '#0866FF', '#E8780A', '#A3B1C6', '#F3C08A', '#8DB4FF'     # blue: the provided file; orange: the recovered rule; grey: the comparison
TAGS = {'exact': ('EXACT IN THE FILE', '#10243E'), 'holds': ('HOLDS IN JULY', BLUE), 'accounts': ('ACCOUNT SPLIT', BLUE), 'reading': ('OUR READING', ORANGE)}

# Smallest sizes on the page (18 November, "moderate"): body text at least 13 pt, chart labels at least 11.5 pt, footer 11.5 pt.
# Every size below 13 that a chart asks for is raised by this table; the leading of a paragraph grows with it.
FLOOR = {9: 11, 9.5: 11, 10: 11.5, 10.5: 12, 11: 12, 11.5: 12.5, 12: 13, 12.5: 13.5}
def S(size): return FLOOR.get(size, size)
def text(p, x, y, s, size=12, col=NAVY, bold=False, anchor='start', fit=None): return p.text(x, y, s, S(size), col, bold, anchor, fit)
def para(p, x, y, s, w, size=12, leading=16, col=GREY_T, max_lines=None, bold=False):
    return p.para(x, y, s, w, S(size), leading * S(size) / size, col, max_lines, bold)

def polygon(p, pts, fill):
    c = p.c; path = c.beginPath(); path.moveTo(pts[0][0], p.h - pts[0][1])
    for x, y in pts[1:]: path.lineTo(x, p.h - y)
    path.close(); c.setFillColor(fill); c.drawPath(path, stroke=0, fill=1)
    p.svg.append(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{fill}"/>')

def chip(p, x, y, level):
    label, col = TAGS[level]; tw = width(label, S(10), True) + 16
    p.box(x, y - 13, tw, 19, col, 9); text(p, x + tw / 2, y, label, 10, WHITE, True, 'middle')
    return x + tw

def legend(p, x, y, items, size=11.5):
    for col, name in items:
        p.box(x, y - 9, 10, 10, col); x = text(p, x + 16, y, name, size, NAVY) + 18
    return x

# The period each chart shows, drawn as a row of filter boxes in the page header (chart 01, 02, 03).
# "Before July and July" = the chart compares the two periods; "Whole file" = 30 April to 31 July 2023.
PERIOD = {
    'parties_v4_chart_01': 'Whole file', 'parties_v4_chart_02': 'July', 'parties_v4_chart_03': 'Whole file',
    'party_details_v4_chart_01': 'Whole file', 'party_details_v4_chart_02': 'Whole file', 'party_details_v4_chart_03': 'Whole file',
    'routing_v4_chart_01': 'Whole file', 'routing_v4_chart_02': 'July', 'routing_v4_chart_03': 'July',
    'institutions_v4_chart_01': 'Whole file', 'institutions_v4_chart_02': 'Before July and July', 'institutions_v4_chart_03': 'Whole file',
    'currency_v4_chart_01': 'Whole file', 'currency_v4_chart_02': 'Whole file', 'currency_v4_chart_03': 'Before July and July',
    'amounts_v4_chart_01': 'July', 'amounts_v4_chart_02': 'Whole file', 'amounts_v4_chart_03': 'Whole file',
    'amounts2_v4_chart_01': 'July', 'amounts2_v4_chart_02': 'Whole file', 'amounts2_v4_chart_03': 'July',
    'time_v4_chart_01': 'Before July and July', 'time_v4_chart_02': 'Whole file', 'time_v4_chart_03': 'July',
    'duration_v4_chart_01': 'July', 'duration_v4_chart_02': 'July', 'duration_v4_chart_03': 'Before July',
    'scams_v4_chart_01': 'July', 'scams_v4_chart_02': 'Whole file', 'scams_v4_chart_03': 'Before July',
    'payment_errors_v4_chart_01': 'July', 'payment_errors_v4_chart_02': 'July', 'payment_errors_v4_chart_03': 'July'}

def filter_bar(p, x, y, charts):
    """PERIOD and one filter box per chart (number and period), in the style of a filter control. Returns the right edge."""
    x = text(p, x, y, 'PERIOD', 10, TEAL, True) + 10
    for k, (gname, _) in enumerate(charts, 1):
        value = PERIOD[gname]
        bw = width(f'{k:02d}', S(11.5), True) + 8 + width(value, S(11.5)) + 34
        p.box(x, y - 15, bw, 22, '#B8C7D1', 4); p.box(x + 1, y - 14, bw - 2, 20, WHITE, 3)
        tx = text(p, x + 9, y, f'{k:02d}', 11.5, TEAL, True); text(p, tx + 8, y, value, 11.5, NAVY)
        cx = x + bw - 15; polygon(p, [(cx - 4, y - 6), (cx + 4, y - 6), (cx, y - 1.5)], GREY_T)
        x += bw + 8
    return x - 8

def heading(p, x0, y0, w, title, note, note_lines=2):
    """Takeaway title and one line on how to read the chart. Returns x and the y below the note."""
    x = x0 + 18
    y = para(p, x, y0 + 29, title, w - 36, 16, 20.5, NAVY, max_lines=2, bold=True)
    y = para(p, x, y + 1, note, w - 36, 12, 16, GREY_T, max_lines=note_lines)
    return x, y

def caption(p, x0, y0, w, h, s, lines=2):
    para(p, x0 + 18, y0 + h - 14 - 17 * (lines - 1), s, w - 36, 12, 16, GREY_T, max_lines=lines)

def hbars(p, x, y, w, rows, ceiling=100, pitch=46, bar=16, name_size=12):
    """rows: (name, value, shown, colour[, note]). Name above the bar, value at its end. Returns the y below the last row."""
    room = max(width(r[2], S(12), True) for r in rows) + 12
    for name, v, shown, col, *note in rows:
        end = text(p, x, y + 11, name, name_size, NAVY, True, fit=w)
        if note and note[0]: text(p, end + 8, y + 11, note[0], 11, GREY_T, fit=x + w - end - 8)
        ln = max((w - room) * v / ceiling, 2)
        p.box(x, y + 17, ln, bar, col, 3); text(p, x + ln + 7, y + 17 + bar - 3.5, shown, 12, NAVY, True)
        y += pitch
    return y

def pair_bars(p, x, y, w, groups, cols, pitch=64, bar=14, fmt=lambda v: f'{v:.1f}%', ceiling=100):
    """groups: (name, [value per series][, note]). Two or more thin bars per group, one colour per series."""
    track = w - 58
    for name, vals, *rest in groups:
        note = rest[:1]; gcols = rest[1] if len(rest) > 1 and rest[1] else cols     # a group may carry its own colours
        end = text(p, x, y + 11, name, 12, NAVY, True, fit=w)
        if note and note[0]: text(p, end + 8, y + 11, note[0], 11, ORANGE if note[0].startswith('the rule') else GREY_T, note[0].startswith('the rule'), fit=x + w - end - 8)
        for k, (v, col) in enumerate(zip(vals, gcols)):
            by = y + 18 + k * (bar + 3); ln = max(track * v / ceiling, 2)
            p.box(x, by, ln, bar, col, 3); text(p, x + ln + 7, by + bar - 2.5, fmt(v), 11.5, NAVY, True)
        y += pitch
    return y

def page(out, name, group, scope, title, subtitle, rule_rows, rule_tags, charts, boxes, foot):
    """rule_rows = [(LABEL, text)] * 4; rule_tags = ([levels], reason); charts = [(graph name, draw(p, x, y, w, h))] * 3; boxes = [(heading, text)] * 3."""
    p = Page(out, name, 1600, 900, group.title(), count=True)
    p.box(0, 0, 1600, 900, PAGE); p.box(0, 0, 12, 900, TEAL)
    # margins: 48 left and right, at least 24 above the header and below the footer
    head = f'UMDAC DATATHON 2026  ·  {TEAM}  ·  10 MILLION FICTITIOUS PAYMENTS, APRIL TO JULY 2023'
    if 48 + width(head, S(13), True) > 760 - 24: PROBLEMS.append(f'{name}: the header reaches the filter boxes')
    text(p, 48, 40, head, 13, TEAL, True)
    text(p, 1552, 40, f'{group}  ·  PAGE {PAGE_NO[name]} OF {len(ORDER)}', 13, GREY_T, True, 'end')
    right = filter_bar(p, 760, 40, charts)
    if right > 1552 - width(f'{group}  ·  PAGE {PAGE_NO[name]} OF {len(ORDER)}', S(13), True) - 24: PROBLEMS.append(f'{name}: the filter boxes reach the page number')
    text(p, 48, 72, scope, 14, TEAL, True, fit=1504)
    text(p, 48, 112, title, 30, NAVY, True, fit=1504)
    text(p, 48, 141, subtitle, 16, GREY_T, fit=1504)
    # the rule band
    T = 156; BH = 124
    p.box(48, T, 1504, BH, LIGHT, 8)
    text(p, 68, T + 27, 'THE BUSINESS RULE', 12, TEAL, True)
    levels, reason = rule_tags; yy = T + 54
    for lv in levels: chip(p, 68, yy, lv); yy += 25
    para(p, 68, yy + 1, reason, 150, 11, 14, GREY_T, max_lines=2 if len(levels) > 1 else 3)
    xs = [246, 566, 926, 1246]; ws = [292, 332, 292, 290]
    for (label, body), cx, cw in zip(rule_rows, xs, ws):
        text(p, cx, T + 27, label, 10.5, TEAL, True)
        para(p, cx, T + 52, body, cw, 14, 19, NAVY, max_lines=3)
    for cx in xs: p.line(cx - 16, T + 14, cx - 16, T + BH - 14, RULE, 1)
    # three evidence charts
    CT, CH = T + BH + 12, 404
    for (gname, fn), gx in zip(charts, (48, 557, 1066)):
        p.box(gx, CT, 486, CH, WHITE, 8); fn(p, gx, CT, 486, CH)
    # our reading, where the file differs from reality, limits
    BT = CT + CH + 12; BBH = 116
    for (bhead, btext), bx in zip(boxes, (48, 557, 1066)):
        p.box(bx, BT, 486, BBH, WHITE, 8)
        text(p, bx + 18, BT + 24, bhead, 11.5, ORANGE if bhead == 'ECONOMIC INTERPRETATION' else TEAL, True)
        para(p, bx + 18, BT + 47, btext, 450, 12, 17, NAVY, max_lines=4)
    FY = BT + BBH + 14
    p.line(48, FY, 1552, FY, RULE, 1)
    para(p, 48, FY + 18, foot, 1504, 10, 12.6, GREY_T, max_lines=2)
    p.save(1.5)
    for gname, fn in charts:                                  # each chart as a file of its own
        q = Page(out, gname, 486, CH, gname); q.box(0, 0, 486, CH, WHITE); fn(q, 0, 0, 486, CH); q.save(3)
    if os.environ.get('FIT_REPORT'):
        for pr in sorted(set(PROBLEMS)): print('  FIT', name, pr[:230])
        PROBLEMS.clear()
    assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
    n_words = sum(len(s.split()) for s in WORDS); WORDS.clear()
    print(Path(out) / (name + '.png'), '| words on the page:', n_words)
