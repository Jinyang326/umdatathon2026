"""Rebuild the Party details dashboard from the aggregate files in data/. No raw payment data is read.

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
N = json.loads((D / 'party_numbers.json').read_text())                 # totals taken from the saved evidence of the two party text notebooks
R = json.loads((D / 'receiver_country_followup.json').read_text())    # written by the party text notebook, follow-up on the receiver's country

s_scope, s_match = N['sender']['texts_with_one_country'], N['sender']['country_equals_bank_country']
r_scope, r_match = N['receiver']['texts_with_one_country'], N['receiver']['country_equals_bank_country']
assert r_scope == R['eligible_records'] and r_match == R['tag_equals_own_bank_country'], 'the two evidence files disagree on the receiver scope'
chance = R['chance_own_bank_percent']; sender_bank = 100 * R['tag_equals_sender_bank_country'] / r_scope
link, link_before, link_july, link_shuffled = (R['correlation'][k] for k in ('all', 'before_july', 'july', 'after_shuffling'))
activity = [(row['records of the receiver account'], row['correlation'], row['accounts'], row['records']) for row in R['by_account_activity']]
assert [a[0] for a in activity] == ['1', '2 to 5', '6 to 50', '51 or more']
names, addresses = N['name_blocks'], N['address_blocks']
for b in (names, addresses):
    assert b['fit_cut_33'] == b['checked'] and b['fit_cut_33_july'] == b['checked_july'], 'the cut after 33 does not fit every checked block'
long_lines = N['texts_with_a_line_over_35']

COUNTRY = {'US': 'United States', 'SG': 'Singapore', 'NL': 'Netherlands', 'LU': 'Luxembourg', 'JP': 'Japan', 'IT': 'Italy', 'IM': 'Isle of Man', 'HK': 'Hong Kong',
           'GB': 'United Kingdom', 'FR': 'France', 'FI': 'Finland', 'DE': 'Germany', 'CN': 'China', 'CH': 'Switzerland', 'BE': 'Belgium', 'AU': 'Australia',
           'BR': 'Brazil', 'ET': 'Ethiopia', 'ID': 'Indonesia', 'IN': 'India', 'KP': 'North Korea', 'KR': 'South Korea', 'MX': 'Mexico', 'PK': 'Pakistan',
           'UA': 'Ukraine', 'VN': 'Vietnam'}
partner = {row['bank_country']: row for row in N['partners_16_largest_bank_countries']}
ladder = [row for row in R['largest_bank_countries'] if row['bank_country'] in partner]          # the 16 largest bank countries, already in order from Z to A
assert len(ladder) == 16 and [r['bank_country'] for r in ladder] == sorted(partner, reverse=True)
assert all(partner[r['bank_country']]['most_common'] == r['most_common_tag'] for r in ladder)
assert [r['most_common_tag'] for r in ladder] == sorted(r['most_common_tag'] for r in ladder), 'the most common receiver countries do not run from A to Z'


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
def ladder_chart(p, x0, y0, w, h):
    """The 16 largest bank countries from Z to A: where the typical country of their receivers stands in the alphabet, against the bank country's own place."""
    x = heading(p, x0, y0, w, '01  Bank countries from Z to A meet receiver countries from A to Z',
                'The 16 largest bank countries. Dot: the typical country of the receivers at these banks, by its place in the alphabet. '
                'Orange mark: the place of the bank\'s own country, counted from Z. Right: the most common receiver country and its share of the texts.')
    legend(p, x, y0 + 100, [(FILE, 'Actual'), (RULES, 'Recovered rule'), (OTHER, 'Middle half of the receivers')])
    left, right = x + 128, x0 + w - 20 - 168               # the track: the alphabet from A to Z
    top, pitch = y0 + 128, 12.9
    X = lambda v: left + (right - left) * v
    hy = y0 + 119
    p.text(x, hy, "RECEIVER'S BANK IN", 9.5, M, True)
    p.text(left, hy, 'A', 9.5, M, True, 'middle'); p.text(right, hy, 'Z', 9.5, M, True, 'middle')
    p.text((left + right) / 2, hy, "PLACE OF THE RECEIVER'S COUNTRY IN THE ALPHABET", 9.5, M, True, 'middle')
    p.text(right + 18, hy, 'MOST COMMON', 9.5, M, True); p.text(x0 + w - 20, hy, 'SHARE', 9.5, M, True, 'end')
    for v in (0, 0.25, 0.5, 0.75, 1):
        p.line(X(v), top - 3, X(v), top + pitch * len(ladder) - 2)
    for i, row in enumerate(ladder):
        y = top + pitch * i + pitch / 2
        code = row['bank_country']; tag = row['most_common_tag']
        end = p.text(x, y + 3.6, code, 10.5, INK, True); p.text(end + 5, y + 3.6, COUNTRY[code], 10.5, INK, fit=128 - 26)
        if row['high'] - row['low'] > 0.002:
            p.box(X(row['low']), y - 2, X(row['high']) - X(row['low']), 4, OTHER, 2)
        p.box(X(row['bank_place']) - 1.5, y - 5.5, 3, 11, RULES)
        p.dot(X(row['tag_place']), y, 3.6, FILE)
        end = p.text(right + 18, y + 3.6, tag, 10.5, INK, True); p.text(end + 5, y + 3.6, COUNTRY[tag], 10.5, INK)
        p.text(x0 + w - 20, y + 3.6, f'{partner[code]["share_percent"]:.0f}%', 10.5, M, anchor='end')
    p.text(x, y0 + h - 20, f'Link between the two places over all {R["records_with_a_place"]:,} receiver texts in scope: {link:.2f}. '
                           f'After shuffling the receiver countries: {abs(link_shuffled):.2f}.', 12, M, fit=w - 40)


def cut_chart(p, x0, y0, w, h):
    """Checked name and address blocks whose visible length does not fit, by the place of the cut."""
    x = heading(p, x0, y0, w, '02  Only a cut after 33 characters fits every checked name and address',
                'Checked name and address blocks whose visible length does not fit when a long line is cut after 32, 33, 34 or 35 characters.', lines=1)
    legend(p, x, y0 + 100, [(RULES, 'Recovered rule: cut after 33'), (OTHER, 'Other places of the cut')])
    panel = (w - 40 - 28) / 2
    ceiling = max(b['checked'] - b[f'fit_cut_{c}'] for b in (names, addresses) for c in (32, 33, 34, 35))
    for k, (title, b) in enumerate((('Business names', names), ('Addresses', addresses))):
        px = x + k * (panel + 28)
        end = p.text(px, y0 + 136, title, 13, INK, True); p.text(end + 8, y0 + 136, f'{b["checked"]:,} blocks checked', 11.5, M)
        p.line(px, y0 + 146, px + panel, y0 + 146)
        bar_x = px + 84; track = panel - 84 - 108
        for i, c in enumerate((32, 33, 34, 35)):
            y = y0 + 168 + i * 40
            miss = b['checked'] - b[f'fit_cut_{c}']
            p.text(px, y + 5, f'Cut after {c}', 12, INK, c == 33)
            length = max(track * miss / ceiling, 3)
            p.box(bar_x, y - 9, length, 18, RULES if c == 33 else OTHER, 3)
            end = p.text(bar_x + length + 8, y + 5, f'{miss:,}', 12.5, INK, True)
            p.text(end + 6, y + 5, 'all blocks fit' if miss == 0 else f'({share(miss, b["checked"])})', 11.5, M)
    caption(p, x0, y0, w, h, f'{names["visible_length_differs"]:,} name blocks ({share(names["visible_length_differs"], names["checked"])}) and '
                             f'{addresses["visible_length_differs"]:,} address blocks ({share(addresses["visible_length_differs"], addresses["checked"])}) '
                             'show fewer characters than they state. Example: 40 stated and character 33 is a space. The line is cut there, the space is dropped, 39 are visible.')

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

busy, single = activity[-1], activity[0]
page('party_details_dashboard', 'PARTY DETAILS',
     "The country in a party's details follows the country of its bank",
     "A sender has the country of its bank. A receiver has a partner country, matched to its bank's country by place in the alphabet. Long lines are cut after 33 characters.",
     f'{N["payments"]:,} PAYMENTS  |  {N["party_texts"]:,} PARTY TEXTS: ONE FOR THE SENDER AND ONE FOR THE RECEIVER OF EVERY PAYMENT  |  JULY 2023 CHECKED SEPARATELY',
     (('SUMMARY', "Sender: the country in the details equals the country of its bank in every checked text. Receiver: almost never equal, yet tied to it: "
                  'bank countries listed from Z to A are matched with receiver countries from A to Z, most clearly for accounts with many payments.'),
      ('WHAT IS STILL OPEN', 'Why the two lists are matched, and the country of receivers with a single payment. '
                             'The names and streets themselves are not recovered.')),
     (f'{link:.2f}', "link: bank's country and receiver's country", '0 = no link, 1 = perfect. Bars: by payments of the account.'),
     [({'1': '1 payment'}.get(name, name), value, f'{value:.2f}', FILE) for name, value, _, _ in activity],
     [(share(s_match, s_scope), "sender's country = its bank's country", f'{s_match:,} of {s_scope:,} sender texts in scope.'),
      (share(r_match, r_scope), "receiver's country = its bank's country", f'{r_match:,} of {r_scope:,}. By chance alone: {chance:.2f}%.')],
     [('graph_01_alphabet_pairing', ladder_chart), ('graph_02_cut_after_33', cut_chart)],
     [('Simpler explanations ruled out',
       f"The receiver's country is its bank's country: {share(r_match, r_scope)} of texts (chance: {chance:.2f}%); the sender's bank's: {sender_bank:.2f}%. "
       f'No line exceeds 35 characters: {long_lines:,} texts hold one.'),
      ('Check on July  |  Confidence: High; pairing Medium',
       f'Pairing, with places learned before July: {link_july:.2f} in July, {link_before:.2f} before. '
       f'All {names["checked_july"]:,} July name blocks and {addresses["checked_july"]:,} July address blocks fit the cut after 33.'),
      ('Limits and interpretation',
       f'Scope: {r_scope / 1e6:.1f} of 10 million receiver texts name one country; the cut is checked on blocks with a stated length. '
       'Interpretation: this is how the file was built, not a banking pattern.')],
     ('Place = where a country stands in the alphabet, counted in receiver texts before July: 0 = start of the list, 1 = end. Bank countries are listed from Z to A, '
      'receiver countries from A to Z. Link = correlation of the two places. Typical = the middle value.',
      'In scope = the details name exactly one country. Block = a name or address part with a stated length. Synthetic data: these are properties of the file, not of real customers. ' + SOURCE))

assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
