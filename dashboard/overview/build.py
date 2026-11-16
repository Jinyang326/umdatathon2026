"""Rebuild the Overview dashboard from data/results_ledger.csv, the results table of the final notebook. No raw payment data is read.

Same design as the Duration dashboard: page size, colours, type sizes, the band, the number cards, three short columns and the footer.
Needs reportlab and pypdfium2. Uses Arial when it is installed (macOS); otherwise Liberation Sans, which has the same letter widths."""
from pathlib import Path
import csv, json, html, math, zipfile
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
B = '#0866FF'; O = '#E77C08'; INK = '#10243E'; M = '#526681'; BG = '#F1F6FC'; GRID = '#DCE6F2'; BAND = '#E4EEFD'; WHITE = '#FFFFFF'


def width(s, size, is_bold=False):
    return pdfmetrics.stringWidth(s, 'Arial-Bold' if is_bold else 'Arial', size)


class Page:
    """One page, drawn twice: as a PDF and as an SVG with the same coordinates (y runs downwards)."""

    def __init__(self, name, w, h):
        self.name = name; self.w = w; self.h = h
        self.c = canvas.Canvas(str(P / (name + '.pdf')), pagesize=(w, h))
        self.c.setTitle('Overview'); self.c.setAuthor('UMDAC Datathon 2026 team')
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']

    def box(self, x, y, w, h, col, r=0):
        self.c.setFillColor(col); self.c.roundRect(x, self.h - y - h, w, h, r, stroke=0, fill=1)
        self.svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{col}"/>')

    def text(self, x, y, s, size=16, col=INK, bold=False, anchor='start', fit=None):
        if fit is not None:
            assert width(s, size, bold) <= fit, f'text is {width(s, size, bold):.0f} wide, room is {fit:.0f}: {s}'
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
        assert max_lines is None or n <= max_lines, f'{n} lines, room for {max_lines}: {s}'
        return y

    def save(self, scale=2):
        self.c.showPage(); self.c.save()
        (P / (self.name + '.svg')).write_text('\n'.join(self.svg + ['</svg>']), encoding='utf-8')
        doc = pypdfium2.PdfDocument(P / (self.name + '.pdf')); assert len(doc) == 1
        doc[0].render(scale=scale).to_pil().save(P / (self.name + '.png'))


# ---------------------------------------------------------------- numbers, all from data/results_ledger.csv
def ledger():
    with (D / 'results_ledger.csv').open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


L = ledger()


def row(group, metric):
    found = [r for r in L if r['group'] == group and r['metric'] == metric]
    assert len(found) == 1, (group, metric)
    return found[0]


num = lambda r, k='value': float(r[k])
pct = lambda v, digits=1: f'{100 * v:.{digits}f}%'
TOTAL_PAYMENTS = 10_000_000            # payments in the provided file (final notebook, section 1)

banks, flag, ptype = row('Routing', 'Route bank count'), row('Routing', 'Continuity flag'), row('Routing', 'Type accuracy on covered records')
conv, cur = row('Currency', 'Conversion-count accuracy'), row('Currency', 'First-bank currency accuracy')
miss_s, miss_r = row('Institutions', 'Sender-bank omission share'), row('Institutions', 'Receiver-bank omission share')
dur, dur30 = row('Duration', 'R²'), row('Duration', 'Within 30 seconds')
amt = row('Amounts', 'Log-amount R²')
day, hour = row('Time', 'Within-week daily-count R²'), row('Time', 'Country hourly-profile R²')
acc_type, acc_country = row('Parties', 'Account type'), row('Parties', 'Account observable country')
details = [r for r in L if r['group'] == 'Party details']
romance, copies = row('Anomalies', 'Romance series: batch label recall'), row('Anomalies', 'Duplicate groups: batch label recall')
pool = row('Anomalies', 'Prior scam-receiver pool recall')          # July scam payments whose receiver is on the list learned before July
found, clean = row('Anomalies', 'Combined retrospective label recall'), row('Anomalies', 'Unlabelled payments left unmarked')

n_july = int(banks['denominator']); n_unlabelled = int(clean['denominator']); n_labelled = int(found['denominator'])
assert n_july == n_unlabelled + n_labelled
assert num(banks) == num(flag) == num(ptype) == 1.0 and int(float(banks['numerator'])) == n_july
assert int(float(conv['errors'])) == n_july - int(float(conv['numerator']))
assert num(acc_type) == num(acc_country) == 1.0 and len(details) == 6 and all(num(r) == 1.0 for r in details)
assert num(romance) == num(copies) == 1.0
type_share = num(ptype, 'coverage')                         # payments for which the rule names a type
from_route = [num(banks), num(flag), type_share, num(conv), num(cur)]      # the five columns that follow from the route

# ---------------------------------------------------------------- the words on the page
TITLE = 'From the route and the accounts, the recovered rules rebuild most of a July payment'
SUBTITLE = 'Five columns follow from the route, the duration is almost fully explained, and the amount and the anomaly labels are only partly explained.'
STRIP = 'RULES LEARNED BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023  |  ROUTE AND ACCOUNTS TAKEN AS RECORDED'
SUMMARY = ('We use ten overlapping business topics. With the July route and accounts supplied, the rules reconstruct five columns, '
           'most duration variation and timing shapes. Amount values and anomaly labels remain partly explained.')
STILL_OPEN = ('Who pays whom. Whether a new pair of end banks is Covered or Indirect. The random part of the amount. Anomalies that are a single payment.')
CARDS = [('10 groups', 'chosen, overlapping business topics',
          'Routing, institutions, currency, duration, amounts, time, parties, party details, scams and payment errors.'),
         (f'{n_july:,}', 'July payments used as the check',
          f'The rules are learned only from the {TOTAL_PAYMENTS - n_july:,} payments before July.'),
         ('5 columns', 'follow from the route',
          f'Number of banks, gap flag, payment type, conversions and currency: right for {pct(min(from_route))} to {pct(max(from_route), 0)} of July payments.')]

RIGHT, EXPLAINED, FOUND = B, O, M          # the three kinds of score and their colours
# group, what the rule says, kind of score, score, simpler guess (or None), words after the number, comparison and scope
ROWS = [('Routing', 'Number of banks, gap flag and payment type follow from the route.', RIGHT, num(banks), None, 'right',
         f'Payment type: where the pair of end banks was seen before July ({pct(type_share)}).'),
        ('Institutions', "The customer's bank is missing from the route in about 5% of payments, at each end.", None, None, None,
         f'{pct(num(miss_s), 2)} and {pct(num(miss_r), 2)} in July',
         f"Before July: {pct(num(miss_s, 'baseline'), 2)} and {pct(num(miss_r, 'baseline'), 2)}. Which payments miss a bank is open."),
        ('Currency', "Conversions = currency borders crossed on the route. Currency = first bank's country.", RIGHT, num(conv), num(conv, 'baseline'), 'right',
         f"All but {int(float(conv['errors']))} payments. Guess from route length: {pct(num(conv, 'baseline'))}. Currency: {pct(num(cur))} right."),
        ('Duration', 'A payment takes about as long as the times of its banks added together.', EXPLAINED, num(dur), num(dur, 'baseline'), 'explained',
         f"Number of banks alone: {pct(num(dur, 'baseline'))}. {pct(num(dur30))} of durations within 30 seconds."),
        ('Amounts', 'Customer types, sender country and sender bank set the typical amount.', EXPLAINED, num(amt), num(amt, 'baseline'), 'explained',
         f"Customer types alone: {pct(num(amt, 'baseline'))}. The remaining variation is not explained."),
        ('Time', 'A fixed weekday shape, and one daily curve moved by whole hours for each country.', EXPLAINED, num(hour), num(hour, 'baseline'), 'explained',
         f"One curve for all countries: {pct(num(hour, 'baseline'))}. The total of each week is not explained."),
        ('Parties', 'An account keeps its customer type and its country.', RIGHT, num(acc_type), None, 'right',
         f"Accounts seen before July: {pct(num(acc_type, 'coverage'))} of July records (type), {pct(num(acc_country, 'coverage'))} (country)."),
        ('Party details', 'Account pattern, IBAN length, city length and sender country match the tagged details.', RIGHT, 1.0, None, 'right',
         'Whole file, where the tags state them. Free text is not re-created.'),
        ('Scams', 'A receiver account from the list of earlier scam receivers marks a scam payment.', FOUND, num(pool), None, 'found',
         f"Romance series: {int(float(romance['numerator']))} of {int(romance['denominator'])}. All labels together: {pct(num(found))} found."),
        ('Payment errors', 'A duplicate copies a payment within two hours. A typing mistake moves the decimal point.', FOUND, num(copies), None, 'found',
         f"{int(float(copies['numerator']))} of {int(copies['denominator'])} July duplicates. Payments without a label left unmarked: {pct(num(clean), 2)}.")]
COLUMNS = [('How to read the scores',
            'Three kinds, not added into one number: payments with the right value, differences between payments explained, labelled payments found.'),
           ('Check on July  |  Confidence: High, within each scope',
            'Rules are learned before 1 July 2023 and checked on July. Each check takes the recorded route and accounts of a payment as given.'),
           ('Limits',
            'Synthetic data. July was seen while the rules were being found, so it checks stability and is not a blind test. No anomaly label does not mean confirmed normal.')]
FOOT_1 = (f'Scores from the {n_july:,} July payments: {n_unlabelled:,} without an anomaly label and {n_labelled:,} with one. Amount differences are measured on a logarithmic scale. '
          'Party details are checked on the whole file.')
FOOT_2 = 'Source: the provided file of 10,000,000 fictitious payments, 30 April to 31 July 2023.'


# ---------------------------------------------------------------- the table of the ten groups
def groups_table(p, x0, y0, w, h):
    x = x0 + 20
    p.text(x, y0 + 31, '01  What the rules give for a July payment, group by group', 20, bold=True, fit=w - 40)
    # legend: the three kinds of score, and the mark of a simpler guess
    lx = x; ly = y0 + 58
    for col, name in ((RIGHT, 'Payments where the rule gives the recorded value'), (EXPLAINED, 'Differences between payments explained'), (FOUND, 'Labelled payments found')):
        p.box(lx, ly - 9, 10, 10, col); lx = p.text(lx + 16, ly, name, 12, INK) + 26
    p.box(lx + 3, ly - 12, 2.5, 16, INK); lx = p.text(lx + 14, ly, 'A simpler guess, where one was tested', 12, INK)
    assert lx <= x0 + w - 20, 'the legend does not fit'
    gx, rx, tx, track, dx = x, x + 138, x + 650, 230, x + 1006        # group, rule, bar track, its length, comparison
    vx = tx + track + 12                                                # the number after the bar
    hy = y0 + 88
    for hx, name in ((gx, 'GROUP'), (rx, 'WHAT THE RULE SAYS'), (tx, 'RESULT'), (dx, 'COMPARED WITH, AND SCOPE')):
        p.text(hx, hy, name, 11, M, True)
    p.line(x, hy + 9, x0 + w - 20, hy + 9)
    pitch = (h - 110 - 12) / len(ROWS)
    for i, (group, says, col, score, guess, word, scope) in enumerate(ROWS):
        y = y0 + 110 + pitch * i + pitch / 2 + 4
        p.text(gx, y, group, 13, INK, True, fit=rx - gx - 8)
        p.text(rx, y, says, 12.5, INK, fit=tx - rx - 14)
        if col is None:
            p.text(tx, y, word, 13, INK, True, fit=dx - tx - 14)
        else:
            p.box(tx, y - 11, track, 14, GRID, 3)
            p.box(tx, y - 11, max(track * score, 2), 14, col, 3)
            if guess is not None: p.box(tx + track * guess - 1.25, y - 14, 2.5, 20, INK)
            shown = pct(score) if score < 0.9995 or score == 1.0 else '100.0%'
            p.text(vx, y, f"{shown.replace('100.0%', '100%') if score == 1.0 else shown} {word}", 13, INK, True, fit=dx - vx - 10)
        p.text(dx, y, scope, 12, M, fit=x0 + w - 20 - dx)
        if i < len(ROWS) - 1: p.line(x, y + pitch / 2 - 4, x0 + w - 20, y + pitch / 2 - 4)


# ---------------------------------------------------------------- the dashboard page
p = Page('overview_dashboard', 1600, 900); p.box(0, 0, 1600, 900, BG); p.box(0, 0, 12, 900, B)
p.text(48, 37, 'UMDAC DATATHON 2026', 14, B, True); p.text(1552, 37, 'OVERVIEW', 13, M, True, 'end')
p.text(48, 87, TITLE, 35, bold=True, fit=1504)
p.text(48, 119, SUBTITLE, 18, M, fit=1504)
p.text(48, 149, STRIP, 11.5, M, True)

p.box(48, 166, 1504, 82, BAND, 7)
p.text(67, 189, 'SUMMARY', 12, B, True)
p.para(67, 211, SUMMARY, 800, 13, 18, INK, max_lines=2)
p.text(915, 189, 'WHAT IS STILL OPEN', 12, B, True)
p.para(915, 211, STILL_OPEN, 615, 13, 18, INK, max_lines=2)

card_w = (1504 - 2 * 18) / 3
for i, (number, label, note) in enumerate(CARDS):
    x = 48 + i * (card_w + 18); p.box(x, 262, card_w, 108, WHITE, 9)
    p.text(x + 19, 302, number, 33, B if i == 2 else INK, True, fit=card_w - 38)
    p.text(x + 19, 328, label, 14, INK, True, fit=card_w - 38)
    p.para(x + 19, 347, note, card_w - 38, 12, 15, max_lines=2)

p.box(48, 384, 1504, 380, WHITE, 9); groups_table(p, 48, 384, 1504, 380)

p.line(48, 778, 1552, 778)
for x, (heading, body) in zip((48, 568, 1084), COLUMNS):
    p.text(x, 801, heading, 16, bold=True, fit=500)
    p.para(x, 820, body, 466, 12, 16, max_lines=2)
p.line(48, 851, 1552, 851)
p.text(48, 869, FOOT_1, 11, M, fit=1504)
p.text(48, 887, FOOT_2, 11, M, fit=1504)
p.save(1.5)
print(P / 'overview_dashboard.png')
