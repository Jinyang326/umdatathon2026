# Latest-commit review and refutation rerun

17 November 2026. Target: `2e764cb75558510f947bee0acb77e7deb8016059`, including corrections in `40c73be`, presentation v3 in `128da14`, and the dashboard index update in `2e764cb`.

## Verdict

The correction commit resolves the principal Time-dashboard metric/cohort error, supplies a valid paired FX comparison, states Institutions' tested-bank coverage, and promotes the corrected R019 weekly bins into the active notebook. These are meaningful corrections.

The new presentation still contains two substantive contradictions: a universal pre-July fitting claim and a slowest-bank duration explanation. It also misattributes the 38.3% amount score and relabels a repeated-pair population statistic as prior-history reuse. Earlier generator and legacy-loader findings remain open. The active R006 notes now reject the zero-variance proof, but its review copy still prints that proof.

## Fresh checks and scope

- Reran `scripts/refute_research.py` at the target revision: **10M original records** and **40M saved generated records** (v2 seed 2026; v3 seeds 2026, 7, 42). This scans retained populations; it does not regenerate them.
- Independently refitted the actual `notebook_support.fit_amounts` model, including its separate type, country and bank scores.
- Executed the current duration-rival cell's fitting and numerical comparisons, including its stricter two-slow-bank variant. Plotting/publication portions were excluded.
- Executed current R019 cells 4 and 6 through their numerical assertions, using a read-only attachment of the fingerprinted source cache. Plotting and narrative portions were excluded.
- Rebuilt all five changed dashboard builders in isolated scratch copies. **All five passed their numeric/text-fit assertions**. Original dashboards were not overwritten.
- Inspected all **19 PDF slides**, extracted their text and parsed all **19 PPTX slide XML files**. This was not a native PowerPoint inspection.
- Compared all five copied dashboard ledgers against the canonical ledger: **82 rows, zero differences**.
- Verified the original CSV is unchanged, SHA-256 `86762a76473bf7ffede73bf794274e94663a84cc9254e5923578dbf4300d8363`.
- The full notebook inventory and expensive full column sweep were **not** rerun. The earlier 34-test result is historical, not a new test run in this review.

Aggregates and provenance are in `outputs/refutation_20261117_2e764cb/`. Private source projections and slide/dashboard previews remain under `/Volumes/Backup/Datathon-refutation-20261117/`.

## New presentation findings

### N01 — [P1] Slides 1 and 3 incorrectly say every parameter came from pre-July records

**Location:** `slides/build.py:235–236` and `:303–304`; PDF slides 1 and 3.

Slide 3 says “every rule and every number in a rule” comes from the 7,100,721 pre-July payments and is applied unchanged to July. This is false for the R007 daily-rate reconstruction. Its held-out comparison splits **accounts**, not time, and the daily rates use contemporaneous amounts from the calibration half, including July.

Fresh counts using R007's exact DuckDB-hash split show **1,414,478 unlabelled July calibration-half records**, including **790,877** July non-USD records eligible for the first-digit stage and **510,376** eligible for the rate-refinement stage. The Time score additionally takes actual July country totals as supplied conditions. The deck correctly discloses explored July data elsewhere, but that does not make the universal fitting statement accurate.

**Correction:** distinguish pre-July-fitted models from contemporaneous account-held-out FX reconstruction, supplied July totals and full-file representation checks. Keep each experiment's design beside its result. This does not invalidate the daily-rate grid finding; it corrects the claimed evaluation design.

**Evidence:** `method_split_audit.json`, `rate_cohort_audit.json`, `time_metric_audit.json`.

### N02 — [P1] Slide 12 repeats the duration rival the notebook rejected

**Location:** `slides/build.py:437–438`; PDF slide 12.

The interpretation says a route is “as slow as its slowest bank.” The rule on the same slide adds bank times, and the follow-up notebook explicitly tested sum versus maximum.

The fresh execution reproduces:

| July cohort | Records | Sum R² | Largest-only R² | Within 30s: sum | Within 30s: largest |
|---|---:|---:|---:|---:|---:|
| At least two slow banks | 213,253 | **98.45%** | **44.92%** | **78.03%** | **3.38%** |
| Stricter two-bank comparison | 73,408 | **99.20%** | **42.00%** | **80.81%** | **2.63%** |

**Correction:** say that slow-bank contributions accumulate along the route. A single slow bank often dominates, but maximum-only is the rejected rival. Retain that bank contributions are inferred, not independently measured processing times.

**Evidence:** `duration_rival_rerun.json`, rerunning the current duration follow-up cell's numerical code.

### N03 — [P2] Slides 1, 11 and 15 omit the bank effect behind 38.3% and its log scale

**Locations:** `slides/build.py:241–242`, `:420`, `:489`; PDF slides 1, 11 and 15. Related shorthand persists in the Amounts/Overview dashboard wording.

The deck attributes **38.3%** to customer types and sender country. The exact fresh model refit gives, on **2,893,513** eligible unlabelled July payments:

| Point model | R² for log10 amount |
|---|---:|
| Customer types | 21.7668% |
| Customer types + sender country | **35.1787%** |
| Those features + sender-bank residual level | **38.3302%** |

**Correction:** show 35.2% for the country/type model and 38.3% after adding the bank effect, or name all included predictors with the 38.3% result. State that this is explained variation in **log amounts**, rather than ordinary dollar variance. The notebook calculations are consistent; the transferred explanation is incomplete.

**Evidence:** `amount_attribution_audit.json`; `notebook_support.py:156–186`.

### N04 — [P2] Slide 16 labels repeated-pair membership as previous-history reuse

**Location:** `slides/build.py:527`; PDF slide 16.

The row says payments on a pair “seen before,” but its 23.67% / 22.60% values count **every payment belonging to a pair observed at least twice**, including that pair's first occurrence.

There are 8,262,434 distinct source pairs and 8,359,119 generated pairs in the two 10M populations. Excluding one first occurrence per pair would instead give **17.3757% source / 16.4088% generated**, before accounting for timestamp ties. Those figures are not substitutes for a properly timestamp-defined prior-history evaluation; they demonstrate the label mismatch.

**Correction:** label the existing row “Payments belonging to sender–receiver pairs observed at least twice.” Retain 23.67% / 22.60%. If historical familiarity is intended, calculate a chronological metric with explicit treatment of ties.

**Evidence:** `pair_metric_label_audit.json`; original topology aggregates.

### N05 — [P2] Corrected claims cite audit files absent from the Git tree

**Locations:** `R007_rate_of_the_day.ipynb:607`; `dashboard/currency/data/rate_of_the_day_numbers.json`; `dashboard/institutions/data/institution_numbers.json`; `slides/build.py:533–534`.

The commits cite these files, but none is tracked at the target revision:

- `scripts/refute_research.py`
- `outputs/refutation_20261117/rate_cohort_audit.json`
- `outputs/refutation_20261117/institution_scope_audit.json`
- `reviews/refutation_20261117.md`

They exist locally from the earlier audit. Their absence does not make the copied numbers false, and the deck notes that the report had not been pushed. It does make a clean-checkout evidence handoff incomplete. The paired R007 result is currently an appended note backed by a missing script/output, while the original executable comparison still uses separate cohorts.

**Correction:** publish the reviewed aggregate evidence and its script, or implement/export the paired calculation directly in the active notebook. Keep raw transactions and private models excluded.

**Evidence:** `revision_review_status.json`, checked using the current Git tree.

### N06 — [P2] Two further slide labels imply evidence that was not collected

**Locations:** `slides/build.py:354` and `:370`; PDF slides 6 and 7.

- Slide 6 says the sender's **largest** bank. The field/model uses its ordering bank; no bank-size ranking was analysed. Remove “largest.”
- Slide 7 calls each country's own earlier profile **best possible**. This is a tested flexible baseline, not a proven optimal error bound. Use “Separate country profiles” or “Best of these tested profiles.”

The Time interpretation about working hours should remain explicitly hypothetical because the fitted offsets were not verified against geographical time zones. The deck already states that those time-zone checks were not performed.

### N07 — [P2] Slide 16 does not visibly identify the opt-in generator version

**Location:** `slides/build.py:510–534`; PDF slide 16.

The visible source says “latest version” and the table uses V3 values. The note identifies V3, but the slide does not state that **V2 remains default and V3 is an opt-in candidate**. V3 improves the displayed counts while regressing on some diagnostics; the choice is material. The title “from the rules alone” also omits the fitted simulation assumptions used for unresolved selection mechanisms.

**Correction:** label the visible slide “V3 opt-in candidate; V2 remains default,” and describe generation as recovered rules **plus fitted approximations**. The slide's explicit account-format, cross-bank and duration limitations are useful and should remain. The account-country mismatch is now disclosed, but has not been fixed in the model.

## Disposition of the earlier seven findings

| Earlier finding | Status at this revision | Evidence/remaining work |
|---|---|---|
| F01: zero account variance proof | **Partially addressed** | Active R006's new note and slide 17 correctly reject the proof. `reviews/R006_random_remainder.ipynb:862` and its saved output still claim mathematical proof of zero. Synchronise or explicitly supersede that review conclusion. |
| F02: generated account-country relation | **Open, now disclosed** | V3 still has 154,763 / 154,068 / 153,941 receiver-account exceptions across the three seeds, versus zero source exceptions. New slide 16 reports the primary mismatch. No renderer/validator code changed. |
| F03: Time metric/cohort label | **Resolved on dashboards** | Graph caption now names the separate 24-hour, 102-country, observed-July-total check. Overview also states the supplied totals. The fresh audit reproduces the unchanged 99.9176% count R². |
| F04: stale legacy source loader | **Open** | Counterexample still selects the old temporary CSV ahead of the fresh ZIP in nine main notebooks and the R006 review copy. No claim that the saved official-data results used another dataset. |
| F05: unpaired FX comparison | **Resolved in the displayed comparison; notebook reproducibility incomplete** | Current data correctly gives 469,165 vs 17,762 round payments on the same 3,607,321 rows, or 13.0059% vs 0.4924%. The notebook records the correction transparently but retains the old runnable comparison and cites untracked audit evidence. |
| F06: false-warning guarantee | **Substantially addressed in active R006** | Main text now says estimated unlabelled exceedance and explicitly rejects an exact false-warning interpretation. Some opening universal phrases and the old review copy remain; this is not a new false-warning result. |
| F07: universal bank independence | **Addressed in dashboard presentation; legacy narrative remains** | Current Institutions page gives 2,450 tested / 8,392 sender banks, 95.4% payment coverage, and excludes smaller/receiver banks from that comparison. It describes an independence-compatible model. R017's original stronger prose was not edited. |

## R019 promotion check

The current active notebook's numerical assertions pass. The fresh execution gives **1,068** pool accounts, **855** before July, **213** first receiving scam money in July, **775** whose first observed payment is scam-labelled, and **7,828** unlabelled payments into the full pool. The corrected 14 weekly counts are:

`126, 92, 77, 113, 93, 81, 78, 104, 91, 51, 49, 49, 55, 9`.

July labelled-scam hits remain **715 / 1,251**. This confirms the weekly-bin fix and unchanged headline figures. It does not establish account birth, legitimacy of unlabelled payments or the benefit of a weekly update policy. “Rejected in part” for whether pool accounts are ordinary accounts remains stronger than the available observations justify; separate observed histories from unobserved legitimacy.

**Evidence:** `r019_current_numeric_cells.json`.

## Delivery and visual checks

The deck has **19 slides**, including ten named business-topic slides, and the dashboard set has eleven pages. The provided Submission Format specifies 10–20 total slides; the deck's own notes still flag whether extra cross-group synthesis/validation pages fit the one-slide-per-feature-group requirement. This review does not declare those methodology pages a violation without an organiser ruling.

All five changed dashboard builders pass in isolated copies. The PDF slide renders show no gross clipping or overlap at the inspected scale. Fonts in the dense graphs/source notes are small, but this review prioritises rule correctness and scope over restyling. Slide 19 discloses AI and tools; an explicit statement about incorporated pre-existing project code is still left open in `slides/info.txt`. No copied external project code was established by this review.

## Reproduction

Rerun the baseline countertests with the same command as the earlier report, changing output to `outputs/refutation_20261117_2e764cb/`. The fresh provenance records revision, source fingerprint, package versions and script hash. Supplementary files record the actual amount-model refit, current duration-cell hash/results, current R019-cell results, paired-statistic label check and isolated builder checks.

No tracked notebook, dashboard, model, presentation or source file was edited by this review. Earlier local audit artifacts and the independent business-rule-map work were preserved. The updated report/evidence remain local review artifacts; this review did not publish changes to GitHub.
