"""Rebuild the Currency dashboard from the aggregate files in data/. No raw payment data is read.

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
N = {k: v['value'] for k, v in json.loads((D / 'currency_numbers.json').read_text()).items()}        # numbers of the two currency notebooks, each with its sentence
import csv
L = {r['metric']: r for r in csv.DictReader((D / 'results_ledger_currency.csv').open())}              # the two rows of the results table of the final notebook
conv = L['Conversion-count accuracy']; first = L['First-bank currency accuracy']
conv_right, conv_all, conv_guess = int(float(conv['numerator'])), int(conv['denominator']), 100 * float(conv['baseline'])
july_home = 100 * float(first['value'])
assert round(july_home, 1) == N['july_home_currency_percent'], 'the notebook and the results table disagree on the July share'
none, one_conv, more = N['conversions_none_one_more_percent']
always, never, sometimes = N['country_pairs_always_never_sometimes']
countries, currencies = N['countries_and_home_currencies']
explanations = N['simpler_explanations_right_percent']; shares = N['currency_of_payment_percent']
assert abs(sum(v for _, v in shares) - 100) < 0.11 and explanations[-1][1] == max(v for _, v in explanations)
missing = N['sender_bank_missing']; low_c, high_c, n_c = N['other_currency_by_country_percent']; low_t, high_t = N['other_currency_by_customer_types_percent']
habit_countries, habit_corr = N['july_country_habit']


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
def bars(p, x, top, pitch, rows, label_w, right, ceiling, rule_row):
    """One bar per row on a scale in percent; the row of the recovered rule is orange."""
    left = x + label_w; X = lambda v: left + (right - left) * v / ceiling
    for i, (name, v, shown) in enumerate(rows):
        y = top + pitch * i + pitch / 2
        p.text(x, y + 4.5, name, 12.5, INK, i == rule_row, fit=label_w - 8)
        p.box(left, y - 9, max(X(v) - left, 2), 18, RULES if i == rule_row else OTHER, 3)
        p.text(max(X(v), left + 2) + 8, y + 4.5, shown, 12.5, INK, True)


def explanations_chart(p, x0, y0, w, h):
    """Payments with three banks or more: share for which each explanation gives the recorded number of conversions."""
    x = heading(p, x0, y0, w, '01  Only currency borders give the recorded conversions',
                f"Share of the {N['payments_three_banks_or_more']:,} payments with three banks or more for which an explanation gives the recorded number of conversions. Whole file.")
    legend(p, x, y0 + 104, [(RULES, 'Recovered rule'), (OTHER, 'Simpler explanations')])
    rows = [(name, v, f'{v:.4f}%' if v > 99.9 else f'{v:.1f}%') for name, v in explanations]
    bars(p, x, y0 + 126, 46, rows, 318, x0 + w - 20 - 76, 100, len(rows) - 1)
    caption(p, x0, y0, w, h, f'Zone = countries whose two-bank payments are never converted between each other ({always:,} pairs of countries are always converted, {never} never, {sometimes} only sometimes). '
                             'With the home currency of a country as its zone, the rule is right for every payment.')


def currency_chart(p, x0, y0, w, h):
    """Which currency a payment is in, against the home currency of the country of the first bank on its route."""
    x = heading(p, x0, y0, w, "02  The first bank's home currency, then euro and US dollars",
                'Share of payments without a label by the currency they are in. Whole file.', lines=1)
    legend(p, x, y0 + 104, [(RULES, 'Recovered rule'), (OTHER, 'Payments in another currency')])
    bars(p, x, y0 + 126, 37, [(name, v, f'{v:.1f}%') for name, v in shares], 300, x0 + w - 20 - 60, 100, 0)
    caption(p, x0, y0, w, h, f'The share of other currencies is {low_t}% to {high_t}% for every pair of customer types, but {low_c}% to {high_c}% by country ({n_c} countries). '
                             f'A country keeps its share in July (correlation {habit_corr}, {habit_countries} countries).')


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

page('currency_dashboard', 'CURRENCY',
     'The route decides the conversions and the currency of a payment',
     "One conversion is counted each time the route enters a country with another home currency. The payment is in the home currency of the first bank's country.",
     'CURRENCY ZONES AND HOME CURRENCIES WORKED OUT FROM PAYMENTS BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023',
     (('SUMMARY', f'Every country has one home currency ({currencies} currencies for {countries} countries). Following the route from bank to bank, each change of home currency '
                  'is one conversion. Nothing else on the payment is needed, not even its own currency.'),
      ('WHAT IS STILL OPEN', f"Why {100 - shares[0][1]:.1f}% of payments are in a currency other than the home currency of the first bank's country, and which payments these are. "
                             'Each country has its own share.')),
     (f'{N["right_with_home_currencies"][0] // 1_000_000} million', 'of 10 million payments: conversions right', 'Whole file. Bars: share of payments by conversions.'),
     [('None', none, f'{none}%', FILE), ('One', one_conv, f'{one_conv}%', FILE), ('Two or more', more, f'{more}%', FILE)],
     [(f'{shares[0][1]}%', "in the home currency of the first bank", f'July: {july_home:.1f}%, with currencies learned before July.'),
      (f'{missing["first_bank_percent"]}%  |  {missing["sender_bank_percent"]}%', "first bank's currency  |  sender's bank's", f'{missing["payments"]:,} payments whose route misses the sender\'s bank.')],
     [('graph_01_explanations_for_conversions', explanations_chart), ('graph_02_currency_of_a_payment', currency_chart)],
     [('Simpler explanations ruled out',
       f"The payment's own currency: a pair of countries is converted always or never, whatever the currency. "
       f"The sender's bank sets the currency: {missing['sender_bank_percent']}% when the route misses it."),
      ('Check on July  |  Confidence: High',
       f'Learned before July: conversions right for {conv_right:,} of {conv_all:,} July payments (from the route length alone: {conv_guess:.1f}%); '
       f'currency right for {july_home:.1f}%.'),
      ('Limits and interpretation',
       'Home currencies are worked out from the payments, not given. Which payment uses another currency is open. '
       'Interpretation: conversions follow the route.')],
     (f"Home currency of a country = the most frequent currency of payments whose route starts there (at least {N['home_currency_least_share_percent']}% in every country). "
      'First bank = the first bank on the route. Conversion = the number recorded on the payment.',
      'Synthetic data; no anomaly label does not mean confirmed normal. Graph 01 and the first card use all payments; graph 02 and the other cards use payments without an anomaly label. ' + SOURCE))

assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
