"""Record every value drawn on the 11 dashboard pages, each chart's title, period and legend, and each page's business rule. Writes chart_values.csv."""
import sys, csv, json, re, math
from pathlib import Path
D = Path(sys.argv[1]); OUTD = Path(sys.argv[2]); OUTD.mkdir(exist_ok=True)
sys.path.insert(0, str(D))
import layout_v4 as L
CUR = {'chart': None, 'title': None, 'note': None}; SEEN = set(); VALS = []; RULES = {}; CHARTS = {}; LEG = {}
def strip(s): return re.sub(r'\*\*', '', s or '').replace('’', "'")
def add(chart, order, label, series, value, shown, colour=None):
    VALS.append(dict(chart=chart, order=order, label=strip(str(label)), series=strip(series), value=float(value), shown=strip(str(shown)), colour=colour or ''))
oh, ob, op, ol = L.heading, L.hbars, L.pair_bars, L.legend
def heading(p, x0, y0, w, title, note, note_lines=2):
    if CUR['chart'] and CUR['title'] is None: CUR['title'], CUR['note'] = strip(title), strip(note)
    return oh(p, x0, y0, w, title, note, note_lines)
def legend(p, x, y, items, size=11.5):
    if CUR['chart']: LEG.setdefault(CUR['chart'], []).extend((c, strip(t)) for c, t in items)
    return ol(p, x, y, items, size)
def hbars(p, x, y, w, rows, ceiling=100, pitch=46, bar=16, name_size=12):
    if CUR['chart']:
        for k, (name, v, shown, col, *note) in enumerate(rows): add(CUR['chart'], k, name, '', v, shown, col)
    return ob(p, x, y, w, rows, ceiling, pitch, bar, name_size)
def pair_bars(p, x, y, w, groups, cols, pitch=64, bar=14, fmt=lambda v: f'{v:.1f}%', ceiling=100):
    if CUR['chart']:
        for k, (name, vals, *rest) in enumerate(groups):
            gcols = rest[1] if len(rest) > 1 and rest[1] else cols
            for s, (v, col) in enumerate(zip(vals, gcols)): add(CUR['chart'], k, name, f'#{s}', v, fmt(v), col)
    return op(p, x, y, w, groups, cols, pitch, bar, fmt, ceiling)
def make_vbars(orig):
    def vbars(p, left, right, top, bottom, cats, series, ceiling, ticks, fmt=lambda t: f'{t}%', bar=22, label=lambda v: f'{v:.1f}', label_series=None):
        if CUR['chart']:
            for i, name in enumerate(cats):
                for s, (col, vals) in enumerate(series): add(CUR['chart'], i, name, f'#{s}', vals[i], label(vals[i]), col)
        return orig(p, left, right, top, bottom, cats, series, ceiling, ticks, fmt, bar, label, label_series)
    return vbars
op_page = L.page
def page(out, name, group, scope, title, subtitle, rule_rows, rule_tags, charts, boxes, foot):
    wrapped = []
    for k, (gname, fn) in enumerate(charts, 1):
        def w(p, x0, y0, ww, h, fn=fn, gname=gname, k=k):
            first = gname not in SEEN
            g = fn.__globals__
            if 'vbars' in g and not getattr(g['vbars'], '_rec', False):
                vb = make_vbars(g['vbars']); vb._rec = True; g['vbars'] = vb
            if first: CUR.update(chart=gname, title=None, note=None)
            r = fn(p, x0, y0, ww, h)
            if first:
                CHARTS[gname] = dict(page=name, group=group, number=k, period=L.PERIOD.get(gname, ''), title=CUR['title'], note=CUR['note'])
                SEEN.add(gname)
            CUR['chart'] = None
            return r
        wrapped.append((gname, w))
    rr = dict(rule_rows)
    RULES[name] = dict(group=group, page_title=strip(title), subtitle=strip(subtitle), when=strip(rr.get('WHEN')), then=strip(rr.get('THEN')),
                       july_test=strip(rr.get('JULY TEST') or rr.get('ACCOUNT TEST')), baseline=strip(rr.get('BASELINE')), confidence=', '.join(rule_tags[0]),
                       **{b[0].lower().replace(' ', '_'): strip(b[1]) for b in boxes})
    return op_page(out, name, group, scope, title, subtitle, rule_rows, rule_tags, wrapped, boxes, foot)
L.heading, L.hbars, L.pair_bars, L.page, L.legend = heading, hbars, pair_bars, page, legend
import pages, pages_more
G, M = vars(pages), vars(pages_more)
got = {v['chart'] for v in VALS}
# charts drawn by hand: take their data from the page modules
def manual(chart, rows):
    if chart in got: return
    for r in rows: add(chart, *r)
manual('routing_v4_chart_03', [(i, r['banks'], 'Actual', a, f'{a:.1f}%', L.BLUE) for i, (r, a) in enumerate(zip(G['by_banks'], G['hp_actual']))] +
                              [(i, r['banks'], 'Rule: 5% at each place', b, f'{b:.1f}%', L.ORANGE) for i, (r, b) in enumerate(zip(G['by_banks'], G['hp_rule']))])
hab = sorted(G['HAB']['rows'], key=lambda r: -r['before'])[:20]
manual('currency_v4_chart_03', [(i, r.get('country', r.get('code', i)), 'Before July', 100 * r['before'], f"{100 * r['before']:.1f}%", L.SOFT) for i, r in enumerate(hab)] +
                               [(i, r.get('country', r.get('code', i)), 'July', 100 * r['july'], f"{100 * r['july']:.1f}%", L.BLUE) for i, r in enumerate(hab)])
B = G['BELL']; tot = sum(B['n']); sd = G['sd']
manual('amounts_v4_chart_02', [(i, f'{z * sd:+.1f}', 'Payments in the file', 100 * n / tot, f'{100 * n / tot:.2f}%', L.BLUE) for i, (z, n) in enumerate(zip(B['z'], B['n']))] +
                              [(i, f'{z * sd:+.1f}', 'Exact bell curve', 100 * 0.2 * math.exp(-z * z / 2) / math.sqrt(2 * math.pi), f'{100 * 0.2 * math.exp(-z * z / 2) / math.sqrt(2 * math.pi):.2f}%', L.ORANGE) for i, z in enumerate(B['z'])])
eu = sorted(G['euro'], key=lambda e: e['typical_usd'])
manual('amounts_v4_chart_03', [(i, e['country'], 'Euro country', e['typical_usd'], f"{e['typical_usd']:,.0f}", L.BLUE) for i, e in enumerate(eu)])
manual('duration_v4_chart_03', [(i, f"{float(r['bin_from_seconds']):.0f} to {float(r['bin_to_seconds']):.0f} s", 'Fast banks', int(r['fast_banks']), r['fast_banks'], L.LIGHT_O) for i, r in enumerate(G['bins'])] +
                               [(i, f"{float(r['bin_from_seconds']):.0f} to {float(r['bin_to_seconds']):.0f} s", 'Slow banks', int(r['slow_banks']), r['slow_banks'], L.ORANGE) for i, r in enumerate(G['bins'])])
PD = M['PD']
manual('party_details_v4_chart_02', [(i, f"{r['bank_country']} to {r['most_common_tag']}", "Share of receivers in that country", PD.partner[r['bank_country']]['share_percent'], f"{PD.partner[r['bank_country']]['share_percent']:.0f}%", L.ORANGE) for i, r in enumerate(PD.ladder)])
rows = []
for name, b in (('Business names', PD.names), ('Addresses', PD.addresses)):
    for k, c in enumerate((32, 33, 34, 35)):
        miss = b['checked'] - b[f'fit_cut_{c}']; rows.append((k, f'Cut after {c}', name, miss, f'{miss:,}', L.ORANGE if c == 33 else L.SOFT))
manual('party_details_v4_chart_03', rows)
IN = M['IN']
manual('institutions_v4_chart_01', [(i, n, "Sender's bank missing", a, f'{a:.2f}%', L.BLUE) for i, (n, _, a, b) in enumerate(IN.N['groups'])] +
                                   [(i, n, "Receiver's bank missing", b, f'{b:.2f}%', L.LIGHT_B) for i, (n, _, a, b) in enumerate(IN.N['groups'])])
SC = M['SC']; parts = ['Individual to individual', 'Individual to business', 'Business to individual', 'Business to business']
rows = []
for i, name in enumerate(SC.SCAMS + ('No anomaly label',)):
    n, *counts = SC.types[name]
    for pn, k in zip(parts, counts): rows.append((i, name, pn, 100 * k / n, f'{100 * k / n:.0f}%', L.BLUE))
manual('scams_v4_chart_02', rows)
a = SC.against
manual('scams_v4_chart_03', [(k - 1, k, 'Actual', a[k], f'{a[k]:.2f}', L.BLUE) for k in range(1, 9)] + [(k - 1, k, 'Rule: 1.5 times the one before', a[1] * 1.5 ** (k - 1), f'{a[1] * 1.5 ** (k - 1):.2f}', L.ORANGE) for k in range(1, 9)])
# series names from the legend colours
for v in VALS:
    if v['series'].startswith('#') or not v['series']:
        names = {c: t for c, t in LEG.get(v['chart'], [])}
        v['series'] = names.get(v['colour'], v['series'] if not v['series'].startswith('#') else '') or ''
ROLE = {L.ORANGE: 'Recovered rule', L.LIGHT_O: 'Recovered rule', L.BLUE: 'The file', L.LIGHT_B: 'The file', L.SOFT: 'Baseline or rival'}
missing = [c for c in CHARTS if c not in {v['chart'] for v in VALS}]
print(len(CHARTS), 'charts,', len(VALS), 'values; missing:', missing)
TITLE = {'parties_v4': 'Parties', 'party_details_v4': 'Party details', 'routing_v4': 'Routing', 'institutions_v4': 'Institutions', 'currency_v4': 'Currency',
         'amounts_v4': 'Amounts I', 'amounts2_v4': 'Amounts II', 'time_v4': 'Time', 'duration_v4': 'Duration', 'scams_v4': 'Scams', 'payment_errors_v4': 'Payment errors'}
ORDER = list(TITLE)
with open(OUTD / 'chart_values.csv', 'w', newline='', encoding='utf-8') as f:
    wr = csv.writer(f)
    wr.writerow(['Page number', 'Feature group', 'Chart', 'Chart title', 'How to read', 'Period', 'Category', 'Category order', 'Series', 'Role', 'Value', 'Value shown',
                 'Rule: when', 'Rule: then', 'July test', 'Baseline', 'Confidence', 'Economic interpretation', 'Banking practice', 'Limits'])
    for v in VALS:
        c = CHARTS[v['chart']]; r = RULES[c['page']]
        wr.writerow([ORDER.index(c['page']) + 1, TITLE[c['page']], f"{TITLE[c['page']]} {c['number']:02d}", re.sub(r'^\d\d\s+', '', c['title']), c['note'], c['period'],
                     v['label'], v['order'], v['series'] or 'Value', ROLE.get(v['colour'], 'Baseline or rival'), round(v['value'], 6), v['shown'],
                     r['when'], r['then'], r['july_test'], r['baseline'], r['confidence'], r.get('economic_interpretation', ''), r.get('banking_practice', ''), r.get('limits', '')])
print('rows', len(VALS))
