"""Rebuild the Payment errors dashboard from the aggregate files in data/. No raw payment data is read.

Same design as the Duration dashboard: page size, colours, type sizes, the band, the number cards, the graph cards (two on this page), three short columns and the footer.
Needs reportlab and pypdfium2. Uses Arial when it is installed (macOS); otherwise Liberation Sans, which has the same letter widths."""
from pathlib import Path
import json, html, math
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2

P = Path(__file__).resolve().parent
D = P / 'data'

# ---------------------------------------------------------------- fonts
FONTS = [('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf')]
regular, bold = next((r, b) for r, b in FONTS if Path(r).exists() and Path(b).exists())
pdfmetrics.registerFont(TTFont('Arial', regular))
pdfmetrics.registerFont(TTFont('Arial-Bold', bold))

# ---------------------------------------------------------------- colours of the first handoff
B = '#0866FF'; O = '#E77C08'; INK = '#10243E'; M = '#526681'; BG = '#F1F6FC'; GRID = '#DCE6F2'; BAND = '#E4EEFD'; WHITE = '#FFFFFF'; SOFT = '#9FB0C6'
FILE, RULES, OTHER = B, O, SOFT       # blue: actual (the provided file); orange: the recovered rule; grey: the comparison group or a simpler rule


def width(s, size, is_bold=False):
    return pdfmetrics.stringWidth(s, 'Arial-Bold' if is_bold else 'Arial', size)


PROBLEMS = []                         # every text that does not fit its room; the build fails at the end if there is one


class Page:
    """One page, drawn twice: as a PDF and as an SVG with the same coordinates (y runs downwards)."""

    def __init__(self, name, w, h, title):
        self.name = name; self.w = w; self.h = h
        self.c = canvas.Canvas(str(P / (name + '.pdf')), pagesize=(w, h))
        self.c.setTitle(title); self.c.setAuthor('UMDAC Datathon 2026 team')
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']

    def box(self, x, y, w, h, col, r=0):
        self.c.setFillColor(col); self.c.roundRect(x, self.h - y - h, w, h, r, stroke=0, fill=1)
        self.svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{col}"/>')

    def text(self, x, y, s, size=16, col=INK, bold=False, anchor='start', fit=None):
        if fit is not None and width(s, size, bold) > fit:
            PROBLEMS.append(f'text is {width(s, size, bold):.0f} wide, room is {fit:.0f}: {s}')
        self.c.setFillColor(col); self.c.setFont('Arial-Bold' if bold else 'Arial', size)
        {'start': self.c.drawString, 'middle': self.c.drawCentredString, 'end': self.c.drawRightString}[anchor](x, self.h - y, s)
        self.svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial, sans-serif" font-size="{size}" fill="{col}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{html.escape(s)}</text>')
        return x + width(s, size, bold) if anchor == 'start' else x

    def line(self, x, y, xx, yy, col=GRID, lw=1, dash=None):
        self.c.setStrokeColor(col); self.c.setLineWidth(lw); self.c.setDash(dash or [])
        self.c.line(x, self.h - y, xx, self.h - yy); self.c.setDash([])
        d = f' stroke-dasharray="{" ".join(str(v) for v in dash)}"' if dash else ''
        self.svg.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{xx:.2f}" y2="{yy:.2f}" stroke="{col}" stroke-width="{lw}"{d}/>')

    def poly(self, points, col, lw=3):
        self.c.setStrokeColor(col); self.c.setLineWidth(lw); self.c.setLineJoin(1); self.c.setLineCap(1)
        path = self.c.beginPath(); path.moveTo(points[0][0], self.h - points[0][1])
        for x, y in points[1:]: path.lineTo(x, self.h - y)
        self.c.drawPath(path, stroke=1, fill=0)
        self.svg.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in points)}" fill="none" stroke="{col}" stroke-width="{lw}" stroke-linejoin="round" stroke-linecap="round"/>')

    def dot(self, x, y, r, col):
        self.c.setFillColor(col); self.c.setStrokeColor(WHITE); self.c.setLineWidth(1.5); self.c.circle(x, self.h - y, r, stroke=1, fill=1)
        self.svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{col}" stroke="{WHITE}" stroke-width="1.5"/>')

    def para(self, x, y, s, w, size=14, leading=20, col=M, max_lines=None):
        """Text wrapped to the width w. Returns the y of the line after the last one."""
        row = ''; n = 0
        for word in s.split():
            new = (row + ' ' + word).strip()
            if width(new, size) > w and row:
                self.text(x, y, row, size, col); y += leading; n += 1; row = word
            else:
                row = new
        if row:
            self.text(x, y, row, size, col); y += leading; n += 1
        if max_lines is not None and n > max_lines: PROBLEMS.append(f'{n} lines, room for {max_lines}: {s}')
        return y

    def save(self, scale=2):
        self.c.showPage(); self.c.save()
        (P / (self.name + '.svg')).write_text('\n'.join(self.svg + ['</svg>']), encoding='utf-8')
        doc = pypdfium2.PdfDocument(P / (self.name + '.pdf')); assert len(doc) == 1
        doc[0].render(scale=scale).to_pil().save(P / (self.name + '.png'))


# ---------------------------------------------------------------- numbers, all from data/
N = {k: v['value'] for k, v in json.loads((D / 'error_numbers.json').read_text()).items()}
C = json.loads((D / 'duplicate_rule_steps.json').read_text())     # written by the notebook on duplicate payments and romance scam series
T = json.loads((D / 'typing_mistakes.json').read_text())          # written by the notebook on typing mistakes

labels = N['labels_whole_file']
n_groups, n_copies, per_original = N['copies_before_july']
assert sum(per_original.values()) == n_groups and sum(int(k) * v for k, v in per_original.items()) == n_copies
copy_typical, copy_last, _ = N['copy_minutes']
copies_found, copies_labelled, copies_others = N['copies_july']
copies_arrive, _, _ = N['copies_as_payments_arrive']
copy_steps = [(found, marked) for _, found, marked in C['copy_steps']]
assert all(f == copies_found for f, _ in copy_steps) and copy_steps[2][1] == copies_found + copies_others
moves = [('Divided by 100', T['weights']['-2']), ('Multiplied by 10', T['weights']['1']), ('Multiplied by 100', T['weights']['2']),
         ('Multiplied by 1,000', T['weights']['3']), ('Multiplied by 10,000', T['weights']['4'])]
assert abs(sum(v for _, v in moves) - 1) < 0.001, 'the five moves do not carry all typing mistakes'
whole_typo, whole_ord, whole_pred = N['typing_whole_usd']; limit_found, limit_precision = N['typing_limit_1000']
assert (f'{100 * T["whole_typo"]:.1f}', f'{100 * T["whole_ord"]:.1f}', f'{100 * T["whole_pred"]:.1f}') == (f'{whole_typo}', f'{whole_ord}', f'{whole_pred}')
mark_1000 = next(m for m in T['marks'] if m[0] == '1,000 times')
assert (f'{100 * mark_1000[1]:.1f}', f'{100 * mark_1000[3]:.1f}') == (f'{limit_found}', f'{limit_precision}')
gap = 100 * T['gap']; typical_times = T['typical_times']


def share(hit, n):
    """A share in plain form: 0%, 0.07%, 21.7%, 100%."""
    if hit == 0: return '0%'
    if hit == n: return '100%'
    v = 100 * hit / n
    return f'{v:.2f}%' if v < 1 else f'{v:.1f}%'


def heading(p, x0, y0, w, title, note, lines=2):
    x = x0 + 20
    p.text(x, y0 + 31, title, 20, bold=True, fit=w - 40)
    p.para(x, y0 + 55, note, w - 40, 12, 16, max_lines=lines)
    return x


def caption(p, x0, y0, w, h, s):
    p.para(x0 + 20, y0 + h - 38, s, w - 40, 12, 16, max_lines=2)


def legend(p, x, y, items):
    for col, name in items:
        p.box(x, y - 9, 10, 10, col); x = p.text(x + 16, y, name, 12, INK) + 22


# ---------------------------------------------------------------- the two graphs
def steps_chart(p, x0, y0, w, h):
    """Duplicate payments in July: share of the marked payments that carry the label, as the parts of the rule are added."""
    x = heading(p, x0, y0, w, '01  The receiver and the time alone are not enough',
                'Share of the marked July payments that carry the duplicate label, as the parts of the rule are added.')
    names = ['A payment to the same receiver is repeated within two hours', '... with the same amount', '... and the same currency, route and duration (the recovered rule)']
    track = w - 40 - 250
    for i, (name, (found, marked)) in enumerate(zip(names, copy_steps)):
        y = y0 + 106 + i * 84
        p.text(x, y, name, 12.5, INK, True)
        length = max(track * found / marked, 2)
        p.box(x, y + 10, length, 18, RULES if i == 2 else OTHER, 3)
        end = p.text(x + length + 8, y + 24, f'{100 * found / marked:.1f}%', 13, INK, True)
        p.text(end + 8, y + 24, f'{found:,} of {marked:,} marked payments', 11.5, M)
    others = [marked - found for found, marked in copy_steps]
    caption(p, x0, y0, w, h, f'Every step finds all {copies_found} labelled July duplicates. Other payments marked: {others[0]:,}, then {others[1]}, then {others[2]}.')


def sizes_chart(p, x0, y0, w, h):
    """Size of the July typing mistakes in five ranges: actual against the mix of five moves learned before July. The five moves are listed beside the graph."""
    x = heading(p, x0, y0, w, '02  Five moves of the decimal point give the July sizes',
                f'Share of the {T["n_july"]} July typing mistakes by size, in times the expected amount, against the mix of moves worked out before July.')
    legend(p, x, y0 + 100, [(FILE, 'Actual'), (RULES, 'Recovered rule')])
    split = x0 + w - 262                                   # the graph on the left, the recovered rule as a small table on the right
    left, right, top, bottom = x + 34, split - 26, y0 + 122, y0 + h - 106
    ceiling = 40
    Y = lambda v: bottom - (bottom - top) * v / ceiling
    for v in (0, 10, 20, 30, 40):
        p.line(left, Y(v), right, Y(v)); p.text(left - 8, Y(v) + 4, f'{v}%', 11, M, anchor='end')
    names = ['Below 1/10', '1/10 to 10', '10 to 100', '100 to 1,000', 'Above 1,000']
    assert len(names) == len(T['bands']) == 5
    slot = (right - left) / 5; bar = 30
    for i, name in enumerate(names):
        cx = left + slot * (i + 0.5)
        for k, (col, v) in enumerate(((FILE, 100 * T['july'][i]), (RULES, 100 * T['predicted'][i]))):
            bx = cx - bar - 2 + k * (bar + 4)
            p.box(bx, Y(v), bar, bottom - Y(v), col, 2)
            p.text(bx + bar / 2, Y(v) - 5, f'{v:.1f}', 11, INK, True, 'middle')
        p.text(cx, bottom + 17, name, 11, M, anchor='middle')
    p.text((left + right) / 2, bottom + 34, 'Size of the mistake, in times the expected amount', 11, M, anchor='middle')
    tx, tr, hy = split, x0 + w - 20, y0 + 104
    p.text(tx, hy, 'THE RECOVERED RULE', 11, M, True); p.text(tr, hy, 'SHARE', 11, M, True, 'end')
    p.line(tx, hy + 9, tr, hy + 9)
    for i, (name, v) in enumerate(moves):
        y = hy + 32 + i * 29
        p.text(tx, y, name, 12.5, INK); p.text(tr, y, f'{100 * v:.1f}%', 12.5, INK, True, 'end')
        p.line(tx, y + 10, tr, y + 10)
    p.para(tx, hy + 32 + len(moves) * 29 + 4, 'Shares worked out before July. They are estimates: the amount that was meant is not in the file.', tr - tx, 11.5, 15, max_lines=3)
    caption(p, x0, y0, w, h, f'Largest difference between actual and recovered rule: {gap:.1f} percentage points.')


# ---------------------------------------------------------------- the dashboard page
def page(name, corner, title, subtitle, strip, band, headline, mini, cards, graphs, columns, foot):
    p = Page(name, 1600, 900, corner.title()); p.box(0, 0, 1600, 900, BG); p.box(0, 0, 12, 900, B)
    p.text(48, 37, 'UMDAC DATATHON 2026', 14, B, True); p.text(1552, 37, corner, 13, M, True, 'end')
    p.text(48, 87, title, 35, bold=True, fit=1504)
    p.text(48, 119, subtitle, 18, M, fit=1504)
    p.text(48, 149, strip, 11.5, M, True, fit=1504)

    p.box(48, 166, 1504, 82, BAND, 7)
    (h1, t1), (h2, t2) = band
    p.text(67, 189, h1, 12, B, True); p.para(67, 211, t1, 800, 13, 18, INK, max_lines=2)
    p.text(915, 189, h2, 12, B, True); p.para(915, 211, t2, 615, 13, 18, INK, max_lines=2)

    # the headline card: the number, and a few bars that show it
    p.box(48, 262, 742, 100, WHITE, 9)
    number, label, note = headline
    p.text(67, 302, number, 33, B, True); p.text(67, 328, label, 14, INK, True, fit=335); p.text(67, 347, note, 12, M, fit=335)
    value_room = max(width(t, 12.5, True) for _, _, t, _ in mini); name_room = max(width(n, 12, True) for n, _, _, _ in mini)
    bar_x = 67 + 335 + 12 + name_room + 10; track = 48 + 742 - 19 - value_room - 8 - bar_x
    assert track >= 120, 'no room for the bars of the headline card'
    p.line(bar_x, 270, bar_x, 354)
    pitch = 84 / len(mini); top = max(v for _, v, _, _ in mini)
    for i, (bar_name, value, shown, col) in enumerate(mini):
        y = 270 + pitch * (i + 0.5) - 6.5
        p.text(bar_x - 10, y + 11, bar_name, 12, INK, True, 'end')
        p.box(bar_x, y, max(track * value / top, 2), 13, col, 3)
        p.text(bar_x + max(track * value / top, 2) + 8, y + 11, shown, 12.5, INK, True)

    for x, (number, label, note) in zip((808, 1189), cards):
        p.box(x, 262, 363, 100, WHITE, 9)
        p.text(x + 19, 302, number, 33, INK, True, fit=325)
        p.text(x + 19, 328, label, 14, INK, True, fit=325)
        p.text(x + 19, 347, note, 12, M, fit=325)

    places = {3: ((48, 666, 1104), (600, 420, 448)), 2: ((48, 808), (742, 744))}[len(graphs)]      # x and width of the graph cards
    for (_, draw), x, w in zip(graphs, *places):
        p.box(x, 376, w, 384, WHITE, 9); draw(p, x, 376, w, 384)

    p.line(48, 776, 1552, 776)
    for x, (head, body) in zip((48, 568, 1084), columns):
        p.text(x, 800, head, 16, bold=True, fit=466)
        p.para(x, 820, body, 466, 12, 16, max_lines=2)
    p.line(48, 851, 1552, 851)
    p.text(48, 869, foot[0], 11, M, fit=1504)
    p.text(48, 887, foot[1], 11, M, fit=1504)
    p.save(1.5)
    for (graph_name, draw), w in zip(graphs, places[1]):
        q = Page(graph_name, w, 384, graph_name); q.box(0, 0, w, 384, WHITE); draw(q, 0, 0, w, 384); q.save(3)
    print(P / (name + '.png'))


SOURCE = 'Source: the provided file of 10,000,000 fictitious payments, 30 April to 31 July 2023.'
EXPECTED = 'Expected amount = the typical amount of payments without a label that have the same sender country and customer types.'

page('payment_errors_dashboard', 'ANOMALIES: PAYMENT ERRORS',
     'A payment error repeats a payment or moves its decimal point',
     'A duplicate is the same payment written again one to four times within two hours. A typing mistake multiplies the amount by 10, 100, 1,000 or 10,000, or divides it by 100.',
     f'WORKED OUT FROM PAYMENTS BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023  |  {labels["Duplicate payment"]} DUPLICATE PAYMENTS AND {labels["Typing mistake"]:,} TYPING MISTAKES WITH A LABEL',
     (('SUMMARY', 'A duplicate copies every field of an earlier payment: sender, receiver, amount, currency, route and duration. Only the time differs. '
                  'A typing mistake is an ordinary payment whose amount is moved by whole decimal places.'),
      ('SELECTION AND CUSTOMER RECALL', f'Duplicate/mistype selection is open. Customer recall ({N["customer_recall"]}): recall and reimbursement requested; '
                                          'no reason required.')),
     (f'{copies_found} of {copies_labelled}', 'July duplicate payments found', f'{copies_others} others marked. Bars: groups by number of copies.'),
     [(f'{k} cop{"y" if k == "1" else "ies"}', v, f'{v} groups', FILE) for k, v in per_original.items()],
     [(f'{copy_typical} minutes', 'typical copy after the original', f'Every copy within two hours. Last copy: {copy_last} minutes.'),
      (f'{typical_times:.0f} times', 'typical typing mistake against expected', 'An ordinary payment: 1.00 times its expected amount.')],
     [('graph_01_duplicate_rule_steps', steps_chart), ('graph_02_typing_mistake_sizes', sizes_chart)],
     [('Simpler explanations ruled out',
       f'Typing mistake always multiplied by 100: fits far worse than the five moves. '
       f'Second sign: {whole_typo}% of US dollar typing mistakes have no cents; ordinary payments {whole_ord}%.'),
      ('Check on July  |  Confidence: High, within each scope',
       f'Duplicates: {copies_found} of {copies_labelled} found, {copies_others} others marked. Typing mistakes: the mix learned before July gives '
       f'every July size range within {gap:.1f} percentage points.'),
      ('Limits and interpretation',
       f'Size alone finds {limit_found}% of July typing mistakes (above 1,000 times expected), and {limit_precision}% of those marked are mistakes. '
       'Interpretation: check a copy when it arrives.')],
     ('Marked = a rule says the payment is a duplicate. Original = the first payment of a group; copies = the later ones. ' + EXPECTED,
      f'Synthetic data; no anomaly label does not mean confirmed normal. As payments arrive, the original cannot be flagged: {copies_arrive} of {copies_labelled}. ' + SOURCE))

assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
