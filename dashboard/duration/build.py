"""Rebuild the Duration dashboard (rule-first version) from the aggregate files in data/. No raw payment data is read.

Design (page size, colours, type sizes, card and band shapes) is kept from the first handoff; the content is rearranged:
the rules first, the headline number with its comparison drawn as two bars, two more numbers, three graphs (the rule against a comparison group, the two groups of banks, the slowest and fastest banks),
then two lines each on what was ruled out, the July check and the limits. Detail that is not on the page is in info.txt.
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
        self.c.setTitle('Duration'); self.c.setAuthor('UMDAC Datathon 2026 team')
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


# ---------------------------------------------------------------- numbers, all from data/
def rows(name):
    with (D / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def pick(table, cohort, model):
    found = [r for r in table if r['cohort'] == cohort and r['model'] == model]
    assert len(found) == 1, (cohort, model)
    return found[0]


fair = rows('r015_fair_comparison.csv')
ALL = 'All lengths July, known banks and count reference'; TWO = 'Two-bank July, common records'; PAIRS = 'Two-bank July, known pairs'
count_only = pick(fair, ALL, 'Bank count only'); bank_sum = pick(fair, ALL, 'Estimated bank sum with length correction')
assert count_only['records'] == bank_sum['records'] == '2884030' and bank_sum['available_july_records'] == '2897152'
n_all, n_july = int(bank_sum['records']), int(bank_sum['available_july_records'])
two = {m: pick(fair, TWO, m) for m in ('First bank only', 'Last bank only', 'Conversion count only', 'UTC hour only', 'Estimated bank sum')}
assert len({r['records'] for r in two.values()}) == 1
n_two = int(two['Estimated bank sum']['records'])
pair_before, pair_after = pick(fair, PAIRS, 'Estimated bank sum'), pick(fair, PAIRS, 'Bank sum plus pair residual')
assert pair_before['records'] == pair_after['records'] == '1013598'
n_pair = int(pair_after['records'])
by_length = {r['model']: float(r['within_30_seconds_percent']) for r in rows('r015_type_length_checks.csv') if r['cohort'] == 'Long-route bank count'}
r002 = json.loads((D / 'r002_validation.json').read_text())
assert (r002['core_comparisons'], r002['core_positive_comparisons']) == (417, 394)
nums = json.loads((D / 'r015_rule_numbers.json').read_text())
same = nums['same_payments_comparison']          # the notebook's own comparison: it must agree with the review file used above
assert same['payments'] == n_all and abs(same['explained_by_bank_times_percent'] - 100 * float(bank_sum['r_squared'])) < 1e-6
route = rows('graph_01_slow_bank_by_route_length.csv'); route_all = route[-1]; route = route[:-1]
assert route_all['banks_on_route'] == 'all' and int(route_all['july_payments']) == sum(int(r['july_payments']) for r in route) == nums['july_payments_in_graph_01']
bins = rows('graph_02_bank_time_groups.csv')
assert sum(int(r['fast_banks']) for r in bins) == nums['fast_banks'] and sum(int(r['slow_banks']) for r in bins) == nums['slow_banks']
assert nums['fast_banks'] + nums['slow_banks'] == nums['banks_with_fitted_time']
ranking = rows('graph_03_bank_ranking.csv'); rank_info = json.loads((D / 'graph_03_bank_ranking_summary.json').read_text())
for name, slower_first in (('slowest', True), ('fastest', False)):
    times = [float(r['bank_time_seconds']) for r in ranking if r['list'] == name]
    assert len(times) == 10 and times == sorted(times, reverse=slower_first), f'the {name} list is not 10 banks in order'
    assert all((v >= nums['slow_bank_limit_seconds']) == slower_first for v in times), f'the {name} list mixes fast and slow banks'
worst_july_difference = max(abs(float(r['bank_time_in_july_seconds']) - float(r['bank_time_seconds'])) for r in ranking)
assert worst_july_difference < 1.5, 'the wording "within about 1 second" no longer fits'
LENGTH_CORRECTION_SECONDS = 5.15968      # taken off for each bank after the second; learned before July (stated in the first handoff's info.txt)

r2 = lambda r: 100 * float(r['r_squared'])
within = lambda r: float(r['within_30_seconds_percent'])
fast_seconds = nums['typical_fast_bank_seconds']; slow_minutes = nums['typical_slow_bank_seconds'] / 60
with_slow, without_slow = float(route_all['slow_payments_percent_with_slow_bank']), float(route_all['slow_payments_percent_without_slow_bank'])
share_delay = nums['pairs_with_delay_percent']
assert 11.5 < share_delay < 13.5, 'the wording "one pair in eight" no longer fits'
assert nums['pair_delays_above_600_seconds_percent'] < 1, 'the wording "about ten minutes" no longer fits'
coverage = 100 * n_all / n_july

# ---------------------------------------------------------------- the words on the page
TITLE = 'Which banks are on the route, far more than how many, decides how long a payment takes'
SUBTITLE = 'The speed of a route is set by the speed of its banks, not by the number of banks: a fast bank adds seconds, a slow bank adds minutes.'
STRIP = 'BANK TIMES WORKED OUT FROM PAYMENTS BEFORE 1 JULY 2023  >  CHECKED ON JULY 2023  |  PAYMENTS WITHOUT AN ANOMALY LABEL'
RULE_R015 = ("A payment takes about as long as the times of the banks on its route added together. Each bank is either fast or slow, "
             "and about one pair of neighbouring banks in eight adds a fixed delay.")
RULE_R002 = (f"With more banks on the route, the typical duration is higher in {r002['core_positive_comparisons']} of {r002['core_comparisons']} comparisons of similar payments. "
             f"The reason: {float(route[0]['share_with_slow_bank_percent']):.0f}% of two-bank routes include a slow bank, "
             f"{float(route[-1]['share_with_slow_bank_percent']):.0f}% of routes with seven banks or more.")
HEADLINE = (f'{r2(bank_sum):.2f}%', 'Explained by which banks are on the route', 'Share of the differences between July durations.')
HEADLINE_BARS = [('Which banks', r2(bank_sum), B), ('How many banks', r2(count_only), M)]
CARDS = [(f'{fast_seconds:.0f} sec  |  {slow_minutes:.0f} min', 'Typical fast bank and typical slow bank',
          f"{nums['fast_banks']:,} fast banks and {nums['slow_banks']:,} slow banks."),
         (f'{with_slow:.1f}%', 'Slow when a slow bank is on the route',
          f'Payments of 100 seconds or more. No slow bank: {without_slow:.1f}%.')]
assert max(r2(two['Conversion count only']), r2(two['UTC hour only'])) < 0.1, 'the wording "under 0.1%" no longer fits'
COLUMNS = [('Simpler explanations ruled out',
            f"July two-bank payments: one bank alone explains {r2(two['First bank only']):.1f}% (first) or {r2(two['Last bank only']):.1f}% (last), "
            f"both together {r2(two['Estimated bank sum']):.1f}%. Currency conversions and the hour of the day: under 0.1%."),
           ('Check on July  |  Confidence: High',
            f'Learned before July only. {within(bank_sum):.2f}% of {n_all:,} July durations are within 30 seconds of the time expected from the route '
            f'(number of banks alone: {within(count_only):.2f}%).'),
           ('Limits and interpretation',
            'Bank times are worked out, not given in the file, and longer routes are less exact. Interpretation: a slow payment is expected when a slow bank is on its route.')]
FOOT_1 = (f'Synthetic data; a payment without an anomaly label is not confirmed as normal. The {r2(bank_sum):.2f}%, {r2(count_only):.2f}% and {within(bank_sum):.2f}% use the same {n_all:,} July payments '
          f"({coverage:.1f}% of the {n_july:,} without a label); graph 01 uses {nums['july_payments_in_graph_01']:,}.")
FOOT_2 = (f'Time expected from the route = sum of the bank times, less {LENGTH_CORRECTION_SECONDS:.2f} seconds for each bank after the second (worked out from payments before July). '
          'Source: the provided file of 10,000,000 fictitious payments, 30 April to 31 July 2023.')


# ---------------------------------------------------------------- the three graphs
def clock(seconds):
    """A time in plain words: 3.5 sec, 45 min, 1 h 48 min."""
    if seconds < 60: return f'{seconds:.1f} sec'
    minutes = round(seconds / 60)
    return f'{minutes} min' if minutes < 60 else f'{minutes // 60} h {minutes % 60:02d} min'


def slow_bank_chart(p, x0, y0, w, h):
    """Main graph: share of July payments of 100 seconds or more, with and without a slow bank on the route, by route length."""
    x = x0 + 20
    p.text(x, y0 + 31, '01  A slow bank makes the payment slow', 20, bold=True, fit=w - 40)
    p.text(x, y0 + 55, 'Share of July payments that take 100 seconds or more, by number of banks on the route.', 12, M, fit=w - 40)
    left, right, top, bottom = x + 46, x0 + w - 24, y0 + 84, y0 + h - 88
    X = lambda i: left + 34 + (right - left - 68) * i / (len(route) - 1)
    Y = lambda v: bottom - (bottom - top) * v / 100
    for tick in (0, 25, 50, 75, 100):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, f'{tick}%', 11, M, anchor='end')
    for i, r in enumerate(route):
        name = r['banks_on_route']
        p.text(X(i), bottom + 20, name if 'more' in name else f'{name} banks', 12, M, anchor='middle')
    # key, colour, name, where the end numbers go, and where the name of the line goes (position on the x axis, point it hangs under, distance below it)
    series = [('slow_payments_percent_with_slow_bank', O, 'A slow bank is on the route', 21, (2.5, 2, 28)),
              ('slow_payments_percent_without_slow_bank', B, 'No slow bank on the route', -12, (4.2, 4, 37))]
    for key, col, name, dy, (at, under, below) in series:
        values = [float(r[key]) for r in route]
        p.poly([(X(i), Y(v)) for i, v in enumerate(values)], col)
        for i, v in enumerate(values):
            p.dot(X(i), Y(v), 5, col)
            if i in (0, len(values) - 1): p.text(X(i), Y(v) + dy, f'{v:.1f}%', 13, INK, True, 'middle')      # only the two ends carry a number
        tw = width(name, 13, True); tx = X(at) - tw / 2; ty = Y(values[under]) + below
        assert tx - 16 >= left and tx + tw <= x0 + w - 16, 'the name of a line does not fit inside the graph'
        p.dot(tx - 10, ty - 5, 5, col); p.text(tx, ty, name, 13, INK, True)
    p.para(x, y0 + h - 38, 'The lower line rises because a longer route has more pairs of banks, and a pair can add a delay.', w - 40, 12, 16, max_lines=2)


def bank_groups_chart(p, x0, y0, w, h):
    """Number of banks by bank time (logarithmic axis), fast banks and slow banks."""
    x = x0 + 20
    p.text(x, y0 + 31, '02  Banks are either fast or slow', 20, bold=True, fit=w - 40)
    p.text(x, y0 + 55, f"Number of banks by the time a bank adds ({nums['banks_with_fitted_time']:,} banks).", 12, M, fit=w - 40)
    p.box(x, y0 + 69, 10, 10, B)
    end = p.text(x + 16, y0 + 78, f"{nums['fast_banks']:,} fast banks", 12, INK)
    p.box(end + 22, y0 + 69, 10, 10, O)
    end = p.text(end + 38, y0 + 78, f"{nums['slow_banks']:,} slow banks", 12, INK)
    assert end <= x0 + w - 20, 'the legend does not fit'
    left, right, top, bottom = x + 36, x0 + w - 24, y0 + 98, y0 + h - 88
    lo, hi = float(bins[0]['bin_from_seconds']), float(bins[-1]['bin_to_seconds'])
    X = lambda seconds: left + (right - left) * math.log10(seconds / lo) / math.log10(hi / lo)
    tallest = max(max(int(r['fast_banks']), int(r['slow_banks'])) for r in bins); top_value = 200 * math.ceil(tallest / 200)
    Y = lambda v: bottom - (bottom - top) * v / top_value
    for tick in range(0, top_value + 1, 200):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, f'{tick}', 11, M, anchor='end')
    for r in bins:
        a, b = X(float(r['bin_from_seconds'])), X(float(r['bin_to_seconds']))
        for count, col in ((int(r['fast_banks']), B), (int(r['slow_banks']), O)):
            if count: p.box(a + 0.5, Y(count), b - a - 1, bottom - Y(count), col)
    limit = nums['slow_bank_limit_seconds']
    p.line(X(limit), top - 4, X(limit), bottom, M, 1, [4, 3])
    for seconds, name in ((1, '1 sec'), (10, '10 sec'), (60, '1 min'), (600, '10 min'), (3600, '1 hour')):
        p.text(X(seconds), bottom + 20, name, 12, M, anchor='start' if seconds == 1 else 'middle')
    p.para(x, y0 + h - 38, f'Dashed line: {limit:.0f} seconds, the limit between fast and slow. Each axis step is ten times longer.', w - 40, 12, 16, max_lines=2)


BANK_COUNTRY = {'CO': 'Colombia', 'DE': 'Germany', 'EE': 'Estonia', 'FR': 'France', 'GB': 'United Kingdom', 'HK': 'Hong Kong', 'JP': 'Japan', 'KW': 'Kuwait',
                'KY': 'Cayman Islands', 'LU': 'Luxembourg', 'MC': 'Monaco', 'OM': 'Oman', 'SA': 'Saudi Arabia', 'TJ': 'Tajikistan', 'US': 'United States'}


def ranking_chart(p, x0, y0, w, h):
    """Which banks: the 10 slowest and the 10 fastest among the banks whose time is best supported. A bank is shown by its country; no bank code is printed."""
    x = x0 + 20
    p.text(x, y0 + 31, '03  The slowest and the fastest banks', 20, bold=True, fit=w - 40)
    p.para(x, y0 + 55, f"Each row is one bank: its country and the time it adds. Ranked: {rank_info['banks_listed_from']:,} banks with "
                       f"{rank_info['minimum_two_bank_payments_before_july']:,} or more payments before July and a steady time.", w - 40, 12, 16, max_lines=2)
    gap = 28; col_w = (w - 40 - gap) / 2
    for k, (name, col) in enumerate((('slowest', O), ('fastest', B))):
        cx = x + k * (col_w + gap)
        p.box(cx, y0 + 89, 10, 10, col); p.text(cx + 16, y0 + 98, f'{name.capitalize()} 10', 13, INK, True)
        part = [r for r in ranking if r['list'] == name]
        for i, r in enumerate(part):
            y = y0 + 122 + i * 22
            p.text(cx + 14, y, r['rank'], 12, M, anchor='end')
            p.text(cx + 24, y, BANK_COUNTRY[r['country_code']], 12.5, INK, fit=col_w - 24 - 8 - width(clock(float(r['bank_time_seconds'])), 12.5, True))
            p.text(cx + col_w, y, clock(float(r['bank_time_seconds'])), 12.5, INK, True, 'end')
            if i < len(part) - 1: p.line(cx, y + 7, cx + col_w, y + 7)
    p.para(x, y0 + h - 38, f'In July each of these 20 banks took the same time as before July, within about {worst_july_difference:.0f} second.', w - 40, 12, 16, max_lines=2)


# ---------------------------------------------------------------- the dashboard page
p = Page('duration_dashboard', 1600, 900); p.box(0, 0, 1600, 900, BG); p.box(0, 0, 12, 900, B)
p.text(48, 37, 'UMDAC DATATHON 2026', 14, B, True); p.text(1552, 37, 'DURATION', 13, M, True, 'end')
p.text(48, 87, TITLE, 34.5, bold=True, fit=1504)       # half a point smaller than on the other pages: the longer title of version 5 has to fit the width
p.text(48, 119, SUBTITLE, 18, M, fit=1504)
p.text(48, 149, STRIP, 11.5, M, True)

# the summary, in the band of the first handoff (no rule codes on the page)
p.box(48, 166, 1504, 82, BAND, 7)
p.text(67, 189, 'SUMMARY', 12, B, True)
p.para(67, 211, RULE_R015, 800, 13, 18, INK, max_lines=2)
p.text(915, 189, 'WHY MORE BANKS USUALLY MEANS A LONGER PAYMENT', 12, B, True)
p.para(915, 211, RULE_R002, 615, 13, 18, INK, max_lines=2)

# the headline: the number, and the same comparison as two bars (this is the title of the page as a picture)
p.box(48, 262, 742, 100, WHITE, 9)
number, label, note = HEADLINE
p.text(67, 302, number, 33, B, True); p.text(67, 328, label, 14, INK, True, fit=335); p.text(67, 347, note, 12, M, fit=335)
value_room = max(width(f'{v:.2f}%', 14, True) for _, v, _ in HEADLINE_BARS)
track = 180; bar_x = 48 + 742 - 19 - value_room - 8 - track
p.line(bar_x, 280, bar_x, 346)
for i, (name, value, col) in enumerate(HEADLINE_BARS):
    y = 286 + i * 32
    assert bar_x - 10 - width(name, 13, True) >= 67 + 335 + 8, 'the bar labels run into the text on the left'
    p.text(bar_x - 10, y + 16, name, 13, INK, True, 'end')
    p.box(bar_x, y, max(track * value / 100, 2), 22, col, 3)
    p.text(bar_x + max(track * value / 100, 2) + 8, y + 16, f'{value:.2f}%', 14, INK, True)

# two more numbers, each with its comparison
for x, (number, label, note) in zip((808, 1189), CARDS):
    p.box(x, 262, 363, 100, WHITE, 9)
    p.text(x + 19, 302, number, 33, INK, True, fit=325)
    p.text(x + 19, 328, label, 14, INK, True, fit=325)
    p.text(x + 19, 347, note, 12, M, fit=325)

# the rule against a comparison group, the two groups of banks, and which banks
GRAPHS = [('graph_01_slow_bank_by_route_length', slow_bank_chart, 48, 600), ('graph_02_bank_time_groups', bank_groups_chart, 666, 420), ('graph_03_bank_ranking', ranking_chart, 1104, 448)]
for _, draw, x, w in GRAPHS:
    p.box(x, 376, w, 384, WHITE, 9); draw(p, x, 376, w, 384)

# what was ruled out, the check, the limits: two lines each
p.line(48, 776, 1552, 776)
for x, (heading, body) in zip((48, 568, 1084), COLUMNS):
    p.text(x, 800, heading, 16, bold=True)
    p.para(x, 820, body, 466, 12, 16, max_lines=2)
p.line(48, 851, 1552, 851)
p.text(48, 869, FOOT_1, 11, M, fit=1504)
p.text(48, 887, FOOT_2, 11, M, fit=1504)
p.save(1.5)

# the three graphs on their own, for Figma or slides
for name, draw, _, w in GRAPHS:
    q = Page(name, w, 384); q.box(0, 0, w, 384, WHITE); draw(q, 0, 0, w, 384); q.save(3)

with zipfile.ZipFile(P / 'duration_handoff.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(P.rglob('*')):
        if f.is_file() and f.suffix != '.zip' and '__pycache__' not in f.parts:
            z.write(f, f.relative_to(P))
print(P / 'duration_handoff.zip')
