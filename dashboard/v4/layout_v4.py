"""Version 4 of the dashboard page, in the colours of the slide deck (navy, teal, grey). One feature group per page:

  business question -> the finding as the title -> the rule band (when, then, July test, baseline, confidence)
  -> three evidence charts, each against a baseline, a rival or a random draw
  -> our reading / where the file differs from reality / limits -> definitions, data, source, team.

No icon graphics on the dashboards: rubric 4.3 scores "purely decorative" visuals lowest, and the dashboard is judged on its charts.
Builds on ../layout.py (Page, wrap, width, PROBLEMS, WORDS).
"""
from pathlib import Path
import sys, math
_UP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_UP if (_UP / 'layout.py').is_file() else _UP / 'src'))      # the repository: dashboard/layout.py
import layout as L
from layout import Page, width, PROBLEMS, WORDS

TEAM = 'TEAM PEARSEN'
# frame: the colours of the slide deck
NAVY, TEAL, GREY_T, LIGHT, RULE, PAGE, WHITE = '#142D4E', '#008FA4', '#536675', '#E9F4F6', '#D9E3E7', '#F4F7F9', '#FFFFFF'
# data: the same meaning on every page and slide
BLUE, ORANGE, SOFT, LIGHT_O, LIGHT_B = '#0866FF', '#E8780A', '#A3B1C6', '#F3C08A', '#8DB4FF'     # blue: the provided file; orange: the recovered rule; grey: the comparison
TAGS = {'exact': ('EXACT IN THE FILE', '#10243E'), 'holds': ('HOLDS IN JULY', BLUE), 'reading': ('OUR READING', ORANGE)}

def text(p, x, y, s, size=12, col=NAVY, bold=False, anchor='start', fit=None): return p.text(x, y, s, size, col, bold, anchor, fit)
def para(p, x, y, s, w, size=12, leading=16, col=GREY_T, max_lines=None, bold=False): return p.para(x, y, s, w, size, leading, col, max_lines, bold)

def polygon(p, pts, fill):
    c = p.c; path = c.beginPath(); path.moveTo(pts[0][0], p.h - pts[0][1])
    for x, y in pts[1:]: path.lineTo(x, p.h - y)
    path.close(); c.setFillColor(fill); c.drawPath(path, stroke=0, fill=1)
    p.svg.append(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{fill}"/>')

def chip(p, x, y, level):
    label, col = TAGS[level]; tw = width(label, 10, True) + 16
    p.box(x, y - 12, tw, 17, col, 8); text(p, x + tw / 2, y, label, 10, WHITE, True, 'middle')
    return x + tw

def legend(p, x, y, items, size=12):
    for col, name in items:
        p.box(x, y - 9, 10, 10, col); x = text(p, x + 16, y, name, size, NAVY) + 18
    return x

def heading(p, x0, y0, w, title, note, note_lines=2):
    """Takeaway title and one line on how to read the chart. Returns x and the y below the note."""
    x = x0 + 18
    y = para(p, x, y0 + 29, title, w - 36, 16, 20.5, NAVY, max_lines=2, bold=True)
    y = para(p, x, y + 1, note, w - 36, 11.5, 15, GREY_T, max_lines=note_lines)
    return x, y

def caption(p, x0, y0, w, h, s, lines=2):
    para(p, x0 + 18, y0 + h - 12 - 15 * (lines - 1), s, w - 36, 11.5, 15, GREY_T, max_lines=lines)

def hbars(p, x, y, w, rows, ceiling=100, pitch=46, bar=16, name_size=12):
    """rows: (name, value, shown, colour[, note]). Name above the bar, value at its end. Returns the y below the last row."""
    room = max(width(r[2], 12, True) for r in rows) + 12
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
    for name, vals, *note in groups:
        end = text(p, x, y + 11, name, 12, NAVY, True, fit=w)
        if note and note[0]: text(p, end + 8, y + 11, note[0], 11, ORANGE if note[0].startswith('the rule') else GREY_T, note[0].startswith('the rule'), fit=x + w - end - 8)
        for k, (v, col) in enumerate(zip(vals, cols)):
            by = y + 18 + k * (bar + 3); ln = max(track * v / ceiling, 2)
            p.box(x, by, ln, bar, col, 3); text(p, x + ln + 7, by + bar - 2.5, fmt(v), 11.5, NAVY, True)
        y += pitch
    return y

def page(out, name, group, question, title, subtitle, rule_rows, rule_tags, charts, boxes, foot):
    """rule_rows = [(LABEL, text)] * 4; rule_tags = ([levels], reason); charts = [(graph name, draw(p, x, y, w, h))] * 3; boxes = [(heading, text)] * 3."""
    p = Page(out, name, 1600, 900, group.title(), count=True)
    p.box(0, 0, 1600, 900, PAGE); p.box(0, 0, 12, 900, TEAL)
    text(p, 48, 36, f'UMDAC DATATHON 2026  ·  {TEAM}', 13, TEAL, True)
    text(p, 1552, 36, group, 13, GREY_T, True, 'end')
    x = text(p, 48, 70, 'BUSINESS QUESTION', 11.5, TEAL, True)
    text(p, x + 12, 70, question, 15, NAVY, fit=1552 - x - 12)
    text(p, 48, 113, title, 32, NAVY, True, fit=1504)
    text(p, 48, 144, subtitle, 16, GREY_T, fit=1504)
    # the rule band
    T = 166; BH = 124
    p.box(48, T, 1504, BH, LIGHT, 8)
    text(p, 68, T + 26, 'THE RULE', 12, TEAL, True)
    levels, reason = rule_tags; yy = T + 52
    for lv in levels: chip(p, 68, yy, lv); yy += 24
    para(p, 68, yy + 2, reason, 140, 11, 14, GREY_T, max_lines=3)
    xs = [236, 556, 916, 1236]; ws = [300, 340, 300, 300]
    for (label, body), cx, cw in zip(rule_rows, xs, ws):
        text(p, cx, T + 26, label, 10.5, TEAL, True)
        para(p, cx, T + 50, body, cw, 14, 19, NAVY, max_lines=4)
    for cx in xs: p.line(cx - 16, T + 14, cx - 16, T + BH - 14, RULE, 1)
    # three evidence charts
    CT, CH = T + BH + 14, 418
    for (gname, fn), gx in zip(charts, (48, 557, 1066)):
        p.box(gx, CT, 486, CH, WHITE, 8); fn(p, gx, CT, 486, CH)
    # our reading, where the file differs from reality, limits
    BT = CT + CH + 14
    for (bhead, btext), bx in zip(boxes, (48, 557, 1066)):
        p.box(bx, BT, 486, 106, WHITE, 8)
        text(p, bx + 18, BT + 23, bhead, 11.5, ORANGE if bhead.startswith('OUR READING') else TEAL, True)
        para(p, bx + 18, BT + 45, btext, 450, 12.5, 17, NAVY, max_lines=4)
    p.line(48, 860, 1552, 860, RULE, 1)
    para(p, 48, 876, foot, 1504, 10.5, 13.5, GREY_T, max_lines=2)
    p.save(1.5)
    for gname, fn in charts:                                  # each chart as a file of its own
        q = Page(out, gname, 486, CH, gname); q.box(0, 0, 486, CH, WHITE); fn(q, 0, 0, 486, CH); q.save(3)
    assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
    n_words = sum(len(s.split()) for s in WORDS); WORDS.clear()
    print(Path(out) / (name + '.png'), '| words on the page:', n_words)
