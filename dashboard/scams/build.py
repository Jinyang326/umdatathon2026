"""Rebuild the Scams dashboard from the aggregate files in data/. No raw payment data is read.

Same design as the Duration dashboard: page size, colours, type sizes, the band, the number cards, three graph cards, three short columns and the footer.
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
N = {k: v['value'] for k, v in json.loads((D / 'scam_numbers.json').read_text()).items()}
S = json.loads((D / 'romance_series.json').read_text())           # written by the notebook on duplicate payments and romance scam series
SENDERS = json.loads((D / 'senders_by_label.json').read_text())   # payments by label, kind of sender and period, counted over the whole file

labels = N['labels_whole_file']
SCAMS = ('Romance scam', 'CEO scam', 'Account replacement scam')
CODE = {'ROMANCE_SCAM': 'Romance scam', 'CEO_SCAM': 'CEO scam', 'ACCOUNT_REPLACEMENT_SCAM': 'Account replacement scam', 'DUPLICATE_PAYMENT': 'Duplicate payment',
        'FAT_FINGER_MISTAKE': 'Typing mistake', 'CUSTOMER_RECALL': 'Customer recall', '': 'No anomaly label'}
senders = {name: [0, 0] for name in CODE.values()}                 # name -> [sent by an individual, all], whole file
for code, business, july, n in SENDERS['sender_by_label']:
    senders[CODE[code]][1] += n
    if not business: senders[CODE[code]][0] += n
assert all(senders[k][1] == labels[k] for k in labels), 'the two notebooks count the labels differently'
assert sum(v[1] for v in senders.values()) == 10_000_000
n_scam = sum(labels[k] for k in SCAMS)

pool = N['pool_july']; pool_hit, pool_scams, pool_share = N['pool_scam_payments_july']
assert pool_scams == sum(n for name, n, _ in pool if name in SCAMS) and pool_hit == sum(h for name, _, h in pool if name in SCAMS)
assert f'{100 * pool_hit / pool_scams:.1f}' == f'{pool_share}'
no_label = next(r for r in pool if r[0] == 'No anomaly label'); no_label_share = 100 * no_label[2] / no_label[1]
pool_marked, pool_precision, scam_rate = N['pool_precision_july']
accounts_all, _, _, _, accounts_shared = N['pool_accounts_whole_file']
rom_july, ceo_july, role_exceptions = N['sender_exceptions_july']
series_found, series_labelled, series_others = N['series_july']
arrive_found, _, _ = N['series_as_payments_arrive']
against = {int(k): v for k, v in S['against_expected'].items()}
assert (f'{S["growth"]:.2f}', f'{against[1]:.2f}', f'{against[3]:.2f}', f'{against[8]:.1f}') == ('1.50', '0.44', '1.18', '8.0')
series_steps = [(found, marked) for _, found, marked in S['series_steps']]
assert all(f == series_found for f, _ in series_steps) and series_steps[2][1] == series_found + series_others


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


# ---------------------------------------------------------------- the three graphs
def receivers_chart(p, x0, y0, w, h):
    """July payments that go to an account which received scam money before July: by label, with the payments without a label as comparison."""
    x = heading(p, x0, y0, w, '01  Scam money goes to accounts used for scams before',
                f'Share of July payments that go to one of the {N["pool_accounts_before_july"]} accounts that received scam money before July.')
    name_room = max(width(r[0], 12, True) for r in pool); bar_x = x + name_room + 12
    track = x0 + w - 20 - bar_x - 150; top = max(100 * r[2] / r[1] for r in pool)
    p.line(bar_x, y0 + 80, bar_x, y0 + 165); p.line(bar_x, y0 + 198, bar_x, y0 + 311)      # the axis, in two parts around the heading of the comparison group
    y = y0 + 84
    for i, (name, n, hit) in enumerate(pool):
        if i == 3:
            p.line(x, y + 3, x0 + w - 20, y + 3); p.text(x, y + 19, 'OTHER LABELS AND PAYMENTS WITHOUT A LABEL, FOR COMPARISON', 10.5, M, True); y += 28
        col = FILE if name in SCAMS else OTHER
        p.text(bar_x - 12, y + 12, name, 12, INK, True, 'end')
        length = max(track * (100 * hit / n) / top, 2)
        p.box(bar_x, y, length, 15, col, 3)
        end = p.text(bar_x + length + 8, y + 12, share(hit, n), 12.5, INK, True)
        p.text(end + 8, y + 12, f'{hit:,} of {n:,}', 11.5, M)
        y += 30
    caption(p, x0, y0, w, h, f'Of the {pool_marked:,} July payments that go to such an account, {pool_precision}% are scam payments. Among all July payments {scam_rate}% are.')


def senders_chart(p, x0, y0, w, h):
    """Share of payments sent by an individual: the three scam types against payments without a label (whole file)."""
    x = heading(p, x0, y0, w, '02  Two scam types have a fixed sender', 'Share of payments sent by an individual (the rest are sent by a business). Whole file.')
    track = w - 40 - 150
    rows = [(name, FILE) for name in SCAMS] + [('No anomaly label', OTHER)]
    for i, (name, col) in enumerate(rows):
        y = y0 + 102 + i * 56
        hit, n = senders[name]
        p.text(x, y, name, 12.5, INK, True)
        length = max(track * hit / n, 2)
        p.box(x, y + 9, length, 15, col, 3)
        end = p.text(x + length + 8, y + 21, share(hit, n), 12.5, INK, True)
        p.text(end + 8, y + 21, f'{hit:,} of {n:,}', 11.5, M)
    caption(p, x0, y0, w, h, 'An account replacement scam has the same mix of senders as payments without a label.')


def series_chart(p, x0, y0, w, h):
    """Typical amount of each payment of a romance series against its expected amount (logarithmic axis), with the rule of 1.5 times."""
    x = heading(p, x0, y0, w, '03  Romance scams start small and grow',
                f'Typical amount of each payment in a series, in times the expected amount. {N["series_before_july"][0]} series before July.')
    legend(p, x, y0 + 100, [(FILE, 'Actual'), (RULES, 'Recovered rule: 1.5 times each payment')])
    left, right, top, bottom = x + 34, x0 + w - 34, y0 + 122, y0 + h - 104
    lo, hi = math.log2(0.25), math.log2(16)
    X = lambda k: left + (right - left) * (k - 1) / 7
    Y = lambda v: bottom - (bottom - top) * (math.log2(v) - lo) / (hi - lo)
    for v, name in ((0.25, '1/4'), (0.5, '1/2'), (1, '1'), (2, '2'), (4, '4'), (8, '8'), (16, '16')):
        p.line(left, Y(v), right, Y(v)); p.text(left - 8, Y(v) + 4, name, 11, M, anchor='end')
    p.line(left, Y(1), right, Y(1), M, 1.2, [4, 3])
    p.text(right, Y(1) + 15, '1 = an ordinary payment', 11, M, anchor='end')
    p.poly([(X(k), Y(against[1] * 1.5 ** (k - 1))) for k in range(1, 9)], RULES, 2.5)
    for k in range(1, 9):
        p.dot(X(k), Y(against[k]), 5, FILE); p.text(X(k), bottom + 18, str(k), 11, M, anchor='middle')
    p.text(X(1) + 9, Y(against[1]) + 16, f'{against[1]:.2f}', 12.5, INK, True)
    p.text(X(3), Y(against[3]) - 12, f'{against[3]:.2f}', 12.5, INK, True, 'middle')
    p.text(X(8) - 10, Y(against[8]) - 8, f'{against[8]:.1f} times', 12.5, INK, True, 'end')
    p.text((left + right) / 2, bottom + 34, 'Payment number in the series', 11, M, anchor='middle')
    caption(p, x0, y0, w, h, f'A series has 2 to 8 payments to a new receiver, typically {N["series_gap_minutes"][0]} minutes apart. Expected amount: see the note below.')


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

    for (_, draw), x, w in zip(graphs, (48, 666, 1104), (600, 420, 448)):
        p.box(x, 376, w, 384, WHITE, 9); draw(p, x, 376, w, 384)

    p.line(48, 776, 1552, 776)
    for x, (head, body) in zip((48, 568, 1084), columns):
        p.text(x, 800, head, 16, bold=True, fit=466)
        p.para(x, 820, body, 466, 12, 16, max_lines=2)
    p.line(48, 851, 1552, 851)
    p.text(48, 869, foot[0], 11, M, fit=1504)
    p.text(48, 887, foot[1], 11, M, fit=1504)
    p.save(1.5)
    for (graph_name, draw), w in zip(graphs, (600, 420, 448)):
        q = Page(graph_name, w, 384, graph_name); q.box(0, 0, w, 384, WHITE); draw(q, 0, 0, w, 384); q.save(3)
    print(P / (name + '.png'))


SOURCE = 'Source: the provided file of 10,000,000 fictitious payments, 30 April to 31 July 2023.'
EXPECTED = 'Expected amount = the typical amount of payments without a label that have the same sender country and customer types.'

page('scams_dashboard', 'ANOMALIES: SCAMS',
     'Scams leave marks in who sends, who receives and how the payments follow',
     'A romance scam is always sent by an individual and a CEO scam by a business. All three scam types pay into one shared group of receiver accounts.',
     f'WORKED OUT FROM PAYMENTS BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023  |  {n_scam:,} PAYMENTS WITH A SCAM LABEL, {pool_scams:,} OF THEM IN JULY',
     (('SUMMARY', 'Two of the three scam types have a fixed kind of sender, and all three pay into the same receiver accounts again and again. '
                  'A romance scam is also a series: 2 to 8 payments to a new receiver, minutes apart, each about 1.5 times the one before.'),
      ('WHAT IS STILL OPEN', 'How the victim of a scam is chosen. A CEO scam and an account replacement scam are single payments: '
                             'apart from the receiver account, we found no mark that sets them apart.')),
     (f'{pool_share}%', 'of July scam payments go to a listed account', 'Listed = received scam money before July.'),
     [('Scam payments', pool_share, f'{pool_share}%', FILE), ('No anomaly label', no_label_share, f'{no_label_share:.2f}%', OTHER)],
     [(f'{series_found} of {series_labelled}', 'July romance scam payments found', f'Whole series known. As payments arrive: {arrive_found} of {series_labelled}.'),
      (f'{role_exceptions} exceptions', 'in who sends a romance or CEO scam', f'{labels["Romance scam"]:,} individuals and {labels["CEO scam"]} businesses, whole file.')],
     [('graph_01_receiver_accounts', receivers_chart), ('graph_02_who_sends', senders_chart), ('graph_03_romance_series', series_chart)],
     [('Simpler explanations ruled out',
       f'Separate receiver accounts for each scam type: no, {accounts_shared} of {accounts_all:,} serve two or three types. '
       f'An individual paying a receiver twice in two hours: {share(*series_steps[0])} are romance scams.'),
      ('Check on July  |  Confidence: High, within each scope',
       f'Senders: {role_exceptions} exceptions in {rom_july + ceo_july:,} July payments. Listed accounts: {pool_share}% of July scam payments. '
       f'Romance series: {series_found} of {series_labelled} found, {series_others} other payments marked.'),
      ('Limits and interpretation',
       f'The kind of sender alone finds no scam. The list misses {100 - pool_share:.1f}% of July scam payments. '
       'Interpretation: keep one list of receiver accounts for all scam types.')],
     ('Scam payment = a payment labelled romance scam, CEO scam or account replacement scam. Listed account = a receiver account that received a scam payment before 1 July 2023. ' + EXPECTED,
      'Synthetic data; no anomaly label does not mean confirmed normal. In the file a romance series is over within about an hour, which real cases are not. ' + SOURCE))

assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
