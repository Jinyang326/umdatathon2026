# Complete local notebook rerun — 16 November 2026

All **23 notebooks / 168 original code cells** passed in fresh kernels against the unchanged official 10,000,000-payment source. The frozen baseline was `998aef8`. Analysis eligibility filters were retained.

## Numerical reconciliation

All **171 existing displayed tables** agree after aligning relational rows and excluding unnamed display row numbers in role/model tables. Seven previously unexecuted quality-audit tables are now present in `read_data.ipynb`. Aggregate JSON results match within relative tolerance `1e-8` and absolute tolerance `1e-10`; integer counts are unchanged.

R012 changed row order in one role/model baseline table, not values: each sender/receiver model has the same eligible count, matches and percentage. Its saved DuckDB version was 2.0.0; this audit used the pinned 1.5.4 environment. Version differences are recorded separately from analytical changes.

## Runtime fixes and attempts

- Added missing Jinja2 3.1.6 and MarkupSafe 3.0.4, required for pandas styled tables. R001 and R002 then passed fresh reruns.
- Made only R012's memory setting configurable through `DATATHON_PROFILE_MEMORY`; the original default remains `1500MB`. No grouping, extraction or statistical formula changed.
- Two slow R012 attempts on external temporary storage were intentionally interrupted; the fresh successful run used `6GB` and local temporary storage (736.1 seconds). The failed/interrupted attempts remain in the local execution evidence; they are not counted as successful first attempts.
- Input CSV and ZIP SHA-256/CRC identities match before and after the full audit. No source rows were changed. Raw profile exports and working databases remain local.

## Shared-document corrections

The shared Google Doc's Feature Discovery, Rules and Tasks tabs were updated and re-exported for verification. All 21 review-matrix rows retain their original author/reviewer votes and Ready statuses. The shared Google Doc lagged the notebooks. Corrections reconcile the combined amount model (2,800,320 eligible payments; exact CDF gap 0.381 percentage points; one-cent count 134 observed / 20 generated), explicit coverage and conditionality, confidence wording and the tested bank-omission/residual claims. All 20 Supported / High entries remain scoped as published.

R014's current detailed record still contained preview statistics, an incorrect 0.1475% paired with the full-file denominator, old medians/maxima and an unsupported real-bank threshold claim. The full-file record now uses 7,006 / 10,000,000 = 0.07006%, 2,476 romance / 945 CEO sender-role cases, current full-file amount summaries, pre-July/July checks and stated exclusions; the original preview remains historical notebook material.

The individual R016 duration-free prefix variant marks 19 romance / 11 duplicate other payments, while the final notebook's explicitly row-ordered variant marks 23 / 12. Both reproduce 624 / 785 and 147 / 198 label recall. Their window/tie conventions differ, and both still condition on the recorded route; quote the exact variant rather than treat these as interchangeable live-detector results.

Execution evidence is separate from the team's named peer-review approvals. A rerun does not mark another reviewer Agreed or a dashboard Ready.

## Per-notebook execution

| Notebook | Code cells | Seconds | Result |
|---|---:|---:|---|
| read_data.ipynb | 6 | 90.1 | Pass |
| R009_R010_format_followup.ipynb | 4 | 77.4 | Pass |
| R001_payment_amounts.ipynb | 12 | 66.9 | Pass |
| R002_payment_duration.ipynb | 14 | 81.8 | Pass |
| R003_covered_or_indirect.ipynb | 6 | 32.6 | Pass |
| R004_currency_conversions.ipynb | 7 | 91.2 | Pass |
| R005_sender_country_level.ipynb | 6 | 25.7 | Pass |
| R006_random_remainder.ipynb | 6 | 25.7 | Pass |
| R007_rate_of_the_day.ipynb | 4 | 24.2 | Pass |
| R008_round_numbers.ipynb | 4 | 24.4 | Pass |
| R009_R010_party_text_patterns.ipynb | 12 | 378.9 | Pass |
| R011_route_gaps.ipynb | 11 | 206.1 | Pass |
| R012_account_profiles.ipynb | 11 | 736.1 | Pass |
| R013_arrival_timing.ipynb | 10 | 48.0 | Pass |
| R014_anomaly_rules.ipynb | 5 | 24.7 | Pass |
| R015_duration_bank_times.ipynb | 7 | 33.8 | Pass |
| R016_duplicate_and_romance_series.ipynb | 8 | 27.9 | Pass |
| R017_missing_customer_bank.ipynb | 5 | 25.1 | Pass |
| R018_currency_of_first_bank.ipynb | 5 | 7.2 | Pass |
| R019_scam_receiver_pool.ipynb | 3 | 4.7 | Pass |
| R020_typing_mistakes_power_of_ten.ipynb | 4 | 7.7 | Pass |
| amounts_rebuild_test.ipynb | 3 | 53.4 | Pass |
| final_rules_rebuild.ipynb | 15 | 165.3 | Pass |

Evidence: [machine-readable audit](../outputs/validation/local_rerun_20261116.json). See [execution instructions](../RECONSTRUCTION.md#complete-local-notebook-audit). Individual successful notebooks and original attempt logs are retained in the isolated local audit checkout.
