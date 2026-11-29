"""Interactive Tableau workbook, version 6, over two aggregate CSV files (no payment rows).

chart_values.csv: every value drawn on the 11 dashboard pages (captured from the build), with each page's rule and boxes.
audit.csv: results by feature group, the 26 structural checks, the 44 comparisons against chance, the final-round
tests and the outside sources (build_audit.py).

Dashboards: 'Search' (type any word: matching rules and every matching value), 'Explorer' (choose a page: rule, three
native charts, readings), 'Rule lookup' (all rules, by confidence), 'Audit' (choose a section; the search box also filters it).
Usage: python make_interactive_v6.py CHART_CSV AUDIT_CSV OUTPUT_DIR DEVICE_DIR
Writes the .twb with its two CSV files (read from DEVICE_DIR) and a packaged .twbx that carries both CSV files.
"""
import csv, html, shutil, sys, uuid, zipfile
from pathlib import Path

CSV, ACSV, OUT, DEVICE_DIR = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4].rstrip('/')
rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
arows = list(csv.DictReader(open(ACSV, encoding='utf-8')))
PAGES = [p for _, p in sorted({(int(r['Page number']), r['Feature group']) for r in rows})]
SECTIONS = sorted({r['Section'] for r in arows})
e = lambda s: html.escape(s, quote=True)
uid = lambda: '{' + str(uuid.uuid4()).upper() + '}'
NAVY, GREY_T, TEAL, ORANGE = '#0E2A47', '#5B6B7F', '#0A8C8C', '#E8780A'
HEAD = 'UMDAC DATATHON 2026  ·  TEAM PEARSEN  ·  10 MILLION PAYMENTS, APRIL TO JULY 2023'


class Source:
    """One CSV data source: columns, types and calculated fields."""
    def __init__(self, key, caption, filename, columns, types, calcs):
        self.ds, self.ts, self.caption, self.filename = f'federated.0pearsen0{key}', f'textscan.0pearsen0{key}', caption, filename
        self.cols, self.types, self.calcs = columns, types, calcs

    def dt(self, c): return self.types.get(c, 'string')
    def role(self, c): return 'measure' if c in self.types else 'dimension'
    def kind(self, c): return 'quantitative' if c in self.types else 'nominal'
    def ref(self, n, agg='none', t='nk'): return f"[{self.ds}].{e(f'[{agg}:{n}:{t}]')}"

    def calc_xml(self, n, ind):
        cap, dt, f = self.calcs[n]
        return f"{ind}<column caption='{e(cap)}' datatype='{dt}' name='[{n}]' role='dimension' type='nominal'><calculation class='tableau' formula='{e(f)}' /></column>\n"

    def col_xml(self, c, ind): return f"{ind}<column datatype='{self.dt(c)}' name='{e('[' + c + ']')}' role='{self.role(c)}' type='{self.kind(c)}' />\n"

    def relation(self):
        cols = ''.join(f"            <column datatype='{self.dt(c)}' name='{e(c)}' ordinal='{k}' />\n" for k, c in enumerate(self.cols))
        return (f"<relation connection='{self.ts}' name='{self.filename}' table='[{self.filename.replace('.', '#')}]' type='table'>\n"
                f"          <columns character-set='UTF-8' header='yes' locale='en_GB' separator=','>\n{cols}          </columns>\n        </relation>\n")

    def xml(self, extra=('', '')):
        RT = {'string': 129, 'integer': 20, 'real': 5}
        def mrec(k, c):
            t = self.dt(c)
            more = "            <scale>1</scale>\n            <width>1073741823</width>\n" if t == 'string' else ''
            coll = "            <collation flag='0' name='LEN_RGB' />\n" if t == 'string' else ''
            return (f"          <metadata-record class='column'>\n            <remote-name>{e(c)}</remote-name>\n            <remote-type>{RT[t]}</remote-type>\n"
                    f"            <local-name>{e('[' + c + ']')}</local-name>\n            <parent-name>[{self.filename}]</parent-name>\n            <remote-alias>{e(c)}</remote-alias>\n"
                    f"            <ordinal>{k}</ordinal>\n            <local-type>{t}</local-type>\n            <aggregation>{'Sum' if t != 'string' else 'Count'}</aggregation>\n{more}"
                    f"            <contains-null>true</contains-null>\n{coll}            <object-id>[Migrated Data]</object-id>\n          </metadata-record>\n")
        cap = ("          <metadata-record class='capability'>\n            <remote-name />\n            <remote-type>0</remote-type>\n"
               f"            <parent-name>[{self.filename}]</parent-name>\n            <remote-alias />\n            <aggregation>Count</aggregation>\n            <contains-null>true</contains-null>\n"
               "            <attributes>\n              <attribute datatype='string' name='character-set'>&quot;UTF-8&quot;</attribute>\n"
               "              <attribute datatype='string' name='collation'>&quot;en_GB&quot;</attribute>\n              <attribute datatype='string' name='field-delimiter'>&quot;,&quot;</attribute>\n"
               "              <attribute datatype='string' name='header-row'>&quot;true&quot;</attribute>\n              <attribute datatype='string' name='locale'>&quot;en_GB&quot;</attribute>\n"
               "              <attribute datatype='string' name='single-char'>&quot;&quot;</attribute>\n            </attributes>\n          </metadata-record>\n")
        rel = self.relation()
        return (f"  <datasource caption='{e(self.caption)}' inline='true' name='{self.ds}' version='18.1'>\n    <connection class='federated'>\n      <named-connections>\n"
                f"        <named-connection caption='{self.filename[:-4]}' name='{self.ts}'>\n          <connection class='textscan' directory='{e(DEVICE_DIR)}' filename='{self.filename}' password='' server='' />\n"
                f"        </named-connection>\n      </named-connections>\n      {rel}      <metadata-records>\n{cap}" + ''.join(mrec(k, c) for k, c in enumerate(self.cols)) +
                "      </metadata-records>\n    </connection>\n    <aliases enabled='yes' />\n" + ''.join(self.col_xml(c, '    ') for c in self.cols) +
                ''.join(self.calc_xml(n, '    ') for n in self.calcs) +
                "    <column caption='Migrated Data' datatype='table' name='[__tableau_internal_object_id__].[Migrated Data]' role='measure' type='quantitative' />\n" + extra[0] +
                "    <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />\n" + extra[1] +
                "    <semantic-values>\n      <semantic-value key='[Country].[Name]' value='&quot;Malaysia&quot;' />\n    </semantic-values>\n"
                f"    <object-graph>\n      <objects>\n        <object caption='Migrated Data' id='Migrated Data'>\n          <properties context=''>\n            {rel}          </properties>\n"
                "        </object>\n      </objects>\n    </object-graph>\n  </datasource>\n")


def pmembers(vals): return ''.join(f"        <member value='&quot;{e(v)}&quot;' />\n" for v in vals)
def param_list(name, cap, vals, ind):
    return (f"{ind}<column caption='{cap}' datatype='string' name='[{name}]' param-domain-type='list' role='measure' type='nominal' value='&quot;{e(vals[0])}&quot;'>\n"
            f"{ind}  <calculation class='tableau' formula='&quot;{e(vals[0])}&quot;' />\n{ind}  <members>\n{pmembers(vals)}{ind}  </members>\n{ind}</column>\n")
def param_any(name, cap, ind):
    return (f"{ind}<column caption='{cap}' datatype='string' name='[{name}]' param-domain-type='any' role='measure' type='nominal' value='&quot;&quot;'>\n"
            f"{ind}  <calculation class='tableau' formula='&quot;&quot;' />\n{ind}</column>\n")
CONF = ['All', 'exact', 'holds', 'reading']
def params(ind): return (param_list('Parameter_page', 'Page', PAGES, ind) + param_list('Parameter_conf', 'Confidence', CONF, ind)
                         + param_any('Parameter_search', 'Search', ind) + param_list('Parameter_section', 'Audit section', SECTIONS, ind))

SEARCH = "[Parameters].[Parameter_search]"
def searchable_text(fields):
    return ' + " " + '.join(f'IFNULL([{field}], "")' for field in fields)


TEXT = searchable_text(('Feature group', 'Rule: when', 'Rule: then', 'July test', 'Baseline', 'Confidence',
                        'Economic interpretation', 'Banking practice', 'Limits', 'Chart title', 'How to read',
                        'Category', 'Series', 'Value shown'))
VC = {'Calc_page': ('On this page', 'boolean', '[Feature group] = [Parameters].[Parameter_page]'),
      'Calc_bar': ('Bar', 'string', "IF [Series] = 'Value' THEN [Category] ELSE [Category] + '  ·  ' + [Series] END"),
      'Calc_conf': ('Confidence chosen', 'boolean', "[Parameters].[Parameter_conf] = 'All' OR CONTAINS([Confidence], [Parameters].[Parameter_conf])"),
      'Calc_blank': ('Blank', 'string', "' '"),
      'Calc_match': ('Matches the search', 'boolean', f"TRIM({SEARCH}) = '' OR CONTAINS(LOWER({TEXT}), LOWER(TRIM({SEARCH})))")}
for k in (1, 2, 3):
    VC[f'Calc_c{k}'] = (f'Chart {k:02d} of this page', 'boolean', f"[Feature group] = [Parameters].[Parameter_page] AND RIGHT([Chart], 2) = '{k:02d}'")
ATEXT = searchable_text(('Section', 'Item', 'Detail', 'Value', 'Comparison', 'Unit', 'Outcome'))
AC = {'Calc_section': ('In this section and the search', 'boolean',
                       f"[Section] = [Parameters].[Parameter_section] AND (TRIM({SEARCH}) = '' OR CONTAINS(LOWER({ATEXT}), LOWER(TRIM({SEARCH}))))"),
      'Calc_gaps': ('A comparison against chance', 'boolean', "LEFT([Section], 1) = '3'"),
      'Calc_ablank': ('Blank', 'string', "' '"),
      'Calc_adetail': ('Details', 'string', "IFNULL([Detail], '')"), 'Calc_avalue': ('Result', 'string', "IFNULL([Value], '')"),
      'Calc_acomp': ('Compared with', 'string', "IFNULL([Comparison], '')"), 'Calc_alink': ('Source link', 'string', "IFNULL([Link], '')")}
V = Source('values', 'Dashboard chart values', 'chart_values.csv', list(rows[0]), {'Page number': 'integer', 'Category order': 'integer', 'Value': 'real'}, VC)
A = Source('audit', 'Audit', 'audit.csv', list(arows[0]), {'Order': 'integer', 'Number': 'real'}, AC)


def inst(n, agg='none', t='nk'):
    return f"            <column-instance column='[{e(n)}]' derivation='{'Sum' if agg == 'sum' else 'None'}' name='{e(f'[{agg}:{n}:{t}]')}' pivot='key' type='{'quantitative' if t == 'qk' else 'nominal'}' />\n"
def deps(src, fields, calcs, insts):
    out = ("          <datasource-dependencies datasource='Parameters'>\n" + params('            ') + "          </datasource-dependencies>\n"
           f"          <datasource-dependencies datasource='{src.ds}'>\n")
    out += ''.join(src.col_xml(c, '            ') for c in fields) + ''.join(src.calc_xml(n, '            ') for n in calcs)
    out += ''.join(inst(*i) if isinstance(i, tuple) else inst(i) for i in insts)
    return out + "          </datasource-dependencies>\n"
def bfilter(src, n): return (f"          <filter class='categorical' column='{src.ref(n)}'>\n            <groupfilter function='member' level='[none:{n}:nk]' member='true' "
                             f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />\n          </filter>\n")
def title(runs): return "      <layout-options>\n        <title>\n          <formatted-text>\n" + ''.join(f"            <run{a}>{t}</run>\n" for a, t in runs) + "          </formatted-text>\n        </title>\n      </layout-options>\n"
def ws(name, ttl, src, fields, calcs, insts, filters, mark, enc, rows_, cols_, extra_view=''):
    flt = ''.join(bfilter(src, f) for f in filters)
    slices = ''.join(f"            <column>{src.ref(f)}</column>\n" for f in filters)
    return (f"    <worksheet name='{e(name)}'>\n{ttl}      <table>\n        <view>\n          <datasources>\n            <datasource caption='{e(src.caption)}' name='{src.ds}' />\n"
            f"            <datasource name='Parameters' />\n          </datasources>\n{deps(src, fields, calcs, insts)}{flt}{extra_view}"
            f"          <slices>\n{slices}          </slices>\n          <aggregation value='true' />\n        </view>\n        <style />\n"
            f"        <panes>\n          <pane selection-relaxation-option='selection-relaxation-allow'>\n            <view>\n              <breakdown value='auto' />\n            </view>\n"
            f"            <mark class='{mark}' />\n            <encodings>\n{enc}            </encodings>\n            <style>\n              <style-rule element='mark'>\n"
            f"                <format attr='mark-labels-show' value='true' />\n                <format attr='mark-labels-cull' value='false' />\n              </style-rule>\n            </style>\n"
            f"          </pane>\n        </panes>\n        <rows>{rows_}</rows>\n        <cols>{cols_}</cols>\n      </table>\n      <simple-id uuid='{uid()}' />\n    </worksheet>\n")

sheets, R = [], V.ref
# Explorer: three charts, the rule band and three reading boxes follow the Page parameter
for k in (1, 2, 3):
    f = ['Chart', 'Feature group', 'Category', 'Category order', 'Series', 'Role', 'Value', 'Value shown', 'Chart title', 'How to read', 'Period']
    t = title([(f" bold='true' fontcolor='{TEAL}' fontsize='11'", f"{k:02d}   PERIOD: &lt;{R('Period')}&gt;"),
               (f" bold='true' fontcolor='{NAVY}' fontsize='13'", f"Æ&#10;&lt;{R('Chart title')}&gt;"),
               (f" fontcolor='{GREY_T}' fontsize='10'", f"Æ&#10;&lt;{R('How to read')}&gt;")])
    enc = (f"              <color column='{R('Role')}' />\n              <text column='{R('Value shown')}' />\n"
           + ''.join(f"              <lod column='{R(n)}' />\n" for n in ('Series', 'Period', 'Chart title', 'How to read')))
    sheets.append(ws(f'Chart {k:02d}', t, V, f, ['Calc_page', 'Calc_bar', f'Calc_c{k}'],
                     [f'Calc_c{k}', 'Calc_bar', ('Category order', 'sum', 'qk'), ('Value', 'sum', 'qk'), 'Role', 'Value shown', 'Series', 'Period', 'Chart title', 'How to read'],
                     [f'Calc_c{k}'], 'Bar', enc, R('Calc_bar'), R('Value', 'sum', 'qk'),
                     f"          <computed-sort column='{R('Calc_bar')}' direction='ASC' using='{R('Category order', 'sum', 'qk')}' />\n"))
rf = ['Feature group', 'Rule: when', 'Rule: then', 'July test', 'Baseline', 'Confidence', 'Economic interpretation', 'Banking practice', 'Limits']
lod = ''.join(f"              <lod column='{R(n)}' />\n" for n in rf)
band = title([(f" bold='true' fontcolor='{TEAL}' fontsize='11'", f"THE BUSINESS RULE  ·  &lt;{R('Feature group')}&gt;  ·  confidence: &lt;{R('Confidence')}&gt;"),
              (f" bold='true' fontcolor='{TEAL}' fontsize='10'", "Æ&#10;WHEN   "), (f" fontcolor='{NAVY}' fontsize='13'", f"&lt;{R('Rule: when')}&gt;"),
              (f" bold='true' fontcolor='{TEAL}' fontsize='10'", "Æ&#10;THEN   "), (f" fontcolor='{NAVY}' fontsize='13'", f"&lt;{R('Rule: then')}&gt;"),
              (f" bold='true' fontcolor='{TEAL}' fontsize='10'", "Æ&#10;JULY TEST   "), (f" fontcolor='{NAVY}' fontsize='13'", f"&lt;{R('July test')}&gt;"),
              (f" bold='true' fontcolor='{TEAL}' fontsize='10'", "Æ&#10;BASELINE   "), (f" fontcolor='{NAVY}' fontsize='13'", f"&lt;{R('Baseline')}&gt;")])
blank = f"              <text column='{R('Calc_blank')}' />\n"
sheets.append(ws('Business rule', band, V, rf, ['Calc_page', 'Calc_blank'], ['Calc_page', 'Calc_blank'] + rf, ['Calc_page'], 'Text', blank + lod, '', ''))
for name in ('Economic interpretation', 'Banking practice', 'Limits'):
    t = title([(f" bold='true' fontcolor='{ORANGE if name.startswith('Economic') else TEAL}' fontsize='11'", name.upper()),
               (f" fontcolor='{NAVY}' fontsize='12'", f"Æ&#10;&lt;{R(name)}&gt;")])
    sheets.append(ws(name, t, V, rf, ['Calc_page', 'Calc_blank'], ['Calc_page', 'Calc_blank'] + rf, ['Calc_page'], 'Text', blank + lod, '', ''))
# Rule lookup
lk = ['Page number', 'Feature group', 'Rule: when', 'Rule: then', 'July test', 'Baseline', 'Confidence']
rows_lk = ' / '.join(R(n, 'none', 'ok') if n == 'Page number' else R(n) for n in lk)
sheets.append(ws('Rule table', title([(f" bold='true' fontcolor='{NAVY}' fontsize='15'", 'All recovered rules, by dashboard page'),
                                        (f" fontcolor='{GREY_T}' fontsize='11'", "Æ&#10;exact = in every payment of the group; holds = learned before July, tested on July; reading = interpretation.")]),
                 V, lk, ['Calc_conf', 'Calc_blank'], ['Calc_conf', 'Calc_blank', ('Page number', 'none', 'ok')] + lk[1:], ['Calc_conf'], 'Text', blank, rows_lk, ''))
# Search: matching rules and every matching value
sr = ['Page number', 'Feature group', 'Rule: then', 'July test', 'Confidence']
rows_sr = ' / '.join(R(n, 'none', 'ok') if n == 'Page number' else R(n) for n in sr)
sheets.append(ws('Search results', title([(f" bold='true' fontcolor='{NAVY}' fontsize='14'", 'Rules that match the search'),
                                            (f" fontcolor='{GREY_T}' fontsize='10'", f"Æ&#10;Searched: &lt;{SEARCH}&gt;  ·  open the page in Explorer to see its charts")]),
                 V, sr, ['Calc_match', 'Calc_blank'], ['Calc_match', 'Calc_blank', ('Page number', 'none', 'ok')] + sr[1:], ['Calc_match'], 'Text', blank, rows_sr, ''))
mv = ['Feature group', 'Chart title', 'Category', 'Series', 'Value shown']
sheets.append(ws('Matching values', title([(f" bold='true' fontcolor='{NAVY}' fontsize='14'", 'Values on the matching pages and charts'),
                                             (f" fontcolor='{GREY_T}' fontsize='10'", 'Æ&#10;Feature group, chart, category, series and the value shown on the dashboard')]),
                 V, mv, ['Calc_match', 'Calc_blank'], ['Calc_match', 'Calc_blank'] + mv, ['Calc_match'], 'Text', blank, ' / '.join(R(n) for n in mv), ''))
# Audit
AR = A.ref
at = ['Order', 'Item', 'Calc_adetail', 'Calc_avalue', 'Calc_acomp', 'Outcome', 'Calc_alink']
at_fields = ['Order', 'Item', 'Detail', 'Value', 'Comparison', 'Unit', 'Outcome', 'Link']
rows_at = ' / '.join(AR(n, 'none', 'ok') if n == 'Order' else AR(n) for n in at)
ablank = f"              <text column='{AR('Calc_ablank')}' />\n"
sheets.append(ws('Audit table', title([(f" bold='true' fontcolor='{NAVY}' fontsize='14'", f"&lt;{AR('Section')}&gt;"),
                                         (f" fontcolor='{GREY_T}' fontsize='10'", 'Æ&#10;Choose a section at the top right; the search box filters this table too.')]),
                 A, at_fields + ['Section'], ['Calc_section', 'Calc_ablank', 'Calc_adetail', 'Calc_avalue', 'Calc_acomp', 'Calc_alink'],
                 ['Calc_section', 'Calc_ablank', ('Order', 'none', 'ok')] + at[1:] + ['Section'], ['Calc_section'], 'Text',
                 ablank + f"              <lod column='{AR('Section')}' />\n", rows_at, ''))
genc = (f"              <color column='{AR('Outcome')}' />\n              <text column='{AR('Value')}' />\n"
        f"              <lod column='{AR('Comparison')}' />\n              <lod column='{AR('Detail')}' />\n")
sheets.append(ws('Gaps against chance', title([(f" bold='true' fontcolor='{NAVY}' fontsize='14'", 'Largest gap of three rebuilds in each of the 44 comparisons'),
                                                 (f" fontcolor='{GREY_T}' fontsize='10'", 'Æ&#10;Percentage points. Hover for the measure and the chance benchmark.')]),
                 A, ['Section', 'Item', 'Order', 'Number', 'Outcome', 'Value', 'Comparison', 'Detail'], ['Calc_gaps'],
                 ['Calc_gaps', 'Item', ('Order', 'sum', 'qk'), ('Number', 'sum', 'qk'), 'Outcome', 'Value', 'Comparison', 'Detail'], ['Calc_gaps'], 'Bar', genc,
                 AR('Item'), AR('Number', 'sum', 'qk'), f"          <computed-sort column='{AR('Item')}' direction='ASC' using='{AR('Order', 'sum', 'qk')}' />\n"))

Z = lambda x, y, w, h: f"h='{int(h * 100000 / 900)}' w='{int(w * 100000 / 1600)}' x='{int(x * 100000 / 1600)}' y='{int(y * 100000 / 900)}'"
def zone(i, x, y, w, h, name): return f"          <zone {Z(x, y, w, h)} id='{i}' name='{e(name)}' show-title='true' />\n"
def head(i, note): return (f"          <zone {Z(48, 14, 1000, 60)} id='{i}' type-v2='text'><formatted-text><run bold='true' fontcolor='{TEAL}' fontsize='12'>{e(HEAD)}</run>"
                           f"<run fontcolor='{GREY_T}' fontsize='11'>Æ&#10;{e(note)}</run></formatted-text></zone>\n")
def ctrl(i, x, w, param, mode='compact'): return f"          <zone {Z(x, 16, w, 56)} id='{i}' mode='{mode}' param='[Parameters].[{param}]' type-v2='paramctrl' />\n"
def board(name, body):
    # the empty root keeps Tableau from re-tiling; each zone is a sibling placed at its own position (as in the static set that rendered correctly)
    return (f"    <dashboard name='{e(name)}'>\n      <style />\n      <size maxheight='900' maxwidth='1600' minheight='900' minwidth='1600' />\n      <zones>\n"
            f"        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0' />\n{body}      </zones>\n      <simple-id uuid='{uid()}' />\n    </dashboard>\n")
boards = [
    ('Search', head(2, 'Type any word: a rule, a country, a currency, a scam type or a number. The matching rules and the values on their charts are listed.')
     + ctrl(3, 1100, 452, 'Parameter_search', 'type_in') + zone(4, 48, 82, 1504, 300, 'Search results') + zone(5, 48, 392, 1504, 490, 'Matching values')),
    ('Explorer', head(2, 'Choose a dashboard page at the top right; the rule, the three charts and the readings follow it. Hover a bar for its exact value.')
     + ctrl(3, 1180, 372, 'Parameter_page') + zone(4, 48, 82, 1504, 150, 'Business rule') + zone(5, 48, 240, 494, 500, 'Chart 01')
     + zone(6, 553, 240, 494, 500, 'Chart 02') + zone(7, 1058, 240, 494, 500, 'Chart 03') + zone(8, 48, 748, 494, 140, 'Economic interpretation')
     + zone(9, 553, 748, 494, 140, 'Banking practice') + zone(10, 1058, 748, 494, 140, 'Limits')),
    ('Rule lookup', head(2, 'Every recovered rule, its July test and its baseline. Choose a confidence level at the top right.')
     + ctrl(3, 1180, 372, 'Parameter_conf') + zone(4, 48, 82, 1504, 800, 'Rule table')),
    ('Audit', head(2, 'Checks behind the findings: results by group, the rebuild checks, comparisons against chance, the tests and the sources.')
     + ctrl(3, 1060, 260, 'Parameter_section') + ctrl(4, 1330, 222, 'Parameter_search', 'type_in')
     + zone(5, 48, 82, 900, 800, 'Audit table') + zone(6, 958, 82, 594, 800, 'Gaps against chance')),
]
VIEW = {'Search': ['Search results', 'Matching values'], 'Explorer': ['Business rule', 'Chart 01', 'Chart 02', 'Chart 03', 'Economic interpretation', 'Banking practice', 'Limits'],
        'Rule lookup': ['Rule table'], 'Audit': ['Audit table', 'Gaps against chance']}
names = [n for v in VIEW.values() for n in v]
# tables stretch to the zone width; the rule band, the reading boxes and the charts fill their zones
FIT = {n: 'fit-width' for n in ('Search results', 'Matching values', 'Rule table', 'Audit table', 'Chart 03')}
windows = ''.join(f"    <window class='worksheet' name='{e(n)}'>\n      <cards>\n        <edge name='left'>\n          <strip size='160'>\n            <card type='pages' />\n            <card type='filters' />\n            <card type='marks' />\n          </strip>\n        </edge>\n        <edge name='top'>\n          <strip size='2147483647'>\n            <card type='columns' />\n          </strip>\n          <strip size='2147483647'>\n            <card type='rows' />\n          </strip>\n          <strip size='31'>\n            <card type='title' />\n          </strip>\n        </edge>\n      </cards>\n      <simple-id uuid='{uid()}' />\n    </window>\n" for n in names)
windows += ''.join(f"    <window class='dashboard'{' maximized=' + repr('true') if d == 'Search' else ''} name='{e(d)}'>\n      <viewpoints>\n" + ''.join(f"        <viewpoint name='{e(n)}'>\n          <zoom type='{FIT.get(n, 'entire-view')}' />\n        </viewpoint>\n" for n in vp) + f"      </viewpoints>\n      <active id='-1' />\n      <simple-id uuid='{uid()}' />\n    </window>\n"
                   for d, vp in VIEW.items())
palette = {'Recovered rule': '#E8780A', 'The file': '#0866FF', 'Baseline or rival': '#A3B1C6'}
apal = {'above chance': '#E8780A', 'within chance': '#0A8C8C'}
def style(src, field, pal): return (f"    <column-instance column='[{field}]' derivation='None' name='[none:{field}:nk]' pivot='key' type='nominal' />\n",
                                    f"    <style>\n      <style-rule element='mark'>\n        <encoding attr='color' field='[none:{field}:nk]' type='palette'>\n"
                                    + ''.join(f"          <map to='{v}'><bucket>&quot;{e(k)}&quot;</bucket></map>\n" for k, v in pal.items()) + "        </encoding>\n      </style-rule>\n    </style>\n")
pds = "  <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>\n    <aliases enabled='yes' />\n" + params('    ') + "  </datasource>\n"
wb = ("<?xml version='1.0' encoding='utf-8' ?>\n\n<workbook source-build='2026.3.0 (20263.26.1022.1645)' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>\n"
      "  <document-format-change-manifest>\n    <AnimationOnByDefault />\n    <MarkAnimation />\n    <ObjectModelEncapsulateLegacy />\n    <ObjectModelTableType />\n    <SchemaViewerObjectModel />\n    <SetMembershipControl />\n    <SheetIdentifierTracking />\n    <SortTagCleanup />\n    <WindowsPersistSimpleIdentifiers />\n  </document-format-change-manifest>\n"
      "  <preferences>\n    <preference name='ui.encoding.shelf.height' value='24' />\n    <preference name='ui.shelf.height' value='26' />\n  </preferences>\n"
      f"  <datasources>\n{pds}{V.xml(style(V, 'Role', palette))}{A.xml(style(A, 'Outcome', apal))}  </datasources>\n  <worksheets>\n{''.join(sheets)}  </worksheets>\n"
      f"  <dashboards>\n{''.join(board(n, b) for n, b in boards)}  </dashboards>\n  <windows source-height='30'>\n{windows}  </windows>\n</workbook>\n")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'PEARSEN_dashboard_interactive_v6.twb').write_text(wb, encoding='utf-8')
shutil.copy(CSV, OUT / 'chart_values.csv'); shutil.copy(ACSV, OUT / 'audit.csv')
# Packaged copy (.twbx) for another laptop: the two CSV files travel inside it under Data/PEARSEN.
packed = wb.replace(f"directory='{e(DEVICE_DIR)}'", "directory='Data/PEARSEN'")
assert packed.count("directory='Data/PEARSEN'") == 2, 'both data sources must point inside the package'
with zipfile.ZipFile(OUT / 'PEARSEN_dashboard_interactive_v6.twbx', 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('PEARSEN_dashboard_interactive_v6.twb', packed)
    z.write(CSV, 'Data/PEARSEN/chart_values.csv'); z.write(ACSV, 'Data/PEARSEN/audit.csv')
print('pages', len(PAGES), 'values', len(rows), 'audit rows', len(arows), 'sheets', len(sheets))
