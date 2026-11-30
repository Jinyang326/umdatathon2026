"""Build the business-rule map from a Git revision (the current commit by default).

The map shows how version 10 of the generator builds a payment, step by step, from the 21 recovered rules,
what the final-round tests changed, and where each rule appears in the final-round dashboards and the 20-slide
and 15-slide decks. It reads only tracked files with `git show` at the revision (rule notebooks, aggregate
outputs, the generator code and the PDFs) and records their SHA-256 values. It never reads the payment file,
a fitted model or generated payments. The map as submitted on 19 November 2026 was built at cbaeda1.

    python business_rule_map/build.py            # Markdown, JSON, Mermaid, SVG, HTML, page previews
    python business_rule_map/build.py --pdf      # also PNG and PDF of the picture (needs rsvg-convert)

Needs pypdf, pdfplumber, pypdfium2, Pillow and reportlab (font widths for line wrapping).
"""
from pathlib import Path
from io import BytesIO
import argparse, hashlib, html, json, re, shutil, statistics, subprocess
from runpy import run_path
from types import SimpleNamespace
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
DEFAULT_COMMIT = 'HEAD'   # the submitted map was built at cbaeda1 (20 November 2026)
BASE = 'https://github.com/Jinyang326/umdatathon2026'
DATE = '29 November 2026'
DASHBOARD_PDF = 'dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf'
SLIDES_PDF = 'slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf'          # the 20-slide deck
SLIDES15_PDF = 'slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf'     # the 15-slide deck
BACKUP_PDF = 'slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_backup.pdf'

parser = argparse.ArgumentParser()
revision = parser.add_mutually_exclusive_group()
revision.add_argument('--commit', default=DEFAULT_COMMIT)
revision.add_argument('--worktree', action='store_true', help='read and fingerprint local source files')
parser.add_argument('--pdf', action='store_true', help='also write the PNG and the PDF of the picture (rsvg-convert)')
args = parser.parse_args()
COMMIT = subprocess.check_output(['git', 'rev-parse', args.commit], cwd=ROOT, text=True).strip()
SOURCES = {}


def url(path):
    quoted = quote(path, safe='/')
    return quoted if args.worktree else f'{BASE}/blob/{COMMIT}/{quoted}'


def read(path):
    raw = ((ROOT / path).read_bytes() if args.worktree else
           subprocess.check_output(['git', 'show', f'{COMMIT}:{path}'], cwd=ROOT))
    SOURCES[path] = dict(path=path, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), url=url(path))
    return raw


def js(path):
    return json.loads(read(path))


def source(path):
    if path not in SOURCES:
        read(path)
    return SOURCES[path]


def has_source(path):
    if args.worktree:
        return (ROOT / path).is_file()
    return subprocess.run(['git', 'cat-file', '-e', f'{COMMIT}:{path}'], cwd=ROOT,
                          stderr=subprocess.DEVNULL).returncode == 0


# ------------------------------------------------------------------ evidence read at the pinned commit
ledger = js('outputs/final/results_ledger.json')
verification = js('outputs/generation_v10/verification.json')
runs = {seed: js(f'outputs/generation_v10/final-{seed}.json') for seed in (2026, 7, 42)}
payee = js('outputs/generation_v10/payee_history.json')
weekly = js('outputs/r022/weekly_volume.json')
r021 = js('outputs/r021/source_evidence.json')
for path in ['outputs/rival_tests_and_column_sweep/summary.json', 'outputs/r009_r010/receiver_country_followup.json',
             'dashboard/amounts/data/amount_rule_numbers.json', 'GENERATION.md', 'ORGANISER_CLARIFICATIONS.md']:
    read(path)

import pdfplumber, pypdfium2
from pypdf import PdfReader
dash_raw, slides_raw = read(DASHBOARD_PDF), read(SLIDES_PDF)
SUBMITTED = ' '.join(p.extract_text() for r in (PdfReader(BytesIO(dash_raw)), PdfReader(BytesIO(slides_raw))) for p in r.pages)
SUBMITTED = re.sub(r'\s+', ' ', SUBMITTED)


def in_submission(*texts):
    """Every number the map quotes must appear in the dashboard PDF or the 20-slide deck."""
    for t in texts:
        assert t in SUBMITTED, f'not found in the dashboard PDF or the 20-slide deck: {t!r}'


# ------------------------------------------------------------------ the ten feature groups
GROUPS = [
 dict(slide15='B2', id='parties', title='Parties', rules=['R012'], pages=[1], slide=5, result='100% correct', baseline='from the bank: 68.2%'),
 dict(slide15='B3', id='party_details', title='Party details', rules=['R009', 'R010'], pages=[2], slide=6, result='100% correct', baseline="receiver's details: 0.98%"),
 dict(slide15='4', id='routing', title='Routing', rules=['R003', 'R011'], pages=[3], slide=7, result='100% correct', baseline='always Indirect: 87.7%'),
 dict(slide15='B4', id='institutions', title='Institutions', rules=['R017'], pages=[4], slide=8, result='4.97% and 4.96%', baseline='before July: 4.96% and 4.97%'),
 dict(slide15='5', id='currency', title='Currency', rules=['R004', 'R018'], pages=[5], slide=9, result='99.9995% correct', baseline='number of banks alone: 77.8%'),
 dict(slide15='6', id='amounts', title='Amounts', rules=['R001', 'R005', 'R006', 'R007', 'R008'], pages=[6, 7], slide=10, result='38.3% explained', baseline='customer types alone: 21.8%'),
 dict(slide15='7', id='time', title='Time', rules=['R013', 'R022'], pages=[8], slide=11, result='99.9% explained', baseline='without the shift: 77.0%'),
 dict(slide15='8', id='duration', title='Duration', rules=['R002', 'R015'], pages=[9], slide=12, result='98.2% explained', baseline='number of banks alone: 2.2%'),
 dict(slide15='9', id='scams', title='Scams', rules=['R014', 'R016', 'R019'], pages=[10], slide=13, result='57.2% found', baseline='precision 27.3%, baseline 0.043%'),
 dict(slide15='10', id='payment_errors', title='Payment errors', rules=['R014', 'R016', 'R020'], pages=[11], slide=14, result='198 of 198 found', baseline='precision 98.0%, baseline 0.63%'),
]
G = {g['id']: g for g in GROUPS}
for g in GROUPS:
    in_submission(g['result'], g['baseline'])

# Page headlines (the 30 pt title of each dashboard page) and slide titles, read from the PDFs.
with pdfplumber.open(BytesIO(dash_raw)) as pdf:
    HEADLINES = []
    for page in pdf.pages:
        big = max(c['size'] for c in page.chars)
        rows = {}
        for c in page.chars:
            if abs(c['size'] - big) < .05:
                rows.setdefault(round(c['top']), []).append(c)
        HEADLINES.append(' '.join(''.join(ch['text'] for ch in sorted(v, key=lambda c: c['x0'])) for _, v in sorted(rows.items())))
SLIDE_TITLES = [p.extract_text().split('\n')[1].strip() for p in PdfReader(BytesIO(slides_raw)).pages]
short_raw, backup_raw = read(SLIDES15_PDF), read(BACKUP_PDF)
SHORT_TITLES = [p.extract_text().split('\n')[1].strip() for p in PdfReader(BytesIO(short_raw)).pages]
BACKUP_TITLES = [p.extract_text().split('\n')[1].strip() for p in PdfReader(BytesIO(backup_raw)).pages]
assert len(SHORT_TITLES) == 15 and len(BACKUP_TITLES) == 6
assert len(HEADLINES) == 11 and len(SLIDE_TITLES) == 20
for g in GROUPS:
    # the group's slide carries the same title in the 15-slide deck or among the backup slides
    s15 = g['slide15']
    assert (BACKUP_TITLES[int(s15[1:]) - 1] if s15.startswith('B') else SHORT_TITLES[int(s15) - 1]) == SLIDE_TITLES[g['slide'] - 1], g['id']
    g['slide15_url'] = url(BACKUP_PDF if s15.startswith('B') else SLIDES15_PDF) + f"#page={s15.lstrip('B')}"
    g['headline'] = HEADLINES[g['pages'][0] - 1]
    g['page_urls'] = [url(DASHBOARD_PDF) + f'#page={n}' for n in g['pages']]

# ------------------------------------------------------------------ the 21 rules
# Plain statements follow the notebook table of README.md. `steps` are the generator steps that use the rule;
# `use` says how version 10 uses it.
META = {
 'R001': ('Payments between two businesses are the largest, payments between two individuals the smallest.', [7], 'Fitted: the business factor of R005 produces this order.'),
 'R002': ('With more banks on the route, the typical duration is usually longer (a direction, with exceptions).', [8], 'Follows from step 8: a longer route adds more bank times.'),
 'R003': ('With three or more banks, the first and the last bank together decide whether a payment is Covered or Indirect.', [12], 'Exact lookup of the bank pairs seen before July; a share for new pairs.'),
 'R004': ('The number of conversions is the number of times the route crosses from one currency zone into another.', [12], 'Exact: counted from the generated route.'),
 'R005': ('Each sender country has its own typical amount; a business sender or receiver multiplies it by about 7.4.', [7], 'Fitted before July: country levels and the business factor.'),
 'R006': ('Around the expected amount, the real amounts are scattered in one bell curve on a logarithmic scale.', [7], 'Fitted: sender-bank effect and the width of the bell curve; the draw is random.'),
 'R007': ('Amounts are chosen in the currency of the payment and converted with one rate per currency and day.', [5, 7], 'Fitted: the rate of each currency and day before July; July rates are drawn from earlier seven-day blocks.'),
 'R008': ('In the currency of the payment, many amounts have no cents or are round amounts.', [7], 'Fitted: the shares of whole and round amounts.'),
 'R009': ('The token fields state the account pattern, the IBAN length and the city length; sender details name the sending bank\'s country.', [13], 'Fitted: 626 masked account formats; the sender\'s country is the sending bank\'s country.'),
 'R010': ('Structured names and addresses fit one cut after 33 characters; a limit of 35 characters per line does not hold.', [13], 'Structured layouts break after 33 characters; other layouts after 35, a placeholder choice.'),
 'R011': ('The mark ... in a route is not a bank; the continuity flag is N exactly when a route has a mark.', [9, 12], 'Fitted: a 5% chance of a hidden part at each place; the bank count and the flag follow exactly.'),
 'R012': ('An account keeps its customer type and its country when it appears again in the same role.', [3, 6], 'Exact by construction: the account key carries its type and country.'),
 'R013': ('Weekdays are busier than weekends, and each sender country has its own busy hours.', [5], 'Fitted: busy hours of each sender-bank country, by weekday.'),
 'R014': ('Romance scams are sent by individuals and CEO scams by businesses; typing mistakes have the largest amounts.', [10], 'Exact: romance senders are individuals, CEO scam senders are businesses.'),
 'R015': ('A fitted time for each bank on the route explains the duration (and the trend of R002).', [8], 'Fitted: each bank\'s own time and the fixed delays of some bank pairs.'),
 'R016': ('Duplicate payments and romance scams are groups of payments that can be found without the label once a group is complete.', [10], 'Fitted: group sizes and gaps; duplicates copy the payment within two hours; romance amounts grow about 1.5 times per payment.'),
 'R017': ('In about 5% of payments the customer\'s own bank is missing from the route, at each end and by chance.', [2], 'Fitted: the share at each end; which payments, and the bank used instead, are random.'),
 'R018': ('The currency is the home currency of the country of the first bank on the route (93.4% of payments).', [4], 'Fitted: home currency of the first bank\'s country; another currency for about 6.6%.'),
 'R019': ('The three scam types send their money to one shared pool of receiver accounts.', [10], 'Fitted: one shared pool of scam receivers and how often a new receiver appears.'),
 'R020': ('A typing mistake moves the decimal point of an ordinary amount.', [10], 'Fitted: the mix of decimal shifts (10 to the power -2, 1, 2, 3 or 4).'),
 'R022': ('Each of the 13 weekly counts lies close to a round target, a multiple of 50,000; the 13 targets add up to exactly 10,000,000.', [5], 'Fitted: the weekly targets; the days inside each week are random.'),
}
RULES = []


def rule(id, title, kind, claim, inputs, outputs, scope, evidence, boundary, notebook, extra=()):
    plain, steps, use = META[id]
    RULES.append(dict(id=id, title=title, kind=kind, plain=plain, claim=claim, inputs=inputs, outputs=outputs,
                      scope=scope, evidence=evidence, boundary=boundary, steps=steps, use=use,
                      groups=[g['id'] for g in GROUPS if id in g['rules']],
                      sources=[source(p) for p in (notebook, *extra)]))


rule('R001','Customer types order the amounts','Statistical relationship',
 'Within eligible currencies, B2B amount medians exceed both mixed-type groups, which exceed C2C.',
 ['ORDERING_TYPE','BENEFICIARY_TYPE','CURRENCY_CODE','USD_AMOUNT'],['Group amount distribution'],
 'Group comparisons in the completed full-file study, with currency and bank controls.',
 '120/120 eligible currencies, covering 9,975,098 payments; 2,629/2,629 matched-bank median ratios exceed one.',
 'This is distributional ordering, not an exact multiplier or an individual-payment guarantee.',
 'R001_payment_amounts.ipynb', ['outputs/r001/research_summary.json','reviews/R001_payment_amounts.ipynb'])
rule('R002','More banks, longer typical duration','Statistical relationship',
 'Higher participant counts usually accompany higher group duration medians under the stated controls.',
 ['PARTICIPANT_COUNT','TOTAL_DURATION','TRANSACTION_TYPE_CODE','CURRENCY_CONVERSION_COUNT','CONTINUITY_QFLAG','CURRENCY_CODE'],
 ['Conditional duration medians'], 'Adjacent-count groups with sufficient support and specified controls.',
 '394/417 comparisons rise, covering 3,404,716 records (34.05%).',
 'A group-comparison rate is not per-payment accuracy or a causal increment. R015 provides a stronger bank-composition explanation.',
 'R002_payment_duration.ipynb',['outputs/r002/research_summary.json'])
rule('R003','Payment type from the end-bank pair','Conditional dependency',
 'Two counted banks imply Direct. For routes with three or more banks, observed start/end pairs retain Covered or Indirect type.',
 ['BIC8_PATH','PARTICIPANT_COUNT'],['TRANSACTION_TYPE_CODE'],
 'Recorded route supplied; historical pair lookup supports already-seen endpoint pairs.',
 'Canonical all-July reconstruction: 0 errors / 2,791,305 eligible payments, 96.276% coverage including Direct routes. The Routing page and slide 4 use the multi-bank cohort: 957,725/1,065,699 have known endpoint pairs (89.9% coverage), with no errors among those known pairs.',
 'The lookup does not identify the assignment algorithm for new pairs (1,979 of 95,890 new July pairs are Covered; copying the reverse route flags 182 and gets 2 right) or verify actual settlement semantics.',
 'R003_covered_or_indirect.ipynb',['outputs/final/results_ledger.json'])
rule('R004','Conversions count currency-zone changes','Derived count with learned zones',
 'Count changes between learned currency zones of consecutive visible route banks.',
 ['BIC8_PATH','Learned bank-country currency zones'],['CURRENCY_CONVERSION_COUNT'],
 'Distinguish the full-file zone map from the map estimated before July.',
 'Canonical pre-July-zone check: 14 errors / 2,899,279 July records. The full-file map reports 10,000,000/10,000,000.',
 'Different zone-learning scopes give different exception counts. The count field does not independently prove executed FX trades.',
 'R004_currency_conversions.ipynb',['outputs/final/results_ledger.json','dashboard/currency/data/currency_numbers.json'])
rule('R005','Sender-country level and business factor','Fitted mechanism',
 'Typical amounts vary by sender-bank country; each business party contributes an approximate multiplicative factor.',
 ['ORDERING_BIC8 country code','ORDERING_TYPE','BENEFICIARY_TYPE'],['Expected amount level'],
 'Estimated country/type group levels, not external economic or population values.',
 'Pre-July business factors are about 7.41 each; July estimates are 7.45 and 7.38. C2C country medians range from USD 3 to 3,075.',
 'Approximate scaling does not identify an exact universal factor or the economic cause of synthetic country levels.',
 'R005_sender_country_level.ipynb',['dashboard/amounts/data/amount_rule_numbers.json'])
rule('R006','Sender-bank effect and log-scale scatter','Fitted mechanism',
 'Around a country/type level with a sender-bank effect, amounts have a broad, approximately bell-shaped log residual.',
 ['Expected amount level','ORDERING_BIC8','USD_AMOUNT'],['Conditional amount distribution'],
 'Unlabelled records, eligible fitted levels and explicit reconstruction conditions.',
 'Canonical July log-amount R-squared is 0.383302 versus 0.217668 for the baseline; 68.3% fall within 8 times their expected level.',
 'Residual shape is an approximation. Unlabelled does not mean confirmed normal, and tails remain imperfect.',
 'R006_random_remainder.ipynb',['outputs/final/results_ledger.json','dashboard/amounts/data/amount_rule_numbers.json'])
rule('R007','One rate per currency and day','Inferred transformation',
 'Daily currency-specific factors expose repeated round local-currency amounts in USD_AMOUNT.',
 ['CURRENCY_CODE','EPOCH_SECONDS UTC date','USD_AMOUNT'],['Inferred currency/day FX mantissa','Local-unit amount diagnostics'],
 'Rates inferred from amounts; separate account-half rate checks from full model refits.',
 '6,278 currency/day rate mantissas across 86 currencies; reported coverage 97.3% including USD. Same-day rates expose more rounding than previous-day rates.',
 'Many absolute scales remain ambiguous by powers of ten. Contemporaneous July rates are conditioning estimates, not future-rate forecasts.',
 'R007_rate_of_the_day.ipynb',['RECONSTRUCTION.md'])
rule('R008','Whole and round amounts','Fitted mechanism',
 'In supported currency-unit comparisons, amounts show excess whole values and single-leading-digit round values.',
 ['USD_AMOUNT','CURRENCY_CODE','Inferred daily FX scale'],['Whole-unit and round-value mass'],
 'Use each figure with its currency, amount threshold and rate-identifiability conditions.',
 'July round shares: 13.2% for USD and about 13.0% for other supported currencies, against about 0.2% without a rounding mechanism.',
 'The canonical combined reconstruction applies whole-unit rounding only to USD; full non-USD absolute scales and one-cent mass remain unresolved.',
 'R008_round_numbers.ipynb',['archive/dashboard_drafts_20261117/amounts/info.txt','RECONSTRUCTION.md'])
rule('R009','Account formats and country tokens','Representation constraint',
 'Eligible supplied token patterns describe raw account character shapes, IBAN-style lengths and observable country tags.',
 ['ORDERING_DETAILS','BENEFICIARY_DETAILS','ORDERING_TOKENS','BENEFICIARY_TOKENS'],['Supported pattern/length consistency checks'],
 'Explicit token/template grammars; the two party roles remain separate.',
 'Sender country tags match sender-bank country in 6,084,595 eligible texts. Receiver tags match receiver-bank country in only 59,826/6,107,358.',
 'TOKENS are engineered summaries, not independent language-model tokens or proof of valid IBAN checksums. Receiver tag allocation has a separate exploratory follow-up.',
 'R009_R010_party_text_patterns.ipynb',['dashboard/party_details/data/party_numbers.json','outputs/r009_r010/receiver_country_followup.json'])
rule('R010','Structured lines break after 33 characters','Representation constraint',
 'Explicit structured name and address templates are compatible with one cut at payload position 33 and edge trimming.',
 ['Supported raw detail blocks','Corresponding TOKENS lengths'],['Structured-cut compatibility'],
 '851,993 name blocks and 1,885,225 address blocks; scopes overlap and are not unique-party coverage.',
 'All eligible blocks fit 33-cut compatibility; nearby widths fail cases. The full file contains 10,371 displayed lines longer than 35 characters.',
 'Compatibility does not recover stripped whitespace, unknown dictionaries, all token semantics or the complete free-text renderer.',
 'R009_R010_format_followup.ipynb',['outputs/r009_r010/format_followup/research_summary.json','dashboard/party_details/data/party_numbers.json'])
rule('R011','Bank count and route gaps','Representation plus stochastic model',
 'PARTICIPANT_COUNT counts visible bank entries, excluding ellipses. QFLAG is N exactly when a gap marker occurs.',
 ['BIC8_PATH'],['PARTICIPANT_COUNT','CONTINUITY_QFLAG','Marker-count distribution'],
 'Exact representation identities are separate from the approximate repeated-insertion model.',
 '10,000,000/10,000,000 representation checks agree. Pre-July slot insertion estimate 4.9887%; July marker-count TV gap 0.0203 pp.',
 'A marker does not establish failed settlement, fraud or the number of unseen banks. Repeated insertion is a fitted candidate.',
 'R011_route_gaps.ipynb',['outputs/r011/research_summary.json'])
rule('R012','Accounts keep their type and country','Conditional dependency',
 'Repeated exact account identifiers retain party type and observable detail-country values within each role.',
 ['ORDERING_ACCOUNT or BENEFICIARY_ACCOUNT','Party role','Earlier observable profile'],['Party type','Observed country tags'],
 'Known role/account keys with observable target attributes; missing evidence is not a conflict.',
 'Canonical July type checks: 4,923,405/4,923,405 eligible role observations, 84.907% coverage. Country checks: 3,986,206/3,986,206, 68.745% coverage.',
 'Do not merge sender and receiver strings into one global profile. Receiver bank affiliation and rendered text can vary.',
 'R012_account_profiles.ipynb',['outputs/r012/research_summary.json','outputs/final/results_ledger.json'])
rule('R013','Weekday and hour profiles','Statistical relationship',
 'Equal-exposure weekday concentration and sender-bank-country UTC-hour patterns recur across complete weeks.',
 ['EPOCH_SECONDS','ORDERING_BIC8 country code'],['Arrival-frequency profiles'],
 'Complete UTC weeks and reported eligible sender-country cohorts.',
 'Weekday/weekend daily mean ratio: 3.171 earlier and 3.212 in July. Global earlier weekly-profile TV gap is 0.459 pp versus 22.421 pp for uniform.',
 'These are record frequencies. The combined notebook also has conditional reconstructions supplying July totals; neither verifies local time zones or future total volume.',
 'R013_arrival_timing.ipynb',['outputs/r013/research_summary.json','RECONSTRUCTION.md'])
rule('R014','Sender types of scams','Observed label constraint',
 'ROMANCE_SCAM senders are consumers and CEO_SCAM senders are businesses in the checked labelled records.',
 ['ANOMALY_TYPE','ORDERING_TYPE'],['Label-conditioned sender-type constraint'],
 'Labelled records only; amount comparisons use their stated type/currency controls.',
 'Full-file checks report 2,476 consumer-sender romance payments and 945 business-sender CEO payments without role exceptions.',
 'Type alone does not identify a scam. CUSTOMER_RECALL has a separate customer-request meaning.',
 'R014_anomaly_rules.ipynb',['dashboard/scams/data/scam_numbers.json','ORGANISER_CLARIFICATIONS.md'])
rule('R015','Duration from bank times','Fitted mechanism',
 'Total duration is well reconstructed using fitted bank contributions, a length correction and specified pair-delay refinements.',
 ['BIC8_PATH','Fitted bank contributions','Supported pair/length effects'],['TOTAL_DURATION prediction'],
 'Canonical July unlabelled cohort with a fitted contribution for every recorded route bank.',
 'R-squared 0.981625 on 2,884,030 records, 99.547% coverage; participant-count baseline 0.021903. Follow-up on 213,253 two-or-more-slow-bank routes: sum R-squared 98.446%, largest-only 44.922%.',
 'Contributions are estimates, not observed bank service times. Follow-up cohort construction differs from the canonical ledger; do not pool their denominators.',
 'R015_duration_bank_times.ipynb',['outputs/final/results_ledger.json','outputs/rival_tests_and_column_sweep/summary.json'])
rule('R016','Duplicate groups and romance sequences','Retrospective signature',
 'Duplicates repeat the specified account/amount/currency/route/duration fields within two hours. Romance groups share specified context, use consumer senders and rising amounts.',
 ['Party accounts','USD_AMOUNT','CURRENCY_CODE','BIC8_PATH','TOTAL_DURATION','EPOCH_SECONDS','ORDERING_TYPE'],
 ['Completed-group signatures','Prefix checks','Romance growth estimate'],
 'Keep duplicate and romance conditions distinct; compare completed groups with explicit prefix variants.',
 'Canonical batch July recall: romance 785/785, duplicates 198/198. Prefix membership without duration: 624/785 and 147/198; recorded route and tie conventions remain supplied.',
 'The about-1.5 growth rule is separate from the perfect-recall detector. Prefix counts do not establish pre-release detection or prevention; unlabelled extra flags have unknown status.',
 'R016_duplicate_and_romance_series.ipynb',['outputs/final/results_ledger.json','archive/dashboard_drafts_20261117/scams/info.txt','archive/dashboard_drafts_20261117/payment_errors/info.txt'])
rule('R017','Customer bank missing from the route','Fitted omission pattern',
 'In unlabelled records, each customer bank is absent from the recorded route in about 5% of payments; labelled scam subsets have specific exceptions.',
 ['ORDERING_BIC8','BENEFICIARY_BIC8','BIC8_PATH','ANOMALY_TYPE'],['Customer-bank presence pattern'],
 'Observed route presence and tested subgroup/period comparisons; distinguish banks from route endpoints.',
 'Canonical July sender/receiver omission: 4.974817% / 4.958663%. Latest full-file follow-up finds receiver bank present in all 4,070 scam-labelled records.',
 'Near-independent frequencies within tested scopes do not prove universal random selection. Which substitute bank is chosen remains open.',
 'R017_missing_customer_bank.ipynb',['outputs/final/results_ledger.json','dashboard/institutions/data/institution_numbers.json','outputs/rival_tests_and_column_sweep/summary.json'])
rule('R018','Payment currency follows the first visible bank','Statistical relationship',
 'Payment currency usually matches the inferred home currency of the first route-bank country, including when the customer bank is absent.',
 ['First visible BIC8_PATH bank country','Learned majority currency'],['CURRENCY_CODE distribution'],
 'Pre-July majority currencies checked on July unlabelled records.',
 '2,705,987/2,897,152 July matches (93.4016%). In the full-file missing-sender-bank subset, first-bank agreement is 93.5%, customer-bank agreement 13.8%.',
 'The remaining currency choice is empirical. A bank-country code is not independently verified customer residence.',
 'R018_currency_of_first_bank.ipynb',['outputs/final/results_ledger.json','dashboard/currency/data/currency_numbers.json'])
rule('R019','One shared pool of scam receivers','Retrospective network relationship',
 'The three scam labels reuse receiver accounts across scam types, and an earlier receiver list covers part of later scam-labelled traffic.',
 ['BENEFICIARY_ACCOUNT','ANOMALY_TYPE','EPOCH_SECONDS'],['Shared receiver-pool evidence','Historical-list flags'],
 'Separate full-file pool description from the pre-July list evaluated on July.',
 '1,068 full-file receivers, 352 used by multiple scam types. The earlier list covers 715/1,251 July scam payments (57.154%); 715/2,622 list flags carry a scam label.',
 'List membership is not proof of fraud. New receiver dynamics, victim selection and causal reasons remain unresolved.',
 'R019_scam_receiver_pool.ipynb',['dashboard/scams/data/scam_numbers.json'])
rule('R020','Typing mistakes move the decimal point','Fitted mechanism',
 'Labelled typing-mistake amounts are compatible with base amounts multiplied by 10^k for k in {-2,1,2,3,4}.',
 ['USD_AMOUNT','Country/type expected amount','CURRENCY_CODE','ANOMALY_TYPE'],['Decimal-shift mixture','Amount-size diagnostics'],
 'Fit before July and compare labelled July size distributions; intended amounts remain latent.',
 'Latest rival test: maximum July bin gap 3.263 pp for decimal shifts, versus 11.233 pp for a bell-shaped continuous factor and 11.186 pp for an even factor; n=588 eligible July labels.',
 'Mixture weights are estimates, not observed corrections. Follow-up and dashboard integrations have distinct numeric variants; amount-only alert thresholds retain a burden trade-off.',
 'R020_typing_mistakes_power_of_ten.ipynb',['outputs/rival_tests_and_column_sweep/summary.json','archive/dashboard_drafts_20261117/payment_errors/info.txt'])


wk_july = weekly['max_pct_july']; wk_before = weekly['max_pct_before_july']
rule('R022', 'Weekly totals near round targets', 'Fitted mechanism',
 'Weeks from Sunday 23:00 UTC have totals close to round targets on a 50,000 grid; the 13 targets add up to the file size.',
 ['EPOCH_SECONDS', 'Week boundary chosen before July'], ['Weekly payment totals'],
 'All 13 weeks; the boundary is chosen on the weeks before July and checked on July.',
 f'Targets from {min(weekly["targets"]):,} to {max(weekly["targets"]):,}, summing to {weekly["targets_sum"]:,}. Largest gap to the target: '
 f'{wk_before:.2f}% before July and {wk_july:.2f}% in July; mean gap {weekly["mean_abs_july"]:,.0f} payments in July against about '
 f'{weekly["chance_mean_abs"]:,.0f} if totals were not round. The 8 largest sender countries ({weekly["countries_share_pct"]:.1f}% of payments) follow the same weekly level.',
 'Which target a week gets follows no order we found. The targets describe this synthetic file, not real payment volumes.',
 'R022_weekly_volume.ipynb', ['outputs/r022/weekly_volume.json'])
assert sum(weekly['targets']) == weekly['targets_sum'] == 10_000_000 and len(weekly['targets']) == 13
RULES.sort(key=lambda r: r['id'])
R = {r['id']: r for r in RULES}
FRT = SimpleNamespace(**run_path(str(OUT / 'final_round.py'),
                                init_globals={'read_source': read, 'has_source': has_source}))
FINAL = {}
for ids, group, before, after, change, test in FRT.CHANGES:
    key = ids.split(',')[0].strip()
    FINAL[key] = dict(rule=ids, group=group, before=before, after=after, change=change, test=test)
for k, v in FINAL.items():
    if k in R:
        R[k]['final_round'] = f"{v['change']} ({v['test']}): {v['after']}"
if FRT.RECOVERY:
    recovery_source = source('reviews/recovery_followup_20261129.md')
    in_submission(f'{FRT.pairs["estimated_new_pairs"]:,}', f'{FRT.receivers["estimated_new_pairs"]:,}',
                  f'{FRT.first_route["auc_july"]:.3f}', f'{FRT.currency["country and route composition"]:.4f}')
    for rule_id, entry in zip(('R003', 'R018'), FRT.RECOVERY[2:]):
        _, evidence, limit = entry
        R[rule_id]['final_round'] += f' Follow-up. {evidence} {limit}'
        R[rule_id]['sources'].append(recovery_source)
assert set(FINAL) == {'R013', 'R018', 'R014', 'R012', 'R003', 'R006', 'R015', 'Step 11'}, set(FINAL)
assert len(RULES) == 21 and set(R) == {f'R{i:03d}' for i in range(1, 23)} - {'R021'}
assert sorted({x for g in GROUPS for x in g['rules']}) == sorted(R), 'every rule belongs to a group'

# ------------------------------------------------------------------ the 13 generator steps, in the order of the code
# Order of PaymentGenerator.chunk in synthetic_generator.py (version 10 model).
STEPS = [
 dict(n=1, title='Route', groups=['routing'], rules=[],
      fitted='first and last bank pairs with their route length; next-bank steps; three-bank routes',
      random='which pair, and the banks in the middle', uses=[],
      code=['synthetic_generator.py', 'three_bank_routes.py']),
 dict(n=2, title='Customer banks', groups=['institutions'], rules=['R017'],
      fitted="the customer's bank is left off the route about 1 time in 20, at each end",
      random='which payments, and the bank used instead', uses=[(1, 'the first and last bank of the route')],
      code=['synthetic_generator.py']),
 dict(n=3, title='Customer types', groups=['parties'], rules=['R012'],
      fitted='how often the customer is a business, at each customer bank',
      random='individual or business, for each side', uses=[(2, 'the customer banks')],
      code=['synthetic_generator.py', 'population_refinements.py']),
 dict(n=4, title='Currency', groups=['currency'], rules=['R018'],
      fitted="home currency of the first bank's country; currency along the route and on two-bank routes",
      random='another currency for about 6.6% of payments', uses=[(1, "the first bank's country and the rest of the route")],
      code=['route_refinements.py', 'two_bank_currency.py', 'payment_fidelity.py']),
 dict(n=5, title='Day and hour', groups=['time'], rules=['R013', 'R022'],
      fitted='13 weekly totals near multiples of 50,000; busy hours of each sender-bank country, by weekday',
      random='the day, the hour and the second', uses=[(2, "the sender bank's country")],
      code=['weekly_targets_and_scam_routes.py', 'additive_fidelity.py']),
 dict(n=6, title='Accounts', groups=['parties'], rules=['R012'],
      fitted='how often accounts repeat and how many are new',
      random='which account; it keeps one type and one country', uses=[(2, 'the customer banks'), (3, 'the customer types')],
      code=['synthetic_generator.py', 'generation_refinements.py']),
 dict(n=7, title='Amount', groups=['amounts'], rules=['R001', 'R005', 'R006', 'R007', 'R008'],
      fitted='sender-country level, × 7.4 per business side, a sender-bank effect, a rate per currency and day, shares of round amounts',
      random='a bell curve on a log scale; July rates from earlier seven-day blocks',
      uses=[(2, "the sender bank and its country"), (3, 'the customer types'), (4, 'the currency'), (5, "the day, which picks that day's rate")],
      code=['notebook_support.py', 'payment_fidelity.py']),
 dict(n=8, title='Duration', groups=['duration'], rules=['R002', 'R015'],
      fitted="each bank's own time; fixed delays of some bank pairs",
      random='small noise', uses=[(1, 'the banks on the route')],
      code=['synthetic_generator.py', 'additive_fidelity.py', 'supported_fidelity.py']),
 dict(n=9, title='Hidden route parts', groups=['routing'], rules=['R011'],
      fitted='a 5% chance of a hidden part at each place',
      random='which places', uses=[(1, 'the route length')],
      code=['synthetic_generator.py']),
 dict(n=10, title='Anomalies', groups=['scams', 'payment_errors'], rules=['R014', 'R016', 'R019', 'R020'],
      fitted='label rates; group sizes and gaps; romance first amount and 1.5 times growth; decimal shifts; one pool of scam receivers; senders who paid before',
      random='which payments are hit',
      uses=[(1, 'duplicates copy the route', ['payment_errors']), (3, 'romance senders are individuals, CEO scam senders businesses', ['scams']),
            (5, 'the time of the first payment of a group'), (6, 'the accounts'), (7, 'the amount'), (8, 'the duration')],
      code=['synthetic_generator.py', 'payment_fidelity.py', 'scam_senders.py', 'romance_first_payment.py']),
 dict(n=11, title='Receivers', groups=['parties'], rules=[], open=True,
      fitted="the receiver's country, given the two bank countries; how often a sender pays an earlier payee",
      random='the payee: who pays whom is not recovered',
      uses=[(2, "the receiver bank's country"), (6, "the sender's earlier payees")],
      code=['generation_refinements.py', 'population_refinements.py', 'receiver_affiliations.py']),
 dict(n=12, title='Route fields', groups=['routing', 'currency'], rules=['R003', 'R004', 'R011'],
      exact='payment type from the first and last bank; conversions = currency-zone changes; flag and bank count from the hidden parts',
      random='Covered or Indirect for bank pairs not seen before July', uses=[(1, 'the route: its banks and their currency zones'), (9, 'the hidden parts', ['routing'])],
      code=['synthetic_generator.py']),
 dict(n=13, title='Party details', groups=['party_details'], rules=['R009', 'R010'],
      fitted='626 masked account formats; structured layouts break after 33 characters; city layouts',
      faker='names, companies, street addresses and cities: four seeded lists of 4,096',
      uses=[(2, 'the bank country'), (3, 'a person or a company name'), (6, 'the account'), (11, "the receiver's country")],
      code=['generation_refinements.py', 'payment_fidelity.py', 'party_city_fidelity.py']),
]
S = {s['n']: s for s in STEPS}
for s in STEPS:
    s['code'] = [source(p) for p in s['code']]
    s['uses'] = [dict(step=u[0], what=u[1], groups=u[2] if len(u) > 2 else s['groups']) for u in s['uses']]
    assert all(u['step'] < s['n'] for u in s['uses'])
assert {x for s in STEPS for x in s['rules']} == set(R), 'every rule is used by a step'
for r in RULES:
    assert any(r['id'] in S[n]['rules'] for n in r['steps']), r['id']
STEP_NOTE = ('For payments without a label, steps 4, 7 and 8 are refined again after step 10 (versions 6 and 7), '
             'so the payments of a duplicate or romance group keep the fields they copied.')
in_submission('another currency for 6.6%', '× 7.4 for each business side', '5% chance', 'Faker writes names', 'after 33 characters')

# Links between feature groups, derived from the steps: what one group's step passes to another group's step.
LINKS = []
for s in STEPS:
    for u in s['uses']:
        a = S[u['step']]
        for ga in a['groups']:
            for gb in u['groups']:
                if ga != gb:
                    LINKS.append(dict(from_group=ga, to_group=gb, from_step=a['n'], to_step=s['n'], what=u['what']))

# ------------------------------------------------------------------ how close the rebuild is (three version 10 files)
gaps = {}
for seed, run in runs.items():
    assert run['rows'] == 10_000_000
    checks = run['structural_checks']
    assert len(checks) == 26 and all(v is True or v == 0 for v in checks.values()), seed
    for g in run['distribution_gaps']:
        gaps.setdefault((g['period'], g['feature']), []).append(g['v10_pp'])
worst = {k: max(v) for k, v in gaps.items()}
below = sum(v < 1 for v in worst.values())
median_worst = statistics.median(worst.values())
top = sorted(worst.items(), key=lambda kv: -kv[1])[:2]
july = {seed: run['metrics']['july'] for seed, run in runs.items()}
REBUILD = dict(
    seeds=list(runs), rows=10_000_000, structural_checks=26, comparisons=len(worst), below_one_point=below,
    median_worst_gap=round(median_worst, 2),
    largest=[dict(period=k[0], feature=k[1], gap=round(v, 2)) for k, v in top],
    romance_first_median=[round(min(j['v10']['median_usd'] for j in july.values())), round(max(j['v10']['median_usd'] for j in july.values()))],
    romance_first_median_file=july[2026]['source']['median_usd'],
    romance_growth=[round(min(j['v10']['median_growth'] for j in july.values()), 2), round(max(j['v10']['median_growth'] for j in july.values()), 2)],
    romance_growth_file=round(july[2026]['source']['median_growth'], 2),
    training_rows=7_100_721)
assert (len(worst), below) == (44, 39) and top[0][0] == ('July', 'sender_country x receiver_country')
in_submission('26 of 26', '39 stay below one percentage point', f'{REBUILD["median_worst_gap"]:.2f} percentage points', f'country, {REBUILD["largest"][0]["gap"]:.2f} percentage points',
              f'bank country, {REBUILD["largest"][1]["gap"]:.2f})', f'USD {REBUILD["romance_first_median"][0]} to {REBUILD["romance_first_median"][1]}',
              f'{REBUILD["romance_growth"][0]:.2f} to {REBUILD["romance_growth"][1]:.2f}', f'{REBUILD["romance_first_median_file"]}')

# ------------------------------------------------------------------ what is not recovered, checks and follow-ups
pj = payee['july']
share = lambda k: 100 * pj[k] / pj['known']
OPEN = [
 dict(title='Who pays whom (step 11)', text=f'Of {pj["known"]:,} unlabelled July payments from senders seen before July, {share("known_edge"):.2f}% went to a payee '
      f'already in that sender\'s history. The most frequent earlier payee is correct {share("top1"):.2f}% of the time, the most recent {share("recent"):.2f}%, '
      f'the sending bank\'s most frequent payee {share("bank1"):.2f}%. The rebuild\'s two largest gaps are here. Final round: ' + FINAL['Step 11']['after'].replace('Still not recovered. ', '')
      + f" A second repair (P5b) gave {min(FRT.s3_p5b):.2f}% to {max(FRT.s3_p5b):.2f}%, and reading each receiver's country from its earlier addresses (receiver-history test) "
        f"{min(FRT.s3_rh):.2f}% to {max(FRT.s3_rh):.2f}%; the same four comparisons get worse by up to {FRT.p5b['pass_mark']['largest_rise_points']:.2f} and {FRT.rh_worse:.2f} points.",
      source=source('outputs/generation_v10/payee_history.json')),
 dict(title='Covered routes on new bank pairs (step 12)', text='Of 95,890 new July pairs, 1,979 were Covered. Copying the reverse route flagged 182 and got 2 right; '
      'the generator uses the earlier Covered share for new pairs. Final round: ' + FINAL['R003']['after'].replace('Adds: ', ''), source=source('R003_covered_or_indirect.ipynb')),
 dict(title='Weekly order and scam victims (steps 5 and 10)', text='Weekly totals sit near round targets, but which target a week gets follows no order we found. '
      'Account replacement victims with an ordinary payment look drawn in proportion to their ordinary payments, but with all victims the business result fails narrowly '
      '(final round, P4); how CEO scam victims are chosen, and which payments become recall requests, '
      'is not known: the generator draws them at the fitted rates.', source=source('R022_weekly_volume.ipynb')),
 dict(title='Details the file never recorded', text='Only total duration is observed: there are no per-bank timestamps, recall reasons or recall outcomes. '
      'Faker supplies placeholder names and addresses; the original word lists are unknown.', source=source('ORGANISER_CLARIFICATIONS.md')),
]
in_submission('Of 95,890 new July pairs, 1,979 were Covered', 'flagged 182 and got 2 right', f'{share("known_edge"):.2f}%', f'{share("top1"):.2f}%', f'{pj["known"]:,}')

rival = 'outputs/rival_tests_and_column_sweep/summary.json'
cur_j = next(x for x in r021['currency'] if x['period'] == 'july'); cur_b = next(x for x in r021['currency'] if x['period'] == 'pre_july')
FOLLOWUPS = [
 dict(id='F01', title='Duration: sum against largest bank time', groups=['duration'],
      result='Among 213,253 July routes with at least two fitted slow banks, the sum explains 98.446% of the variation, the largest bank time alone 44.922%.',
      boundary='This follow-up cohort has 2,884,033 records against 2,884,030 in the final ledger; keep the two apart.', source=source(rival)),
 dict(id='F02', title='Typing mistakes: decimal shifts against smooth factors', groups=['payment_errors', 'amounts'],
      result='On 588 July typing-mistake labels, the largest bin gap is 3.263 points for decimal shifts and about 11.2 points for either smooth factor.',
      boundary='This does not reveal each intended amount or prove the original mix.', source=source(rival)),
 dict(id='F03', title='Search across all column pairs', groups=['routing', 'currency', 'parties'],
      result='506 single checks and 4,620 pairs of columns considered (4,001 tested on a sample, 49 on the full file): 17 exact identities by construction and no new exact rule.',
      boundary='Identities that follow from how a column is written are not separate rules; the search does not cover every possible mechanism.', source=source(rival)),
 dict(id='F04', title='Scam routes and bank pairs', groups=['scams', 'routing', 'institutions'],
      result="The receiver's bank is on the route in all 4,070 scam-labelled payments. All 368 multi-bank scam payments on bank pairs used by unlabelled payments keep that pair's type.",
      boundary='New-pair assignment remains open; route patterns are not a general scam detector.', source=source(rival)),
 dict(id='F05', title='Recall requests', groups=['payment_errors'],
      result='317 labelled records, 89 in July. Of 15 properties tested, only the gap flag has a tail share below 5% in random draws (2.62%).',
      boundary='One result among 15 comparisons is not a selection rule. No reason, separate request time or refund outcome is recorded; the generator uses the label rate only.',
      source=source(rival)),
 dict(id='F06', title="Receivers' country in the details", groups=['party_details', 'parties'],
      result='Within the one-country-tag scope, the rank correlation between bank and tag is 0.664 overall, 0.981 for accounts with 51 or more records and 0.080 for accounts seen once.',
      boundary="An association that grows with activity does not give the exact allocation or a customer's real residence.",
      source=source('outputs/r009_r010/receiver_country_followup.json')),
 dict(id='F07', title='Mixed-party amount scale', groups=['amounts'],
      result='The R001 review finds a median ratio of 1.01 between the two mixed groups across 120 currencies, 63 above one and 57 below.',
      boundary='Ratios run from 0.52 to 2.01: a shared middle tier, not exact equality.', source=source('reviews/R001_payment_amounts.ipynb')),
 dict(id='F08', title='R021: currency along the route and account formats', groups=['currency', 'routing', 'party_details'],
      result=f'Of payments in another currency than the first bank\'s home currency, {100*cur_b["foreign_match"]/cur_b["foreign_payments"]:.2f}% before July and '
             f'{100*cur_j["foreign_match"]/cur_j["foreign_payments"]:.2f}% in July pass a bank of that currency\'s country. '
             f'Account bodies: {r021["accounts"]["ordering"]["wrong_country"] + r021["accounts"]["beneficiary"]["wrong_country"]} wrong countries in '
             f'{r021["accounts"]["ordering"]["shaped_accounts"] + r021["accounts"]["beneficiary"]["shaped_accounts"]:,} shaped accounts.',
      boundary='A check used to fit generator versions 4 to 6, not a separate rule. The final round compared it with routes swapped at random (see R018).',
      source=source('R021_route_currency_and_account_checks.ipynb')),
]
NOTES = [
 'The final ledger combines Scams and Payment errors in one Anomalies group (nine groups); the dashboards and slides keep them apart (ten groups).',
 'Routing: known bank pairs cover 89.9% of July payments with three banks or more, and 96.3% of all July payments when Direct routes are counted. The denominators differ.',
 'Currency: the zone map learned before July leaves 14 exceptions in July; a map learned on the whole file leaves none. Keep each figure with its map.',
 'Institutions: a customer bank is missing when it appears nowhere on the route.',
 'Party details: the account-format cohorts differ between the dedicated and the combined checks; do not add their counts together.',
]

# ------------------------------------------------------------------ dashboard page previews
pages_dir = OUT / 'dashboard_pages'
shutil.rmtree(pages_dir, ignore_errors=True); pages_dir.mkdir()
doc = pypdfium2.PdfDocument(dash_raw)
PAGES = []
for i in range(len(doc)):
    name = f'dashboard_pages/page_{i + 1:02d}.png'
    doc[i].render(scale=.5).to_pil().save(OUT / name, optimize=True)
    group = next(g for g in GROUPS if i + 1 in g['pages'])
    PAGES.append(dict(n=i + 1, group=group['id'], title=group['title'], headline=HEADLINES[i], preview=name, url=url(DASHBOARD_PDF) + f'#page={i + 1}'))
PAGES[5]['title'], PAGES[6]['title'] = 'Amounts I', 'Amounts II'
for r in RULES:
    r['pages'] = [6] if r['id'] in ('R001', 'R005', 'R006') else [7] if r['id'] in ('R007', 'R008') else [n for g in r['groups'] for n in G[g]['pages']]
    r['slides'] = [G[g]['slide'] for g in r['groups']]

# ------------------------------------------------------------------ picture (SVG), shared by the HTML page
from reportlab.pdfbase.pdfmetrics import stringWidth
NAVY, TEAL, GREY, LINE, PAGE, ORANGE, FAKER = '#142D4E', '#008FA4', '#536675', '#D9E3E7', '#F4F7F9', '#E8780A', '#6B4FA0'
W, H, BW, BH, GAP, X0 = 1600, 1064, 284, 212, 20, 50
COL = lambda c: X0 + c * (BW + GAP)
ROWS = [176, 440, 704]
POS = {1: (0, 0), 2: (1, 0), 3: (2, 0), **{n: (n - 4, 1) for n in range(4, 9)}, **{n: (n - 9, 2) for n in range(9, 14)}}
FONT = 'Arial, Liberation Sans, Helvetica, sans-serif'


def width(s, size, bold=False):
    return stringWidth(s, 'Helvetica-Bold' if bold else 'Helvetica', size)


def wrap(text, w, size, first_indent=0.0):
    lines, cur, room = [], '', w - first_indent
    for word in text.split():
        trial = (cur + ' ' + word).strip()
        if width(trial, size) <= room:
            cur = trial
        else:
            lines.append(cur); cur, room = word, w
    lines.append(cur)
    return lines


def t(x, y, s, size, fill=GREY, bold=False, anchor='start'):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}"'
            f'{" font-weight=\"700\"" if bold else ""}{f" text-anchor=\"{anchor}\"" if anchor != "start" else ""}>{html.escape(s)}</text>')


def labelled(x, y, label, color, text, w, size=14, lead=17.5, max_lines=4):
    """A bold label followed by wrapped text; returns the SVG and the next y."""
    lw = width(label + ' ', size, True)
    lines = wrap(text, w, size, lw)
    assert len(lines) <= max_lines, (label, text)
    out = [f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{GREY}"><tspan font-weight="700" fill="{color}">{label}</tspan> {html.escape(lines[0])}</text>']
    for k, line in enumerate(lines[1:], 1):
        out.append(t(x, y + k * lead, line, size))
    return out, y + len(lines) * lead


HEIGHTS = {}


def step_box(s):
    c, r = POS[s['n']]
    x, y = COL(c), ROWS[r]
    dash = ' stroke-dasharray="6 4"' if s.get('open') else ''
    out = [f'<g class="step" data-step="{s["n"]}" tabindex="0" role="button" aria-label="Step {s["n"]}: {html.escape(s["title"])}">',
           f'<rect x="{x}" y="{y}" width="{BW}" height="{BH}" rx="6" fill="#FFFFFF" stroke="{GREY if s.get("open") else LINE}" stroke-width="1.4"{dash}/>',
           f'<circle cx="{x + 24}" cy="{y + 27}" r="14" fill="{NAVY}"/>', t(x + 24, y + 32.5, str(s['n']), 14, '#FFFFFF', True, 'middle')]
    title = s['title']
    assert width(title, 19, True) <= BW - 60, title
    out.append(t(x + 46, y + 33, title, 19, NAVY, True))
    groups = ' · '.join(G[g]['title'] for g in s['groups'])
    rules = ', '.join(s['rules']) if s['rules'] else ('not recovered' if s.get('open') else 'drawn from earlier routes')
    line2 = f'{groups} · {rules}'
    color = ORANGE if s['rules'] else GREY
    if width(line2, 14, True) <= BW - 32:   # group in navy, rules in orange
        out.append(f'<text x="{x + 16}" y="{y + 58}" font-family="{FONT}" font-size="14" font-weight="700" fill="{NAVY}">{html.escape(groups)} · '
                   f'<tspan fill="{color}">{html.escape(rules)}</tspan></text>'); yy = y + 84
    else:   # groups and rules on two lines
        assert width(groups, 14, True) <= BW - 32 and width(rules, 14, True) <= BW - 32, line2
        out += [t(x + 16, y + 58, groups, 14, NAVY, True), t(x + 16, y + 76, rules, 14, color, True)]; yy = y + 102
    if s.get('fitted'):
        part, yy = labelled(x + 16, yy, 'FITTED', TEAL, s['fitted'], BW - 32, max_lines=5); out += part; yy += 4
    if s.get('exact'):
        part, yy = labelled(x + 16, yy, 'EXACT', NAVY, s['exact'], BW - 32, max_lines=4); out += part; yy += 4
    if s.get('random'):
        part, yy = labelled(x + 16, yy, 'RANDOM', GREY, s['random'], BW - 32, max_lines=3); out += part; yy += 4
    if s.get('faker'):
        part, yy = labelled(x + 16, yy, 'FAKER', FAKER, s['faker'], BW - 32, max_lines=3); out += part
    HEIGHTS[s['n']] = round(yy - y)
    assert yy <= y + BH + 8, (s['n'], yy - y)
    out.append('</g>')
    return out


def arrow(points):
    d = 'M ' + ' L '.join(f'{px:.1f} {py:.1f}' for px, py in points)
    return f'<path d="{d}" fill="none" stroke="{GREY}" stroke-width="1.6" marker-end="url(#arrow)"/>'


svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
       f'aria-label="How generator version 10 builds a payment from the 21 recovered rules, in 13 steps">',
       f'<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="{GREY}"/></marker></defs>',
       f'<rect width="{W}" height="{H}" fill="{PAGE}"/>',
       t(X0, 58, 'UMDAC DATATHON 2026  ·  TEAM PEARSEN  ·  BUSINESS-RULE MAP', 14, TEAL, True),
       t(X0, 102, 'How the generator builds a payment from the 21 rules', 34, NAVY, True),
       t(X0, 138, f'Generator version 10, fitted on the {REBUILD["training_rows"]:,} payments before July 2023. Every payment passes the 13 steps in this order.', 17, GREY)]
for s in STEPS:
    svg += step_box(s)
for n in [1, 2, 4, 5, 6, 7, 9, 10, 11, 12]:
    (c, r) = POS[n]
    y = ROWS[r] + BH / 2
    svg.append(arrow([(COL(c) + BW, y), (COL(c + 1) - 2, y)]))
for a, b in [(3, 4), (8, 9)]:
    (ca, ra), (cb, rb) = POS[a], POS[b]
    xa, ya, xb, yb = COL(ca) + BW / 2, ROWS[ra] + BH, COL(cb) + BW / 2, ROWS[rb]
    mid = (ya + yb) / 2
    svg.append(arrow([(xa, ya), (xa, mid), (xb, mid), (xb, yb - 2)]))
# The rebuild panel fills the right of the first row.
px, py, pw = COL(3), ROWS[0], 2 * BW + GAP
rb_ = REBUILD
svg += [f'<rect x="{px}" y="{py}" width="{pw}" height="{BH}" rx="6" fill="#E9F4F6" stroke="{LINE}"/>',
        t(px + 20, py + 33, 'How close the rebuild is', 19, NAVY, True)]
yy = py + 58
for line in [f'Three files of {rb_["rows"]:,} payments, seeds 2026, 7 and 42: all pass {rb_["structural_checks"]} of {rb_["structural_checks"]} structural checks.',
             f'{rb_["below_one_point"]} of {rb_["comparisons"]} distribution comparisons stay below one point in every file; median worst gap {rb_["median_worst_gap"]:.2f} points.',
             f'Largest gaps: July sender country against receiver country ({rb_["largest"][0]["gap"]:.2f} points) and receiver-bank country ({rb_["largest"][1]["gap"]:.2f}), from who pays whom.',
             f'Romance scams in July: first payment median USD {rb_["romance_first_median"][0]} to {rb_["romance_first_median"][1]} (file {rb_["romance_first_median_file"]}); growth {rb_["romance_growth"][0]:.2f} to {rb_["romance_growth"][1]:.2f} per payment (file {rb_["romance_growth_file"]:.2f}).']:
    for k, ln in enumerate(wrap(line, pw - 40, 14.5)):
        svg.append(t(px + 20, yy, ln, 14.5)); yy += 17.5
    yy += 4
assert yy <= py + BH + 6, yy - py
# Legend and notes under the steps.
ly = ROWS[2] + BH + 44
legend = [('FITTED', TEAL, 'estimated from the payments before July'), ('EXACT', NAVY, 'follows from earlier steps'),
          ('RANDOM', GREY, 'drawn with NumPy for each payment'), ('FAKER', FAKER, 'placeholder text, not fitted from the file')]
lx = X0
for label, color, text in legend:
    svg.append(f'<text x="{lx}" y="{ly}" font-family="{FONT}" font-size="14.5" fill="{GREY}"><tspan font-weight="700" fill="{color}">{label}</tspan> {html.escape(text)}</text>')
    lx += width(label + ' ' + text, 14.5) + 44
receiver_note = 'The dashed step draws the payee from fitted shares. Individual payees remain open.'
if FRT.RECOVERY:
    receiver_note += ' The follow-up estimates new bank and receiver links from their earlier frequencies.'
svg.append(t(X0, ly + 28, receiver_note, 14.5))
svg.append(t(X0, ly + 52, STEP_NOTE, 14.5))
svg.append(t(X0, ly + 76, f'Source: GitHub {COMMIT[:7]}, generator code (synthetic_generator.py and its modules) and outputs/generation_v10. {DATE}.', 13, GREY))
assert ly + 76 <= H - 12
svg.append('</svg>')
SVG = '\n'.join(svg)
(OUT / 'business_rule_map.svg').write_text(SVG + '\n', encoding='utf-8')

# ------------------------------------------------------------------ Mermaid (for GitHub)
def node(s):
    rules = ', '.join(s['rules']) if s['rules'] else ('not recovered' if s.get('open') else 'earlier routes')
    groups = ' · '.join(G[g]['title'] for g in s['groups'])
    return f'    S{s["n"]}["{s["n"]} · {s["title"]}<br/>{groups}<br/>{rules}"]'


mermaid = ['flowchart TB']
for name, label, members in [('A', 'Steps 1 to 3: route and customers', [1, 2, 3]), ('B', 'Steps 4 to 8: the payment', [4, 5, 6, 7, 8]),
                             ('C', 'Steps 9 to 13: anomalies, receivers and text', [9, 10, 11, 12, 13])]:
    mermaid += [f'  subgraph {name}["{label}"]', '    direction LR'] + [node(S[n]) for n in members]
    mermaid.append('    ' + ' --> '.join(f'S{n}' for n in members))
    if name == 'C':
        mermaid += ['    F(["Faker: names, companies,<br/>addresses, cities"]) -.-> S13']
    mermaid.append('  end')
mermaid += ['  A --> B', '  B --> C', '  classDef open stroke-dasharray: 5 5', '  class S11 open', '']
MERMAID = '\n'.join(mermaid)
(OUT / 'map.mmd').write_text(MERMAID, encoding='utf-8')

# ------------------------------------------------------------------ registers
source_mode = 'worktree' if args.worktree else 'commit'
payload = dict(title='Business-rule map', date=DATE, commit=COMMIT, commit_url=f'{BASE}/commit/{COMMIT}', source_mode=source_mode,
               source_population=10_000_000, groups=GROUPS, rules=RULES, steps=STEPS, step_note=STEP_NOTE, links=LINKS,
               rebuild=REBUILD, open=OPEN, followups=FOLLOWUPS, notes=NOTES, pages=PAGES, slides=SLIDE_TITLES,
               dashboard_pdf=url(DASHBOARD_PDF), slides_pdf=url(SLIDES_PDF), slides15_pdf=url(SLIDES15_PDF), backup_pdf=url(BACKUP_PDF),
               slides15=SHORT_TITLES, backup=BACKUP_TITLES, final_round=list(FINAL.values()), recovery=FRT.RECOVERY,
               recovery_url=url('reviews/recovery_followup_20261129.md') if FRT.RECOVERY else None,
               scope='Built from notebooks, aggregate outputs, the final-round test outputs, the generator code, the dashboard PDF and the slide decks. No payment data is read. '
                     'Arrows show the order in which the generator builds a payment, not a recovered copy of the original program.',
               sources=sorted(SOURCES.values(), key=lambda s: s['path']))
(OUT / 'rules.json').write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
(OUT / 'relationships.json').write_text(json.dumps(dict(steps=[dict(n=s['n'], title=s['title'], uses=s['uses']) for s in STEPS], links=LINKS), indent=2) + '\n')
(OUT / 'source_manifest.json').write_text(json.dumps(dict(commit=COMMIT, source_mode=source_mode, files=payload['sources']), indent=2) + '\n')

# ------------------------------------------------------------------ BUSINESS_RULE_MAP.md
gt = lambda ids: ', '.join(G[g]['title'] for g in ids)
md = [f'# Business-rule map', '',
      'How version 10 of the generator builds a payment from the 21 recovered rules, what the final-round tests changed, and where each rule is shown in the '
      'final-round dashboards, the 20-slide deck and the 15-slide deck.', '',
      'This is the 761 MB generator of the first round. The 5 MB package submitted in the final round is mapped in '
      '[PACKAGE_RULE_MAP.md](PACKAGE_RULE_MAP.md): what each of the 13 steps applies there, what the final round added '
      'and which tables did not fit.', '',
      f'{"Working tree based on" if args.worktree else "Snapshot"} [{COMMIT[:7]}]({BASE}/commit/{COMMIT}), {DATE}. The source manifest records the fingerprints of the files used. '
      f'The map as submitted on 19 November 2026 is at [cbaeda1]({BASE}/blob/cbaeda1b68e57d1a2221f0d27b0e51e3d15d72c1/BUSINESS_RULE_MAP.md). '
      '[FINAL_ROUND_CHANGES.md](business_rule_map/FINAL_ROUND_CHANGES.md) sets each changed statement beside the submitted one '
      f'(fingerprints in [`source_manifest.json`](business_rule_map/source_manifest.json)). No payment data is read.', '',
      '[Interactive map](business_rule_map/index.html) · [Picture (PNG)](business_rule_map/business_rule_map.png) · [SVG](business_rule_map/business_rule_map.svg) · '
      '[PDF](business_rule_map/output/pdf/business_rule_map.pdf) · [Rule register (JSON)](business_rule_map/rules.json)', '',
      '## How a payment is built', '',
      f'Every payment passes the 13 steps below in this order, as written in `PaymentGenerator.chunk` of [`synthetic_generator.py`]({url("synthetic_generator.py")}) '
      'and the modules it calls. **Fitted** parts are estimated from the 7,100,721 payments before July; **random** parts are NumPy draws for each payment; '
      '**exact** parts follow from earlier steps; **Faker** supplies placeholder names and addresses, nothing fitted from the file.', '',
      '```mermaid', MERMAID.rstrip('\n'), '```', '',
      '| Step | Feature group | Rules | Fitted from payments before July | Random for each payment | Uses |', '| --- | --- | --- | --- | --- | --- |']
for s in STEPS:
    fitted = s.get('fitted') or ('Exact: ' + s['exact'])
    rand = s.get('random') or ''
    if s.get('faker'):
        rand = (rand + '; ' if rand else '') + 'Faker: ' + s['faker']
    uses = '; '.join(f'{u["step"]}: {u["what"]}' for u in s['uses']) or '–'
    rules = ', '.join(f'[{r}](#rule-{r.lower()})' for r in s['rules']) or ('not recovered' if s.get('open') else '–')
    md.append(f'| {s["n"]}. {s["title"]} | {gt(s["groups"])} | {rules} | {fitted} | {rand} | {uses} |')
md += ['', STEP_NOTE, '',
       'Slide 15 of the 20-slide deck (slide 11 of the 15-slide deck) lists the same rules from Parties to Anomalies: each account\'s type and country are fixed once for all its payments, '
       'so the deck starts with Parties, while the code draws the route first and the account afterwards.', '',
       'Faker: a seeded `Faker(\'en_US\')` (version 40.54.0) fills four lists of 4,096 names, companies, street addresses and cities. '
       'Account numbers come from the 626 masked formats fitted on the file (R009), not from Faker.', '',
       '## The 21 rules', '',
       '| Rule | In plain words | Feature group | Dashboard page | Slide (20-slide deck) | Generator step | How version 10 uses it |', '| --- | --- | --- | --- | --- | --- | --- |']
for r in RULES:
    pages = ', '.join(f'[{n}]({url(DASHBOARD_PDF)}#page={n})' for n in r['pages'])
    slides = ', '.join(f'[{n}]({url(SLIDES_PDF)}#page={n})' for n in r['slides'])
    md.append(f'| [{r["id"]}](#rule-{r["id"].lower()}) | {r["plain"]} | {gt(r["groups"])} | {pages} | {slides} | {", ".join(map(str, r["steps"]))} | {r["use"]} |')
md += ['', 'R021 is not a rule: it is the check of currency along the route and of account formats used to fit generator versions 4 to 6 (follow-up F08 below).', '',
       '## What the final-round tests changed', '',
       'Tests of 28 and 29 November 2026, each with a card written before it ran ([cards](reviews/final_round_test_cards_20261128.md), '
       '[results](reviews/final_round_results_20261128.md)). The generator stays at version 10: the two receiver repairs did not pass their cards.', '',
       '| Rule | Group | After the final-round tests | Change | Test |', '| --- | --- | --- | --- | --- |']
md += [f'| {v["rule"]} | {v["group"]} | {v["after"]} | {v["change"]} | {v["test"]} |' for v in FINAL.values()]
if FRT.RECOVERY:
    md += ['', '## Statistical recovery follow-up', '',
           'The count estimates apply Good–Toulmin to pre-July frequencies at the observed July volume. They are aggregate benchmarks for Steps 1 and 11.',
           '', *[f'- **{title}.** {result} {limit}' for title, result, limit in FRT.RECOVERY],
           '', '[Test methods and data provenance](reviews/recovery_followup_20261129.md).']
md += ['',
       '## Feature groups', '',
       '| Group | Rules | July result | Baseline | Dashboard headline | Page | Slide (20-slide deck) | Slide (15-slide deck) |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
for g in GROUPS:
    md.append(f'| {g["title"]} | {", ".join(g["rules"])} | {g["result"]} | {g["baseline"]} | {g["headline"]} | '
              f'{", ".join(f"[{n}]({u})" for n, u in zip(g["pages"], g["page_urls"]))} | [{g["slide"]}]({url(SLIDES_PDF)}#page={g["slide"]}) | [{g["slide15"]}]({g["slide15_url"]}) |')
md += ['', 'Slides numbered B2 to B4 are backup slides of the 15-slide deck. Results and baselines as in the table of slide 1. Two rules serve both Scams and Payment errors (R014 and R016), so the groups list 23 entries for 21 rules.', '',
       '## Links between feature groups', '',
       'What one group\'s step passes to a later step of another group.', '',
       '| From | To | What passes | Steps |', '| --- | --- | --- | --- |']
seen = set()
for l in LINKS:
    key = (l['from_group'], l['to_group'], l['what'])
    if key in seen:
        continue
    seen.add(key)
    md.append(f'| {G[l["from_group"]]["title"]} | {G[l["to_group"]]["title"]} | {l["what"]} | {l["from_step"]} → {l["to_step"]} |')
rb_ = REBUILD
md += ['', '## How close the rebuild is', '',
       f'- Three files of {rb_["rows"]:,} payments (seeds 2026, 7 and 42) all pass {rb_["structural_checks"]} of {rb_["structural_checks"]} structural checks, such as one profile per account.',
       f'- {rb_["below_one_point"]} of {rb_["comparisons"]} distribution comparisons stay below one percentage point in every file; the median of the worst-seed gaps is {rb_["median_worst_gap"]:.2f} points.',
       f'- The largest gaps are July sender country against receiver country ({rb_["largest"][0]["gap"]:.2f} points) and against receiver-bank country ({rb_["largest"][1]["gap"]:.2f} points): who pays whom.',
       f'- Romance scams in July: first payment median USD {rb_["romance_first_median"][0]} to {rb_["romance_first_median"][1]} against {rb_["romance_first_median_file"]} in the file; '
       f'each payment {rb_["romance_growth"][0]:.2f} to {rb_["romance_growth"][1]:.2f} times the one before, against {rb_["romance_growth_file"]:.2f}.',
       f'- Final round: two files drawn from the same rules differ by {FRT.a["chance_typical"]:.2f} and {FRT.b["chance_typical"]:.2f} points on the two largest comparisons, so each '
       f'gap is about 0.4 points above the simulated average (the simulation draws payments independently; real payments reuse accounts and routes); '
       f'{FRT.noise["comparisons"] - FRT.noise["above_chance"]} of the {FRT.noise["comparisons"]} comparisons are within the simulated range.',
       f'- The largest miss: a bank\'s busiest earlier receiver gets 17.00% of its July payments in the file and {min(FRT.s3_v10):.2f}% to {max(FRT.s3_v10):.2f}% in version 10. '
       f'Version 11 reached {min(FRT.s3_v11):.2f}% to {max(FRT.s3_v11):.2f}%, the receiver repair (P5) {min(FRT.s3_p5):.2f}% to {max(FRT.s3_p5):.2f}%, its second version (P5b) '
       f'{min(FRT.s3_p5b):.2f}% to {max(FRT.s3_p5b):.2f}% and the receiver-history test {min(FRT.s3_rh):.2f}% to {max(FRT.s3_rh):.2f}%; none passed, so version 10 stays.', '',
       f'Sources: [`outputs/generation_v10/`]({BASE}/tree/{COMMIT}/outputs/generation_v10), [`outputs/final_round_20261128/`]({BASE}/tree/{COMMIT}/outputs/final_round_20261128), '
       f'slide 15 of the 20-slide deck, [GENERATION.md]({url("GENERATION.md")}).', '',
       '## Not recovered', '']
md += [f'- **{o["title"]}.** {o["text"]} [Source]({o["source"]["url"]}).' for o in OPEN]
md += ['', '## Checks and follow-ups', '']
for f in FOLLOWUPS:
    md += [f'**{f["id"]}: {f["title"]}.** {f["result"]} {f["boundary"]} [Source]({f["source"]["url"]}).', '']
md += ['## Reading notes', ''] + [f'- {n}' for n in NOTES] + ['', '## Rule cards', '']
for r in RULES:
    md += [f'<a id="rule-{r["id"].lower()}"></a>', '', f'### {r["id"]}: {r["title"]}', '',
           f'**{r["kind"]}.** {r["claim"]}', '',
           f'- Feature group: {gt(r["groups"])}. Generator step: {", ".join(map(str, r["steps"]))}. {r["use"]}',
           f'- Inputs: {", ".join(r["inputs"])}.', f'- Output: {", ".join(r["outputs"])}.', f'- Scope: {r["scope"]}',
           f'- Evidence: {r["evidence"]}', f'- Limits: {r["boundary"]}',
           *([f'- Final round: {r["final_round"]}'] if r.get('final_round') else []),
           '- Sources: ' + ', '.join(f'[{s["path"]}]({s["url"]})' for s in r['sources']), '']
md += ['## Rebuilding', '',
       '`python business_rule_map/build.py --pdf` rebuilds from the current commit. Use `--commit` to choose another snapshot or `--worktree` to read local files. '
       'The build records SHA-256 values and checks the dashboard PDF and 20-slide deck against the quoted numbers. '
       'See [business_rule_map/README.md](business_rule_map/README.md).', '']
(ROOT / 'BUSINESS_RULE_MAP.md').write_text('\n'.join(md), encoding='utf-8')

# ------------------------------------------------------------------ interactive page
template = (OUT / 'template.html').read_text(encoding='utf-8')
data = json.dumps(dict(payload, svg=SVG), ensure_ascii=False).replace('</', '<\\/')
(OUT / 'index.html').write_text(template.replace('__PAYLOAD__', data), encoding='utf-8')

# ------------------------------------------------------------------ PNG and PDF of the picture
if args.pdf:
    tool = shutil.which('rsvg-convert')
    (OUT / 'output/pdf').mkdir(parents=True, exist_ok=True)
    if tool:
        subprocess.run([tool, '-f', 'png', '-z', '1.25', '-o', str(OUT / 'business_rule_map.png'), str(OUT / 'business_rule_map.svg')], check=True)
        subprocess.run([tool, '-f', 'pdf', '-o', str(OUT / 'output/pdf/business_rule_map.pdf'), str(OUT / 'business_rule_map.svg')], check=True)
    else:
        import cairosvg
        cairosvg.svg2png(bytestring=SVG.encode(), scale=1.25, write_to=str(OUT / 'business_rule_map.png'))
        cairosvg.svg2pdf(bytestring=SVG.encode(), write_to=str(OUT / 'output/pdf/business_rule_map.pdf'))

print('box heights', HEIGHTS)
print(json.dumps(dict(commit=COMMIT[:7], rules=len(RULES), groups=len(GROUPS), steps=len(STEPS), links=len(LINKS),
                      pages=len(PAGES), sources=len(SOURCES), pdf=args.pdf)))
