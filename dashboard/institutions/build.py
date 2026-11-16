"""Rebuild the Institutions dashboard from the aggregate files in data/. No raw payment data is read.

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
N = {k: v['value'] for k, v in json.loads((D / 'institution_numbers.json').read_text()).items()}     # numbers of the notebook on the missing customer bank, each with its sentence
import csv
L = {r['metric']: r for r in csv.DictReader((D / 'results_ledger_institutions.csv').open())}          # the two rows of the results table of the final notebook
july_s, july_r = 100 * float(L['Sender-bank omission share']['value']), 100 * float(L['Receiver-bank omission share']['value'])
before_s, before_r = 100 * float(L['Sender-bank omission share']['baseline']), 100 * float(L['Receiver-bank omission share']['baseline'])
n_july = int(L['Sender-bank omission share']['denominator'])
assert [round(july_s, 2), round(july_r, 2)] == N['july_missing_percent_sender_receiver'], 'the notebook and the results table disagree on July'
assert [round(before_s, 2), round(before_r, 2)] == N['missing_percent_sender_receiver'], 'the notebook and the results table disagree on the share before July'
both, independent = N['both_missing_percent_actual_and_if_independent']
labels = N['labels']; scam = [r for r in labels if 'scam' in r[0].lower()]
n_scam = sum(r[1] for r in scam); assert sum(r[3] for r in scam) == 0 and n_scam == 4070
plain = labels[0]; assert plain[0] == 'No anomaly label' and plain[1] == N['payments_without_label']
banks, corr = N['banks_compared_and_correlation']; spread = N['spread_between_sender_banks']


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



LIGHT = '#8DB8FF'                      # the second actual series (the receiver's end)


def paired_rows(p, x, top, pitch, rows, label_w, right, ceiling, ticks, rule=None, zero_note=None):
    """Rows with two bars each (sender's end, receiver's end) on a shared scale in percent. rows: (name, sender value, receiver value, note for a zero)."""
    left = x + label_w; X = lambda v: left + (right - left) * v / ceiling
    bottom = top + pitch * len(rows)
    for v in ticks:
        p.line(X(v), top - 4, X(v), bottom); p.text(X(v), bottom + 14, f'{v}%', 11, M, anchor='middle')
    if rule is not None:
        p.line(X(rule), top - 4, X(rule), bottom, RULES, 1.6, [5, 4])
    for i, (name, a, b, zero) in enumerate(rows):
        y = top + pitch * i + pitch / 2
        p.text(x, y + 4, name, 12, INK, True, fit=label_w - 8)
        for k, (v, col) in enumerate(((a, FILE), (b, LIGHT))):
            by = y - 10 + k * 11
            if v == 0:
                p.box(left, by, 2.5, 9, RULES); p.text(left + 8, by + 8.5, zero[k], 10.5, RULES, True)
            else:
                p.box(left, by, X(v) - left, 9, col, 2); p.text(max(X(v), X(rule) if rule is not None else 0) + 6, by + 8.5, f'{v:.2f}%', 10.5, INK)
    return bottom


# ---------------------------------------------------------------- the two graphs
def groups_chart(p, x0, y0, w, h):
    """Share of payments whose customer bank is missing from the route, for every pair of customer types and every payment type."""
    x = heading(p, x0, y0, w, '01  Every kind of payment misses its bank equally often',
                'Share of payments whose customer bank is missing from the route, by customer types and by payment type. Whole file.', lines=1)
    legend(p, x, y0 + 96, [(FILE, "Sender's bank missing"), (LIGHT, "Receiver's bank missing"), (RULES, 'Recovered rule: about 1 in 20')])
    rows = [(name, a, b, None) for name, _, a, b in N['groups']]
    paired_rows(p, x, y0 + 116, 28, rows, 168, x0 + w - 20 - 58, 6, (0, 2, 4, 6), rule=N['missing_percent_sender_receiver'][0])
    caption(p, x0, y0, w, h, f"Banks differ no more than random variation gives: among {spread['banks']:,} sender banks the spread of the share is "
                             f"{spread['actual_percent']:.2f}%, and one equal share for all banks would also give {spread['by_chance_percent']:.2f}%.")


def labels_chart(p, x0, y0, w, h):
    """The same share for payments with an anomaly label: the three scam labels never miss the receiver's bank."""
    x = heading(p, x0, y0, w, "02  A scam payment always reaches the receiver's bank",
                'The same share for payments with an anomaly label, against payments without one. Whole file.', lines=1)
    legend(p, x, y0 + 96, [(FILE, "Sender's bank missing"), (LIGHT, "Receiver's bank missing"), (RULES, 'Never missing')])
    rows = [(name, 100 * s / n, 100 * r / n, (f'0 of {n:,}', f'0 of {n:,}')) for name, n, s, r in labels]
    paired_rows(p, x, y0 + 116, 28, rows, 168, x0 + w - 20 - 58, 7, (0, 2, 4, 6))
    caption(p, x0, y0, w, h, f"Receiver's bank missing: 0 of {n_scam:,} scam payments; at the ordinary share about {round(n_scam * plain[3] / plain[1]):,} would be expected. "
                             'Typing mistakes, duplicates and recalls miss a bank about as often as ordinary payments.')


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

page('institutions_dashboard', 'INSTITUTIONS',
     "At each end, the customer's own bank is missing from one route in twenty",
     'The share is the same for every bank, country, payment type and customer type, and the two ends are independent. Scam payments are the exception.',
     'SHARE WORKED OUT FROM PAYMENTS BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023  |  PAYMENTS WITHOUT AN ANOMALY LABEL',
     (('SUMMARY', "Every payment names the sender's bank and the receiver's bank. In about 5% of payments at each end, the route starts or ends at another bank. "
                  'No property of the payment that we tested changes how often this happens.'),
      ('WHAT IS STILL OPEN', f"Why a route leaves the customer's bank out, and which bank takes its place. When the sender's bank is missing, the route starts "
                             f"in another country in {N['route_starts_in_another_country_percent']}% of payments.")),
     ('1 in 20', "routes miss the customer's bank, at each end", 'Bars: share before July and in July.'),
     [('Sender, before July', before_s, f'{before_s:.2f}%', FILE), ('Sender, July', july_s, f'{july_s:.2f}%', FILE),
      ('Receiver, before July', before_r, f'{before_r:.2f}%', LIGHT), ('Receiver, July', july_r, f'{july_r:.2f}%', LIGHT)],
     [(f'{both}%', 'of payments miss both banks', f'If the two ends are independent: {independent}%.'),
      (f'0 of {n_scam:,}', "scam payments miss the receiver's bank", f'Payments without a label: {100 * plain[3] / plain[1]:.2f}%.')],
     [('graph_01_every_kind_of_payment', groups_chart), ('graph_02_anomaly_labels', labels_chart)],
     [('Simpler explanations ruled out',
       f"A bank's own habit: its shares before July and in July are unrelated (correlation {corr}). "
       f"A change of bank: all {N['sender_accounts_with_one_bank']:,} sender accounts keep one bank."),
      ('Check on July  |  Confidence: High',
       f'Before July: {before_s:.2f}% (sender) and {before_r:.2f}% (receiver). In July: {july_s:.2f}% and {july_r:.2f}%. '
       f"Both ends in July: {N['july_both_missing_percent']}%. No July scam payment misses the receiver's bank."),
      ('Limits and interpretation',
       "The rule gives how often a bank is left out, not which payment or why. Interpretation: a missing bank is no warning sign; "
       "a missing receiver's bank points away from a scam.")],
     ("Missing = the sender's bank is not the first bank of the route, or the receiver's bank is not the last bank. Spread = how far the shares of single banks lie apart (standard deviation). "
      'Correlation: 0 = no link, 1 = perfect.',
      'Synthetic data; no anomaly label does not mean confirmed normal. Scam payments = the three scam labels (romance, CEO, account replacement). ' + SOURCE))

assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
