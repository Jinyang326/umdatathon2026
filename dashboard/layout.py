"""Shared layout of the dashboard pages. Each page folder has a build.py that imports this file and reads only its own data/.

A page reads from top to bottom:
  title (the main finding) and one line under it;
  two or three columns, one for each finding: the headline number, the rule in full sentences with its comparison,
  a confidence tag, and the graph that shows the rule;
  one paragraph with the limits of the rules;
  one footer line with definitions and the source.

In a paragraph, words between ** and ** are drawn in bold (the keywords).
Needs reportlab and pypdfium2. Uses Arial when it is installed (macOS); otherwise Liberation Sans, which has the same letter widths."""
from pathlib import Path
import html, re
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2

# ---------------------------------------------------------------- fonts
FONTS = [('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf')]
_regular, _bold = next((r, b) for r, b in FONTS if Path(r).exists() and Path(b).exists())
pdfmetrics.registerFont(TTFont('Arial', _regular))
pdfmetrics.registerFont(TTFont('Arial-Bold', _bold))

# ---------------------------------------------------------------- colours, the same meaning on every page
B = '#0866FF'; O = '#E77C08'; INK = '#10243E'; M = '#526681'; BG = '#F1F6FC'; GRID = '#DCE6F2'; BAND = '#E4EEFD'; WHITE = '#FFFFFF'; SOFT = '#9FB0C6'
LIGHT_B = '#8DB4FF'
FILE, RULES, OTHER = B, O, SOFT       # blue: actual (the provided file); orange: from the recovered rule; grey: the comparison or the simpler guess

SOURCE = '**Source:** the provided file of 10,000,000 fictitious payments, 30 April to 31 July 2023.'

PROBLEMS = []                         # every text that does not fit its room; finish() stops the build if there is one
WORDS = []                            # every text drawn on a dashboard page, to count the words


def width(s, size, is_bold=False):
    return pdfmetrics.stringWidth(s, 'Arial-Bold' if is_bold else 'Arial', size)


def share(hit, n):
    """A share in plain form: 0%, 0.07%, 21.7%, 100%."""
    if hit == 0: return '0%'
    if hit == n: return '100%'
    v = 100 * hit / n
    return f'{v:.2f}%' if v < 1 else f'{v:.1f}%'


def wrap(s, w, size, bold=False):
    """The lines of a text wrapped to the width w. A line is a list of words; a word is a list of (text, bold) pieces that are not separated by a space."""
    words = []; cur = []
    for seg in re.split(r'(\*\*.+?\*\*)', s):
        if not seg: continue
        marked = seg.startswith('**') and seg.endswith('**'); txt = seg[2:-2] if marked else seg
        for part in re.split(r'(\s+)', txt):
            if part == '': continue
            if part.isspace():
                if cur: words.append(cur); cur = []
            else:
                cur.append((part, bold or marked))
    if cur: words.append(cur)
    space = width(' ', size)
    rows = []; row = []; used = 0
    for word in words:
        ww = sum(width(tx, size, b) for tx, b in word)
        if row and used + space + ww > w:
            rows.append(row); row = [word]; used = ww
        else:
            used = ww if not row else used + space + ww; row.append(word)
    if row: rows.append(row)
    return rows


class Page:
    """One page, drawn twice: as a PDF and as an SVG with the same coordinates (y runs downwards)."""

    def __init__(self, out, name, w, h, title, count=False):
        self.out = Path(out); self.name = name; self.w = w; self.h = h; self.count = count
        self.c = canvas.Canvas(str(self.out / (name + '.pdf')), pagesize=(w, h))
        self.c.setTitle(title); self.c.setAuthor('UMDAC Datathon 2026 team')
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']

    def box(self, x, y, w, h, col, r=0):
        self.c.setFillColor(col); self.c.roundRect(x, self.h - y - h, w, h, r, stroke=0, fill=1)
        self.svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{col}"/>')

    def text(self, x, y, s, size=16, col=INK, bold=False, anchor='start', fit=None):
        if fit is not None and width(s, size, bold) > fit:
            PROBLEMS.append(f'text is {width(s, size, bold):.0f} wide, room is {fit:.0f}: {s}')
        if self.count: WORDS.append(s)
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

    def dot(self, x, y, r, col, edge=WHITE):
        self.c.setFillColor(col); self.c.setStrokeColor(edge); self.c.setLineWidth(1.5); self.c.circle(x, self.h - y, r, stroke=1, fill=1)
        self.svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{col}" stroke="{edge}" stroke-width="1.5"/>')

    def para(self, x, y, s, w, size=14, leading=20, col=M, max_lines=None, bold=False):
        """Text wrapped to the width w. Words between ** and ** are drawn in bold (the keywords). Returns the y of the line after the last one."""
        rows = wrap(s, w, size, bold)
        space = width(' ', size)
        for row in rows:
            runs = []                                         # pieces of one weight in a row are drawn as one text
            for i, word in enumerate(row):
                for j, (tx, b) in enumerate(word):
                    gap = i > 0 and j == 0
                    if runs and runs[-1][1] == b: runs[-1][0] += (' ' if gap else '') + tx
                    else: runs.append([tx, b, gap])
            at = x
            for tx, b, gap in runs:
                if gap and at > x: at += space
                self.text(at, y, tx, size, col, b); at += width(tx, size, b)
            y += leading
        if max_lines is not None and len(rows) > max_lines: PROBLEMS.append(f'{len(rows)} lines, room for {max_lines}: {s}')
        return y

    def save(self, scale=2):
        self.c.showPage(); self.c.save()
        (self.out / (self.name + '.svg')).write_text('\n'.join(self.svg + ['</svg>']), encoding='utf-8')
        doc = pypdfium2.PdfDocument(self.out / (self.name + '.pdf')); assert len(doc) == 1
        doc[0].render(scale=scale).to_pil().save(self.out / (self.name + '.png'))


# ---------------------------------------------------------------- parts of a graph card
def heading(p, x0, y0, w, title, note, lines=2):
    """The title of a graph (its takeaway) and one line on how to read it. Returns x of the text and y below the note."""
    x = x0 + 20
    y = p.para(x, y0 + 31, title, w - 40, 18, 23, INK, max_lines=2, bold=True)
    y = p.para(x, y + 1, note, w - 40, 12, 16, max_lines=lines)
    return x, y


def caption(p, x0, y0, w, h, s, lines=2):
    """One or two lines at the bottom of a graph card."""
    p.para(x0 + 20, y0 + h - 14 - 16 * (lines - 1), s, w - 40, 12, 16, max_lines=lines)


def legend(p, x, y, items):
    for col, name in items:
        p.box(x, y - 9, 10, 10, col); x = p.text(x + 16, y, name, 12, INK) + 20
    return x


def frame(out, name, corner, title, subtitle):
    """The page with its title lines; returns the Page."""
    p = Page(out, name, 1600, 900, corner.title(), count=True); p.box(0, 0, 1600, 900, BG); p.box(0, 0, 12, 900, B)
    p.text(48, 37, 'UMDAC DATATHON 2026', 14, B, True); p.text(1552, 37, corner, 13, M, True, 'end')
    p.text(48, 87, title, 35, bold=True, fit=1504)
    p.text(48, 119, subtitle, 18, M, fit=1504)
    return p


def closing(p, head, text, foot, lines=2):
    """The paragraph with the limits and the footer line. Returns the y where the cards above must end."""
    first = 848 - 18 * (lines - 1)
    p.text(48, first - 20, head, 12, B, True)
    p.para(48, first, text, 1504, 13, 18, INK, max_lines=lines)
    p.line(48, 863, 1552, 863)
    p.para(48, 881, foot, 1504, 11, 14, M, max_lines=1)
    return first - 46


TAGS = {'exact': INK, 'holds': B, 'reading': O}     # the three levels of confidence: exact in the file; holds when tested; our reading


def tag(p, x, y, level, label, reason, room):
    tw = width(label, 10, True) + 16
    p.box(x, y - 12, tw, 17, TAGS[level], 8); p.text(x + tw / 2, y, label, 10, WHITE, True, 'middle')
    p.text(x + tw + 9, y + 1, reason, 12, M, fit=room - tw - 9)


def dashboard(out, name, corner, title, subtitle, columns, limits, foot, limit_lines=2):
    """A page of two or three findings. Each column: dict(head, number, rule, tag=(level, label, reason), graph=(file name, draw function))."""
    p = frame(out, name, corner, title, subtitle)
    bottom = closing(p, 'LIMITS OF THESE RULES', limits, foot, limit_lines)
    n = len(columns); assert n in (2, 3)
    W = 486 if n == 3 else 741; xs = (48, 557, 1066) if n == 3 else (48, 811)
    TOP = 142; FIND = 158; GRAPH = bottom - (TOP + FIND + 12)
    for x, col in zip(xs, columns):
        p.box(x, TOP, W, FIND, BAND, 7)
        p.text(x + 19, TOP + 24, col['head'], 12, B, True, fit=W - 38)
        p.text(x + 19, TOP + 61, col['number'], 31, B, True, fit=W - 38)
        p.para(x + 19, TOP + 84, col['rule'], W - 38, 13.5, 18.5, INK, max_lines=3)
        level, label, reason = col['tag']
        tag(p, x + 19, TOP + FIND - 15, level, label, reason, W - 38)
        p.box(x, TOP + FIND + 12, W, GRAPH, WHITE, 9); col['graph'][1](p, x, TOP + FIND + 12, W, GRAPH)
    p.save(1.5)
    for col in columns:                                   # each graph also as a file of its own, for the slides
        graph_name, draw = col['graph']
        q = Page(out, graph_name, W, GRAPH, graph_name); q.box(0, 0, W, GRAPH, WHITE); draw(q, 0, 0, W, GRAPH); q.save(3)
    finish(out, name)


def finish(out, name):
    assert not PROBLEMS, 'text does not fit:\n' + '\n'.join(sorted(set(PROBLEMS)))
    print(Path(out) / (name + '.png'), '| words on the page:', sum(len(s.split()) for s in WORDS))


def bars(p, x, y, w, rows, ceiling, pitch=46, bar=16):
    """Rows of one bar each, with the name on the line above the bar. rows: (name, value, shown, colour) or (name, value, shown, colour, note).
    Returns the y below the last row."""
    room = max(width(r[2], 12.5, True) for r in rows) + 12
    for name, v, shown, col, *note in rows:
        end = p.text(x, y + 11, name, 12.5, INK, True, fit=w)
        if note and note[0]: p.text(end + 8, y + 11, note[0], 11.5, M, fit=x + w - end - 8)
        length = max((w - room) * v / ceiling, 2)
        p.box(x, y + 18, length, bar, col, 3)
        p.text(x + length + 8, y + 18 + bar - 3.5, shown, 12.5, INK, True)
        y += pitch
    return y
