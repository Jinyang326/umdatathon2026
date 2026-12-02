# Standalone dataset generation

This experiment extends the conditional reconstruction into a generator for all **21 source-schema columns**. Generation takes a frozen model and a seed; it does not read or resample original transaction rows. Banks, accounts, names, addresses, amounts, timestamps, routes and labels are newly generated. This is a complete-schema simulation with explicit approximations, rather than proof that Swift's original generator has been recovered.

The original 23-notebook audit and its metrics remain a separate result. The newer generator is judged by comparing freshly generated populations with the original population, not by predicting the original row values.

**Final version: V10** (19 November 2026). Each version from V3 to V10 refines the frozen model of the version before it, fitted on payments before July; V10 is the model behind slide 15 of the submitted deck. Its three 10,000,000-row runs (seeds 2026, 7 and 42) pass all 26 structural checks, and 39 of the 44 distribution comparisons stay below one percentage point in every run. Evidence: [`outputs/generation_v10/`](outputs/generation_v10/). The order in which V10 builds a payment, with the rules each step uses, is drawn in [BUSINESS_RULE_MAP.md](BUSINESS_RULE_MAP.md). The sections below keep the history: the table under *What is fitted and what is approximated* and the *Reproduce* commands describe the first full-schema versions (V1 and V2); the later sections add V4 to V10 in order.

## Grand Finale package

The [final-round release](reviews/final_generator_release_20261130.md) documents the smaller submission model, the routing comparison and the rules for reproducing the one-million-row CSV. The records and fitted parameters are stored locally. The package the team submits is [`submission/PEARSEN_generator.zip`](submission/README.md).

The [aligned package](reviews/final_generator_alignment_results_20261130.md) keeps that model and writes the columns as the Swift file writes them: the file's own bank codes, accounts that start with `_FAKE_`, durations with one decimal (whole seconds since package 8, as the Swift file writes them), uppercase party text cut every 35 characters, and receiver accounts that repeat. Build it on the team's computer:

```bash
python scripts/compact_final_model.py /path/to/pooled/model.pkl compact.pkl
python scripts/fit_endpoint_novelty.py /path/to/source_profiles.duckdb compact.pkl routed.pkl
python scripts/fit_final_reference.py /path/to/source_profiles.duckdb routed.pkl reference.pkl
python scripts/fit_party_text.py /path/to/source.parquet reference.pkl aligned.pkl --rows 600000 --shapes 1200
for seed in 11 12 13 14; do
  python scripts/run_final_candidate.py aligned.pkl uncalibrated-$seed.csv --seed $seed --without v7_duration
done
python scripts/fit_duration_calibration.py quantiles uncalibrated.json uncalibrated-1?.csv
python scripts/fit_duration_calibration.py fit /path/to/source_profiles.duckdb aligned.pkl uncalibrated.json final.pkl
python scripts/build_final_zip.py final.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

On 1 December 2026 the rules of the [targeted-changes card](reviews/final_generator_targeted_changes_card_20261130.md)
were added to that model ([results](reviews/final_generator_targeted_changes_results_20261201.md)):

```bash
python scripts/candidate_model.py final.pkl rule.pkl --route-rule /path/to/source.parquet
for seed in 11 12 13 14; do
  python scripts/run_final_candidate.py rule.pkl uncalibrated-rule-$seed.csv --seed $seed --without v7_duration
done
python scripts/fit_duration_calibration.py quantiles uncalibrated-rule.json uncalibrated-rule-1?.csv
python scripts/fit_duration_calibration.py fit /path/to/source_profiles.duckdb rule.pkl uncalibrated-rule.json timed.pkl
python scripts/candidate_model.py timed.pkl final-1201.pkl --type-fallback /path/to/source.parquet \
  --iban-bank-body --bank-formats /path/to/source.parquet --account-serial-digits
python scripts/build_final_zip.py final-1201.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

[Package 2](reviews/final_generator_package_2_20261201.md) of 1 December 2026 replaces the route list by the bank
network and adds two party text rules:

```bash
python scripts/fit_bank_network.py final-1201.pkl network.pkl --version 3 --source /path/to/source.parquet
python scripts/run_package_seeds.py PACKAGE_FOLDER runs 11 12 13 14 --without v7_duration
python scripts/fit_duration_calibration.py quantiles uncalibrated-network.json runs/output-1?.csv
python scripts/fit_duration_calibration.py fit /path/to/source_profiles.duckdb network.pkl uncalibrated-network.json timed-network.pkl
python scripts/candidate_model.py timed-network.pkl package-2.pkl --party-text-rules /path/to/source.parquet
python scripts/build_final_zip.py package-2.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

[Package 3](reviews/final_generator_package_3_20261201.md) adds the sender and receiver account numbers of a
teammate's package to that model and then fits the short-duration curves last:

```bash
python scripts/run_package_seeds.py PACKAGE_FOLDER runs 11 12 13 14
python scripts/fit_short_duration_curves.py /path/to/source.parquet package-3-without-curves.pkl package-3.pkl runs/output-1?.csv
python scripts/build_final_zip.py package-3.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

[Package 4](reviews/final_generator_package_4_20261201.md) adds six tables to package 3's model, each switched on by
its own entry, and then fits the account reuse on one run of the package:

```bash
python scripts/package_4_tables.py /path/to/source.parquet package-3.pkl package-4-tables.pkl
python scripts/fit_account_reuse.py PACKAGE_FOLDER /path/to/score-cache package-4.pkl --seed 7   # PACKAGE_FOLDER: the code and package-4-tables.pkl as model.pkl
python scripts/build_final_zip.py package-4.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

[Package 5](reviews/final_generator_package_5_20261201.md) adds romance victims by country, hour tables by the
first bank's country and 6,000 text layouts to package 4's model:

```bash
python scripts/package_5_tables.py /path/to/source.parquet package-4.pkl package-5.pkl
```

[Package 6](reviews/final_generator_package_6_20261201.md) is the teammate's model from
`PEARSEN_generator_pkg4_s3.zip` (built on package 4; receivers and senders by bank and customer type, account
numbers in the range of the bank's country, a third detail line in the party text), with the code of this
repository and the Unidecode spelling. His fitting scripts are not in this repository; the fit records inside the
model give the cut-off and the counts. The script can also add package 5's hour tables and romance victims, which the
package 6 results left out:

```bash
python scripts/package_6_tables.py teammate-model.pkl package-5.pkl package-6.pkl   # options: --hour-tables --romance-victims
python scripts/build_final_zip.py package-6.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

[Package 7](reviews/final_generator_package_7_20261201.md) is the teammate's next model, from
`PEARSEN_generator_pkg4_s5.zip` (SHA-256 fae216cd...), as he built it: on top of his s3 tables it fits the weekday
profile by the first bank's country, romance victims by country, the second account format, cents, rates, durations
and party-text masks by country, all on payments before July. With the code of this repository:

```bash
python scripts/build_final_zip.py teammate-s5-model.pkl submission/PEARSEN_generator.zip
python business_rule_map/package_map.py
```

`scripts/network_measures.py` measures the bank network and `scripts/rule_checks.py` each rule inside its condition.
`scripts/score_targeted.py` scores the checks named at the second workshop; `scripts/run_package_seeds.py` writes
one million rows per seed from a ZIP or a package folder.

The four uncalibrated runs and the duration fit were added in the evening of 30 November 2026: the 5 MB model had
been skipping the duration calibration and the amount refinement of the first round
([results](reviews/final_generator_refinement_block_results_20261130.md)). The last command rebuilds
[PACKAGE_RULE_MAP.md](PACKAGE_RULE_MAP.md), the list of what each generator step applies in the package.

On 30 November 2026 the three modules named after versions were renamed for what they do:
`v8_fidelity.py` is now `weekly_targets_and_scam_routes.py`, `v9_fidelity.py` is `scam_senders.py` and
`v10_fidelity.py` is `romance_first_payment.py` (tests renamed alike). Reviews written before that date keep the old
names. The ZIP leaves out the four modules the 5 MB model never loads (`population_refinements.py`,
`supported_fidelity.py`, `receiver_affiliations.py`, `scam_senders.py`); `scripts/build_final_zip.py` stops if a
model carries a table that needs one of them. The output is byte for byte the same as before the rename.

Score a generated file on every column, and check that no record repeats a Swift record:

```bash
python scripts/score_like_leaderboard.py reference /path/to/source.parquet cache/
python scripts/score_like_leaderboard.py score cache/ output.csv report.json
python scripts/record_digests.py digest output.csv digests.npy
python scripts/record_digests.py overlap /path/to/swift_file.csv digests.npy
```

## Feature groups and labels

The generator composes customer/account attributes, payment-network routes, currency/conversions, amounts, duration, calendar timing, party text and anomaly events. Dependencies connect the groups: customer types affect amounts; routes determine participant and conversion counts; duplicate events share their core payment fields; romance sequences use individual senders and increasing amounts. This is multi-feature construction, with both supported rules and fitted approximations.

**Individual (`C`) and business (`B`) describe each party; anomaly labels describe the payment.** They are separate axes. The generated population includes C→C, C→B, B→C and B→B payments, including unlabelled payments and eligible labelled events. Romance senders are C; CEO-scam senders are B. Empty `ANOMALY_TYPE` means **unlabelled**, not independently verified normal behaviour. The seven output label states are empty, `ROMANCE_SCAM`, `CEO_SCAM`, `ACCOUNT_REPLACEMENT_SCAM`, `DUPLICATE_PAYMENT`, `FAT_FINGER_MISTAKE` and `CUSTOMER_RECALL`. The last three are not all scam categories.

The current interface generates a population at fitted label/type frequencies, then exports its type-by-label counts. It does not yet offer arbitrary class quotas; filtering a generated population is possible, but forcing quotas would require preserving event groups and their constraints.

The organiser permits overlapping business-topic groups: the same field can contribute to account, formatting, amount, routing or anomaly analyses. Our groups are a modelling choice. The organiser also defines `CUSTOMER_RECALL` as an ordering customer's request for recall and reimbursement, with no required explanation. Its meaning is resolved; its reason is unobserved, and the label alone does not imply a scam, error or completed refund. See [the clarification](ORGANISER_CLARIFICATIONS.md).

## What is fitted and what is approximated

All parameter fitting uses the **7,100,721 records before 1 July 2023**. July was already explored during earlier rule discovery and pilot validation; the later-period comparisons are consistency checks, not blind discovery tests. The pilot exposed missing joint relationships and motivated the endpoint/length and receiver-residence conditionals below. No seed is chosen for the best July score.

| Component | Implementation | Interpretation |
|---|---|---|
| Bank universe | New eight-character codes retaining fitted country composition | Fresh identifiers; fitted bank roles remain a relabelled structural model |
| Payment flow | Pre-July joint endpoint/route-length frequencies; new intermediate Markov walks | Empirical approximation; route choice and unseen bank behaviour remain unresolved |
| Customer types | Country-conditional type mixture; account identity encodes stable type | Stable attributes are supported; entity selection is approximated |
| Receiver residence | Sender-country / receiver-bank-country conditional distribution and residence-specific account pools | Empirical approximation to who pays whom |
| Currency and conversions | Currency conditional on first-bank country; zone crossings computed from the generated route | Reuses R004/R018 mechanisms; alternative-currency selection remains empirical |
| Duration | R015 fitted bank contributions, length correction, known pair residuals, stable approximate unseen-pair delays and residual noise | Additive mechanism supported; individual times are estimates and long-route pair-delay transfer is approximate |
| Amount | R001/R005–R008 level, type multipliers, bank effect, log scatter and rounding | NumPy sampling; pre-July currency median mantissas replace unknown future FX dynamics |
| Timing | Country-specific hourly mixture and complete-week weekday weights | Future weekly volume and changes in activity are not recovered; the requested row count is a run configuration |
| Accounts | Weighted synthetic actor ranks, a novelty tail and recurring preferred payees within bank/type/residence contexts | Pre-July frequency moments and pair reuse are fitted; global account topology and bank changes remain approximate |
| Party text | 626 masked account templates, conditional IBAN/chr presentation and structured-format probabilities; seeded Faker 40.54.0 names/companies/addresses | Account-format mixtures are fitted; English-language lexical placeholders, original dictionaries, locale choice and full renderer remain unresolved |
| Duplicates | Fitted 2–5 payment group sizes; copied fields, up to two hours | Supported group signature; event selection and within-window timing are approximations |
| Romance scams | Fitted 2–8 payment group sizes; individual sender, fresh victim pair, shared activity-weighted receiver pool, about 1.5× amount growth | Supported sequence structure; victim selection, pool dynamics and timing/noise are approximations |
| Typing mistakes | Pre-July fitted mixture of decimal shifts, applied to generated base amounts | Supported mixture; intended amount is latent, not observed |
| CEO/account-replacement scams | Receiver pool plus sender constraint for CEO scams | Partial mechanism; victim selection is approximated |
| Customer recall | Pre-July request-label rate on otherwise base-generated payments | Defined customer-requested recall with an unobserved reason; rate-only selection is an empirical baseline, with dependencies untested |

Faker and NumPy are implementation tools, not evidence of which libraries Swift or Exactpro used. Exactpro's published objective of preserving financial distributions and relationships is a methodological reference; no Exactpro code or outside primary dataset is used here. [Exactpro research description](https://exactpro.com/ideas/research-papers/approach-create-synthetic-financial-transactions-dataset-based-nda-protected).

V2 replaces v1's uniform account selection and hard-coded scam-pool size, birth/recency weighting and 75% business mixture. It fits discounted activity frequencies and a new-account tail to pre-July occupied-account and singleton counts, then fits a recurring-payee mixture to pre-July pair reuse. The chosen preferred-payee probability is 0.5546875. Receiver counts are fitted within bank/type/residence contexts; a source account appearing in several bank contexts is counted in each, so matching these moments does not establish correct global entity counts. The calibration uses approximate 64-bit pair hashes; final topology diagnostics use exact account pairs.

The shared scam pool is fitted to pre-July receiver event frequencies (romance sequences collapsed by labelled pair), plus the joint bank/type/residence mix. Its fitted novelty probability is about 0.178. This is an empirical event approximation; it does not recover receiver birth times, victim selection or temporal causality. Its roster reserve is a capacity setting, not an inferred population size. Exponential romance gaps with a 216-second mean, uniform duplicate delays inside two hours, and log-noise of 0.25 around romance growth remain **simulation choices**. Faker's four 4,096-entry name/company/address/city pools remain lexical placeholders.

Account templates preserve masked lengths, case and punctuation where identifier capacity permits. A six-character synthetic metadata prefix separates contexts and overflow buckets; very small patterns use a nine-digit surrogate. Uppercase country-prefix bodies may receive `<iban:22>` or matching chr tokens according to fitted context and presentation probabilities. Sender presentation is stable per account; receiver presentation can vary per event while the canonical account remains unchanged. Source IBAN-style tags describe a 22-character pattern and do not establish a valid-IBAN checksum rule. The renderer therefore does not impose real-world IBAN validation.

## Reproduce

The default `fit` command below produces v2. Add `--population` to opt into the v3 actor candidate. Its account identity is global within a role, with fitted affiliation profiles and recurring payees; novelty is separate from preferred-payee reuse. This is a fitted anonymous structural model, not identification of the original account-selection program. V3 retains the v2 calendar by default; `--experimental-weekly` additionally enables the weekly model that did not meet the monthly-fidelity objective.

Install the pinned base environment and Faker:

```bash
.venv/bin/python -m pip install -r requirements-generator.txt
```

Keep the source read-only. Put calibration databases, frozen models and generated transaction files **outside the repository**. The model contains fitted bank-network parameters and must remain local. The model file is a Python pickle produced by this code; load only your own fitted model.

```bash
.venv/bin/python scripts/regenerate_dataset.py fit \
  --source /absolute/path/to/official_source.csv \
  --work /absolute/path/to/local/calibration \
  --model /absolute/path/to/local/model

.venv/bin/python scripts/regenerate_dataset.py generate \
  --model /absolute/path/to/local/model \
  --output /absolute/path/to/local/full-2026 \
  --rows 10000000 --seed 2026 --chunk-size 200000

.venv/bin/python scripts/regenerate_dataset.py validate \
  --work /absolute/path/to/local/calibration \
  --generated /absolute/path/to/local/full-2026 \
  --output /absolute/path/to/local/validation-2026

.venv/bin/python scripts/regenerate_dataset.py extras \
  --work /absolute/path/to/local/calibration \
  --generated /absolute/path/to/local/full-2026 \
  --output /absolute/path/to/local/validation-2026
```

Run the additional seeds with separate output directories. The recorded experiment uses 10 million rows for seed 2026 and 1 million each for seeds 7 and 42. Those smaller runs demonstrate simulation variation with larger sampling error; they are not equal-size confidence intervals. Reproducibility requires the same frozen model, package versions, seed and chunk size. Existing output directories are never overwritten.

The November 17 matched benchmark instead uses **10 million rows for all three seeds, in both v2 and v3**. Preserve the original mixed-size evidence. Refine a local frozen v2 model without refitting its inherited mechanisms:

```bash
.venv/bin/python scripts/regenerate_dataset.py refine --population \
  --base-model /absolute/path/to/local/model-v2 \
  --work /absolute/path/to/local/calibration \
  --output /absolute/path/to/local/model-v3

.venv/bin/python scripts/regenerate_dataset.py run \
  --work /absolute/path/to/local/calibration \
  --model /absolute/path/to/local/model-v3 \
  --output /absolute/path/to/local/v3-experiment \
  --secondary-rows 10000000
```

Run the same three-seed command with the frozen v2 model and another output directory for a matched baseline. Refinement checks both model/cache source identity and the actual CSV fingerprint. Validation opens the calibration database read-only and uses temporary views and separate spill directories.

After fitting, this single command runs that entire three-seed experiment, including primary topology/text diagnostics, in order:

```bash
.venv/bin/python scripts/regenerate_dataset.py run \
  --work /absolute/path/to/local/calibration \
  --model /absolute/path/to/local/model \
  --output /absolute/path/to/local/final-experiment
```

Generated data are Zstandard-compressed Parquet parts in the exact 21-column order. Read the explicit file list in `run_manifest.json`, rather than globbing `*.parquet`: macOS may create `._` resource-fork files on an external drive. All-row output includes every label, while amount/duration CDF comparisons use unlabelled records and state their own counts. CDF distance and total variation are descriptive distribution gaps, not classification accuracy or hypothesis-test p-values.

```bash
.venv/bin/python scripts/report_regeneration.py \
  --runs /absolute/path/to/local/validation-2026 \
         /absolute/path/to/local/validation-7 \
         /absolute/path/to/local/validation-42 \
  --baseline outputs/generation \
  --output outputs/generation_v2

.venv/bin/python -m unittest discover -s tests -v
```

## Validation and interpretation

The validator separates hard structural checks from statistical fidelity. Hard checks include row count/schema, positive finite amounts, route-derived fields, stable account attributes, token/account agreement, text line widths, anomaly group signatures and exact source-identifier overlap. Their success is a programming/integrity result, not proof of realistic payment behaviour.

The placeholder renderer's line-width contract is **not** an inferred rule for the source. R009/R010 already shows that source lines can exceed 35 characters. The extra diagnostics explicitly report IBAN-family coverage and source/generated overlong-line shares, account/pair reuse and prior scam-receiver reuse. The simulator does not supersede Jinyang's supported structured-format findings.

Fidelity diagnostics compare full-period and July marginal distributions, six joint distributions, exact amount/duration CDFs, country/type amount medians and amount tails. Joint diagnostics include an independent-column baseline constructed from original marginals: it shows how much relationship information would be lost even if individual distributions matched perfectly. It is a separate analytical baseline, not another generated dataset.

Only aggregate diagnostics and plots belong in `outputs/generation_v2/`, `outputs/generation_v2_matched/` and `outputs/generation_v3/`. `outputs/generation/` preserves the first experiment for comparison. The generated rows, source cache, fitted model and original identifiers are excluded from version control. See the dated execution reports under `reviews/` for measured results and remaining mismatches.

Expanded diagnostics can be regenerated with `scripts/report_population.py --work ... --generated ... --output ...` for a run. After exporting the distribution reports, `scripts/compare_population.py --baseline /local/v2-experiment --candidate /local/v3-experiment --output outputs/generation_v3` compares the three equal-size populations; `--calendar-experiment /local/prototype-experiment` optionally includes the rejected calendar results. No overall accuracy score is computed.

The published country/type median table includes only groups with at least 300 original and 300 generated July records. Smaller-cell medians remain in local validation files and are not published as evidence.

## Isolated V4 route and account experiment

[R021](R021_route_currency_and_account_checks.ipynb) measures visible-route currency matches, bank positions, and the scoped account-body invariant. V4 adds three options on top of the frozen V3 actor model: weighted middle-bank transitions, route-aware foreign currency, and stable account prefix repair. The foreign-currency weights use only pre-July unlabelled source payments. A match uses inferred home currency by country, with positive probability for off-route currencies. Intermediate draws use the observed middle-position distribution for previously unseen predecessors. The account repair preserves customer residence and uses a stable non-IBAN representation for modeled multi-bank actors that would otherwise have an IBAN-shaped body. See the [matched benchmark](reviews/route_candidate_20261118.md) for results and gaps.

With the original private calibration cache and V3 model available locally:

```bash
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" \
  --base-model "$V3_MODEL" --route-candidate all --output "$V4_MODEL"
python scripts/regenerate_dataset.py run --work "$CALIBRATION" --model "$V4_MODEL" \
  --output "$V4_RUNS" --rows 10000000 --secondary-rows 10000000
python scripts/report_route_candidate.py --work "$CALIBRATION" \
  --baseline "$V3_RUNS" --candidate "$V4_RUNS" --seed 2026 \
  --output "$V4_RUNS/route_comparison_2026.json"
```

Use separate new folders and repeat the comparison for seeds 7 and 42. For 1M ablations use `--route-candidate currency`, `middle` or `accounts`, with the same seed and chunk size. The validator adds four zero-error checks when account repair is enabled. The comparison reports every existing distribution-gap change, first-hop and loop metrics, and matched July duration summaries. V4 retains the inherited duration parameters; it does not change the default model, forecast daily FX, or infer the cause of an anomaly.

## Isolated V5 three-bank experiment

V5 keeps the frozen V4 endpoints and route lengths. It samples the middle bank and currency together for three-bank routes, using pre-July unlabelled counts. The model prefers the exact bank pair where there is enough support, then falls back through one bank plus the other endpoint's country, the country pair, and V4. It still allows payments in currencies with no matching visible bank. These are aggregate counts for relabelled banks; generation does not read payment rows.

The pilots separate `three-bank-middle` (new middle bank, V4 currency rule), `three-bank-joint` (new joint choice, V4 duration rule) and `three-bank-joint-known-delays` (also omits estimated delays on unseen pairs for three-bank routes). The last variant retains the fitted bank contributions, observed-pair delays and the existing noise distribution. It does not refit or change the duration rule for other route lengths.

```bash
python scripts/audit_three_bank_duration.py --work "$CALIBRATION" \
  --model "$V4_MODEL" --output "$V5_WORK/observed-duration.json"
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" \
  --base-model "$V4_MODEL" --route-candidate three-bank-joint-known-delays --output "$V5_MODEL"
python scripts/regenerate_dataset.py run --work "$CALIBRATION" --model "$V5_MODEL" \
  --output "$V5_RUNS" --rows 10000000 --secondary-rows 10000000
python scripts/report_three_bank_routes.py --work "$CALIBRATION" \
  --baseline "$V4_RUNS/run-2026" --baseline-validation "$V4_RUNS/validation-2026" \
  --candidate "$V5_RUNS/run-2026" --candidate-validation "$V5_RUNS/validation-2026" \
  --output "$V5_RUNS/seed-2026.json"
```

Repeat the report for seeds 7 and 42. The comparison checks the model lineage, seed, size, source and chunk size and includes every existing distribution gap. The observed-route audit is conditional and uses frozen bank and pair parameters that include June. It does not measure fresh generation or a blind test. V2 remains the default.

See the [V5 experiment report](reviews/three_bank_routes_20261118.md) for the isolated pilots, matched benchmark and remaining gaps.

## Isolated V6 two-bank currency experiment

V6 draws currency for unlabelled two-bank payments from earlier counts conditional on the two visible endpoints. Sparse pairs borrow from broader route groups and V5. It updates the USD amount only when the currency changes, using the same latent draw and amount-writing rules. It leaves all other fields and all other payments intact.

```bash
python scripts/audit_two_bank_transfer.py --work "$CALIBRATION" \
  --model "$V5_MODEL" --baseline "$V5_RUNS/run-2026" --output "$V6_WORK/june-transfer.json"
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" \
  --base-model "$V5_MODEL" --route-candidate two-bank-currency \
  --two-bank-v5-share 0.1 --output "$V6_MODEL"
python scripts/regenerate_dataset.py run --work "$CALIBRATION" --model "$V6_MODEL" \
  --output "$V6_RUNS" --rows 10000000 --secondary-rows 10000000
python scripts/report_two_bank_currency.py --work "$CALIBRATION" \
  --baseline "$V5_RUNS/run-2026" --baseline-validation "$V5_RUNS/validation-2026" \
  --candidate "$V6_RUNS/run-2026" --candidate-validation "$V6_RUNS/validation-2026" \
  --output "$V6_RUNS/seed-2026.json"
```

Use a new directory for each run and repeat the report for seeds 7 and 42. The June check chooses the blend from earlier data while retaining a frozen V5 fallback that already saw June. The report checks source and model lineage, existing distribution gaps, and exact equality of protected fields with V5. The default remains V2.

See the [V6 experiment report](reviews/two_bank_currency_20261118.md) for the pilot, blend selection and matched comparison.

## V7 payment fidelity benchmark

Use a private working directory with space for the local models and generated payments. Each refinement checks the official CSV fingerprint. A calibration run supplies its **earlier** simulated payments for comparison with the earlier source. The V6 input below is the frozen 10M seed-2026 run. The opt-in model can generate from its saved parameters without reopening any source or calibration rows.

```bash
set -e
fit_step() {
  python scripts/regenerate_dataset.py refine --work "$CALIBRATION" \
    --route-candidate "$1" --base-model "$2" --baseline-run "$3" --output "$4"
}
primary_run() {
  python scripts/regenerate_dataset.py generate --model "$1" --output "$2" --rows 10000000 --seed 2026
}
fit_step payment-fidelity "$V6_MODEL" "$V6_RUNS/run-2026" "$V7_WORK/model"
primary_run "$V7_WORK/model" "$V7_WORK/first-2026"
fit_step supported-fidelity "$V7_WORK/model" "$V7_WORK/first-2026" "$V7_WORK/model-supported"
fit_step additive-fidelity "$V7_WORK/model-supported" "$V7_WORK/first-2026" "$V7_WORK/model-additive"
primary_run "$V7_WORK/model-additive" "$V7_WORK/additive-2026"
fit_step bounded-fidelity "$V7_WORK/model-additive" "$V7_WORK/additive-2026" "$V7_WORK/model-bounded"
primary_run "$V7_WORK/model-bounded" "$V7_WORK/bounded-2026"
fit_step receiver-identity "$V7_WORK/model-bounded" "$V7_WORK/bounded-2026" "$V7_WORK/model-identity"
primary_run "$V7_WORK/model-identity" "$V7_WORK/identity-2026"
fit_step receiver-affiliations "$V7_WORK/model-identity" "$V7_WORK/identity-2026" "$V7_WORK/model-affiliations"
primary_run "$V7_WORK/model-affiliations" "$V7_WORK/affiliations-2026"
fit_step party-layout "$V7_WORK/model-affiliations" "$V7_WORK/affiliations-2026" "$V7_WORK/model-selected"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$V7_WORK/model-selected" \
    --output "$V7_WORK/selected-$seed" --rows 10000000 --seed "$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" \
    --generated "$V7_WORK/selected-$seed" --output "$V7_WORK/validation-$seed"
  python scripts/report_payment_fidelity.py --work "$CALIBRATION" \
    --baseline "$V6_RUNS/run-$seed" --baseline-validation "$V6_RUNS/validation-$seed" \
    --candidate "$V7_WORK/selected-$seed" --candidate-validation "$V7_WORK/validation-$seed" \
    --output "$V7_WORK/comparison-$seed.json"
done
python scripts/audit_fidelity_transfer.py --work "$CALIBRATION" --model "$V7_WORK/model-selected" \
  --baseline "$V6_RUNS/run-2026" --candidate "$V7_WORK/selected-2026" --output "$V7_WORK/timing-fx.json"
```

The full-schema output uses independent simulated dates by default. The optional argument `generate --window-total 10000000` conditions the share of dates after June on a supplied full-period population size and the known pre-July count. Use a separate directory for this scenario. Its monthly share measures conditional simulation. The future path of daily FX and the choice of future weekly volumes remain uncertain.

The [V7 benchmark](reviews/payment_fidelity_20261118.md) reports the earlier variants, route-level timing check, common-size account comparison and remaining gaps. Historical results refer to their frozen model and executable fingerprints.

## V8 weekly rule

V8 refines the frozen V7 model with two components fitted on payments before July. `weeks` applies R022: each week (Sunday 23:00 to Sunday 23:00 UTC) has a target on a grid of 50,000 payments. Actual weekly counts vary around those targets, and the 13 weekly targets add up to the file size. The 8 earlier weeks keep their observed days, the week that crosses 1 July gets the target implied by its days before July (950,000), and the later weeks share what the file size leaves in equal round targets (700,000 each for 10,000,000 rows). `scam_routes` lowers how often a scam payment on a route of three or more banks keeps a Covered receiver, by the ratio of the source rate to the V7 rate before July. Two further components, `top_receivers` and `layouts`, were tested and rejected; the [V8 review](reviews/payment_fidelity_v8_20261118.md) gives the reasons and the results.

```bash
set -e
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" --route-candidate v8-fidelity \
  --v8-components weeks,scam_routes --base-model "$V7_WORK/model-selected" \
  --baseline-run "$V7_WORK/selected-2026" --output "$V8_WORK/model"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$V8_WORK/model" \
    --output "$V8_WORK/run-$seed" --rows 10000000 --seed "$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" \
    --generated "$V8_WORK/run-$seed" --output "$V8_WORK/validation-$seed"
  python scripts/report_v8.py --work "$CALIBRATION" \
    --baseline "$V7_WORK/selected-$seed" --baseline-validation "$V7_WORK/validation-$seed" \
    --candidate "$V8_WORK/run-$seed" --candidate-validation "$V8_WORK/validation-$seed" \
    --output "$V8_WORK/report-final-$seed.json"
done
python scripts/summarize_v8.py "$V8_WORK" --prefix report-final
python scripts/audit_v8_scam_routes.py --work "$CALIBRATION" \
  --v7 "$V7_WORK"/selected-{2026,7,42} --v8 "$V8_WORK"/run-{2026,7,42} --output "$V8_WORK/scam_routes_audit.json"
```

The fit refuses any parent other than the frozen V7 model and any calibration run made with a supplied total. With 10,000,000 rows the file size already fixes July's volume, so `--window-total 10000000` gives the same calendar; a pilot too small for the fitted earlier weeks falls back to targets drawn from the earlier ones. [Scorecard](outputs/generation_v8/scorecard.json) · [Limits audit](outputs/generation_v8/limits_audit.json)


## V9 scam sender history

V9 can draw a CEO or romance scam sender from the existing synthetic sender accounts at its bank and of its customer type. The outcome is a strictly earlier unlabelled payment by that account. A first-pass simulation estimates how often reusing an account produces that history. The final fit uses only events before July from the source and the first-pass simulation. For the released fit, the first-pass run has 10 million rows and seed 2026.

Set `V9_WORK` to a new working directory. Use `CALIBRATION` and the V8 model, runs and validation directories from the preceding section.

```bash
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" --base-model "$V8_WORK/model" \
  --route-candidate v9-fidelity --output "$V9_WORK/first-model"
python scripts/regenerate_dataset.py generate --model "$V9_WORK/first-model" \
  --rows 10000000 --seed 2026 --output "$V9_WORK/first-2026"
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" --base-model "$V8_WORK/model" \
  --route-candidate v9-fidelity --baseline-run "$V9_WORK/first-2026" --output "$V9_WORK/final-model"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$V9_WORK/final-model" \
    --rows 10000000 --seed "$seed" --output "$V9_WORK/final-$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" --generated "$V9_WORK/final-$seed" \
    --output "$V9_WORK/validation-$seed"
  python scripts/report_v9.py --work "$CALIBRATION" --baseline "$V8_WORK/run-$seed" \
    --baseline-validation "$V8_WORK/validation-$seed" --candidate "$V9_WORK/final-$seed" \
    --candidate-validation "$V9_WORK/validation-$seed" --output "$V9_WORK/final-$seed.json"
done
python scripts/refute_v9.py --work "$CALIBRATION" --reports "$V9_WORK" \
  --candidate "$V9_WORK"/final-{2026,7,42} --output "$V9_WORK/independent-check.json"
```

The [V9 review](reviews/refutation_b0b0516_20261119.md) compares the six earlier and July label groups, the 26 structural checks and the 44 distribution comparisons. The notebook reads the saved reports. The commands above build and test new payment files.

## V10 — first payments in romance-scam series

V10 uses the calibrated V9 model as its parent. It fits the distribution of opening amounts across pre-July labelled sender–receiver pairs and retains the escalation within a series. The matched-run comparison, including the first unsuccessful specification, is in the [V10 review](reviews/v10_20261119.md).

```sh
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" --base-model "$V9_WORK/final-model" \
  --route-candidate v10-fidelity --output "$V10_WORK/model"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$V10_WORK/model" --seed "$seed" --rows 10000000 --output "$V10_WORK/run-$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" --generated "$V10_WORK/run-$seed" --output "$V10_WORK/validation-$seed"
  python scripts/report_v10.py --work "$CALIBRATION" --baseline "$V9_WORK/final-$seed" --candidate "$V10_WORK/run-$seed" \
    --baseline-validation "$V9_WORK/validation-$seed" --candidate-validation "$V10_WORK/validation-$seed" \
    --output "$V10_WORK/reports/final-$seed.json"
done
python scripts/audit_payee_history.py --work "$CALIBRATION" --output "$V10_WORK/reports/payee_history.json"
python scripts/refute_v10.py --source "$CALIBRATION/official_source.csv" --reports "$V10_WORK/reports" \
  --baseline "$V9_WORK"/final-{2026,7,42} --candidate "$V10_WORK"/run-{2026,7,42} --output "$V10_WORK/reports/independent.json"
```

## Final-round checks of version 10 (28 November 2026)

Version 10 stays the released model; the generator files in this repository are unchanged. The checks are
recorded in [reviews/final_round_results_20261128.md](reviews/final_round_results_20261128.md), with the cards
in [reviews/final_round_test_cards_20261128.md](reviews/final_round_test_cards_20261128.md) and the scripts in
[scripts/final_round_20261128/](scripts/final_round_20261128/). The final version 10 model is the one whose
SHA-256 value begins `76d23791`.

- **Chance in the 44 comparisons.** Two files drawn from the same rules also differ. For July sender country
  against receiver country and against receiver-bank country, chance alone gives 2.58 and 2.30 points;
  version 10 has 2.99 and 2.66, and the file's own June against its July 2.53 and 2.26. 15 of the 44
  comparisons are within chance (`outputs/final_round_20261128/comparison_noise_floor.json`).
- **Rules that passed.** Version 10 reproduces the currency of a country on the route (80.45% to 80.48% of
  other-currency payments in July, against 80.79% in the file) and each country's hour shift (105 of 105
  countries).
- **What it misses.** In July a bank's busiest earlier receiver gets 17.00% of its payments in the file and
  10.13% to 10.16% in version 10; its ten busiest 41.73% against 30.49% to 30.55%. Version 10 has about 41,000
  new bank pairs on routes of three or more banks in July, against 95,890 in the file. CEO scam victims have
  a median of 128 to 158 earlier payments, against 31.
- **Version 11, rejected.** Drawing the receiver's country from the earlier payments of the same sender
  country to the same bank moved the busiest-receiver share to 10.69% to 10.72%; its card needed 13.6%. The
  26 structural checks passed and no comparison rose by more than 0.135 points. The code is kept in
  [scripts/final_round_20261128/v11_rejected/](scripts/final_round_20261128/v11_rejected/).
- **One cause found.** 18.28% of receiver addresses show no country. The calibration database fills them with
  the bank's country, so its receiver-country field equals the bank's country in 19.09% of unlabelled
  payments. Version 10 was fitted on that field and gives those payments accounts of their own: in the file,
  35,457 of the 35,700 receiver accounts with 20 or more payments before July show both kinds; in version 10,
  none of 53,001. This explains part of the miss.
- **Receiver repair (P5), not adopted.** On the version 10 model, the receiver's country is drawn from the
  addresses that show a country, the account is chosen as before, and then the address of 18.28% of pairs of
  sender and receiver leaves the country out. The busiest-receiver share rises to 12.36% to 12.37% (file
  17.00%) and the ten busiest to 34.70% to 34.75% (file 41.73%), and all 26 structural checks pass. But four
  receiver-country comparisons get worse by up to 0.45 points (the card allowed 0.2), so version 10 stays the
  reference. Addresses without a country explain about a third of the busiest-receiver gap. Code, patch and
  how to repeat the run: [scripts/final_round_20261128/p5_receiver_repair/](scripts/final_round_20261128/p5_receiver_repair/);
  result: [reviews/final_round_results_20261128.md](reviews/final_round_results_20261128.md).
- **Receiver repair, second version (P5b), not adopted.** Drawing the receiver's country as the account's home
  country, and leaving the country out only for other accounts, gives 12.22% to 12.27% for the busiest receiver,
  but the same four comparisons get worse by up to 1.09 points. Code: [scripts/final_round_20261128/p5b_receiver_repair/](scripts/final_round_20261128/p5b_receiver_repair/).
- **Receiver country from earlier addresses (run by Codex), not adopted.** Reading each receiver account's country
  from its addresses before July gives 14.90% to 15.01% for the busiest receiver and matches both address measures,
  but the same four comparisons get worse by up to 2.04 points and payees repeat too often (26.3% against 21.3%).
  The card was committed with its results. Code: [scripts/final_round_20261128/receiver_history/](scripts/final_round_20261128/receiver_history/).

### Statistical targets for a future generator

The [recovery follow-up](reviews/recovery_followup_20261129.md) uses the **Good–Toulmin estimator** from
published statistics. The input is how often each pair or link appears in this file before the test window.
The estimate also takes the observed number of later payments as input. The count is evidence about this
synthetic file and can calibrate a draw at a given volume.

| July comparison | Estimated from earlier counts | In the file |
| --- | ---: | ---: |
| New endpoint pairs on routes with three or more banks | 95,956 | 95,890 |
| Of those pairs, used once in July | 85,974 | 85,902 |
| New bank–receiver links on unlabelled payments | 634,147 | 633,762 |

V10 has 40,995–41,489 new July endpoint pairs at comparable route-length volumes. About 99% of the
missing pairs are single-use pairs. The next candidate needs wider endpoint support, with distinct treatment of
recurring pairs and pairs that appear once. A receiver candidate also needs to separate the creation of new
bank–receiver links from the selection of returning payees. Check both against the saved V10 seeds and evaluate
country shares, receiver concentration and returning payees together.

Other follow-up results apply **given the observed route**. The first route raises Covered AUC on new pairs
from 0.831 to 0.843. Route composition improves July currency-switch log loss from 0.2308 to 0.2293.
Actual endpoint, payee and currency-switch choices remain open. V10 is the released benchmark. The count and
ranking tests are recorded separately from its end-to-end generated results.
