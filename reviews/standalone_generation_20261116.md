# Standalone generation experiment — 16 November 2026

## Outcome

Built and executed a standalone **21-column** payment generator using fitted pre-July parameters, fresh bank/account identities, Faker text and NumPy sampling. The primary run generated **10,000,000 new records**. Seeds 7 and 42 generated **1,000,000 records each**, for 12 million records across the final three runs. The generation step takes only the frozen model and configuration; it does not open the official dataset or resample original transaction rows.

All **22 structural checks** passed for all three runs, including zero original bank-code/account-identifier overlap, stable account types/countries, route-derived fields, matching account tokens and consistent duplicate/romance group signatures. The test suite passes **18 tests**. Structural validity is distinct from statistical similarity.

**Assessment:** this is a working standalone simulator and a useful reconstruction experiment. Amount distributions and several conditional relationships reproduce well. Account activity, repeated sender–receiver relationships, scam-pool evolution, calendar volume and the complete text renderer remain materially incomplete. These results do not justify claiming that the original Swift generator has been recovered.

## Population and provenance

- Official source: 10,000,000 records. Parameter calibration uses only the **7,100,721 pre-July records**.
- Primary generated population: 10,000,000 records, 50 compressed Parquet parts, **941,732,563 bytes**. Generation took **43.24 seconds**, excluding calibration and validation.
- July comparison: **2,899,279 original** versus **3,247,664 generated** records. Amount/duration CDF checks use their unlabelled subsets: **2,897,152** and **3,245,355**.
- Source CSV SHA-256 after generation remains `86762a76473bf7ffede73bf794274e94663a84cc9254e5923578dbf4300d8363`, matching calibration and the earlier notebook audit.
- July had already been explored during original discovery and pilot evaluation. The first pilot exposed missing joint flow relationships and led to additional endpoint/length and residence conditionals. These are consistency checks, not newly blind holdout results.
- All seeds use the same frozen model. The smaller runs have more sampling error and are not equal-size confidence intervals. No best seed was selected.

## Measured agreement

Gaps below are **percentage points**; lower is better. CDF distance is the maximum difference in cumulative shares. Total variation is half the sum of absolute cell-share differences. Neither is an overall accuracy score.

| July measurement | Primary run |
|---|---:|
| Amount CDF gap, unlabelled records | 0.830 pp |
| Duration CDF gap, unlabelled records | 2.954 pp |
| Customer-type mix, total variation | 0.046 pp |
| Banks-per-route mix, total variation | 0.044 pp |
| Transaction-type mix, total variation | 0.022 pp |
| Hidden-route flag mix, total variation | 0.042 pp |
| Currency mix, total variation | 0.415 pp |
| Conversion-count mix, total variation | 1.089 pp |
| Sender-country × currency, joint total variation | 4.072 pp |
| Sender-country × receiver-bank-country, joint total variation | 2.894 pp |
| Sender-country × receiver residence, joint total variation | 3.042 pp |
| Customer types × amount band, joint total variation | 0.281 pp |
| Route length × duration band, joint total variation | 3.859 pp |
| Day-of-week mix, total variation | 3.565 pp |

Across the three fixed seeds, amount CDF gaps are **0.803–0.851 pp** and duration gaps **2.910–2.999 pp**. The plot also compares joint gaps with an independent-column baseline constructed from original marginal frequencies. Preserving individual column distributions alone loses much of the relationship structure.

Country/type amount medians are within 25% of the original for **404/444 eligible groups**; both populations must contribute at least 300 records to an eligible group. Original/generated July median amounts are **3,660.765 / 3,645.22 USD**. Fine amount details remain imperfect: **147/2,897,152 original** unlabelled July payments are exactly one cent, versus **35/3,245,355 generated** payments.

The earlier conditional amount reconstruction's 0.350–0.382 pp result and duration model's 98.16% R² answer different questions on different populations. They are not interchangeable with the new standalone population gaps. Even the new duration median differs: **56 seconds original versus 85 seconds generated**.

## Important remaining mismatches

1. **Payment relationships are not recovered.** Across equal-size full populations, **23.67%** of original payments belong to a repeated sender–receiver pair, versus **5.26%** generated. Receiver-account reuse is also too concentrated in the wrong way: payments on repeated receiver accounts are **79.77% original versus 94.42% generated**, but the largest receiver has **53,350 versus 2,412 payments**. Country-level flow agreement does not establish correct account-level topology. Uniform selection within fitted account pools remains an approximation.

2. **Scam-pool evolution is incomplete.** **57.15%** of original July scam-labelled payments go to an account used for scams before July, versus **37.08%** generated. Sequence signatures and label rates alone do not recover how receivers, victims and pool birth/activity are selected.

3. **Faker is a placeholder renderer.** Original July sender/receiver records use the IBAN token family in **50.39% / 49.73%** of cases; this generator currently produces **0% / 0%**. It implements one account-pattern family and English-language name/address pools. Structured-format shares are relatively close, but the complete formatting mixture and lexical dictionaries are not reproduced. Source text can exceed 35 characters per line; the simulator's stricter line contract is an implementation choice, not a newly recovered source rule. Existing R009/R010 findings retain their own scopes.

4. **Calendar volumes are unresolved.** The generated July share is **32.48%** of the full run, compared with **28.99%** in the original. The model learns weekday/hour profiles but does not explain weekly/monthly activity levels. The requested total of 10 million records is a run configuration, not a prediction of total volume.

5. **Some anomaly mechanisms remain placeholders.** Duplicate/romance group signatures, sender constraints and the fitted decimal-shift mixture are implemented. Who is selected for an anomaly, recipient replacement and customer recall are not fully explained. Recall is injected using its earlier label rate only. Changed customer types feed the amount model, but this is not a complete model of scam victim selection or excess amounts.

## Reproducible artifacts

- `standalone_regeneration.ipynb`: executable review of the saved aggregate evidence and both plots.
- `synthetic_generator.py`, `scripts/regenerate_dataset.py`: fitting, standalone generation and validation.
- `GENERATION.md`: methods, approximation inventory and reproduction commands.
- `outputs/generation/`: three validation reports, run manifests, source fingerprint, metrics, aggregate medians, topology/text diagnostics and figures.
- Local primary generated records: `/Volumes/Backup/Datathon-generation-20261116/final-experiment/run-2026/`.
- Local frozen model: `/Volumes/Backup/Datathon-generation-20261116/model-final/`.

Generated rows, fitted network/model parameters and working databases remain outside version control. Zero source identifiers is an identity-copy check, not a formal privacy guarantee for a fitted structural model.

Validation records preserve the slow initial conversion-check attempt and pilot runs separately. The final checker validates each distinct country sequence once and was tested against deliberately corrupted conversion counts. Final reports are under `final-experiment/`; earlier pilots are not presented as the final results.

Exactpro's public paper description motivated checking complete generated populations and their relationships. This implementation does not use Exactpro source code, assume its library choices, identify its protected dataset, or provide a common benchmark ranking against its solution.
