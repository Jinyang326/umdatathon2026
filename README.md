# UMDAC Datathon 2026 — Swift Payment Analysis

## Project Overview

This project investigates a synthetic cross-border payment dataset
provided for the UMDAC Datathon 2026.

Our objective is to reconstruct the business rules and relationships
used to generate the data, support our findings with evidence,
and explain the economic behaviour these rules may represent.

The dataset is artificial and does not represent actual Swift
payment transactions or real-world market distributions.

## Analysis Goals

We aim to investigate:

- Payment amounts, currencies, and transaction timing.
- Differences between business and consumer payments.
- Bank routing, currency conversions, and payment duration.
- Account relationships and party-detail patterns.
- Anomaly types and their underlying mechanisms.

For each proposed rule, we will document its scope, supporting
evidence, exceptions, and limitations.

The organiser confirms that feature groups are **overlapping business topics**
chosen by the team. A column can appear on multiple dashboards/slides for its
structure, meaning or relationships. The analysis ledger combines anomalies in
one of nine groups; the overview dashboard splits Scams and Payment errors into
ten topics. Both are our data-model/presentation choices. See
[organiser clarifications](ORGANISER_CLARIFICATIONS.md).

## Competition Deliverables

**Submitted on 19 November 2026, before the 11:59 PM deadline**, through the organisers' form:

| File | Content | Repository copy | SHA-256 (first 16 characters) |
|---|---|---|---|
| `PEARSEN_slides.pdf` | 19 slides: headline, hypotheses, method, data preparation, one slide per feature group (10), rebuild check, limits, conclusion, tools and references | [`slides/v4/out/UMDAC_2026_PEARSEN_slides.pdf`](slides/v4/out/UMDAC_2026_PEARSEN_slides.pdf) | c6c74d2d717dbf22 |
| `PEARSEN_dashboard.pdf` | 11 dashboard pages, one feature group each (Amounts on two pages), each with the business rule and three charts against a baseline or rival | [`dashboard/v4/out/UMDAC_2026_PEARSEN_dashboards.pdf`](dashboard/v4/out/UMDAC_2026_PEARSEN_dashboards.pdf) | 2d9e95b93b2e1f17 |

Both files are the build of commit `374400a`; their full fingerprints are in
[`outputs/generation_v10/verification.json`](outputs/generation_v10/verification.json).
The editable `.pptx` is next to the slides PDF. See [dashboard/v4/README.md](dashboard/v4/README.md) and [slides/v4/README.md](slides/v4/README.md).

## Remaining Gaps to Close

What the submitted analysis does not yet explain, with the measured state of each gap. The first two were
followed up on 19 November with further tests (local review notes `2026-11-19-open-gaps-follow-up.md`,
`2026-11-19-reconstruction-control-tests.md` and `2026-11-19-banking-hypothesis-tests.md`; scripts and
aggregate outputs on the Backup drive in `Datathon-open-gaps-20261119/`). These follow-ups are not in the submission.

1. **Who pays whom (payee choice).** Of 2,847,043 unlabelled July payments from senders seen before July,
   611,970 (21.49%) went to a payee already in that sender's history, and 20.94% went to a payee never seen
   before in either role. The sender's most frequent payee is right 2.65% of the time and the sending bank's
   2.94%. Weekly or monthly payment cadence (1.37%), payees shared by similar senders (0.90%) and splitting by
   sender type (43.40% against 43.61%) add nothing. Given the route's last visible bank, a ten-name list holds
   the payee 39.74% of the time, or 43.61% with the sender's history, but that uses the route, which comes after
   the payee is chosen. The rebuild's largest gaps are here: July sender country against receiver country
   (2.99 points) and against receiver-bank country (2.66 points). Next: graph measures (in- and out-degree,
   communities) and how new accounts are created.
2. **Covered routes on new bank pairs.** 1,979 of 95,890 new July pairs (2.06%) are Covered. Copying the reverse
   route gets 2 of 182 right. Ranking new pairs by the earlier Covered rates of their two banks and their country
   pair puts 205 Covered pairs in the top 959 (21.4%, about 10 times the base rate); a boosted ranking reaches 270
   (28.2%) but finds only 13.6% of them. With Covered labels shuffled inside each country pair, the same shortlist
   averages 74 Covered pairs (highest of 999 shuffles: 106), so the signal comes from the banks. Earlier
   same-currency paths add nothing (265 against 270); pairs with a common intermediary are Covered less often
   (1.90% against 2.86% in July). The exact rule is still open; for the final round, prefer the simple ranking.
3. **Weekly volume targets.** Each week lies within 0.19% of a round total in July, but which total a week gets
   follows no order we found.
4. **Scam victims.** The receiver list finds 57.2% of July scam payments and 72.7% of its flags carry no scam
   label. How victims are chosen is unknown; CEO and account replacement scams have no mark besides the receiver.
5. **Amounts.** 61.7% of the variation in log amounts is unexplained, and nothing we tested tells which payment
   is chosen round.
6. **Currency.** Why 6.6% of payments use a currency other than the first bank's home currency.
7. **Time.** The hour shifts are worked out from the payments, not checked against time zones; for 19 of 97
   countries, 12:00 to 18:00 is not the busier window.
8. **Duration.** Bank times are estimated, not measured; 16.1% of July payments are more than 30 seconds off,
   and why a bank is slow is not in the file.
9. **Recalls.** The 317 customer recall requests record no reason or outcome; the file cannot answer this.
10. **Validation.** July was seen while the rules were found, so the July results show stability, not a blind
    test. A period not seen during discovery would be the stronger test.
11. **Deliverables, for the final round.** Pages are text-heavy (about 500 to 600 words per dashboard page);
    two lines end in a lone word (slides 14 and 15). The interactive Tableau workbook (page dropdown, rule band,
    three charts, tooltips, rule lookup) opens, but its Explorer layout still needs fixing; it is kept locally and
    is not shared.

## Current Status

Initial data quality checks have been completed on all 10,000,000 records.

The notebook `read_data.ipynb` checks dataset structure, blank values, numeric
values, timestamps, selected categories, surrounding spaces in checked fields,
and agreement between path gaps and continuity flags.
No cleaning is indicated by the checks completed so far. The original data
has not been modified.

Individual studies now support scoped structural and statistical rules. The final
reconstruction reports accuracy, coverage, baselines, exceptions and unresolved
mechanisms separately; it does not claim the complete generator is recovered.

Start with `final_rules_rebuild.ipynb` and `amounts_rebuild_test.ipynb`.
Both use `notebook_support.py` and export aggregate evidence. See
[RECONSTRUCTION.md](RECONSTRUCTION.md) for the reproducible run, output definitions
and validation conditions. Jinyang's completed R009/R010 formatting refinements
retain **Supported / High within their explicit scopes**.

The newer standalone experiment is documented in [GENERATION.md](GENERATION.md).
It generates all 21 columns using fresh identities and seeded Faker/NumPy values,
then compares distributions and relationships with the original data. See
`standalone_regeneration.ipynb` for the saved results. This generator uses explicit
approximations for unresolved mechanisms; its existence does not establish complete
recovery of the original Swift generator. Generated rows and fitted models stay local.
The [v2 refinement report](reviews/generation_refinements_20261116.md) records the
new activity-weighted accounts, recurring payees, scam-receiver reuse and account
format mixtures. `outputs/generation_v2/` contains the new three-seed evidence;
`outputs/generation/` preserves the first experiment. Party types and anomaly
labels are separate axes; unlabelled payments are not certified normal.
The [generator upgrade plan](GENERATOR_UPGRADE_PLAN.md) sets out the next stages,
proposed fidelity targets and limits requiring additional evidence. Its targets
are planned work, not completed results.
The [November 17 population report](reviews/population_upgrade_20261117.md)
evaluates the opt-in v3 actor candidate against v2 using six 10M-row runs.
Account-count targets pass; reuse, concentration and calendar limits remain.
V2 stays the default. The standalone notebook shows the matched comparison,
failed calendar experiment and remaining targets.

The [November 18 V4 comparison](reviews/route_candidate_20261118.md) tests three
isolated route and account changes on three matched 10M runs. V4 remains opt-in;
the [R021 notebook](R021_route_currency_and_account_checks.ipynb) provides the
source evidence for those changes.

The [V5 three-bank experiment](reviews/three_bank_routes_20261118.md) tests joint
middle-bank/currency selection and a separate duration change. The final opt-in
candidate passed the comparison across three matched 10M runs.

The [V6 two-bank currency experiment](reviews/two_bank_currency_20261118.md)
improves currency matching while keeping routes and duration fixed. The opt-in
candidate passed all gates across three matched 10M runs.

The [V7 payment benchmark](reviews/payment_fidelity_20261118.md) compares fresh simulations with V6 and the source on route currency, individual payment delays, account relationships, daily activity, amounts and text. The [standalone notebook](standalone_regeneration.ipynb) shows the measured gaps.

The [V8 review](reviews/payment_fidelity_v8_20261118.md) describes the weekly calendar. The 13 inferred targets sum to the file size. Observed weekly counts cluster around those targets. Across three seeds, the July weekday gap fell from 3.52–3.56 to 0.22–0.24 percentage points of total variation.

The [V9 refutation and rubric review](reviews/refutation_b0b0516_20261119.md) tests sender history against matched V8 runs. Across three 10-million-payment V9 files, 91.6–92.9% of July CEO scam senders and 18.7–25.5% of romance scam senders had an earlier unlabelled payment. Both rates were zero in V8. The [standalone notebook](standalone_regeneration.ipynb) walks through V9, including the remaining gap against the source.

The [V10 review](reviews/v10_20261119.md) tests romance-scam opening amounts across three matched runs and measures how often a known sender pays a previous recipient. The [standalone notebook](standalone_regeneration.ipynb) includes both comparisons.

The original complete local audit ran all 23 notebooks then present in fresh kernels through
`scripts/run_all_notebooks.py`; setup and comparison requirements are documented
in [RECONSTRUCTION.md](RECONSTRUCTION.md#complete-local-notebook-audit).
The [16 November execution record](reviews/local_rerun_20261116.md) verifies
23/23 successful notebooks and unchanged analytical results after row alignment.
The [18 November audit](reviews/notebook_audit_20261118.md) verifies the current
26 notebooks, including the paired FX test, R021 and the V4 comparison.

## Notebooks

R001 to R020 are the original rule numbers used in the team's records. R021 is the later generator evidence check; R022 (weekly volume) was added on 19 November.

| Notebook | Rules | Feature group | What it shows |
|---|---|---|---|
| `read_data.ipynb` | – | All | Structure and quality checks on all records. |
| `R001_payment_amounts.ipynb` | R001 | Amounts | Payments between two businesses are the largest, payments between two individuals the smallest. |
| `R002_payment_duration.ipynb` | R002 | Duration | With more banks on the route, the typical duration is usually longer (a direction, with exceptions). |
| `R003_covered_or_indirect.ipynb` | R003 | Routing | With three or more banks, the first and the last bank together decide whether a payment is Covered or Indirect. |
| `R004_currency_conversions.ipynb` | R004 | Currency | The number of conversions is the number of times the route crosses from one currency zone into another. |
| `R005_sender_country_level.ipynb` | R005 | Amounts | Each sender country has its own typical amount; a business sender or receiver multiplies it by about 7.4. |
| `R006_random_remainder.ipynb` | R006 | Amounts | Around the expected amount, the real amounts are scattered in one bell curve on a logarithmic scale. |
| `R007_rate_of_the_day.ipynb` | R007 | Currency | Amounts are chosen in the currency of the payment and converted with one rate per currency and day. |
| `R008_round_numbers.ipynb` | R008 | Amounts | In the currency of the payment, many amounts have no cents or are round amounts. |
| `R009_R010_party_text_patterns.ipynb`, `R009_R010_format_followup.ipynb` | R009, R010 | Party details | `TOKENS` states the account pattern, the IBAN length and the city length of the party texts; a limit of 35 characters per line does not hold; structured names and addresses fit one cut after 33 characters. |
| `R011_route_gaps.ipynb` | R011 | Routing | The mark `...` in a route is not a bank; the flag is N exactly when a route has a mark. |
| `R012_account_profiles.ipynb` | R012 | Parties | An account keeps its customer type and its country when it appears again in the same role. |
| `R013_arrival_timing.ipynb` | R013 | Time | Weekdays are busier than weekends, and each sender country has its own busy hours. |
| `R014_anomaly_rules.ipynb` | R014 | Anomalies | Romance scams are sent by individuals and CEO scams by businesses; typing mistakes have the largest amounts. |
| `R015_duration_bank_times.ipynb` | R015 | Duration | A fitted time for each bank on the route explains the duration (and the trend of R002). |
| `R016_duplicate_and_romance_series.ipynb` | R016 | Anomalies | Duplicate payments and romance scams are groups of payments that can be found without the label once a group is complete. |
| `R017_missing_customer_bank.ipynb` | R017 | Institutions | In about 5% of payments the customer's own bank is missing from the route, at each end and by chance. |
| `R018_currency_of_first_bank.ipynb` | R018 | Currency | The currency is the home currency of the country of the first bank on the route (93.4% of payments). |
| `R019_scam_receiver_pool.ipynb` | R019 | Anomalies | The three scam types send their money to one shared pool of receiver accounts. |
| `R020_typing_mistakes_power_of_ten.ipynb` | R020 | Anomalies | A typing mistake moves the decimal point of an ordinary amount. |
| `R021_route_currency_and_account_checks.ipynb` | Follow-up to R003/R015/R018 and the Parties study | Routing, currency, accounts | Compares earlier and July visible-route currency matches and bank positions, and checks synthetic account-body prefixes against customer-bank country. |
| `R022_weekly_volume.ipynb` | R022 | Time | Each of the 13 weekly counts lies within 0.39% of a round target (500,000 to 1,200,000, a multiple of 50,000); the 13 targets add up to exactly 10,000,000, and the 8 largest sender countries (51.1% of payments) follow the same weekly level. The week boundary is chosen before July and checked on July. |
| `amounts_rebuild_test.ipynb` | R001, R005 to R008 | Amounts | Re-creates the July amounts from the amount rules. |
| `final_rules_rebuild.ipynb` | All | All | Re-creates every feature group from its rules, checks each on July, and lists what is not explained. |
| `standalone_regeneration.ipynb` | All, with explicit approximations | Full generated dataset | Reviews fresh 21-column populations, structural checks, joint-distribution gaps and unresolved account/text mechanisms. |

Charts are saved in `outputs/`, one folder per rule (`outputs/r001/` to
`outputs/r022/`), plus `outputs/final/` for the ten charts of the final notebook.

## Project Structure

```text
umdatathon2026/
├── README.md                      this file: deliverables, remaining gaps, status, setup
├── BUSINESS_RULE_MAP.md           every rule and how the rules link the feature groups
├── RECONSTRUCTION.md              how to re-run the reconstruction and what each output means
├── GENERATION.md                  the standalone generator (rebuild of the file from the rules)
├── GENERATOR_UPGRADE_PLAN.md      planned generator stages and their targets
├── FINDINGS_TO_GENERATION_PLAN.md how each finding maps to a generator step
├── ORGANISER_CLARIFICATIONS.md    answers from the organisers and the developer
├── requirements.txt               analysis environment
├── requirements-generator.txt     extra packages for the generator
├── requirements-lock.txt          pinned versions
├── requirements-deliverables.txt  packages to rebuild the submitted PDFs
│
├── read_data.ipynb                data quality checks on all 10,000,000 rows
├── R001_…ipynb to R022_…ipynb     one notebook per rule study (R009/R010 share two notebooks)
├── amounts_rebuild_test.ipynb     the amount rules R001 and R005 to R008 together
├── final_rules_rebuild.ipynb      every feature group re-created from its rules, one score each
├── rival_tests_and_column_sweep.ipynb   rival explanations and the 20-column coverage check
├── standalone_regeneration.ipynb  generator versions compared with the file
├── notebook_support.py            shared loader and helpers for the notebooks
│
├── synthetic_generator.py         the generator; the *_fidelity.py, *_refinements.py,
│   …                              three_bank_routes.py, two_bank_currency.py and
│                                  receiver_affiliations.py modules add its later steps
├── scripts/                       run, audit and report scripts (run_all_notebooks.py,
│                                  run_reconstruction.py, report_v*.py, audit_*.py, refute_*.py)
├── tests/                         unit tests: python -m unittest discover -s tests
│
├── outputs/                       aggregate results only, no payment rows
│   ├── r001/ … r022/              per-rule tables and charts
│   ├── final/                     results of final_rules_rebuild.ipynb
│   ├── generation/ … generation_v10/   generator runs; generation_v10/verification.json
│   │                              holds the fingerprints of the submitted PDFs
│   └── refutation_*/, validation/, reviews_20261116/   review evidence
│
├── dashboard/
│   ├── v4/                        the submitted dashboards: build_dashboards.py,
│   │                              pages.py, pages_more.py, layout_v4.py;
│   │                              out/UMDAC_2026_PEARSEN_dashboards.pdf
│   ├── layout.py                  page drawing and text-fit checks, used by v4
│   ├── amounts/, currency/, …     one data/ folder per feature group, read by v4
│   │                              (overview/data/ feeds the optional overview page)
│   └── by jinyang/                Jinyang's draft screenshots
│
├── slides/
│   └── v4/                        the submitted deck: slides.py, slides_more.py,
│                                  slide_kit.py; out/UMDAC_2026_PEARSEN_slides.pdf and .pptx
│
├── business_rule_map/             the rule map diagram (index.html, PNG, SVG) and its data
├── archive/                       earlier drafts: the 16–17 Nov dashboard pages and the
│                                  version 3 deck (see archive/README.md)
├── reviews/                       dated review notes; RULE_NUMBERS.md explains the
│                                  16 Nov renumbering
└── data/raw/                      the official dataset ZIP; not in Git (see Dataset Setup)
```

The submitted files are built from `dashboard/v4/` and `slides/v4/`; the slides import the dashboard
numbers, so build the dashboards first. Interactive Tableau files and generated payment rows are kept
locally and are not in the repository.

## Dataset Setup

Each team member must obtain the official dataset separately.

Place the inner dataset ZIP at:

```text
data/raw/swift_umdac_datathon_2026_fictitious_payment_data.zip
```

This ZIP must contain a single CSV file. Do not use the outer archive
containing both competition documents and the dataset ZIP.

Raw data is excluded from Git through `.gitignore`.
Keep the original dataset unchanged.

The reconstruction notebooks also accept `DATATHON_DATA` pointing to the official
CSV or ZIP. Set `DATATHON_WORK_DIR` to a scratch drive if necessary. Their shared
loader fingerprints the source and verifies ZIP caches instead of silently using
an old temporary CSV. Start those notebooks at the repository root.

## Environment Setup

Open a terminal in the project directory.

### macOS / Linux

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the pinned dependencies (the reconstruction run is tested with Python 3.14.0rc2):

```bash
python -m pip install -r requirements.txt
```

### Windows PowerShell

Create a virtual environment:

```powershell
py -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Running the Project

### Jupyter Notebooks

Install JupyterLab in the project environment if it is not already available:

```bash
python -m pip install jupyterlab ipykernel
```

On Windows PowerShell, use `.\.venv\Scripts\python.exe` in place of `python`.

From the project folder, launch JupyterLab:

```bash
python -m jupyter lab
```

Alternatively, open the notebooks in VS Code with its Jupyter extension and
select the project's `.venv` Python environment as the kernel.

1. Open `read_data.ipynb` to inspect the full dataset.
2. Run each code cell in order with **Shift+Enter**, waiting for it to finish.
3. After running the setup cell in section 1, sections 4–5 can be run
   independently of the earlier blank-value scan.

The notebook reads every record in batches of 100,000. It reports:

- Total records, total columns, and blank counts and percentages.
- Numeric parsing failures, nonfinite values, negative values, and fractional counts.
- Numeric ranges and the timestamp range in UTC.
- Party types, continuity flags, routing categories, and anomaly labels.
- Surrounding spaces in the checked numeric and categorical fields.
- Disagreements between continuity flags and `...` in the route.

Zero currency conversions are valid and require no cleaning.
The organiser has clarified `CUSTOMER_RECALL`: the ordering customer requested
recall and reimbursement, without having to disclose a reason. The label alone
does not establish fraud, an input mistake or completed reimbursement. See
[the recorded clarification](ORGANISER_CLARIFICATIONS.md#customer_recall-is-a-customer-requested-recall).

The initial audit does not establish that every record is correct. Later rule
notebooks investigate duplicate groups and account/text consistency; their scopes
and exclusions are documented separately. Large values, repeated payments and
anomaly labels are retained. Source data is not modified.

The project now uses notebooks in place of the original Python script.
Summary outputs can be retained to document findings. Review outputs before
committing to avoid including raw record previews unintentionally.

### Building the submitted PDFs

```bash
cd dashboard/v4 && python build_dashboards.py      # 11 pages and their links -> out/UMDAC_2026_PEARSEN_dashboards.pdf
cd ../../slides/v4 && python slides_more.py       # 19 slides -> out/UMDAC_2026_PEARSEN_slides.pptx
cd out && soffice --headless --convert-to pdf UMDAC_2026_PEARSEN_slides.pptx
python ../../../dashboard/v4/link_urls.py UMDAC_2026_PEARSEN_slides.pdf   # run once: makes the web addresses clickable
```

Run with `FIT_REPORT=1` to list any text that does not fit its box. Install `requirements-deliverables.txt` first (ReportLab, pypdf and pdfplumber for the dashboards; python-pptx and Pillow for the slides) and LibreOffice for the slides PDF. Run `python -m unittest discover -s tests` before committing. Do not run `link_urls.py` on the dashboards: `build_dashboards.py` adds their links itself.

## Team Workflow

- Share code and documentation through this repository.
- Keep raw datasets on each team member's own computer.
- Use consistent project-relative paths.
- Check staged changes before committing.
- Document the evidence behind each finding.
- Distinguish observations, proposed rules, and economic interpretations.
- Review important findings with another team member.
