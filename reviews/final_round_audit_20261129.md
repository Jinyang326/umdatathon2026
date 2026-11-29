# Final-round audit · 29 November 2026

**Keep V10 as the reference generator. Correct the scam-victim claim and refresh the Tableau Audit page before the pitch.** The strongest operational result survives a fresh source-data check. A receiver list frozen before July flagged 2,622 of 2,899,279 July payments and found 715 of the 1,251 labelled scams. The strongest new generator finding is that a plausible country total can hide two wrong address statistics.

Reviewed GitHub `main` and `final-round` at [a0171ca](https://github.com/Jinyang326/umdatathon2026/commit/a0171ca2c9cce31fcbe9754565fd37f5abac0ba9). The tip adds P5b to the rule map. Its parent records the experiment. This audit covers both and the intervening changes since the 28 November deck review.

## Corrections before the pitch

| Priority | Where | Evidence and correction |
|---|---|---|
| 1 | Scam slides 13 and 16 in the long deck, dashboard 10, R014 and the rule map | The victim test silently excludes 10 of 649 account-replacement payments. Including all ten changes the business result under the team's own criterion. Say **“Among victims with an ordinary payment in the file, activity most closely resembled payment-weighted selection. The business result is sensitive to including all victims.”** Keep the receiver watchlist result. It uses a separate population and test. |
| 1 | Tableau V6, Audit → final-round tests | The local packaged workbook and a clean build both show P5 as scheduled for 1–2 December. Both omit P5b. Read both outcomes from the committed reports, regenerate the package, then find P5 and P5b in Tableau and check the displayed numbers. The slide on rebuilding already reports P5. One backup line on P5b is sufficient. [Audit builder](../tableau/build_audit.py) |
| 2 | Time slide 11, dashboard 8 and the rule map | “The volume ignores Saudi and US bank holidays” goes beyond five Saudi working dates and three US holidays. On 4 July, US payments were 0.561 times their comparison volume and the other-country control was 0.570. All five Saudi controls also fell outside the card's 0.8–1.2 band. Say **“On the eight dates tested, we found no distinct holiday drop relative to other countries.”** The cited Saudi working-hours rule covers remittance centres. [Holiday data](../outputs/final_round_20261128/h1_bank_holidays.json) |
| 2 | Rebuild slide 15 and the rule map | The 2.99 and 2.66 percentage-point gaps exceed the simulated mean distances by 0.41 and 0.36. Those differences do not estimate the amount of structural model error. The simulation draws independent rows from the file's observed frequencies. Actual payments reuse accounts and routes. Keep both benchmarks and label them **“above the simulated average.”** [Simulation](../scripts/final_round_20261128/comparison_noise_floor.py) |
| 2 | Standalone dashboard and party-details result box | The 11-page PDF has no searchable disclosure that the payments are fictitious. Identify the dataset once on the first page or in the shared header. Slide 6's headline scopes the sender-address result correctly, but its 100% result box drops the condition. Write **“All 6,084,595 sender texts with one identified country named the sending bank's country.”** [Count](../dashboard/party_details/data/party_numbers.json) |

### Why the scam correction matters

The code constructs the comparison roster from accounts with an ordinary payment somewhere in the file. An inner join then drops victim payments whose sender never appears on that roster. I reran the committed test, then restored those payments with zero earlier ordinary payments. The comparison draws and victim dates stayed the same. A smaller Kolmogorov–Smirnov distance means a closer match between the two activity distributions. [Test implementation](../scripts/final_round_20261128/p4_victim_choice.py) · [Committed results](../outputs/final_round_20261128/p4_victim_choice.json)

| Payment-weighted draw | Published cohort and distance | All labelled payments and distance | Team's cutoff on all payments |
|---|---:|---:|---:|
| Account replacement, individual sender | 136 of 141 · 0.0502 | 141 · 0.0640 | 0.1145 · passes |
| Account replacement, business sender | 503 of 508 · 0.0568 | 508 · 0.0617 | 0.0603 · fails |
| CEO scam, business sender | 916 of 945 · 0.2593 | 945 · 0.2710 | 0.0442 · fails |

The result supports an activity pattern. The selection probabilities use each account's ordinary payments over the **whole file**, including later dates. Report it as a retrospective comparison. To reproduce the sensitivity check, change the victim join to a left join and group by `coalesce(b.earlier, 0)`, retaining the existing candidate draws. Report both eligible and total counts. The narrow business miss also warrants restraint about the nominal 5% threshold for discrete, repeated observations.

## Generator decision

The retained V10, P5 and P5b results use the same seeds, 2026, 7 and 42, with 10 million payments each. I replayed both repair reports against the final pooled V10 parent and the archived validation manifests. Both reproduced the committed JSON byte for byte. All 26 structural checks passed across the three seeds for each repair. The rejection follows the card's maximum permitted deterioration of 0.2 percentage points on any of 44 distribution comparisons. [Test cards](final_round_test_cards_20261128.md) · [P5](../outputs/final_round_20261128/p5_report.json) · [P5b](../outputs/final_round_20261128/p5b_report.json)

| July measure | Organisers' file | V10 | P5 | P5b |
|---|---:|---:|---:|---:|
| Payments to the bank's busiest earlier receiver | 17.00% | 10.13–10.16% | 12.36–12.37% | 12.22–12.27% |
| Payments to the bank's ten busiest earlier receivers | 41.73% | 30.49–30.55% | 34.70–34.75% | 34.40–34.42% |
| Largest increase in a distribution gap relative to V10 | — | reference | 0.454 pp | 1.086 pp |
| New directed endpoint pairs on routes with at least three banks | 95,890 | 40,995–41,489 | 40,995–41,489 | 40,995–41,489 |

Receiver shares use unlabelled July payments from senders with pre-July history. Each receiver's rank at its bank is frozen before July. V10 keeps 39 of 44 distribution gaps below one percentage point across all three runs. That result describes the tested distributions. It is a different measure from recovering a payment's exact route or recipient. [Per-seed receiver and route counts](../outputs/final_round_20261128/generated_checks_v10.json)

### What P5b gets wrong in the generated rows

I read the beneficiary address tokens in the organisers' CSV and the retained Parquet files, taking an explicit country code or, failing that, the country in a city token. Measuring the two observable rates separately exposes what is lost when missing countries are filled with the bank's country. [Source definition and counts](../outputs/final_round_20261128/t9_address_country.json) · [P5b fit](../scripts/final_round_20261128/p5b_receiver_repair/p5b_fidelity.py)

| Address measure | Organisers' file | P5, seed 2026 | P5b, all three seeds |
|---|---:|---:|---:|
| No country visible, all payments | 18.28% | 18.26% | 12.71–12.84% |
| Visible country equals the bank's country, among unlabelled payments with a visible country | 0.986% | 0.982% | 7.429–7.438% |

P5b gives roughly 19.20–19.33% domestic receivers after fallback on ordinary pre-July payments, close to the file's 19.09%. It gets there with too few blank addresses and too many visibly domestic ones.

### A tested way to improve the next receiver fit

I froze each receiver account's visible country using only unlabelled payments before 1 July. Of 1,980,781 receiver accounts in that period, 1,690,131 had a visible country and none showed two different ones. I then applied that frozen lookup to July.

| July unlabelled payments | Payments | Earlier visible country available | Cross-check |
|---|---:|---:|---|
| Address shows no country | 529,602 | 408,773 (77.18%) | On 406,371 of these, the account's earlier country differed from the receiving bank's country. |
| Address shows a country | 2,367,550 | 1,822,874 (76.99%) | All 1,822,874 visible July countries matched the account's earlier country. |

This gives an evidence-backed calibration change. For an account with an earlier visible country, use it when estimating country and popularity distributions, while retaining the fact that the current address is blank. For the other 120,829 blank July payments, the earlier lookup has no answer. The visible July records validate consistency wherever a comparison is possible. A blank July address itself supplies no ground truth. Keep source account identifiers out of the synthetic roster and carry only aggregate distributions into generation.

**Reproduction.** Filter the official CSV to empty anomaly labels. Compute `shown` using the country-code-then-city rule in T9. Group rows with `EPOCH_SECONDS < 1688169600` by the full `BENEFICIARY_ACCOUNT` string and keep the minimum nonempty `shown` and the count of distinct nonempty `shown`. Left-join July rows on that account. Count by whether July's `shown` is empty and whether the pre-July distinct count is one. For July rows with both countries visible, compare the two codes. This checks the interpretation of missing data before changing the account sampler.

Before a new full run, test both address measures on pre-July data. Then assess the busiest receiver, top ten, first-seen receivers, repeat payees and the existing 26/44 checks on matched runs. June and July have already informed development.

The other worthwhile generator investigation is **new endpoint pairs**. Profile the shortfall by start bank and its earlier activity to distinguish too few available destinations from too much reuse of existing pairs. P2 ranks which new pairs will be Covered after the endpoints are given. It does not generate the missing pairs. Treat a route experiment as a separate change so its effect can be measured.

### Protect future pass/fail decisions

- The Tableau structural-check builder treats boolean `False` as equal to the numeric count zero. The P5 and P5b report diagnostics omit both a false Boolean and a numeric error count of one when listing failed checks. The underlying validator handles the two types correctly. Use its distinction in all reports and check it with explicit failing examples. [Tableau builder](../tableau/build_audit.py) · [Repair report](../scripts/final_round_20261128/p5b_report.py) · [Validator](../synthetic_generator.py)
- Both repair reports compare the 0.2-point gate after rounding changes to three decimals and record the parent-validator difference without enforcing equivalence as a pass condition. Compare at full precision, assert all required checks are present and enforce validator parity first. The observed regressions of 0.454 and 1.086 leave the current decisions clear. [P5 report](../scripts/final_round_20261128/p5_report.py) · [P5b report](../scripts/final_round_20261128/p5b_report.py)

## Presentation and delivery

The methodology section and feature-level **“How we found and tested it”** are present. Keep them. Anchor the pitch in one exact rule (957,725 known-pair payments classified correctly), one practical decision (the scam review queue) and one failed reconstruction (P5b). Together they show discovery, economic value and a limit the team could actually measure.

- On the impact slide, the USD 211.5 million is the labelled scam value **flagged** out of USD 353.7 million in July. The replay did not measure prevention. Of the 2,622 flags, 1,907 were outside the three scam labels, including one typing mistake. If a bank held every flagged payment, customers would also incur delays. Distinguish that proposed action from a review queue in the measured replay. [Impact calculation](../scripts/final_round_20261128/impact_numbers.py)
- The short deck contains approximately 5,051 extracted words including chart labels and references. Use one chart and one comparison per spoken finding. Keep the full pages available for questions. For Tableau, rehearse one rule search and one audit lookup on the pitch laptop, with the dashboard PDF ready. The packaged V6 contains both CSVs, 4 dashboard tabs, 12 worksheets, 33 charts represented by 457 values, and 117 audit rows. The packaged data match a fresh build. Live navigation remains unverified here because Tableau showed its crash-recovery prompt and the Mac locked.
- Refresh the evidence pointers in R014 (victim cohort), R003 (P2), R018 (P1) and R013 (H1). The standalone notebook already reaches V10. The slide README still says the team is keeping 19 slides even though the current exports have 20, 15 and 6 backup pages. Distinguish workshop decisions and rehearsals awaiting people from experiments already completed. [Slide inventory](../slides/v5/README.md) · [Final-round queue](final_round_queue_20261128.md)

Against the published **preliminary** rubric, the known-pair rule and scam workload support insight quality (45%). The operational trade-off strengthens interpretation (12%). The cohort correction and the two address measures matter most for evidence and integrity (23%). A working, current lookup and a timed short-deck rehearsal matter most for communication (20%). Final-round format, the IANA reference question and a live run in the pitch setting still need team confirmation. [Organiser clarifications](../ORGANISER_CLARIFICATIONS.md)

## Verification record

63 repository tests passed. I rebuilt the dashboard, all three PPTX variants, the rule-map change page and the Tableau package in a clean export of the commit. The text of all 41 rebuilt slides matched the committed PPTX files. I rendered the four committed PDFs, totalling 52 pages. All 19 checksums in the rule-map change page matched. The saved H1, P1, P2, P4 and scam-impact results reproduced byte for byte from the local 10-million-row source database. All 27 root notebooks parsed without stored error outputs. This audit used archived generator rows and manifests and inspected the notebooks without re-executing every notebook. The frozen preliminary PDF directories matched the submission tag. Git records the file versions; a submission receipt would establish what the organisers received.
