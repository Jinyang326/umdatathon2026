"""Build a rule map from a pinned Git revision. Reads tracked aggregates, never payments."""
from pathlib import Path
import argparse, csv, hashlib, html, json, math, re, subprocess
from datetime import datetime
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
DEFAULT_COMMIT = 'e840f177f51427b77827422b2d42896f891f660a'
BASE = 'https://github.com/Jinyang326/umdatathon2026'

parser = argparse.ArgumentParser()
parser.add_argument('--commit', default=DEFAULT_COMMIT)
parser.add_argument('--pdf', action='store_true')
args = parser.parse_args()
COMMIT = subprocess.check_output(['git','rev-parse',args.commit], cwd=ROOT, text=True).strip()
SOURCES = {}

def read(path):
    raw = subprocess.check_output(['git','show',f'{COMMIT}:{path}'], cwd=ROOT)
    SOURCES[path] = dict(path=path, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw),
                         url=f'{BASE}/blob/{COMMIT}/{quote(path, safe="/")}')
    return raw

def js(path):
    return json.loads(read(path))

def source(path):
    if path not in SOURCES: read(path)
    return SOURCES[path]

def finite(value):
    if isinstance(value,float) and not math.isfinite(value): return None
    if isinstance(value,list): return [finite(v) for v in value]
    if isinstance(value,dict): return {k:finite(v) for k,v in value.items()}
    return value

ledger = js('outputs/final/results_ledger.json')
rivals = js('outputs/rival_tests_and_column_sweep/summary.json')
country_followup = js('outputs/r009_r010/receiver_country_followup.json')
amounts = js('dashboard/amounts/data/amount_rule_numbers.json')
generation = js('outputs/generation_v2/summary.json')
generation_check = js('outputs/generation_v2/execution_verification.json')
generation_diag = js('outputs/generation_v2/additional_diagnostics.json')
generation_metrics = list(csv.DictReader(read('outputs/generation_v2/fidelity_metrics.csv').decode().splitlines()))
for path in ['README.md','RECONSTRUCTION.md','GENERATION.md','GENERATOR_UPGRADE_PLAN.md',
             'ORGANISER_CLARIFICATIONS.md','dashboard/README.md','reviews/RULE_NUMBERS.md',
             'reviews/generation_refinements_20261116.md','outputs/r012/research_summary.json',
             'outputs/r013/research_summary.json','outputs/r011/research_summary.json']:
    read(path)

TOPICS = [
 dict(id='parties',title='Parties',rules=['R012'],related=['R009','R014','R017','R019'],column=0,row=0,
      summary='Role/account profiles retain type and observable country tags.', dashboard=None),
 dict(id='institutions',title='Institutions',rules=['R017'],related=['R003','R018','R019'],column=0,row=1,
      summary='Customer banks can be absent from the recorded route.',dashboard='institutions'),
 dict(id='time',title='Time',rules=['R013'],related=['R007','R016'],column=0,row=2,
      summary='UTC weekday and country-hour profiles recur.',dashboard=None),
 dict(id='routing',title='Routing',rules=['R003','R011'],related=['R004','R015','R016','R017','R018'],column=1,row=0,
      summary='Visible banks, gap markers and endpoint pairs constrain route attributes.',dashboard=None),
 dict(id='currency',title='Currency',rules=['R004','R007','R018'],related=['R008','R017'],column=1,row=1,
      summary='Zone transitions, first-bank currency and daily FX estimates.',dashboard='currency'),
 dict(id='party_details',title='Party details',rules=['R009','R010'],related=['R012'],column=1,row=2,
      summary='Supported text/token grammar; complete renderer remains open.',dashboard='party_details'),
 dict(id='duration',title='Duration',rules=['R002','R015'],related=['R003','R011','R017'],column=2,row=0,
      summary='Bank composition explains more variation than bank count.',dashboard='duration'),
 dict(id='amounts',title='Amounts',rules=['R001','R005','R006','R008'],related=['R007','R016','R020'],column=2,row=1,
      summary='Country/type level, bank effect, log scatter and rounding.',dashboard='amounts'),
 dict(id='scams',title='Scams',rules=['R014','R016','R019'],related=['R003','R017','R018'],column=3,row=0,
      summary='Sender constraints, shared receivers and romance sequences.',dashboard='scams'),
 dict(id='payment_errors',title='Payment errors',rules=['R016','R020'],related=['R006','R007','R008'],column=3,row=1,
      summary='Copied payment groups and fitted decimal-shift mixtures.',dashboard='payment_errors'),
]

RULES = []
def rule(id,title,kind,claim,inputs,outputs,scope,evidence,boundary,notebook,extra=()):
    paths=[notebook,*extra]
    RULES.append(dict(id=id,title=title,kind=kind,claim=claim,inputs=inputs,outputs=outputs,
                      scope=scope,evidence=evidence,boundary=boundary,
                      topics=[t['id'] for t in TOPICS if id in t['rules']],
                      related_topics=[t['id'] for t in TOPICS if id in t['related']],
                      sources=[source(p) for p in paths]))

rule('R001','Party types and amount ordering','Statistical relationship',
 'Within eligible currencies, B2B amount medians exceed both mixed-type groups, which exceed C2C.',
 ['ORDERING_TYPE','BENEFICIARY_TYPE','CURRENCY_CODE','USD_AMOUNT'],['Group amount distribution'],
 'Group comparisons in the completed full-file study, with currency and bank controls.',
 '120/120 eligible currencies, covering 9,975,098 payments; 2,629/2,629 matched-bank median ratios exceed one.',
 'This is distributional ordering, not an exact multiplier or an individual-payment guarantee.',
 'R001_payment_amounts.ipynb', ['outputs/r001/research_summary.json','reviews/R001_payment_amounts.ipynb'])
rule('R002','Participant count and typical duration','Statistical relationship',
 'Higher participant counts usually accompany higher group duration medians under the stated controls.',
 ['PARTICIPANT_COUNT','TOTAL_DURATION','TRANSACTION_TYPE_CODE','CURRENCY_CONVERSION_COUNT','CONTINUITY_QFLAG','CURRENCY_CODE'],
 ['Conditional duration medians'], 'Adjacent-count groups with sufficient support and specified controls.',
 '394/417 comparisons rise, covering 3,404,716 records (34.05%).',
 'A group-comparison rate is not per-payment accuracy or a causal increment. R015 provides a stronger bank-composition explanation.',
 'R002_payment_duration.ipynb',['outputs/r002/research_summary.json'])
rule('R003','Routing type from count and endpoint pair','Conditional dependency',
 'Two counted banks imply Direct. For routes with three or more banks, observed start/end pairs retain Covered or Indirect type.',
 ['BIC8_PATH','PARTICIPANT_COUNT'],['TRANSACTION_TYPE_CODE'],
 'Recorded route supplied; historical pair lookup supports already-seen endpoint pairs.',
 'Canonical all-July reconstruction: 0 errors / 2,791,305 eligible payments, 96.276% coverage including Direct routes. The latest Overview uses the multi-bank cohort: 957,725/1,065,699 have known endpoint pairs (89.9% coverage), with no errors among those known pairs.',
 'The lookup does not identify the assignment algorithm for new pairs or verify actual settlement semantics.',
 'R003_covered_or_indirect.ipynb',['outputs/final/results_ledger.json'])
rule('R004','Conversions count currency-zone transitions','Derived count with learned zones',
 'Count changes between learned currency zones of consecutive visible route banks.',
 ['BIC8_PATH','Learned bank-country currency zones'],['CURRENCY_CONVERSION_COUNT'],
 'Distinguish the full-file zone map from the map estimated before July.',
 'Canonical pre-July-zone check: 14 errors / 2,899,279 July records. The full-file map reports 10,000,000/10,000,000.',
 'Different zone-learning scopes give different exception counts. The count field does not independently prove executed FX trades.',
 'R004_currency_conversions.ipynb',['outputs/final/results_ledger.json','dashboard/currency/data/currency_numbers.json'])
rule('R005','Sender-bank country and party-type scale','Fitted mechanism',
 'Typical amounts vary by sender-bank country; each business party contributes an approximate multiplicative factor.',
 ['ORDERING_BIC8 country code','ORDERING_TYPE','BENEFICIARY_TYPE'],['Expected amount level'],
 'Estimated country/type group levels, not external economic or population values.',
 'Pre-July business factors are about 7.41 each; July estimates are 7.45 and 7.38. C2C country medians range from USD 3 to 3,075.',
 'Approximate scaling does not identify an exact universal factor or the economic cause of synthetic country levels.',
 'R005_sender_country_level.ipynb',['dashboard/amounts/data/amount_rule_numbers.json'])
rule('R006','Bank effects and log-scale scatter','Fitted mechanism',
 'Around a country/type level with a sender-bank effect, amounts have a broad, approximately bell-shaped log residual.',
 ['Expected amount level','ORDERING_BIC8','USD_AMOUNT'],['Conditional amount distribution'],
 'Unlabelled records, eligible fitted levels and explicit reconstruction conditions.',
 'Canonical July log-amount R-squared is 0.383302 versus 0.217668 for the baseline; 68.3% fall within 8 times their expected level.',
 'Residual shape is an approximation. Unlabelled does not mean confirmed normal, and tails remain imperfect.',
 'R006_random_remainder.ipynb',['outputs/final/results_ledger.json','dashboard/amounts/data/amount_rule_numbers.json'])
rule('R007','Currency/day FX writing','Inferred transformation',
 'Daily currency-specific factors expose repeated round local-currency amounts in USD_AMOUNT.',
 ['CURRENCY_CODE','EPOCH_SECONDS UTC date','USD_AMOUNT'],['Inferred currency/day FX mantissa','Local-unit amount diagnostics'],
 'Rates inferred from amounts; separate account-half rate checks from full model refits.',
 '6,278 currency/day rate mantissas across 86 currencies; reported coverage 97.3% including USD. Same-day rates expose more rounding than previous-day rates.',
 'Many absolute scales remain ambiguous by powers of ten. Contemporaneous July rates are conditioning estimates, not future-rate forecasts.',
 'R007_rate_of_the_day.ipynb',['RECONSTRUCTION.md'])
rule('R008','Whole and round amount writing','Fitted mechanism',
 'In supported currency-unit comparisons, amounts show excess whole values and single-leading-digit round values.',
 ['USD_AMOUNT','CURRENCY_CODE','Inferred daily FX scale'],['Whole-unit and round-value mass'],
 'Use each figure with its currency, amount threshold and rate-identifiability conditions.',
 'July round shares: 13.2% for USD and about 13.0% for other supported currencies, against about 0.2% without a rounding mechanism.',
 'The canonical combined reconstruction applies whole-unit rounding only to USD; full non-USD absolute scales and one-cent mass remain unresolved.',
 'R008_round_numbers.ipynb',['dashboard/amounts/info.txt','RECONSTRUCTION.md'])
rule('R009','Account and country token representations','Representation constraint',
 'Eligible supplied token patterns describe raw account character shapes, IBAN-style lengths and observable country tags.',
 ['ORDERING_DETAILS','BENEFICIARY_DETAILS','ORDERING_TOKENS','BENEFICIARY_TOKENS'],['Supported pattern/length consistency checks'],
 'Explicit token/template grammars; the two party roles remain separate.',
 'Sender country tags match sender-bank country in 6,084,595 eligible texts. Receiver tags match receiver-bank country in only 59,826/6,107,358.',
 'TOKENS are engineered summaries, not independent language-model tokens or proof of valid IBAN checksums. Receiver tag allocation has a separate exploratory follow-up.',
 'R009_R010_party_text_patterns.ipynb',['dashboard/party_details/data/party_numbers.json','outputs/r009_r010/receiver_country_followup.json'])
rule('R010','Scoped structured name/address cuts','Representation constraint',
 'Explicit structured name and address templates are compatible with one cut at payload position 33 and edge trimming.',
 ['Supported raw detail blocks','Corresponding TOKENS lengths'],['Structured-cut compatibility'],
 '851,993 name blocks and 1,885,225 address blocks; scopes overlap and are not unique-party coverage.',
 'All eligible blocks fit 33-cut compatibility; nearby widths fail cases. The full file contains 10,371 displayed lines longer than 35 characters.',
 'Compatibility does not recover stripped whitespace, unknown dictionaries, all token semantics or the complete free-text renderer.',
 'R009_R010_format_followup.ipynb',['outputs/r009_r010/format_followup/research_summary.json','dashboard/party_details/data/party_numbers.json'])
rule('R011','Visible-bank count and path gaps','Representation plus stochastic model',
 'PARTICIPANT_COUNT counts visible bank entries, excluding ellipses. QFLAG is N exactly when a gap marker occurs.',
 ['BIC8_PATH'],['PARTICIPANT_COUNT','CONTINUITY_QFLAG','Marker-count distribution'],
 'Exact representation identities are separate from the approximate repeated-insertion model.',
 '10,000,000/10,000,000 representation checks agree. Pre-July slot insertion estimate 4.9887%; July marker-count TV gap 0.0203 pp.',
 'A marker does not establish failed settlement, fraud or the number of unseen banks. Repeated insertion is a fitted candidate.',
 'R011_route_gaps.ipynb',['outputs/r011/research_summary.json'])
rule('R012','Role/account type and observed country stability','Conditional dependency',
 'Repeated exact account identifiers retain party type and observable detail-country values within each role.',
 ['ORDERING_ACCOUNT or BENEFICIARY_ACCOUNT','Party role','Earlier observable profile'],['Party type','Observed country tags'],
 'Known role/account keys with observable target attributes; missing evidence is not a conflict.',
 'Canonical July type checks: 4,923,405/4,923,405 eligible role observations, 84.907% coverage. Country checks: 3,986,206/3,986,206, 68.745% coverage.',
 'Do not merge sender and receiver strings into one global profile. Receiver bank affiliation and rendered text can vary.',
 'R012_account_profiles.ipynb',['outputs/r012/research_summary.json','outputs/final/results_ledger.json'])
rule('R013','Recurring weekday and UTC-hour profiles','Statistical relationship',
 'Equal-exposure weekday concentration and sender-bank-country UTC-hour patterns recur across complete weeks.',
 ['EPOCH_SECONDS','ORDERING_BIC8 country code'],['Arrival-frequency profiles'],
 'Complete UTC weeks and reported eligible sender-country cohorts.',
 'Weekday/weekend daily mean ratio: 3.171 earlier and 3.212 in July. Global earlier weekly-profile TV gap is 0.459 pp versus 22.421 pp for uniform.',
 'These are record frequencies. The combined notebook also has conditional reconstructions supplying July totals; neither verifies local time zones or future total volume.',
 'R013_arrival_timing.ipynb',['outputs/r013/research_summary.json','RECONSTRUCTION.md'])
rule('R014','Label-specific sender constraints','Observed label constraint',
 'ROMANCE_SCAM senders are consumers and CEO_SCAM senders are businesses in the checked labelled records.',
 ['ANOMALY_TYPE','ORDERING_TYPE'],['Label-conditioned sender-type constraint'],
 'Labelled records only; amount comparisons use their stated type/currency controls.',
 'Full-file checks report 2,476 consumer-sender romance payments and 945 business-sender CEO payments without role exceptions.',
 'Type alone does not identify a scam. CUSTOMER_RECALL has a separate customer-request meaning.',
 'R014_anomaly_rules.ipynb',['dashboard/scams/data/scam_numbers.json','ORGANISER_CLARIFICATIONS.md'])
rule('R015','Duration from bank composition','Fitted mechanism',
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
 'R016_duplicate_and_romance_series.ipynb',['outputs/final/results_ledger.json','dashboard/scams/info.txt','dashboard/payment_errors/info.txt'])
rule('R017','Customer-bank omission and scam exceptions','Fitted omission pattern',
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
rule('R019','Shared scam receiver activity','Retrospective network relationship',
 'The three scam labels reuse receiver accounts across scam types, and an earlier receiver list covers part of later scam-labelled traffic.',
 ['BENEFICIARY_ACCOUNT','ANOMALY_TYPE','EPOCH_SECONDS'],['Shared receiver-pool evidence','Historical-list flags'],
 'Separate full-file pool description from the pre-July list evaluated on July.',
 '1,068 full-file receivers, 352 used by multiple scam types. The earlier list covers 715/1,251 July scam payments (57.154%); 715/2,622 list flags carry a scam label.',
 'List membership is not proof of fraud. New receiver dynamics, victim selection and causal reasons remain unresolved.',
 'R019_scam_receiver_pool.ipynb',['dashboard/scams/data/scam_numbers.json'])
rule('R020','Typing mistakes as a decimal-shift mixture','Fitted mechanism',
 'Labelled typing-mistake amounts are compatible with base amounts multiplied by 10^k for k in {-2,1,2,3,4}.',
 ['USD_AMOUNT','Country/type expected amount','CURRENCY_CODE','ANOMALY_TYPE'],['Decimal-shift mixture','Amount-size diagnostics'],
 'Fit before July and compare labelled July size distributions; intended amounts remain latent.',
 'Latest rival test: maximum July bin gap 3.263 pp for decimal shifts, versus 11.233 pp for a bell-shaped continuous factor and 11.186 pp for an even factor; n=588 eligible July labels.',
 'Mixture weights are estimates, not observed corrections. Follow-up and dashboard integrations have distinct numeric variants; amount-only alert thresholds retain a burden trade-off.',
 'R020_typing_mistakes_power_of_ten.ipynb',['outputs/rival_tests_and_column_sweep/summary.json','dashboard/payment_errors/info.txt'])

RELATIONSHIPS = [
 ('E01','parties','amounts','fitted',['R001','R005'],'Party types and sender-bank-country context support expected amount levels.',True),
 ('E02','institutions','routing','fitted',['R017'],'Customer banks can differ from visible route endpoints; full route selection remains open.',True),
 ('E03','routing','currency','structural',['R004'],'Consecutive visible bank-country zones determine the derived conversion count, conditional on the learned zone map.',True),
 ('E04','routing','currency','fitted',['R018'],'The first visible bank-country context predicts the usual payment currency.',False),
 ('E05','routing','duration','fitted',['R002','R015'],'Recorded bank composition supports duration prediction.',True),
 ('E06','time','currency','fitted',['R007'],'UTC date indexes the inferred currency/day FX factor; this does not determine currency choice.',True),
 ('E07','currency','amounts','fitted',['R007','R008'],'Currency/day factors expose local-unit rounding and enter conditional USD reconstruction.',True),
 ('E08','parties','party_details','structural',['R009','R010','R012'],'Known role/account profiles and supported tokens constrain detail representations; a full renderer is not recovered.',True),
 ('E09','parties','scams','signature',['R014','R019'],'Sender-role constraints and receiver-history lists provide label-conditioned evidence.',True),
 ('E10','amounts','scams','signature',['R005','R006','R016'],'Expected amounts provide a reference for romance amount growth; this is not the exact detector threshold.',True),
 ('E11','amounts','payment_errors','signature',['R016','R020'],'Duplicate amount equality and the decimal-shift mixture use amount evidence.',True),
 ('E12','routing','scams','signature',['R003','R016','R017'],'Romance signatures use recorded route context; scam-bank-presence and existing-pair consistency are checked separately.',False),
 ('E13','routing','payment_errors','signature',['R016'],'Duplicate groups match the specified recorded route and duration fields.',False),
 ('E14','time','scams','signature',['R016'],'Completed and prefix romance groups use inter-payment timing and explicit order conventions.',False),
 ('E15','time','payment_errors','signature',['R016'],'Duplicate groups use a two-hour event window.',False),
 ('E16','party_details','parties','structural',['R009','R012'],'Parsed country evidence tests role/account stability; detail-country and bank-country are distinct.',False),
 ('E17','institutions','currency','fitted',['R017','R018'],'When the customer bank is absent, currency still usually follows the first visible route bank.',False),
]
relationships=[dict(id=id,from_topic=a,to_topic=b,kind=k,rules=rules,meaning=m,overview=show) for id,a,b,k,rules,m,show in RELATIONSHIPS]

recall = dict(id='CUSTOMER_RECALL',title='Customer recall',kind='Organiser definition; selection unresolved',
 claim='The ordering customer requested recall and reimbursement without a required explanation.',
 evidence='317 labelled records, including 89 in July. The follow-up tests 15 properties; only the gap flag has a nominal random-draw tail share below 5% (2.62%).',
 boundary='One nominal result among 15 comparisons is not an established selection rule. No required reason, separate request timestamp or confirmed refund outcome is supplied. Independent random selection is not proved.',
 sources=[source('ORGANISER_CLARIFICATIONS.md'),source('outputs/rival_tests_and_column_sweep/summary.json')])

FOLLOWUPS = [
 dict(id='F01',title='Duration: sum versus largest bank term',topics=['duration'],status='Supports an additive explanation within the tested cohort',
      result='Among 213,253 July routes with at least two fitted slow banks, sum R-squared is 98.446% versus 44.922% for the largest term alone.',
      boundary='The overall follow-up cohort has 2,884,033 records versus 2,884,030 in the canonical ledger. Keep those variants separate.',source=source('outputs/rival_tests_and_column_sweep/summary.json')),
 dict(id='F02',title='Typing: decimal shifts versus continuous factors',topics=['payment_errors','amounts'],status='Favors the fitted decimal-shift candidate among tested alternatives',
      result='On 588 eligible July typing labels, maximum bin gaps are 3.263 pp for decimal shifts and about 11.2 pp for either continuous rival.',
      boundary='This comparison does not reveal each intended amount or prove the unique original mixture.',source=source('outputs/rival_tests_and_column_sweep/summary.json')),
 dict(id='F03',title='Column-dependency sweep',topics=['routing','currency','parties'],status='No new exact rule found in the tested search',
      result='506 single checks; 4,620 double combinations considered, 4,001 tested on the sample and 49 on the full file. There are 17 exact construction identities and zero new exact rules.',
      boundary='Derived identities are not independent business-rule discoveries. This bounded search does not exhaust every possible mechanism.',source=source('outputs/rival_tests_and_column_sweep/summary.json')),
 dict(id='F04',title='Scam route and endpoint-pair checks',topics=['scams','routing','institutions'],status='Cross-topic evidence with selection still unresolved',
      result='Receiver bank is present in all 4,070 full-file scam labels. All 368 multi-bank scam payments on endpoint pairs used by unlabelled traffic retain that pair type.',
      boundary='Unknown-pair assignment remains open. Route associations do not establish a general scam detector.',source=source('outputs/rival_tests_and_column_sweep/summary.json')),
 dict(id='F05',title='Recall request checks',topics=['payment_errors'],status='Meaning resolved; selection mechanism remains open',
      result=recall['evidence'],boundary=recall['boundary'],source=source('outputs/rival_tests_and_column_sweep/summary.json')),
 dict(id='F06',title='Receiver detail-country allocation',topics=['party_details','parties'],status='Exploratory rank-pattern candidate',
      result='Within the one-country-tag scope, the bank/tag rank correlation is 0.664 overall and 0.981 for accounts with 51+ observations, versus 0.080 for singletons.',
      boundary='Activity-dependent association does not identify an exact allocation algorithm or real customer residence. The latest dashboard labels the alphabetical-pairing explanation OUR READING.',source=source('outputs/r009_r010/receiver_country_followup.json')),
 dict(id='F07',title='Additional review: mixed-party amount scale',topics=['amounts'],status='Latest review reports similar intermediate scales, without exact parity',
      result='The R001 review reports a B2C/C2B median-ratio centre of 1.01 across 120 eligible currencies, with 63 currencies above one and 57 below.',
      boundary='The reported currency ratios range from 0.52 to 2.01. A shared intermediate tier does not mean identical mixed-group medians, exact equality or a causal effect.',source=source('reviews/R001_payment_amounts.ipynb')),
]

tree = subprocess.check_output(['git','ls-tree','-r','--name-only',COMMIT],cwd=ROOT,text=True).splitlines()
dashboards=[]
snapshot_dir=OUT/'dashboard_snapshots';snapshot_dir.mkdir(parents=True,exist_ok=True)
import pypdfium2 as pdfium
for p in tree:
    if re.fullmatch(r'dashboard/[^/]+/[^/]+_dashboard\.pdf',p):
        folder=p.split('/')[1]
        raw=read(p)
        local_pdf=f'dashboard_snapshots/{folder}.pdf'
        (OUT/local_pdf).write_bytes(raw)
        preview=f'dashboard_snapshots/{folder}.png'
        pdfium.PdfDocument(raw)[0].render(scale=.6).to_pil().save(OUT/preview)
        info=f'dashboard/{folder}/info.txt'
        if info in tree:read(info)
        datafiles=[q for q in tree if q.startswith(f'dashboard/{folder}/data/') and q.endswith(('.csv','.json'))]
        for q in datafiles:read(q)
        dashboards.append(dict(id=folder,title='Overview' if folder=='overview' else next(t['title'] for t in TOPICS if t['id']==folder),
                               pdf=p,local_pdf=local_pdf,preview=preview,
                               source=source(p),status='Tracked draft PDF',data_sources=datafiles))

from PIL import Image
from io import BytesIO
additional_drafts=[]
for p in tree:
    if p.startswith('dashboard/by jinyang/') and p.endswith('_dashboard.png'):
        topic=Path(p).stem.removesuffix('_dashboard')
        if topic not in {t['id'] for t in TOPICS}: continue
        alternate='/repeated dashboard/' in p
        name=f'jinyang_{topic}'+('_alternate' if alternate else '')
        preview=f'dashboard_snapshots/{name}.png'
        im=Image.open(BytesIO(read(p)));im.thumbnail((1200,900));im.save(OUT/preview)
        additional_drafts.append(dict(id=name,topic=topic,title=next(t['title'] for t in TOPICS if t['id']==topic),
                                     preview=preview,status='Alternative PNG draft' if alternate else 'PNG draft; separate from the PDF set',
                                     alternate=alternate,source=source(p)))
for t in TOPICS:
    t['png_drafts']=[d['id'] for d in additional_drafts if d['topic']==t['id']]

known_conflicts = [
 'The latest Overview defines ten team topics by separating Scams and Payment errors. Older README/reconstruction/clarification prose still says nine; it is a documentation count lag, not an organiser requirement.',
 'Canonical Currency uses a pre-July zone map with 14 July exceptions. Full-file map claims and alternative zone constructions must retain their own scope.',
 'Party-text account-pattern cohorts differ across dedicated and combined checks. Their matching counts must not be pooled.',
 'Follow-up duration and typing comparisons have distinct cohort or integration variants from the canonical ledger and dashboard captions.',
 'The latest Institutions handoff corrects missing to mean that the bank occurs nowhere on the route. This map uses that corrected definition.',
 'The latest Overview uses R003 multi-bank coverage of 89.9%, while the canonical all-July ledger gives 96.3% including Direct routes. These denominators are different, not interchangeable.',
 'The Overview retains the combined notebook\'s shifted time-profile wording; Jinyang\'s Time draft uses the dedicated profile study. The team still needs to reconcile that presentation choice.',
 'The new sender/receiver split in Scams data/customer_types_by_label.json is documented as not yet in a notebook and not yet checked by a second member. It is a draft finding, not an added validated rule in this map.',
 'Routing, Time and Parties now have Jinyang PNG drafts. They do not yet have dedicated PDFs in the eight-page shared-layout set. Repeated-topic PNG drafts are alternatives, not additional independent discoveries.',
 'Dashboard captions remain presentation drafts. Scope and conditioning in the ledger/notebooks take precedence over a compressed caption.'
]

payload=finite(dict(title='Payment business-rule map',date='17 November 2026',commit=COMMIT,commit_url=f'{BASE}/commit/{COMMIT}',
                   source_population=10000000,topics=TOPICS,rules=sorted(RULES,key=lambda r:r['id']),relationships=relationships,
                   recall=recall,followups=FOLLOWUPS,dashboards=dashboards,additional_drafts=additional_drafts,metrics=ledger,
                   generator=dict(summary=generation,execution=generation_check,
                                  topology=generation_diag['topology'],
                                  metrics=[r for r in generation_metrics if r['seed']=='2026' and r['period']=='July' and r['feature'] in ['duration_cdf','amount_cdf','route_length x duration_band']]),
                   source_notes=known_conflicts,
                   scope='Snapshot of committed studies and aggregate outputs, not a new raw-payment execution. Arrows show rule inputs or checks, not a uniquely recovered causal program.',
                   sources=list(SOURCES.values())))
OUT.mkdir(exist_ok=True)
(OUT/'rules.json').write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n')
(OUT/'relationships.json').write_text(json.dumps(relationships,indent=2)+'\n')
(OUT/'source_manifest.json').write_text(json.dumps(dict(commit=COMMIT,files=list(SOURCES.values())),indent=2)+'\n')

mermaid='''flowchart LR
  P["Parties: role/account profiles<br/>R012"]
  I["Institutions: customer-bank presence<br/>R017"]
  T["Time: UTC activity profiles<br/>R013"]
  R["Routing: count, gaps and pair type<br/>R003 / R011"]
  C["Currency: zones, first bank and daily FX<br/>R004 / R007 / R018"]
  D["Duration: fitted bank contributions<br/>R002 / R015"]
  A["Amounts: level, scatter and rounding<br/>R001 / R005 / R006 / R008"]
  F["Party details: supported text/token grammar<br/>R009 / R010"]
  S["Scams: roles, receivers and romance groups<br/>R014 / R016 / R019"]
  E["Payment errors: duplicate groups and decimal shifts<br/>R016 / R020"]
  Q["CUSTOMER_RECALL: request defined<br/>selection / reason / refund outcome unresolved"]
  P -->|"type / country context"| A
  I -.->|"customer versus route banks"| R
  R -->|"zone crossings / first bank"| C
  R -.->|"bank composition"| D
  T -.->|"UTC date indexes FX"| C
  C -.->|"local-unit writing"| A
  P -->|"profile / representation checks"| F
  P -->|"sender roles / receiver history"| S
  A -->|"growth reference"| S
  A -->|"equality / decimal shifts"| E
  R -->|"recorded route in signatures"| S
  R -->|"copied route in groups"| E
  T -->|"series timing"| S
  T -->|"duplicate event window"| E
'''
(OUT/'map.mmd').write_text(mermaid)

md=f'''# Payment business-rule map

Snapshot: [{COMMIT[:7]}]({BASE}/commit/{COMMIT}), 17 November 2026. Built from committed notebook evidence, aggregate ledgers, eight tracked dashboard PDFs and Jinyang's PNG drafts. Raw payments were not rerun.

[Open the interactive map](business_rule_map/index.html) · [Download the map PDF](business_rule_map/output/pdf/business_rule_map.pdf) · [Editable SVG](business_rule_map/business_rule_map.svg) · [Rule and evidence register](business_rule_map/rules.json)

## Reading the map

The current Overview defines **ten overlapping team business topics**, including separate Scams and Payment errors topics. These are our presentation/data-model choices. Columns may belong to several topics. CUSTOMER_RECALL is a defined request label shown separately from a proven scam or payment mistake.

Arrows describe inputs, fitted relationships or checks used by reconstructed rules. They do not establish a unique original causal program. Exact representation checks, statistical fits, retrospective signatures and generator approximations retain separate meanings.

```mermaid
{mermaid}```

## Business-rule register

| ID | Rule | Kind | Primary topics |
| --- | --- | --- | --- |
'''
for r in payload['rules']:
    topic_names=', '.join(t['title'] for t in TOPICS if t['id'] in r['topics'])
    md+=f"| [{r['id']}](#rule-{r['id'].lower()}) | {r['title']} | {r['kind']} | {topic_names} |\n"
md+='\n## Dashboard coverage at this commit\n\n| Topic | Dashboard | Rules |\n| --- | --- | --- |\n'
for t in TOPICS:
    link=f"[Tracked draft PDF]({BASE}/blob/{COMMIT}/dashboard/{t['dashboard']}/{t['dashboard']}_dashboard.pdf)" if t['dashboard'] else '[PNG draft]('+next(d['source']['url'] for d in additional_drafts if d['topic']==t['id'])+'); no dedicated PDF in shared-layout set'
    md+=f"| {t['title']} | {link} | {', '.join(t['rules'])} |\n"
md+='\nThere are eight PDFs: Overview plus seven dedicated topic pages. Routing, Time and Parties also have Jinyang PNG drafts, while five repeated-topic PNGs are alternative proposals. The map keeps these formats and versions distinct. This is coverage against the team\'s current plan, not an organiser mandate for ten separate PDFs. The local gallery snapshots the pinned assets so it remains consistent when the working checkout changes.\n'
md+='\n## Cross-topic relationships\n\n| From | To | Relationship used by the rule | Rule IDs |\n| --- | --- | --- | --- |\n'
topic_by_id={t['id']:t for t in TOPICS}
for e in relationships:
    md+=f"| {topic_by_id[e['from_topic']]['title']} | {topic_by_id[e['to_topic']]['title']} | {e['meaning']} | {', '.join(e['rules'])} |\n"
md+='\n## Latest follow-up evidence\n'
for f in FOLLOWUPS:
    md+=f"\n### {f['id']}: {f['title']}\n\n**{f['status']}.** {f['result']}\n\nBoundary: {f['boundary']} [Aggregate source]({f['source']['url']}).\n"
md+=f"\n## CUSTOMER_RECALL\n\n{recall['claim']}\n\n{recall['evidence']}\n\n{recall['boundary']}\n\n[Organiser clarification]({recall['sources'][0]['url']}). The standalone generator's fitted rate is a baseline, not a recovered selection mechanism.\n"
md+='\n## Standalone generator boundary\n\nV2 generates the complete 21-column schema from a frozen model. Its 12M-record saved experiment passes 22 structural checks per run. This is separate from conditional reconstruction using supplied routes, identities, totals or contemporaneous rates. A structural pass does not establish full distributional fidelity or recovery of the original generator.\n\nOpen approximations include global actor/recurring-payee selection, unseen routes and pairs, calendar volume, FX dynamics, text dictionaries and event/victim selection. Compare generated-population metrics only with their own cohorts.\n'
md+='\n## Evidence reconciliation notes\n\n'+'\n'.join('- '+s for s in known_conflicts)+'\n'
md+='\n## Detailed rule cards\n'
for r in payload['rules']:
    md+=f"\n<a id=\"rule-{r['id'].lower()}\"></a>\n\n### {r['id']}: {r['title']}\n\n**{r['kind']}.** {r['claim']}\n\n- Inputs: {', '.join(r['inputs'])}.\n- Output: {', '.join(r['outputs'])}.\n- Scope: {r['scope']}\n- Evidence: {r['evidence']}\n- Boundary: {r['boundary']}\n- Sources: "+', '.join(f"[{s['path']}]({s['url']})" for s in r['sources'])+'.\n'
md+='\n## Rebuilding\n\nThe builder reads only tracked notebook/document/aggregate blobs with `git show` at the pinned revision and records their SHA-256 values. It never reads the participant payment file. See [build instructions](business_rule_map/README.md).\n'
(ROOT/'BUSINESS_RULE_MAP.md').write_text(md)

template=(OUT/'template.html').read_text()
(OUT/'index.html').write_text(template.replace('__PAYLOAD__',json.dumps(payload,ensure_ascii=False,allow_nan=False).replace('</','<\\/')))

# A static overview uses the same topic positions and rule register as the interactive map.
NODES=[dict(t,x=56+t['column']*376,y=238+t['row']*190,w=320,h=139) for t in TOPICS]
NODES.append(dict(id='recall',title='Customer recall',rules=['Definition known'],summary='Request label; reason, selection and reimbursement outcome remain unobserved.',x=1184,y=618,w=320,h=139))
N={n['id']:n for n in NODES}
COLORS=dict(ink='#183a35',green='#166651',muted='#546d68',paper='#f5f7f3',line='#d2ded5',fitted='#aa5a22',signature='#386baa')

def wrap(s,width):
    import textwrap
    return textwrap.wrap(s,width=width,break_long_words=False,break_on_hyphens=False)

def edge_points(e):
    a,b=N[e['from_topic']],N[e['to_topic']]
    ax,ay=a['x']+a['w'],a['y']+a['h']/2
    bx,by=b['x'],b['y']+b['h']/2
    if e['id']=='E03': return [(a['x']+160,a['y']+139),(b['x']+160,b['y'])]
    if e['id']=='E01': return [(ax,ay),(405,ay),(405,407),(782,407),(782,by),(bx,by)]
    if e['id']=='E09': return [(a['x']+240,a['y']),(a['x']+240,192),(1525,192),(1525,b['y']+b['h']/2),(b['x']+b['w'],b['y']+b['h']/2)]
    return [(ax,ay),(ax+28,ay),(bx-28,by),(bx,by)]

def svg_text(x,y,text,size=18,fill=None,bold=False):
    return f'<text x="{x}" y="{y}" fill="{fill or COLORS["ink"]}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}">{html.escape(text)}</text>'

svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1560 920" width="1560" height="920" role="img" aria-label="Payment business rule map at {COMMIT[:7]}">',
     '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#6a8178"/></marker></defs>',
     f'<rect width="1560" height="920" fill="{COLORS["paper"]}"/>',
     svg_text(56,55,'PAYMENT BUSINESS-RULE MAP',16,COLORS['green'],True),
     svg_text(56,103,'One payment, overlapping business rules',38,COLORS['ink'],True),
     svg_text(56,141,f'GitHub {COMMIT[:7]} / 17 November 2026 / 20 rule IDs / 10 team topics',18,COLORS['muted']),
     svg_text(56,176,'Arrows show rule inputs and checks. The original causal program remains only partly reconstructed.',18,COLORS['muted'])]
for i,label in enumerate(['Profiles and context','Structure and representation','Payment values','Sequences and customer actions']):svg.append(svg_text(56+i*376,224,label,17,COLORS['muted'],True))
for e in relationships:
    if not e['overview']: continue
    pts=edge_points(e); coords=' '.join(f'{x},{y}' for x,y in pts)
    dash=' stroke-dasharray="7 5"' if e['kind']=='fitted' else (' stroke-dasharray="2 5"' if e['kind']=='signature' else '')
    color=COLORS['fitted'] if e['kind']=='fitted' else (COLORS['signature'] if e['kind']=='signature' else COLORS['green'])
    if len(pts)==4 and e['id'] not in ['E01','E09']:
        (x0,y0),(x1,y1),(x2,y2),(x3,y3)=pts
        svg.append(f'<path d="M{x0},{y0} C{x1},{y1} {x2},{y2} {x3},{y3}" fill="none" stroke="{color}" stroke-width="1.5"{dash} marker-end="url(#arrow)"/>')
    else:
        svg.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="1.5"{dash} marker-end="url(#arrow)"/>')
for n in NODES:
    svg.append(f'<rect x="{n["x"]}" y="{n["y"]}" width="320" height="139" rx="5" fill="#ffffff" stroke="{COLORS["line"]}"/>')
    svg.append(svg_text(n['x']+18,n['y']+32,n['title'],23,COLORS['ink'],True))
    svg.append(svg_text(n['x']+18,n['y']+58,' / '.join(n['rules']),15,COLORS['green']))
    for i,line in enumerate(wrap(n['summary'],39)[:3]):svg.append(svg_text(n['x']+18,n['y']+83+i*20,line,16,COLORS['muted']))
svg.extend([svg_text(56,810,'Solid: structural rule inputs     Dashed: fitted relationships     Dotted: signature or history inputs',17,COLORS['muted']),
            svg_text(56,845,'Main connections shown. The interactive map and rule register contain all 17 cross-topic relationships and their scopes.',17,COLORS['muted']),
            svg_text(56,880,'July was previously explored. Existing aggregate outputs were read; raw payments were not rerun.',16,COLORS['muted']),'</svg>'])
(OUT/'business_rule_map.svg').write_text('\n'.join(svg))

if args.pdf:
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.colors import HexColor
    import pypdfium2 as pdfium
    fonts=Path('/System/Library/Fonts/Supplemental')
    for name,file in [('Map','Arial.ttf'),('MapBold','Arial Bold.ttf')]:pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    pdfdir=OUT/'output/pdf';pdfdir.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(pdfdir/'business_rule_map.pdf'),pagesize=(1560,920))
    c.setTitle('Payment business-rule map');c.setAuthor('UMDAC Datathon team')
    c.setFillColor(HexColor(COLORS['paper']));c.rect(0,0,1560,920,fill=1,stroke=0)
    def txt(x,y,s,size=18,color='ink',bold=False):
        c.setFillColor(HexColor(COLORS.get(color,color)));c.setFont('MapBold' if bold else 'Map',size);c.drawString(x,920-y,s)
    txt(56,55,'PAYMENT BUSINESS-RULE MAP',16,'green',True)
    txt(56,103,'One payment, overlapping business rules',38,'ink',True)
    txt(56,141,f'GitHub {COMMIT[:7]} / 17 November 2026 / 20 rule IDs / 10 team topics',18,'muted')
    txt(56,176,'Arrows show rule inputs and checks. The original causal program remains only partly reconstructed.',18,'muted')
    for i,label in enumerate(['Profiles and context','Structure and representation','Payment values','Sequences and customer actions']):txt(56+i*376,224,label,17,'muted',True)
    for e in relationships:
        if not e['overview']:continue
        pts=edge_points(e);c.setLineWidth(1.5)
        c.setStrokeColor(HexColor(COLORS['fitted'] if e['kind']=='fitted' else COLORS['signature'] if e['kind']=='signature' else COLORS['green']))
        c.setDash([7,5] if e['kind']=='fitted' else [2,5] if e['kind']=='signature' else [])
        p=c.beginPath();p.moveTo(pts[0][0],920-pts[0][1])
        if len(pts)==4 and e['id'] not in ['E01','E09']:
            (x1,y1),(x2,y2),(x3,y3)=pts[1:];p.curveTo(x1,920-y1,x2,920-y2,x3,920-y3)
        else:
            for x,y in pts[1:]:p.lineTo(x,920-y)
        c.drawPath(p);c.setDash([])
        (x0,y0),(x1,y1)=pts[-2:];angle=math.atan2(y1-y0,x1-x0);L=8
        c.line(x1,920-y1,x1-L*math.cos(angle-.4),920-(y1-L*math.sin(angle-.4)))
        c.line(x1,920-y1,x1-L*math.cos(angle+.4),920-(y1-L*math.sin(angle+.4)))
    for n in NODES:
        c.setFillColor(HexColor('#ffffff'));c.setStrokeColor(HexColor(COLORS['line']));c.setLineWidth(.8)
        c.roundRect(n['x'],920-n['y']-139,320,139,5,fill=1,stroke=1)
        txt(n['x']+18,n['y']+32,n['title'],23,'ink',True)
        txt(n['x']+18,n['y']+58,' / '.join(n['rules']),15,'green')
        for i,line in enumerate(wrap(n['summary'],39)[:3]):txt(n['x']+18,n['y']+83+i*20,line,16,'muted')
    txt(56,810,'Solid: structural rule inputs     Dashed: fitted relationships     Dotted: signature or history inputs',17,'muted')
    txt(56,845,'Main connections shown. The interactive map and rule register contain all 17 cross-topic relationships and their scopes.',17,'muted')
    txt(56,880,'July was previously explored. Existing aggregate outputs were read; raw payments were not rerun.',16,'muted')
    c.linkURL(payload['commit_url'],(56,770,800,796),relative=0,thickness=0)
    c.showPage();c.save()
    d=pdfium.PdfDocument(str(pdfdir/'business_rule_map.pdf'))
    d[0].render(scale=1.3).to_pil().save(OUT/'business_rule_map.png')

print(json.dumps(dict(commit=COMMIT,rule_ids=len(RULES),topics=len(TOPICS),relationships=len(relationships),dashboard_pdfs=len(dashboards),additional_png_drafts=len(additional_drafts),source_blobs=len(SOURCES),pdf=args.pdf)))
