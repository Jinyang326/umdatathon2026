# Population upgrade candidate — 17 November 2026

## Outcome and release decision

Implemented and evaluated a **v3 actor candidate** with global anonymous account profiles, linked bank affiliations, independent novelty decisions, recurring payees and bank-conditional party types/customer-bank substitutions. It substantially improves account counts and sender activity. It remains **opt-in**: v2 is the default because reuse targets, receiver concentration, calendar volume and some anomaly diagnostics remain imperfect. The experimental weekly calendar was not promoted.

The final matched benchmark generated **60,000,000 records**: v2 and v3 each generated 10 million rows for seeds **2026, 7 and 42**. All **22 structural checks** passed on all six runs. **34 tests** pass, including cross-bank identity, new-account versus recurring-payee separation, event groups, cutoff protection and rejection of a model/cache source mismatch. The standalone notebook was rerun on the resulting aggregate evidence.

## Primary comparison

Each generated population below contains 10 million records, with all labels included; seed 2026 is the disclosed primary seed. Source is the same 10-million-record official file.

| Measurement | Source | V2 | V3 candidate |
|---|---:|---:|---:|
| Unique senders | 391,132 | 523,909 | **393,125** |
| Unique receivers | 2,590,877 | 3,237,074 | **2,669,606** |
| Payments on repeated sender–receiver pairs | 23.6698% | 20.5558% | **22.6011%** |
| Payments on repeated receiver accounts | 79.7671% | 73.7023% | **78.1313%** |
| Sender median/p90/p99 activity, payments | 3 / 33 / 404 | 1 / 23 / 304 | **3 / 33 / 401** |
| Receiver accounts observed at multiple banks | 61,606 | 0 | **23,699** |
| Sender-country × currency July joint gap | — | 4.0703 pp | **1.0600 pp** |

V3 sender-count error is **0.51–0.62%** across the three equal-size runs; receiver-count error is **3.00–3.04%**. Both meet the proposed 5% count objective. Pair-share gaps remain **1.069–1.089 pp**, and receiver-reuse gaps **1.633–1.636 pp**; both miss the proposed 1 pp objective. These near misses are retained rather than rounded into a pass. See `outputs/generation_v3/target_status.json`.

## Mechanism changes

- The account roster is now global within each role. Source keys are used locally to link account observations, then discarded from the saved profile arrays. Accounts are fresh identifiers; model parameters retain anonymous profile frequencies and affiliations and remain local. This is a fitted structural approximation, not a formal privacy guarantee or original-code recovery.
- Bank affiliation and the bank used to render a stable account representation are separate. A receiver can appear at more than one bank without becoming a different account or changing its stable type/country representation. The chosen country is an inferred canonical profile attribute, not independently verified residence.
- Source-bank omissions use fitted endpoint/customer-bank relationships rather than uniform replacement inside the endpoint country. Party-type probabilities are fitted by customer bank. This improves the country/currency joint distribution without changing its currency-zone rules.
- The pre-July repeated-counterparty distribution selects **two preferred anchors**. Novelty is a separate event decision: a draw described as new cannot become a permanently reused preferred anchor. Training calibration jointly checks receiver counts, singleton counts and pair reuse.
- The selected pre-July settings are preferred-payee probability **0.9765625**, novelty probability **0.1719423531**, and retained-singleton profile weight **0.02**. These are fitted simulation parameters. The retention value reaches the searched lower boundary, which is not evidence for the original selection algorithm.
- In calibration, the candidate gives **1,965,617 receiver profiles** against **1,980,781 observed**, **1,553,737 singletons** against **1,556,054**, and **21.1171% pair reuse** against **21.1148%**. Small calibration residuals do not establish correct future account growth.

All parameter fitting uses the **7,100,721 pre-July records**, with actor fitting on their **7,095,842 unlabelled records**. Known full-period/July diagnostics informed prototype design and the decision not to promote the calendar. July has already been explored; this is a consistency comparison, not a blind test. No best seed was selected.

## Preserved behaviour and regressions

The matched v2 primary run reproduces the earlier v2 counts, cohorts, hard checks and amount-detail diagnostics exactly. Its fidelity metrics differ only by floating-point summation order (maximum numeric difference **1.11e-16**). The original 1M secondary-run reports remain in `outputs/generation_v2/`; they are not substituted for the new equal-size baseline.

V3 July amount CDF gaps are **0.788–0.881 pp**, against **0.803–0.852 pp** for matched v2. Duration gaps are **2.919–2.983 pp**, against **2.959–2.979 pp**. Every paired change is below 0.1 pp; these results do not close the amount/duration objectives. The primary duration median is **86 seconds versus 56 source**. Among the **441 country/type groups eligible in both candidates**, medians within 25% of source increase from **402 to 411**; this common cohort avoids comparing different eligibility sets.

Important remaining problems:

1. **Receiver concentration worsens in the primary run.** The largest receiver has **38,480 payments**, against **44,557 v2 / 53,350 source**. Top-ten receiver share is **1.320%**, against **1.376% / 2.032%**. The largest pair improves to **3,092**, against **4,489 v2 / 2,311 source**, but is still too concentrated. Activity quantiles and observed spans also remain imperfect.
2. **Cross-bank identities are still underrepresented.** Implementing stable identity across affiliations produces 23,699 multi-bank receivers, below the 61,606 observed. First-observed-in-July counts improve but remain high: **50,431 senders / 725,364 receivers**, against **43,351 / 609,208**. First observation and observed span are not account birth or lifetime.
3. **Scam-pool realism is unresolved.** July prior scam-receiver reuse is **63.00%** in the v3 primary run, versus **56.09% v2 / 57.15% source**. Across fixed seeds it is **61.66–70.04% v3** and **56.09–67.46% v2**. Inherited scam-model parameters are unchanged, but the population simulation and cohort realisations differ. Three seeds are not a parameter confidence interval or an explanation for the difference. The primary result is a regression, not an upgrade claim. Per-label route/type diagnostics are exported separately.
4. **Scam route/type mixtures are not recovered.** Both versions overproduce Covered routes among scam-labelled payments with three or more banks: roughly **8–12% generated**, against **0.3–2.0% source** across the three scam labels. Receiver-bank endpoint constraints hold, but a small all-record routing gap hides this class-specific mismatch. This is now visible in `scenario_profiles.csv` and belongs to the route/anomaly stages.
5. **Text remains a placeholder beyond the fitted representations.** Account/token checks pass, but lexical pools, full renderer, lengths and source line-width exceptions remain open. Existing R009/R010 scopes remain intact.

## Calendar experiment and rejection

Fitted historical weekly intensity and a bootstrap distribution for future weeks before July, comparing stationary and linear-trend point models on earlier chronological weeks. A one-standard-error preference retained the simpler stationary point model. This is a forecasting/simulation assumption, not recovered future volume.

The experimental weekly calendar produced July shares **37.65%, 31.63%, 35.76%** for the fixed seeds, against **28.99% source**. It did not reliably improve monthly fidelity and is **off by default**. The v3 actor benchmark retains the v2 calendar, giving July shares **32.47–32.50%**; the calendar target remains unmet. The experimental prototype used an earlier actor variant, so it is not a controlled ablation of all other metrics. Its calendar results and the unchanged calendar specification are retained as diagnostic evidence only.

Historical date-count replay could reproduce observed calendar shares in a separately labelled in-sample mode; it would not recover the original volume-selection mechanism or forecast future totals. No July-specific correction was added here.

## Provenance and artifacts

- Original source SHA-256 after execution: `86762a76473bf7ffede73bf794274e94663a84cc9254e5923578dbf4300d8363`, unchanged.
- V3 model SHA-256: `18bc56f441bf219b5d54a33a33fea3d58c4d744755138c8ed79006ce1c175aa8`.
- V3 primary generation: **87.56 seconds**, excluding fitting and validation; **50 parts / 1,087,875,298 bytes**.
- Frozen executable copies, local models and generated rows: `/Volumes/Backup/Datathon-generation-20261117/`; final candidate model is `model-v3-joint/`, benchmark outputs are `v3-final/` and `v2-matched-final/`.
- Published aggregate comparisons: `outputs/generation_v3/` and `outputs/generation_v2_matched/`. Country/type amount tables retain their minimum sample-size conditions.
- `scripts/report_population.py` and `scripts/compare_population.py` reproduce the expanded diagnostics and matched comparison; `scripts/report_regeneration.py` renders the distribution evidence with explicit version labels.
- An initial read-only validator attempt failed because a relation was being registered as a persistent view. Temporary registration and per-run spill directories corrected it; a 1M integration check and all six final runs passed afterward. Preliminary models/runs and failed logs remain separate from the final benchmark.

The latest-commit review covers teammate changes through `3aac2b7`. It corrected the follow-up's source cache and claim scope and rebuilt the Overview, Routing and Parties pages with explicit score populations while preserving the shared layout. Its setup was tested; the expensive full sweep and full notebook inventory were not rerun for this stage. The default audit inventory includes all 25 top-level notebooks; the additional R001 review copy is outside it and was checked independently on its headline aggregates. Original conditional reconstruction metrics are separate from this fresh-population experiment.
