# Adversarial review of notebooks, dashboards and regeneration

17 November 2026. Reviewed revision: `3bdce8ab208ceb4e27f706d7e0733b6d9ff8a8b7`, including the latest R006 review copy. This is an adversarial review, not an attempt to manufacture a rejection of every result.

## Verdict

The arithmetic largely holds, but a blanket statement that every recovered rule, dashboard interpretation and generated relationship tallies is too strong. There are seven actionable findings below. The most consequential are the invalid proof of zero account variance, a missing account-format relationship in generated populations, and the Time dashboard's metric/cohort mismatch.

The new checks read the unchanged 10M-row official source and 40M previously generated records: the primary v2 run and all three v3 runs. They do not regenerate those populations or rerun the entire notebook suite. All findings distinguish a demonstrated failure from an inference that has not been established.

## F01 — [P1] Shrinkage convergence does not prove zero account variance

**Location:** `reviews/R006_random_remainder.ipynb`, final code cell, especially JSON source line 862; the same claim is in its saved output. Related overclaims remain in the main R006 notebook.

**Claim challenged:** convergence toward zero predictive gain under shrinkage “mathematically confirms” `sigma^2_acct = 0` and establishes that the original generating process has no account scale beyond the bank.

**Refutation:** the prediction is `sum(residual)/(n+k)`. As `k` tends to infinity, the prediction tends to zero, so its error tends to the bank-only baseline by construction. This limit does not identify the true variance component. Three fixed positive shrinkage strengths are neither an estimate nor an uncertainty bound for that component.

An executable counterexample uses 10,000 accounts with a deliberately **nonzero stable account effect**, standard deviation 0.005, observation noise 0.90 and 30 earlier/later observations per account. With fixed seed 2026, incremental test gains are:

| k | Test MSE improvement over baseline |
|---:|---:|
| 0 | -3.4899% |
| 50 | -0.5193% |
| 200 | -0.0732% |
| 500 | -0.0177% |

This reproduces negative gains approaching zero despite a nonzero between-account variance of `2.5282e-05`. It refutes the proposed logical proof; it does **not** establish an account effect in the official dataset.

**Required correction:** say that the tested raw/shrunk account offsets did not improve July prediction on the eligible cohort. Remove the mathematical-proof and original-process claims. A stronger conclusion needs a variance estimate, uncertainty and a stated detectable-effect range, accounting for the modelling assumptions.

**Evidence:** `outputs/refutation_20261117/shrinkage_counterexample.json`.

## F02 — [P1] A source account-format relationship is missing from the generator checks

**Locations:** `R012_account_profiles.ipynb` bank-form check; `generation_refinements.py:280–293`; `synthetic_generator.py:734–742` validator account checks. The Parties dashboard presents the related account-format/bank model.

**Claim challenged:** the generator preserves all established account relationships because all 22 structural checks pass.

**Independent source check:** all **111,194 sender** and **1,355,669 receiver** IBAN-shaped source accounts have a body country prefix matching their customer bank's country. There are **zero** prefix exceptions and zero multi-bank IBAN-shaped accounts. These are observed string relationships; no checksum or real-world IBAN rule is assumed.

For comparison, ignore the first six metadata characters in both source and generated accounts and apply the same body-shape predicate: `[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}`. The generator intentionally changes the six-character metadata prefix, so a literal `_FAKE_` predicate would be an unfair comparison.

| Population | IBAN-shaped receiver accounts | Prefix/bank-country mismatches |
|---|---:|---:|
| Official source | 1,355,669 | **0** |
| V2, seed 2026 | 1,652,435 | **255,982 (15.49%)** |
| V3, seed 2026 | 1,430,018 | **154,763 (10.82%)** |
| V3, seed 7 | 1,431,004 | **154,068 (10.77%)** |
| V3, seed 42 | 1,431,341 | **153,941 (10.76%)** |

V3 improves this issue, but does not preserve the relationship. Its sender side also has 16/31/22 exceptions. The shape and token-length checks pass because they do not compare the body country prefix with the bank country. The renderer emits the selected template's literal country prefix; sparse-context fallback is not constrained by a hard prefix/bank-country check.

**Required correction:** add this source-backed invariant to validation and constrain account-template selection accordingly. Check it jointly with stable account identity and bank affiliation. Until fixed, describe account-format composition as approximate. The source finding itself survives; the failure is in composing it into generated data.

**Evidence:** `source_account_invariants.json` and `generated_account_invariants.json` in the audit output folder.

## F03 — [P2] The Time dashboard labels a raw-count score as a share score

**Locations:** `dashboard/time/build.py:121–122`; `final_rules_rebuild.ipynb`, time cell, JSON source lines 1564–1568.

**Claim challenged:** the moved pattern explains 99.9% of differences “between the hour shares of the countries.”

The calculation actually flattens **raw country/hour counts** and scales predictions by each country's **observed July total**. Repeating that calculation gives **99.9176%**. Computing R² on each country's normalised hourly shares instead gives **97.2685%**. The latter gives countries equal weight and is a different metric, not evidence that the original arithmetic was wrong. Even uniform hours with supplied country totals gives **73.4718%** raw-count R².

There is a second scope mismatch: the adjacent figure describes a **168-hour weekly model across 97 countries**, while the 99.9% caption comes from the separate **24-hour reconstruction across 102 countries**. These are useful distinct experiments, but cannot silently share one result label.

**Required correction:** label the 99.9% score as conditional raw-count R² and name its 102-country/24-hour cohort, or remove it from the 97-country weekly figure and calculate a metric for that figure's own model/cohort. **Do not simply substitute 97.27% into the weekly figure:** that number still belongs to the separate daily model. The stated limitation on unexplained weekly volume should remain.

**Evidence:** `time_metric_audit.json`; the committed Time PNG was visually inspected.

## F04 — [P2] Nine main notebooks can silently choose a stale source cache

**Locations:** `R006_random_remainder.ipynb:104–107`, the equivalent loaders in R005, R008, R015–R020, and the R006 review copy. Full file list is in `cache_counterexample.json`.

**Failure reproduced:** put a fresh named dataset ZIP in a project and an older named CSV in the historical temporary `swift_payment_data` directory. The actual R006 `find_data` function selects the old CSV before opening the requested ZIP. No CRC/source-content match is required. The test uses sentinel files in an isolated temporary directory and never replaces official data.

The corrected shared reconstruction loader and rival-tests loader do not have this particular failure. Fixing those did not fix the remaining nine main notebooks and the new review copy.

**Required correction:** use the verified common loader or bind extraction caches to the requested archive's identity. Record the selected source fingerprint. This is a reproducibility defect, **not evidence that the saved official-data figures were calculated on another dataset**.

## F05 — [P2] R007's same-day/previous-day comparison changes cohorts

**Locations:** `R007_rate_of_the_day.ipynb:404–408`; `dashboard/currency/build.py:60–66` and `:88–92`.

The rate-calibration/account-holdout design is useful. However, the same-day test inner-joins by the current day, while the previous-day test inner-joins by the prior day. Their row counts differ, although the dashboard names one tested population.

Independent reproduction using the original DuckDB-hash account split:

| Test | Payments | Round amounts |
|---|---:|---:|
| Original same-day cohort | 3,674,615 | 12.9833% |
| Original previous-day cohort | 3,647,990 | 0.4886% |
| **Same-day, common cohort** | **3,607,321** | **13.0059%** |
| **Previous-day, common cohort** | **3,607,321** | **0.4924%** |

**The daily-grid finding survives this attempted refutation.** The defect is the unpaired comparison and its displayed denominator, not the direction or practical magnitude of the result. USD is a separate reference population and should remain labelled as such.

**Required correction:** score the two rate variants on the intersection with both rates available, and publish that denominator. Phrase the result as evidence for a common daily amount-writing/conversion grid within covered currencies; partial roundness alone does not prove every payment uses one uniquely identified latent FX rate.

**Evidence:** `rate_cohort_audit.json`.

## F06 — [P2] R006 turns unlabelled tail rates into false-warning guarantees

**Locations:** `R006_random_remainder.ipynb:529`, `:672`, `:781`, with the same assertions in the review copy. The amount dashboard's “our reading” wording is more cautious.

R006 says it knows in advance how many **normal** payments will exceed a limit and how many **false warnings** there will be. Its population is payments with an empty anomaly label. That does not independently establish that the payments are legitimate, and approximate distributional stability is not an exact future alert-rate guarantee. The project README and final reconstruction already recognise this distinction.

Also, the “variance explained” screens primarily test shifts in conditional means. Near-zero mean improvement cannot rule out feature-dependent variance, tails or interactions. An unsuccessful set of point models does not prove that no rule can predict an individual amount closely.

**Required correction:** describe the estimated exceedance rate among unlabelled payments under the fitted model; show empirical later-period deviations and subgroup tails. Remove exact false-warning and universal-impossibility claims. The supported findings are broad log-scale scatter and a modest bank-level predictive contribution.

## F07 — [P2] Institutions turns limited compatibility tests into universal independence

**Locations:** `R017_missing_customer_bank.ipynb:437–454`; `dashboard/institutions/build.py:84–88`.

The missing-bank rate is approximately 5%, and the two-end marginal comparison is close. The source-backed recheck gives **0.244952% both missing**, versus **0.246740%** from the product of marginal rates. That supports a simple approximate marginal model; it does not establish identical probabilities for every bank, conditional independence or independent decisions over time.

The bank-heterogeneity test includes **2,450 of 8,392 sender banks**, using a 400-payment threshold. They cover **9,533,732 of 9,992,994 unlabelled payments**. The threshold is sensible, but the dashboard says “every ... bank,” while 5,942 sender banks are outside this test. The spread calculation tests sender omissions and is not a separate receiver-bank heterogeneity test. Matching one observed standard deviation to a binomial benchmark does not prove the selection mechanism.

**Required correction:** say that the tested groups and marginal joint rate are compatible with an approximately common 5% model. Name tested-bank coverage, retain the scam exception, and separate assumptions from established mechanisms.

**Evidence:** `institution_scope_audit.json`; the committed Institutions PNG was visually inspected.

## What survived

- All **82 rows across five copied dashboard ledger files** match their canonical final-ledger entries, including definitions/conditions in shared fields. No numerical or textual drift was found in those copies. This does not certify every hand-transcribed aggregate on every page.
- The same-day FX-grid advantage remains on 3,607,321 common holdout payments.
- The generated endpoint-pair/type relationship has **zero mixed-type pairs** in all four inspected 10M populations.
- No inspected generated IBAN-shaped account occurs at multiple banks. That part of the source account relationship was preserved.
- The conditional hourly pattern remains strong after using the correctly named share metric. The country/type amount results and source structural observations are not invalidated by the issues above.
- Existing disclosures about explored July data, completed-group anomaly checks, unavailable recall reasons and approximate text generation are legitimate limitations. They were not relabelled as newly discovered failures.

## Review dimensions

| Dimension | Assessment |
|---|---|
| Correctness | Needs revision: invalid zero-variance proof; metric/cohort mislabelling; missing generated relationship; overstrong alert/independence claims. |
| Source integrity/security | No new secret/exfiltration finding. The reproduced legacy source-cache defect threatens correct-data selection. Models and row-level projections remain local. |
| Performance | Focused aggregate scans are practical; the expensive sweep/full notebook audit was not repeated. No new performance blocker identified. |
| Maintainability | Shared helpers and ledgers are strengths; parallel legacy loaders and manually transferred model/cohort labels permit inconsistencies. |

## Reproduce and scope

From the repository root, with the existing pinned environment and locally retained benchmark data:

```bash
.venv/bin/python scripts/refute_research.py \
  --source /absolute/path/to/official_source.csv \
  --work /absolute/path/to/calibration \
  --scratch /absolute/path/to/private/refutation-scratch \
  --generated-root /absolute/path/to/Datathon-generation-20261117 \
  --output outputs/refutation_20261117
```

The generated root must contain the retained `v2-matched-final/run-2026` and `v3-final/run-{2026,7,42}` folders. The source projection and identifiers stay in external scratch storage; published evidence contains only aggregates/counterexamples. `provenance.json` records revision, script hash, package versions, source SHA-256 and unchanged-source verification.

Source SHA-256: `86762a76473bf7ffede73bf794274e94663a84cc9254e5923578dbf4300d8363`. The local audit used DuckDB 1.5.4, NumPy 2.3.3 and pandas 2.3.2. The R007 reproduction explicitly uses its own DuckDB-hash split, not the generator cache's different MD5 split.

No existing notebook, dashboard input, builder, model or source file was edited by this audit. The first audit attempt stopped on an SQL alias parser error before creating the source projection; it was corrected, its log/partial scratch retained separately, and the final audit completed. This report is a focused adversarial assessment, not a fresh execution certificate for all 27 notebook files (25 top-level plus two review copies).
