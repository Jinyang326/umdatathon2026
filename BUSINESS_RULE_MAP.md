# Payment business-rule map

Snapshot: [e840f17](https://github.com/Jinyang326/umdatathon2026/commit/e840f177f51427b77827422b2d42896f891f660a), 17 November 2026. Built from committed notebook evidence, aggregate ledgers, eight tracked dashboard PDFs and Jinyang's PNG drafts. Raw payments were not rerun.

[Open the interactive map](business_rule_map/index.html) · [Download the map PDF](business_rule_map/output/pdf/business_rule_map.pdf) · [Editable SVG](business_rule_map/business_rule_map.svg) · [Rule and evidence register](business_rule_map/rules.json)

## Reading the map

The current Overview defines **ten overlapping team business topics**, including separate Scams and Payment errors topics. These are our presentation/data-model choices. Columns may belong to several topics. CUSTOMER_RECALL is a defined request label shown separately from a proven scam or payment mistake.

Arrows describe inputs, fitted relationships or checks used by reconstructed rules. They do not establish a unique original causal program. Exact representation checks, statistical fits, retrospective signatures and generator approximations retain separate meanings.

```mermaid
flowchart LR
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
```

## Business-rule register

| ID | Rule | Kind | Primary topics |
| --- | --- | --- | --- |
| [R001](#rule-r001) | Party types and amount ordering | Statistical relationship | Amounts |
| [R002](#rule-r002) | Participant count and typical duration | Statistical relationship | Duration |
| [R003](#rule-r003) | Routing type from count and endpoint pair | Conditional dependency | Routing |
| [R004](#rule-r004) | Conversions count currency-zone transitions | Derived count with learned zones | Currency |
| [R005](#rule-r005) | Sender-bank country and party-type scale | Fitted mechanism | Amounts |
| [R006](#rule-r006) | Bank effects and log-scale scatter | Fitted mechanism | Amounts |
| [R007](#rule-r007) | Currency/day FX writing | Inferred transformation | Currency |
| [R008](#rule-r008) | Whole and round amount writing | Fitted mechanism | Amounts |
| [R009](#rule-r009) | Account and country token representations | Representation constraint | Party details |
| [R010](#rule-r010) | Scoped structured name/address cuts | Representation constraint | Party details |
| [R011](#rule-r011) | Visible-bank count and path gaps | Representation plus stochastic model | Routing |
| [R012](#rule-r012) | Role/account type and observed country stability | Conditional dependency | Parties |
| [R013](#rule-r013) | Recurring weekday and UTC-hour profiles | Statistical relationship | Time |
| [R014](#rule-r014) | Label-specific sender constraints | Observed label constraint | Scams |
| [R015](#rule-r015) | Duration from bank composition | Fitted mechanism | Duration |
| [R016](#rule-r016) | Duplicate groups and romance sequences | Retrospective signature | Scams, Payment errors |
| [R017](#rule-r017) | Customer-bank omission and scam exceptions | Fitted omission pattern | Institutions |
| [R018](#rule-r018) | Payment currency follows the first visible bank | Statistical relationship | Currency |
| [R019](#rule-r019) | Shared scam receiver activity | Retrospective network relationship | Scams |
| [R020](#rule-r020) | Typing mistakes as a decimal-shift mixture | Fitted mechanism | Payment errors |

## Dashboard coverage at this commit

| Topic | Dashboard | Rules |
| --- | --- | --- |
| Parties | [PNG draft](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/by%20jinyang/parties_dashboard.png); no dedicated PDF in shared-layout set | R012 |
| Institutions | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/institutions/institutions_dashboard.pdf) | R017 |
| Time | [PNG draft](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/by%20jinyang/time_dashboard.png); no dedicated PDF in shared-layout set | R013 |
| Routing | [PNG draft](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/by%20jinyang/routing_dashboard.png); no dedicated PDF in shared-layout set | R003, R011 |
| Currency | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/currency/currency_dashboard.pdf) | R004, R007, R018 |
| Party details | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/party_details/party_details_dashboard.pdf) | R009, R010 |
| Duration | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/duration/duration_dashboard.pdf) | R002, R015 |
| Amounts | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/amounts/amounts_dashboard.pdf) | R001, R005, R006, R008 |
| Scams | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/scams/scams_dashboard.pdf) | R014, R016, R019 |
| Payment errors | [Tracked draft PDF](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/payment_errors/payment_errors_dashboard.pdf) | R016, R020 |

There are eight PDFs: Overview plus seven dedicated topic pages. Routing, Time and Parties also have Jinyang PNG drafts, while five repeated-topic PNGs are alternative proposals. The map keeps these formats and versions distinct. This is coverage against the team's current plan, not an organiser mandate for ten separate PDFs. The local gallery snapshots the pinned assets so it remains consistent when the working checkout changes.

## Cross-topic relationships

| From | To | Relationship used by the rule | Rule IDs |
| --- | --- | --- | --- |
| Parties | Amounts | Party types and sender-bank-country context support expected amount levels. | R001, R005 |
| Institutions | Routing | Customer banks can differ from visible route endpoints; full route selection remains open. | R017 |
| Routing | Currency | Consecutive visible bank-country zones determine the derived conversion count, conditional on the learned zone map. | R004 |
| Routing | Currency | The first visible bank-country context predicts the usual payment currency. | R018 |
| Routing | Duration | Recorded bank composition supports duration prediction. | R002, R015 |
| Time | Currency | UTC date indexes the inferred currency/day FX factor; this does not determine currency choice. | R007 |
| Currency | Amounts | Currency/day factors expose local-unit rounding and enter conditional USD reconstruction. | R007, R008 |
| Parties | Party details | Known role/account profiles and supported tokens constrain detail representations; a full renderer is not recovered. | R009, R010, R012 |
| Parties | Scams | Sender-role constraints and receiver-history lists provide label-conditioned evidence. | R014, R019 |
| Amounts | Scams | Expected amounts provide a reference for romance amount growth; this is not the exact detector threshold. | R005, R006, R016 |
| Amounts | Payment errors | Duplicate amount equality and the decimal-shift mixture use amount evidence. | R016, R020 |
| Routing | Scams | Romance signatures use recorded route context; scam-bank-presence and existing-pair consistency are checked separately. | R003, R016, R017 |
| Routing | Payment errors | Duplicate groups match the specified recorded route and duration fields. | R016 |
| Time | Scams | Completed and prefix romance groups use inter-payment timing and explicit order conventions. | R016 |
| Time | Payment errors | Duplicate groups use a two-hour event window. | R016 |
| Party details | Parties | Parsed country evidence tests role/account stability; detail-country and bank-country are distinct. | R009, R012 |
| Institutions | Currency | When the customer bank is absent, currency still usually follows the first visible route bank. | R017, R018 |

## Latest follow-up evidence

### F01: Duration: sum versus largest bank term

**Supports an additive explanation within the tested cohort.** Among 213,253 July routes with at least two fitted slow banks, sum R-squared is 98.446% versus 44.922% for the largest term alone.

Boundary: The overall follow-up cohort has 2,884,033 records versus 2,884,030 in the canonical ledger. Keep those variants separate. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

### F02: Typing: decimal shifts versus continuous factors

**Favors the fitted decimal-shift candidate among tested alternatives.** On 588 eligible July typing labels, maximum bin gaps are 3.263 pp for decimal shifts and about 11.2 pp for either continuous rival.

Boundary: This comparison does not reveal each intended amount or prove the unique original mixture. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

### F03: Column-dependency sweep

**No new exact rule found in the tested search.** 506 single checks; 4,620 double combinations considered, 4,001 tested on the sample and 49 on the full file. There are 17 exact construction identities and zero new exact rules.

Boundary: Derived identities are not independent business-rule discoveries. This bounded search does not exhaust every possible mechanism. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

### F04: Scam route and endpoint-pair checks

**Cross-topic evidence with selection still unresolved.** Receiver bank is present in all 4,070 full-file scam labels. All 368 multi-bank scam payments on endpoint pairs used by unlabelled traffic retain that pair type.

Boundary: Unknown-pair assignment remains open. Route associations do not establish a general scam detector. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

### F05: Recall request checks

**Meaning resolved; selection mechanism remains open.** 317 labelled records, including 89 in July. The follow-up tests 15 properties; only the gap flag has a nominal random-draw tail share below 5% (2.62%).

Boundary: One nominal result among 15 comparisons is not an established selection rule. No required reason, separate request timestamp or confirmed refund outcome is supplied. Independent random selection is not proved. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

### F06: Receiver detail-country allocation

**Exploratory rank-pattern candidate.** Within the one-country-tag scope, the bank/tag rank correlation is 0.664 overall and 0.981 for accounts with 51+ observations, versus 0.080 for singletons.

Boundary: Activity-dependent association does not identify an exact allocation algorithm or real customer residence. The latest dashboard labels the alphabetical-pairing explanation OUR READING. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r009_r010/receiver_country_followup.json).

### F07: Additional review: mixed-party amount scale

**Latest review reports similar intermediate scales, without exact parity.** The R001 review reports a B2C/C2B median-ratio centre of 1.01 across 120 eligible currencies, with 63 currencies above one and 57 below.

Boundary: The reported currency ratios range from 0.52 to 2.01. A shared intermediate tier does not mean identical mixed-group medians, exact equality or a causal effect. [Aggregate source](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/reviews/R001_payment_amounts.ipynb).

## CUSTOMER_RECALL

The ordering customer requested recall and reimbursement without a required explanation.

317 labelled records, including 89 in July. The follow-up tests 15 properties; only the gap flag has a nominal random-draw tail share below 5% (2.62%).

One nominal result among 15 comparisons is not an established selection rule. No required reason, separate request timestamp or confirmed refund outcome is supplied. Independent random selection is not proved.

[Organiser clarification](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/ORGANISER_CLARIFICATIONS.md). The standalone generator's fitted rate is a baseline, not a recovered selection mechanism.

## Standalone generator boundary

V2 generates the complete 21-column schema from a frozen model. Its 12M-record saved experiment passes 22 structural checks per run. This is separate from conditional reconstruction using supplied routes, identities, totals or contemporaneous rates. A structural pass does not establish full distributional fidelity or recovery of the original generator.

Open approximations include global actor/recurring-payee selection, unseen routes and pairs, calendar volume, FX dynamics, text dictionaries and event/victim selection. Compare generated-population metrics only with their own cohorts.

## Evidence reconciliation notes

- The latest Overview defines ten team topics by separating Scams and Payment errors. Older README/reconstruction/clarification prose still says nine; it is a documentation count lag, not an organiser requirement.
- Canonical Currency uses a pre-July zone map with 14 July exceptions. Full-file map claims and alternative zone constructions must retain their own scope.
- Party-text account-pattern cohorts differ across dedicated and combined checks. Their matching counts must not be pooled.
- Follow-up duration and typing comparisons have distinct cohort or integration variants from the canonical ledger and dashboard captions.
- The latest Institutions handoff corrects missing to mean that the bank occurs nowhere on the route. This map uses that corrected definition.
- The latest Overview uses R003 multi-bank coverage of 89.9%, while the canonical all-July ledger gives 96.3% including Direct routes. These denominators are different, not interchangeable.
- The Overview retains the combined notebook's shifted time-profile wording; Jinyang's Time draft uses the dedicated profile study. The team still needs to reconcile that presentation choice.
- The new sender/receiver split in Scams data/customer_types_by_label.json is documented as not yet in a notebook and not yet checked by a second member. It is a draft finding, not an added validated rule in this map.
- Routing, Time and Parties now have Jinyang PNG drafts. They do not yet have dedicated PDFs in the eight-page shared-layout set. Repeated-topic PNG drafts are alternatives, not additional independent discoveries.
- Dashboard captions remain presentation drafts. Scope and conditioning in the ledger/notebooks take precedence over a compressed caption.

## Detailed rule cards

<a id="rule-r001"></a>

### R001: Party types and amount ordering

**Statistical relationship.** Within eligible currencies, B2B amount medians exceed both mixed-type groups, which exceed C2C.

- Inputs: ORDERING_TYPE, BENEFICIARY_TYPE, CURRENCY_CODE, USD_AMOUNT.
- Output: Group amount distribution.
- Scope: Group comparisons in the completed full-file study, with currency and bank controls.
- Evidence: 120/120 eligible currencies, covering 9,975,098 payments; 2,629/2,629 matched-bank median ratios exceed one.
- Boundary: This is distributional ordering, not an exact multiplier or an individual-payment guarantee.
- Sources: [R001_payment_amounts.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R001_payment_amounts.ipynb), [outputs/r001/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r001/research_summary.json), [reviews/R001_payment_amounts.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/reviews/R001_payment_amounts.ipynb).

<a id="rule-r002"></a>

### R002: Participant count and typical duration

**Statistical relationship.** Higher participant counts usually accompany higher group duration medians under the stated controls.

- Inputs: PARTICIPANT_COUNT, TOTAL_DURATION, TRANSACTION_TYPE_CODE, CURRENCY_CONVERSION_COUNT, CONTINUITY_QFLAG, CURRENCY_CODE.
- Output: Conditional duration medians.
- Scope: Adjacent-count groups with sufficient support and specified controls.
- Evidence: 394/417 comparisons rise, covering 3,404,716 records (34.05%).
- Boundary: A group-comparison rate is not per-payment accuracy or a causal increment. R015 provides a stronger bank-composition explanation.
- Sources: [R002_payment_duration.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R002_payment_duration.ipynb), [outputs/r002/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r002/research_summary.json).

<a id="rule-r003"></a>

### R003: Routing type from count and endpoint pair

**Conditional dependency.** Two counted banks imply Direct. For routes with three or more banks, observed start/end pairs retain Covered or Indirect type.

- Inputs: BIC8_PATH, PARTICIPANT_COUNT.
- Output: TRANSACTION_TYPE_CODE.
- Scope: Recorded route supplied; historical pair lookup supports already-seen endpoint pairs.
- Evidence: Canonical all-July reconstruction: 0 errors / 2,791,305 eligible payments, 96.276% coverage including Direct routes. The latest Overview uses the multi-bank cohort: 957,725/1,065,699 have known endpoint pairs (89.9% coverage), with no errors among those known pairs.
- Boundary: The lookup does not identify the assignment algorithm for new pairs or verify actual settlement semantics.
- Sources: [R003_covered_or_indirect.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R003_covered_or_indirect.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json).

<a id="rule-r004"></a>

### R004: Conversions count currency-zone transitions

**Derived count with learned zones.** Count changes between learned currency zones of consecutive visible route banks.

- Inputs: BIC8_PATH, Learned bank-country currency zones.
- Output: CURRENCY_CONVERSION_COUNT.
- Scope: Distinguish the full-file zone map from the map estimated before July.
- Evidence: Canonical pre-July-zone check: 14 errors / 2,899,279 July records. The full-file map reports 10,000,000/10,000,000.
- Boundary: Different zone-learning scopes give different exception counts. The count field does not independently prove executed FX trades.
- Sources: [R004_currency_conversions.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R004_currency_conversions.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json), [dashboard/currency/data/currency_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/currency/data/currency_numbers.json).

<a id="rule-r005"></a>

### R005: Sender-bank country and party-type scale

**Fitted mechanism.** Typical amounts vary by sender-bank country; each business party contributes an approximate multiplicative factor.

- Inputs: ORDERING_BIC8 country code, ORDERING_TYPE, BENEFICIARY_TYPE.
- Output: Expected amount level.
- Scope: Estimated country/type group levels, not external economic or population values.
- Evidence: Pre-July business factors are about 7.41 each; July estimates are 7.45 and 7.38. C2C country medians range from USD 3 to 3,075.
- Boundary: Approximate scaling does not identify an exact universal factor or the economic cause of synthetic country levels.
- Sources: [R005_sender_country_level.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R005_sender_country_level.ipynb), [dashboard/amounts/data/amount_rule_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/amounts/data/amount_rule_numbers.json).

<a id="rule-r006"></a>

### R006: Bank effects and log-scale scatter

**Fitted mechanism.** Around a country/type level with a sender-bank effect, amounts have a broad, approximately bell-shaped log residual.

- Inputs: Expected amount level, ORDERING_BIC8, USD_AMOUNT.
- Output: Conditional amount distribution.
- Scope: Unlabelled records, eligible fitted levels and explicit reconstruction conditions.
- Evidence: Canonical July log-amount R-squared is 0.383302 versus 0.217668 for the baseline; 68.3% fall within 8 times their expected level.
- Boundary: Residual shape is an approximation. Unlabelled does not mean confirmed normal, and tails remain imperfect.
- Sources: [R006_random_remainder.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R006_random_remainder.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json), [dashboard/amounts/data/amount_rule_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/amounts/data/amount_rule_numbers.json).

<a id="rule-r007"></a>

### R007: Currency/day FX writing

**Inferred transformation.** Daily currency-specific factors expose repeated round local-currency amounts in USD_AMOUNT.

- Inputs: CURRENCY_CODE, EPOCH_SECONDS UTC date, USD_AMOUNT.
- Output: Inferred currency/day FX mantissa, Local-unit amount diagnostics.
- Scope: Rates inferred from amounts; separate account-half rate checks from full model refits.
- Evidence: 6,278 currency/day rate mantissas across 86 currencies; reported coverage 97.3% including USD. Same-day rates expose more rounding than previous-day rates.
- Boundary: Many absolute scales remain ambiguous by powers of ten. Contemporaneous July rates are conditioning estimates, not future-rate forecasts.
- Sources: [R007_rate_of_the_day.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R007_rate_of_the_day.ipynb), [RECONSTRUCTION.md](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/RECONSTRUCTION.md).

<a id="rule-r008"></a>

### R008: Whole and round amount writing

**Fitted mechanism.** In supported currency-unit comparisons, amounts show excess whole values and single-leading-digit round values.

- Inputs: USD_AMOUNT, CURRENCY_CODE, Inferred daily FX scale.
- Output: Whole-unit and round-value mass.
- Scope: Use each figure with its currency, amount threshold and rate-identifiability conditions.
- Evidence: July round shares: 13.2% for USD and about 13.0% for other supported currencies, against about 0.2% without a rounding mechanism.
- Boundary: The canonical combined reconstruction applies whole-unit rounding only to USD; full non-USD absolute scales and one-cent mass remain unresolved.
- Sources: [R008_round_numbers.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R008_round_numbers.ipynb), [dashboard/amounts/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/amounts/info.txt), [RECONSTRUCTION.md](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/RECONSTRUCTION.md).

<a id="rule-r009"></a>

### R009: Account and country token representations

**Representation constraint.** Eligible supplied token patterns describe raw account character shapes, IBAN-style lengths and observable country tags.

- Inputs: ORDERING_DETAILS, BENEFICIARY_DETAILS, ORDERING_TOKENS, BENEFICIARY_TOKENS.
- Output: Supported pattern/length consistency checks.
- Scope: Explicit token/template grammars; the two party roles remain separate.
- Evidence: Sender country tags match sender-bank country in 6,084,595 eligible texts. Receiver tags match receiver-bank country in only 59,826/6,107,358.
- Boundary: TOKENS are engineered summaries, not independent language-model tokens or proof of valid IBAN checksums. Receiver tag allocation has a separate exploratory follow-up.
- Sources: [R009_R010_party_text_patterns.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R009_R010_party_text_patterns.ipynb), [dashboard/party_details/data/party_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/party_details/data/party_numbers.json), [outputs/r009_r010/receiver_country_followup.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r009_r010/receiver_country_followup.json).

<a id="rule-r010"></a>

### R010: Scoped structured name/address cuts

**Representation constraint.** Explicit structured name and address templates are compatible with one cut at payload position 33 and edge trimming.

- Inputs: Supported raw detail blocks, Corresponding TOKENS lengths.
- Output: Structured-cut compatibility.
- Scope: 851,993 name blocks and 1,885,225 address blocks; scopes overlap and are not unique-party coverage.
- Evidence: All eligible blocks fit 33-cut compatibility; nearby widths fail cases. The full file contains 10,371 displayed lines longer than 35 characters.
- Boundary: Compatibility does not recover stripped whitespace, unknown dictionaries, all token semantics or the complete free-text renderer.
- Sources: [R009_R010_format_followup.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R009_R010_format_followup.ipynb), [outputs/r009_r010/format_followup/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r009_r010/format_followup/research_summary.json), [dashboard/party_details/data/party_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/party_details/data/party_numbers.json).

<a id="rule-r011"></a>

### R011: Visible-bank count and path gaps

**Representation plus stochastic model.** PARTICIPANT_COUNT counts visible bank entries, excluding ellipses. QFLAG is N exactly when a gap marker occurs.

- Inputs: BIC8_PATH.
- Output: PARTICIPANT_COUNT, CONTINUITY_QFLAG, Marker-count distribution.
- Scope: Exact representation identities are separate from the approximate repeated-insertion model.
- Evidence: 10,000,000/10,000,000 representation checks agree. Pre-July slot insertion estimate 4.9887%; July marker-count TV gap 0.0203 pp.
- Boundary: A marker does not establish failed settlement, fraud or the number of unseen banks. Repeated insertion is a fitted candidate.
- Sources: [R011_route_gaps.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R011_route_gaps.ipynb), [outputs/r011/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r011/research_summary.json).

<a id="rule-r012"></a>

### R012: Role/account type and observed country stability

**Conditional dependency.** Repeated exact account identifiers retain party type and observable detail-country values within each role.

- Inputs: ORDERING_ACCOUNT or BENEFICIARY_ACCOUNT, Party role, Earlier observable profile.
- Output: Party type, Observed country tags.
- Scope: Known role/account keys with observable target attributes; missing evidence is not a conflict.
- Evidence: Canonical July type checks: 4,923,405/4,923,405 eligible role observations, 84.907% coverage. Country checks: 3,986,206/3,986,206, 68.745% coverage.
- Boundary: Do not merge sender and receiver strings into one global profile. Receiver bank affiliation and rendered text can vary.
- Sources: [R012_account_profiles.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R012_account_profiles.ipynb), [outputs/r012/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r012/research_summary.json), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json).

<a id="rule-r013"></a>

### R013: Recurring weekday and UTC-hour profiles

**Statistical relationship.** Equal-exposure weekday concentration and sender-bank-country UTC-hour patterns recur across complete weeks.

- Inputs: EPOCH_SECONDS, ORDERING_BIC8 country code.
- Output: Arrival-frequency profiles.
- Scope: Complete UTC weeks and reported eligible sender-country cohorts.
- Evidence: Weekday/weekend daily mean ratio: 3.171 earlier and 3.212 in July. Global earlier weekly-profile TV gap is 0.459 pp versus 22.421 pp for uniform.
- Boundary: These are record frequencies. The combined notebook also has conditional reconstructions supplying July totals; neither verifies local time zones or future total volume.
- Sources: [R013_arrival_timing.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R013_arrival_timing.ipynb), [outputs/r013/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/r013/research_summary.json), [RECONSTRUCTION.md](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/RECONSTRUCTION.md).

<a id="rule-r014"></a>

### R014: Label-specific sender constraints

**Observed label constraint.** ROMANCE_SCAM senders are consumers and CEO_SCAM senders are businesses in the checked labelled records.

- Inputs: ANOMALY_TYPE, ORDERING_TYPE.
- Output: Label-conditioned sender-type constraint.
- Scope: Labelled records only; amount comparisons use their stated type/currency controls.
- Evidence: Full-file checks report 2,476 consumer-sender romance payments and 945 business-sender CEO payments without role exceptions.
- Boundary: Type alone does not identify a scam. CUSTOMER_RECALL has a separate customer-request meaning.
- Sources: [R014_anomaly_rules.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R014_anomaly_rules.ipynb), [dashboard/scams/data/scam_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/scams/data/scam_numbers.json), [ORGANISER_CLARIFICATIONS.md](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/ORGANISER_CLARIFICATIONS.md).

<a id="rule-r015"></a>

### R015: Duration from bank composition

**Fitted mechanism.** Total duration is well reconstructed using fitted bank contributions, a length correction and specified pair-delay refinements.

- Inputs: BIC8_PATH, Fitted bank contributions, Supported pair/length effects.
- Output: TOTAL_DURATION prediction.
- Scope: Canonical July unlabelled cohort with a fitted contribution for every recorded route bank.
- Evidence: R-squared 0.981625 on 2,884,030 records, 99.547% coverage; participant-count baseline 0.021903. Follow-up on 213,253 two-or-more-slow-bank routes: sum R-squared 98.446%, largest-only 44.922%.
- Boundary: Contributions are estimates, not observed bank service times. Follow-up cohort construction differs from the canonical ledger; do not pool their denominators.
- Sources: [R015_duration_bank_times.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R015_duration_bank_times.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json), [outputs/rival_tests_and_column_sweep/summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

<a id="rule-r016"></a>

### R016: Duplicate groups and romance sequences

**Retrospective signature.** Duplicates repeat the specified account/amount/currency/route/duration fields within two hours. Romance groups share specified context, use consumer senders and rising amounts.

- Inputs: Party accounts, USD_AMOUNT, CURRENCY_CODE, BIC8_PATH, TOTAL_DURATION, EPOCH_SECONDS, ORDERING_TYPE.
- Output: Completed-group signatures, Prefix checks, Romance growth estimate.
- Scope: Keep duplicate and romance conditions distinct; compare completed groups with explicit prefix variants.
- Evidence: Canonical batch July recall: romance 785/785, duplicates 198/198. Prefix membership without duration: 624/785 and 147/198; recorded route and tie conventions remain supplied.
- Boundary: The about-1.5 growth rule is separate from the perfect-recall detector. Prefix counts do not establish pre-release detection or prevention; unlabelled extra flags have unknown status.
- Sources: [R016_duplicate_and_romance_series.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R016_duplicate_and_romance_series.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json), [dashboard/scams/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/scams/info.txt), [dashboard/payment_errors/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/payment_errors/info.txt).

<a id="rule-r017"></a>

### R017: Customer-bank omission and scam exceptions

**Fitted omission pattern.** In unlabelled records, each customer bank is absent from the recorded route in about 5% of payments; labelled scam subsets have specific exceptions.

- Inputs: ORDERING_BIC8, BENEFICIARY_BIC8, BIC8_PATH, ANOMALY_TYPE.
- Output: Customer-bank presence pattern.
- Scope: Observed route presence and tested subgroup/period comparisons; distinguish banks from route endpoints.
- Evidence: Canonical July sender/receiver omission: 4.974817% / 4.958663%. Latest full-file follow-up finds receiver bank present in all 4,070 scam-labelled records.
- Boundary: Near-independent frequencies within tested scopes do not prove universal random selection. Which substitute bank is chosen remains open.
- Sources: [R017_missing_customer_bank.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R017_missing_customer_bank.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json), [dashboard/institutions/data/institution_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/institutions/data/institution_numbers.json), [outputs/rival_tests_and_column_sweep/summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json).

<a id="rule-r018"></a>

### R018: Payment currency follows the first visible bank

**Statistical relationship.** Payment currency usually matches the inferred home currency of the first route-bank country, including when the customer bank is absent.

- Inputs: First visible BIC8_PATH bank country, Learned majority currency.
- Output: CURRENCY_CODE distribution.
- Scope: Pre-July majority currencies checked on July unlabelled records.
- Evidence: 2,705,987/2,897,152 July matches (93.4016%). In the full-file missing-sender-bank subset, first-bank agreement is 93.5%, customer-bank agreement 13.8%.
- Boundary: The remaining currency choice is empirical. A bank-country code is not independently verified customer residence.
- Sources: [R018_currency_of_first_bank.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R018_currency_of_first_bank.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/final/results_ledger.json), [dashboard/currency/data/currency_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/currency/data/currency_numbers.json).

<a id="rule-r019"></a>

### R019: Shared scam receiver activity

**Retrospective network relationship.** The three scam labels reuse receiver accounts across scam types, and an earlier receiver list covers part of later scam-labelled traffic.

- Inputs: BENEFICIARY_ACCOUNT, ANOMALY_TYPE, EPOCH_SECONDS.
- Output: Shared receiver-pool evidence, Historical-list flags.
- Scope: Separate full-file pool description from the pre-July list evaluated on July.
- Evidence: 1,068 full-file receivers, 352 used by multiple scam types. The earlier list covers 715/1,251 July scam payments (57.154%); 715/2,622 list flags carry a scam label.
- Boundary: List membership is not proof of fraud. New receiver dynamics, victim selection and causal reasons remain unresolved.
- Sources: [R019_scam_receiver_pool.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R019_scam_receiver_pool.ipynb), [dashboard/scams/data/scam_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/scams/data/scam_numbers.json).

<a id="rule-r020"></a>

### R020: Typing mistakes as a decimal-shift mixture

**Fitted mechanism.** Labelled typing-mistake amounts are compatible with base amounts multiplied by 10^k for k in {-2,1,2,3,4}.

- Inputs: USD_AMOUNT, Country/type expected amount, CURRENCY_CODE, ANOMALY_TYPE.
- Output: Decimal-shift mixture, Amount-size diagnostics.
- Scope: Fit before July and compare labelled July size distributions; intended amounts remain latent.
- Evidence: Latest rival test: maximum July bin gap 3.263 pp for decimal shifts, versus 11.233 pp for a bell-shaped continuous factor and 11.186 pp for an even factor; n=588 eligible July labels.
- Boundary: Mixture weights are estimates, not observed corrections. Follow-up and dashboard integrations have distinct numeric variants; amount-only alert thresholds retain a burden trade-off.
- Sources: [R020_typing_mistakes_power_of_ten.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/R020_typing_mistakes_power_of_ten.ipynb), [outputs/rival_tests_and_column_sweep/summary.json](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/outputs/rival_tests_and_column_sweep/summary.json), [dashboard/payment_errors/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/e840f177f51427b77827422b2d42896f891f660a/dashboard/payment_errors/info.txt).

## Rebuilding

The builder reads only tracked notebook/document/aggregate blobs with `git show` at the pinned revision and records their SHA-256 values. It never reads the participant payment file. See [build instructions](business_rule_map/README.md).
