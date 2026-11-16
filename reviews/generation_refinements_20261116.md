# Multi-feature generation refinements — 16 November 2026

## Outcome

V2 now combines **activity-weighted accounts, recurring payees, fitted scam-receiver reuse and conditional account-format mixtures** with the existing route, amount, duration, timing, text and anomaly components. It generates the complete 21-column schema from a frozen model without reading original rows during generation. Individual/business party types and payment labels are separate axes, and the primary output contains every eligible type-by-label combination. An empty label means unlabelled, not verified normal.

The full experiment generated **10,000,000 records with seed 2026**, plus **1,000,000 each with seeds 7 and 42**. All **22 structural checks** passed on each run; **24 tests** passed. The updated `standalone_regeneration.ipynb` executes the saved evidence and checks the cohort constraints. The original 23-notebook audit is a separate earlier result; those notebooks were not changed by this refinement.

## What changed

1. **Account activity:** fit discounted frequency weights and a novelty tail to pre-July occupied-account and singleton counts. New synthetic ranks replace uniform pool selection; source account identifiers are not stored in the fitted activity component.
2. **Recurring payees:** a weighted independent receiver draw is mixed with a stable preferred payee for each sender and receiver context. Pre-July unlabelled pair reuse is 21.1148%; the selected mixture probability, 0.5546875, yields 21.1075% in calibration. The calibration uses approximate 64-bit pair hashes; the final reported topology uses exact account pairs.
3. **Shared scam receivers:** replace the hard-coded pool size, birth/recency curve and business mixture with pre-July receiver event-frequency weights, a fitted novelty tail and a joint bank/type/residence mixture. Romance sequences are collapsed by labelled pair for fitting. This is an empirical event construction, not a recovered victim-selection or temporal-pool mechanism.
4. **Account representations:** fit 626 masked templates and conditional structured/IBAN-style presentation mixtures before July. Canonical receiver identity remains stable when its presentation changes across events. Sender presentation remains stable per account. Short-pattern capacity is handled through synthetic metadata buckets, with a surrogate fallback for very small patterns. Faker names/addresses remain placeholders.
5. **Validation:** publish type-by-label cohort counts; check duplicate events in time-local groups so a recurring pair can have separate duplicate events. Tests include deliberately corrupted duplicates and latent event-group assertions. This corrects a validator assumption exposed by recurring accounts; it does not remove the copied-field or two-hour constraints.

## Measured change

The primary v1 and v2 populations each contain 10 million records. The same source and metric definitions are used throughout. Values are shares, not model accuracy.

| Measurement and population | Original | V1 | V2 |
|---|---:|---:|---:|
| Payments on repeated sender–receiver pairs; all records | 23.67% | 5.26% | **20.56%** |
| Payments on repeated receiver accounts; all records | 79.77% | 94.42% | **73.70%** |
| Payments to receivers used for scams before July; July scam-labelled records | 57.15% | 37.08% | **56.09%** |
| Sender IBAN-style tokens; July records | 50.39% | 0% | **50.35%** |
| Receiver IBAN-style tokens; July records | 49.73% | 0% | **49.89%** |

The scam-receiver denominator includes romance, CEO and account-replacement labels: source **715/1,251**, v2 **746/1,330**. It excludes mistakes and recall. Account-format coverage does not establish real-world IBAN validity: source tags denote a 22-character format and do not support a valid-checksum rule.

Largest receiver activity is now **44,557 payments**, against **53,350 original** and **2,412 v1**. However, global entity counts still differ: **523,909 generated senders versus 391,132 original**, and **3,237,074 generated receivers versus 2,590,877 original**. The receiver repeated-payment share moved from above the source to below it. Receiver activity is fitted within bank/type/residence contexts, whereas original accounts can occur across bank contexts; these context-specific moments do not establish correct global identities. The largest repeated pair is also too large: **4,489 versus 2,311 payments**. Closer headline shares are therefore partial progress.

July amount CDF gap is **0.803 pp** (v1 0.830 pp), and duration CDF gap is **2.959 pp** (v1 2.954 pp), using unlabelled records. Across the three fixed seeds, gaps are **0.769–0.813 pp** for amounts and **2.959–3.096 pp** for duration. The two smaller runs have greater sampling variation and are not equal-size confidence intervals. The joint customer-types/amount-band gap is **0.258 pp**, while route-length/duration-band is **3.876 pp**; these are total variation gaps, not classification scores.

Country/type amount medians within 25% of source are **403/444 eligible groups**, slightly below v1's 404/444. Eligibility requires at least 300 July unlabelled records in both populations. Median amounts are **3,660.765 USD original / 3,635.49 generated**; median durations remain **56 / 85 seconds**. Exact one-cent counts remain too low: **147/2,897,152 original versus 38/3,244,558 generated**. No single score summarizes these distinct successes and failures.

## Generated cohorts and limits

The primary run has **9,993,087 unlabelled** records, **2,406 romance**, **951 CEO scam**, **608 account-replacement scam**, **741 duplicate**, **1,868 fat-finger mistake** and **339 recall** records. The counts sum to 10 million; the complete sender/receiver C/B cross-tab is published in `outputs/generation_v2/cohort_counts.csv` and the notebook. Romance has only individual senders; CEO scams have only business senders.

The current CLI samples fitted class frequencies. It does not promise arbitrary class quotas or a complete real-banking fraud simulator. Customer recall is still a rate-only placeholder; victim selection, recipient replacement, excess-amount mechanisms, complete text dictionaries and cross-bank identity behaviour remain open.

Calendar volume is unresolved: July contains **3,246,836 generated records (32.47%)**, versus **2,899,279 original (28.99%)**. Names/address lexicons, detail lengths and exceptional source line widths are not fully reproduced. The renderer's 35-character contract is a generated-output consistency choice, not a universal source business rule.

## Provenance and reproduction

All fitting uses records before **1 July 2023 UTC**; the latest format-calibration timestamp is **1688169599**. July was previously explored, including the v1 gaps that motivated this work, so these are consistency comparisons rather than blind discovery results. Refinement parameters are fitted before July; they were not selected by a July score. All three runs use one frozen model and fixed, disclosed seeds.

- Model SHA-256: `1d4bb85f2a88394f65451fc4f9c29f700a41f5ec26cd6d10767669a557c97454`.
- Source SHA-256 after execution: `86762a76473bf7ffede73bf794274e94663a84cc9254e5923578dbf4300d8363`, unchanged from calibration and the previous audit.
- Primary generation: **73.77 seconds**, excluding fitting and validation; **50 Parquet parts, 1,093,882,698 bytes**. The run manifest records package versions, chunk size, code hashes, part count and output size.
- Local model: `/Volumes/Backup/Datathon-generation-20261116/model-v2-final/`.
- Local experiment: `/Volumes/Backup/Datathon-generation-20261116/v2-experiment/`.
- Current aggregate evidence: `outputs/generation_v2/`; preserved baseline: `outputs/generation/` and `reviews/standalone_generation_20261116.md`.

See `GENERATION.md` for complete fit/generate/validate commands and the approximation inventory. Raw source/generated records, working databases and fitted models remain outside version control. Zero identifier overlap is an identity-copy check, not a formal privacy guarantee or recovery of the original generator.
