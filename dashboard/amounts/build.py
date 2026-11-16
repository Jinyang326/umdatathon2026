"""Rebuild the Amounts dashboard from the aggregate files in data/. No raw payment data is read.

Same design as the Duration dashboard: page size, colours, type sizes, the band, the number cards, three graph cards, three short columns and the footer.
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
B = '#0866FF'; O = '#E77C08'; INK = '#10243E'; M = '#526681'; BG = '#F1F6FC'; GRID = '#DCE6F2'; BAND = '#E4EEFD'; WHITE = '#FFFFFF'; SOFT = '#9FB0C6'


def width(s, size, is_bold=False):
    return pdfmetrics.stringWidth(s, 'Arial-Bold' if is_bold else 'Arial', size)


PROBLEMS = []                         # every text that does not fit its room; the build fails at the end if there is one


class Page:
    """One page, drawn twice: as a PDF and as an SVG with the same coordinates (y runs downwards)."""

    def __init__(self, name, w, h):
        self.name = name; self.w = w; self.h = h
        self.c = canvas.Canvas(str(P / (name + '.pdf')), pagesize=(w, h))
        self.c.setTitle('Amounts'); self.c.setAuthor('UMDAC Datathon 2026 team')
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
def rows(name):
    with (D / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


FILE, RULES = B, O                    # blue: actual (the provided file); orange: built from the recovered rules
N = {k: v['value'] for k, v in json.loads((D / 'amount_rule_numbers.json').read_text()).items()}
groups = rows('amount_groups.csv')
types = [r for r in groups if r['family'] == 'Customer types']
cells = [r for r in groups if r['family'] == 'Country and types']
assert len(types) == 4 and len(cells) > 100
TYPE_NAMES = {'Sender individual; receiver individual': 'Individual to individual', 'Sender individual; receiver business': 'Individual to business',
              'Sender business; receiver individual': 'Business to individual', 'Sender business; receiver business': 'Business to business'}
assert [r['group'] for r in types] == list(TYPE_NAMES)
tails = {r['check']: r for r in rows('amount_tails.csv')}
shape = {r['check']: r for r in rows('amount_shape.csv')}
coverage = {r['reason']: int(r['payments']) for r in rows('amount_coverage.csv')}
n_cohort, n_unlabelled = coverage['Full conditional cohort'], coverage['Unlabelled July population']
assert n_cohort == sum(int(r['n']) for r in types) == int(float(tails['Quantile 0.5']['real_n']))
ledger = [r for r in rows('results_ledger.csv') if r['group'] == 'Amounts' and r['metric'] == 'Log-amount R²']
assert len(ledger) == 1
explained, types_alone = 100 * float(ledger[0]['value']), 100 * float(ledger[0]['baseline'])
differences = sorted(abs(float(r['median_relative_error'])) for r in cells)
half_within = 100 * differences[len(differences) // 2]                       # half of the groups differ by less than this
within_25 = sum(d <= 0.25 for d in differences)
def correlation(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    return sum((u - ma) * (v - mb) for u, v in zip(a, b)) / math.sqrt(sum((u - ma) ** 2 for u in a) * sum((v - mb) ** 2 for v in b))


actual_log = [math.log10(float(r['real_median_usd'])) for r in cells]; recovered_log = [math.log10(float(r['generated_median_usd'])) for r in cells]
level_correlation = correlation(actual_log, recovered_log)                   # on a logarithmic scale, as the graph is drawn
assert half_within < 5.5 and N['business_factor'] == 7.41, 'the wording "less than 5%" or "7.4 times" no longer fits'
lo_c, hi_c = N['country_typical_usd_min_max']; lo_e, hi_e = N['euro_countries_typical_usd_min_max']
july_8, expected_8 = N['within_8_times_july_and_expected_percent']
stable = N['countries_within_25_percent_in_july']
countries = json.loads((D / 'sender_country_levels.json').read_text())          # typical amount between two individuals, for every sender country (whole file)
levels = countries['all_countries_typical_usd']; euro = countries['euro_countries']
assert (round(min(levels)), round(max(levels)), len(levels)) == (lo_c, hi_c, N['sender_countries']), 'the country levels differ from the numbers copied from the notebook'
assert (round(min(e['typical_usd'] for e in euro)), round(max(e['typical_usd'] for e in euro))) == (lo_e, hi_e)
cent_actual, cent_rules = int(float(tails['Exactly USD 0.01']['real'])), int(float(tails['Exactly USD 0.01']['generated']))
not_explained = round(100 - explained)


def money(v):
    """An amount in plain words: 1.12, 132, 98,439, 1.24 million."""
    if v >= 1e6: return f'{v / 1e6:.2f} million'
    return f'{v:,.2f}' if v < 100 else f'{v:,.0f}'


# ---------------------------------------------------------------- the words on the page
TITLE = "Customer types and sender country set the typical amount of a payment"
SUBTITLE = (f"A business sender or receiver makes a payment about {N['business_factor']:.1f} times larger, and the sender's country moves the typical amount from {lo_c} to {hi_c:,} US dollars.")
STRIP = 'TYPICAL AMOUNTS WORKED OUT FROM PAYMENTS BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023  |  PAYMENTS WITHOUT AN ANOMALY LABEL'
SUMMARY = ("The typical amount follows from the two customer types and the sender's country, with a small level for each sender bank. "
           "Single payments vary around it in one stable spread: two in three are within 8 times of the typical amount.")
STILL_OPEN = (f"Why a country has its level. The {not_explained}% of the differences between single payments that no column we tested explains; we read it as a random draw. "
              f"Payments of one cent: {cent_actual} actual, {cent_rules} from the rules.")
HEADLINE = (f"{N['business_factor']:.1f} times", 'larger for each side that is a business', 'Measured inside one sender country.')
CARDS = [(f'{lo_c} to {hi_c:,}', 'Typical amount by sender country', f'Two individuals, US dollars. Euro countries: {lo_e} to {hi_e:,}.'),
         ('2 in 3', 'payments within 8 times of typical', f'July: {july_8}%. Expected from before July: {expected_8}%.')]
COLUMNS = [('Simpler explanations ruled out',
            f"Not the currency: euro countries range from {lo_e} to {hi_e:,} US dollars. Receiver's country explains {N['receiver_country_explains_percent']}%. "
            f"Route, payment type, weekday, hour: under {N['other_features_explain_less_than_percent']}% of the rest."),
           ('Check on July  |  Confidence: High, within its scope',
            f"High for the typical amount of a group: in July, {stable['share_percent']}% of {stable['countries']} countries stay within 25% of it. "
            'A single amount cannot be predicted.'),
           ('Limits and interpretation',
            f'{explained:.1f}% of the differences between single payments are explained (customer types alone: {types_alone:.1f}%). '
            'Interpretation: an amount is unusual only against its own group.')]
FOOT_1 = ('Actual = the July payments in the provided file. Recovered rules = amounts built only from the rules we recovered, in one random draw; the exchange rate of each day is worked out from '
          'the July payments themselves. Typical amount = the middle amount of a group.')
FOOT_2 = (f'Synthetic data; no anomaly label does not mean confirmed normal. Graphs 02 and 03: {n_cohort:,} July payments ({100 * n_cohort / n_unlabelled:.1f}% of the {n_unlabelled:,} without a label). '
          'Differences are measured on a logarithmic scale. Source: the provided file of 10,000,000 fictitious payments, 30 April to 31 July 2023.')


# ---------------------------------------------------------------- the three graphs
def countries_chart(p, x0, y0, w, h):
    """Typical amount between two individuals for every sender country (grey) and for the countries that use the euro (blue), on one logarithmic axis."""
    x = x0 + 20
    p.text(x, y0 + 31, '01  The country sets the level, not the currency', 20, bold=True, fit=w - 40)
    p.para(x, y0 + 55, "Typical amount of a payment between two individuals, by country of the sender's bank, in US dollars. One point for each country. Whole file.", w - 40, 12, 16, max_lines=2)
    left, right = x + 16, x0 + w - 36
    X = lambda v: left + (right - left) * math.log10(v) / 4                       # 1 to 10,000 US dollars
    axis = y0 + h - 100
    for e in range(5):
        v = 10 ** e
        p.line(X(v), y0 + 100, X(v), axis); p.text(X(v), axis + 16, f'{v:,}', 11, M, anchor='middle')
    p.text((left + right) / 2, axis + 32, 'US dollars (each step is ten times larger)', 11, M, anchor='middle')
    row_all, row_euro = y0 + 140, y0 + 236
    def label(y, words):                                                          # a row label on a white patch, so no grid line runs through it
        p.box(x - 2, y - 13, width(words, 12.5, True) + 8, 18, WHITE); p.text(x, y, words, 12.5, INK, True)
    label(row_all - 20, f'All {len(levels)} sender countries')
    for v in levels: p.dot(X(v), row_all, 3.6, '#7F92AB')
    q1, q3 = countries['middle_half']
    p.line(X(q1), row_all + 14, X(q3), row_all + 14, M, 1.5); p.line(X(q1), row_all + 9, X(q1), row_all + 19, M, 1.5); p.line(X(q3), row_all + 9, X(q3), row_all + 19, M, 1.5)
    p.text((X(q1) + X(q3)) / 2, row_all + 31, f'half of the countries: {q1:,.0f} to {q3:,.0f}', 11, M, anchor='middle')
    label(row_euro - 34, f'The {len(euro)} countries that use the euro')
    for e in euro: p.dot(X(e['typical_usd']), row_euro, 4.6, FILE)
    named = {e['country']: e['typical_usd'] for e in euro}
    for name, above in (('Martinique', False), ('Portugal', True), ('Germany', False), ('Luxembourg', True), ('Monaco', False)):
        v = named[name]; ty = row_euro - 12 if above else row_euro + 22
        p.text(X(v), ty, f'{name} {v:,.0f}', 11.5, INK, True, 'middle')
    p.para(x, y0 + h - 38, f'If the currency set the level, the {len(euro)} blue points would sit in one place. They run from {lo_e} to {hi_e:,} US dollars.', w - 40, 12, 16, max_lines=2)


def groups_chart(p, x0, y0, w, h):
    """Typical amount of each group of sender country and customer types: actual against recovered rules (both axes logarithmic)."""
    x = x0 + 20
    p.text(x, y0 + 31, f'02  Correlation {level_correlation:.3f} with actual', 20, bold=True, fit=w - 40)
    p.para(x, y0 + 55, f'Typical amount of {len(cells)} groups of sender country and customer types, July: recovered rules against actual.', w - 40, 12, 16, max_lines=2)
    left, right, top, bottom = x + 58, x0 + w - 30, y0 + 96, y0 + h - 92
    values = [float(r[k]) for r in cells for k in ('real_median_usd', 'generated_median_usd')]
    lo, hi = math.floor(math.log10(min(values))), math.ceil(math.log10(max(values)))
    X = lambda v: left + (right - left) * (math.log10(v) - lo) / (hi - lo)
    Y = lambda v: bottom - (bottom - top) * (math.log10(v) - lo) / (hi - lo)
    tick = lambda v: '1 million' if v == 1_000_000 else f'{v:,}'
    for e in range(lo, hi + 1):
        v = 10 ** e
        p.line(left, Y(v), right, Y(v)); p.text(left - 8, Y(v) + 4, tick(v), 10.5, M, anchor='end')
        p.line(X(v), top, X(v), bottom); p.text(X(v), bottom + 16, tick(v), 10.5, M, anchor='middle')
    p.line(X(10 ** lo), Y(10 ** lo), X(10 ** hi), Y(10 ** hi), M, 1, [4, 3])
    for r in cells:
        p.dot(X(float(r['real_median_usd'])), Y(float(r['generated_median_usd'])), 2.8, FILE)
    p.text(left + 8, top + 15, 'Recovered rules (US dollars)', 11, M)
    p.text((left + right) / 2, bottom + 33, 'Actual (US dollars)', 11, M, anchor='middle')
    p.text(right - 8, bottom - 9, 'Dashed line: recovered = actual', 11, M, anchor='end')
    p.para(x, y0 + h - 38, f'This is for the typical amount of a group, not for single payments. {within_25} of {len(cells)} groups differ by less than 25%.', w - 40, 12, 16, max_lines=2)


def round_chart(p, x0, y0, w, h):
    """Share of round amounts and of amounts with no cents: in the file and from the rules."""
    x = x0 + 20
    p.text(x, y0 + 31, '03  Round amounts: 13% against 0.2%', 20, bold=True, fit=w - 40)
    p.para(x, y0 + 55, 'Share of July payments, seen in the currency of the payment. Round amounts: among payments of 100 US dollars or more.', w - 40, 12, 16, max_lines=2)
    p.box(x, y0 + 87, 10, 10, FILE); end = p.text(x + 16, y0 + 96, 'Actual', 12, INK)
    p.box(end + 22, y0 + 87, 10, 10, RULES); p.text(end + 38, y0 + 96, 'Recovered rules', 12, INK)
    accident = N['round_by_accident_percent'] / 100          # share of round amounts if amounts were not chosen round
    checks = [('Round amount, US dollar payments', 'One significant digit, USD >= 100', accident), ('Round amount, other currencies', 'One significant digit, non-USD >= 100', accident),
              ('No cents, US dollar payments', 'Whole USD amounts', None)]
    track = w - 40 - 60; top_value = 0.5
    for i, (name, key, by_accident) in enumerate(checks):
        y = y0 + 122 + i * 72
        p.text(x, y, name, 12.5, INK, True)
        for k, (col, field) in enumerate(((FILE, 'real'), (RULES, 'generated'))):
            v = float(shape[key][field]); by = y + 9 + k * 17
            p.box(x, by, track * v / top_value, 13, col, 3)
            p.text(x + track * v / top_value + 8, by + 11, f'{100 * v:.1f}%', 12.5, INK, True)
        if by_accident is not None:
            by = y + 9 + 2 * 17
            p.box(x, by, max(track * by_accident / top_value, 2), 13, M, 2)
            p.text(x + max(track * by_accident / top_value, 2) + 8, by + 11, f'{100 * by_accident:.1f}% without a rounding rule', 12.5, M)
    p.para(x, y0 + h - 38, "Round amount: one digit, then only zeros, such as 1,000 or 5,000. Grey: the share if amounts were not chosen round.", w - 40, 12, 16, max_lines=2)


# ---------------------------------------------------------------- the dashboard page
p = Page('amounts_dashboard', 1600, 900); p.box(0, 0, 1600, 900, BG); p.box(0, 0, 12, 900, B)
p.text(48, 37, 'UMDAC DATATHON 2026', 14, B, True); p.text(1552, 37, 'AMOUNTS', 13, M, True, 'end')
p.text(48, 87, TITLE, 35, bold=True, fit=1504)
p.text(48, 119, SUBTITLE, 18, M, fit=1504)
p.text(48, 149, STRIP, 11.5, M, True)

p.box(48, 166, 1504, 82, BAND, 7)
p.text(67, 189, 'SUMMARY', 12, B, True)
p.para(67, 211, SUMMARY, 800, 13, 18, INK, max_lines=2)
p.text(915, 189, 'WHAT IS STILL OPEN', 12, B, True)
p.para(915, 211, STILL_OPEN, 615, 13, 18, INK, max_lines=2)

# the headline: the number, and the four typical amounts as bars (the title of the page as a picture)
p.box(48, 262, 742, 100, WHITE, 9)
number, label, note = HEADLINE
p.text(67, 302, number, 33, B, True); p.text(67, 328, label, 14, INK, True, fit=335); p.text(67, 347, note, 12, M, fit=335)
medians = [(TYPE_NAMES[r['group']], float(r['real_median_usd'])) for r in types]
value_room = max(width(f'{v:,.0f}', 12.5, True) for _, v in medians)
name_room = max(width(n, 12, True) for n, _ in medians)
bar_x = 67 + 335 + 12 + name_room + 10; track = 48 + 742 - 19 - value_room - 8 - bar_x
assert track >= 120, 'no room for the bars of the headline card'
p.text(bar_x - 10 - name_room, 279, 'Typical July amount, all countries together, US dollars', 11, M, fit=48 + 742 - 19 - (bar_x - 10 - name_room))
p.line(bar_x, 286, bar_x, 356)
for i, (name, value) in enumerate(medians):
    y = 288 + i * 17.5
    p.text(bar_x - 10, y + 10.5, name, 12, INK, True, 'end')
    p.box(bar_x, y, max(track * value / max(v for _, v in medians), 2), 12, FILE, 3)
    p.text(bar_x + max(track * value / max(v for _, v in medians), 2) + 8, y + 10.5, f'{value:,.0f}', 12.5, INK, True)

for x, (number, label, note) in zip((808, 1189), CARDS):
    p.box(x, 262, 363, 100, WHITE, 9)
    p.text(x + 19, 302, number, 33, INK, True, fit=325)
    p.text(x + 19, 328, label, 14, INK, True, fit=325)
    p.text(x + 19, 347, note, 12, M, fit=325)

GRAPHS = [('graph_01_sender_countries', countries_chart, 48, 600), ('graph_02_recovered_against_actual', groups_chart, 666, 420), ('graph_03_round_amounts', round_chart, 1104, 448)]
for _, draw, x, w in GRAPHS:
    p.box(x, 376, w, 384, WHITE, 9); draw(p, x, 376, w, 384)

p.line(48, 776, 1552, 776)
for x, (heading, body) in zip((48, 568, 1084), COLUMNS):
    p.text(x, 800, heading, 16, bold=True, fit=466)
    p.para(x, 820, body, 466, 12, 16, max_lines=2)
p.line(48, 851, 1552, 851)
p.text(48, 869, FOOT_1, 11, M, fit=1504)
p.text(48, 887, FOOT_2, 11, M, fit=1504)
p.save(1.5)

for name, draw, _, w in GRAPHS:
    q = Page(name, w, 384); q.box(0, 0, w, 384, WHITE); draw(q, 0, 0, w, 384); q.save(3)
print(P / 'amounts_dashboard.png')
assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
