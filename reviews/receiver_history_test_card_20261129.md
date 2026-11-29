# Receiver country from earlier address history

**Baseline** The pooled V10 model, with 10 million payments at each of seeds 2026, 7 and 42. P5 and P5b are comparison points. The discovery audit recovered an earlier visible country for 77.18% of unlabelled July payments with no country visible.

**Change** Use only unlabelled records before 1 July 2023. Link observations by the exact receiver account. Use a country if the account has exactly one visible country, then count all of that account's payments toward its receiver profile, including blank addresses. Fit a separate group for accounts with no recoverable country. Preserve anonymous account ranks, affiliations and V10's existing novelty and recurring-payee settings. Draw the receiver using the expanded country profiles, then omit the address country based on pre-July visibility. Accounts in the unknown group have blank addresses. Known accounts use observed omission rates, pooled by bank countries and whether the receiver lives in the receiving bank's country. Use a stable sender–receiver draw for omission. The synthetic roster contains anonymous profiles.

**Inputs and validation** Compare identical row counts and seeds and keep calendars unconditioned on July volumes. Recheck the revised country reader against an archived V10 run. Compare beneficiary addresses using the visible country code or city country, both before July and in the whole file. Use the existing July test for receiver concentration, repeat payees and first-seen receivers. Include occupied receivers, singletons and bank affiliations so a concentration gain can be interpreted.

**Adoption** All 26 structural checks must pass on every seed and no distribution gap may widen by more than 0.2 percentage points across the original 44 comparisons. The share going to each bank's busiest earlier receiver must increase by at least 1 percentage point on every seed. Call the main receiver gap closed if the resulting share is within 3.4 points of the file's 17.0% and the other gates pass. As a further check of this mechanism, require the share of blank receiver addresses to be within 0.5 points of the file and the share of visibly domestic addresses within 0.2 points, both before July among unlabelled payments and for their original T9 whole-file cohorts. These address tolerances were chosen for this trial before fitting.

June and July already informed the project. This is a retrospective test using a pre-July fit.

**Record.** This card was committed together with its results on 29 November 2026, not before the runs, so Git cannot show that the pass marks were set before fitting. The decision does not depend on it: the candidate fails the 0.2-point limit on four comparisons on every seed.

## Results from the three matched runs

**Retain V10.** The candidate recovered 69–71% of the gap in payments to each bank's busiest earlier receiver. Every run met the receiver-concentration target, the address tolerances and all 26 structural checks. Four country comparisons exceeded the 0.2 percentage-point limit on every seed. The largest deterioration was 2.04 points for the joint sender and receiver country distribution over the whole file. The other 40 comparisons were identical to V10 on the matched seeds.

| Measure | Source file | V10 | Receiver-history candidate |
|---|---:|---:|---:|
| July payments to the bank's busiest earlier receiver | 17.00% | 10.13–10.16% | 14.90–15.01% |
| July payments to the bank's ten busiest earlier receivers | 41.72% | 30.49–30.55% | 37.87–38.01% |
| July payments to a payee previously seen for the same sender and bank | 21.26% | 20.91–20.95% | 26.30–26.41% |
| July payments to a receiver first seen at that bank | 22.64% | 22.54–22.58% | 20.43–20.45% |
| Pre-July distinct receivers, unlabelled payments | 1,980,781 | 1,976,703–1,977,111 | 1,820,553–1,820,974 |
| Pre-July receivers seen once, unlabelled payments | 1,556,054 | 1,548,227–1,548,294 | 1,394,710–1,395,503 |
| Receiver address omits the country, whole file | 18.28% | 0.00% | 18.34–18.47% |
| Visible receiver country matches the bank, unlabelled and visible, whole file | 0.986% | 19.06–19.10% | 0.975–0.985% |

The July receiver measures use unlabelled payments from senders observed before July. Receiver ranks are fixed at the start of July. The concentration improvement came with too much reuse of previous payees and too few distinct receivers. Matching the two address frequencies also left the joint country distribution further from the file. The experiment changes the country draw, roster and address omission together, so it measures their combined effect.

The updated validator reproduced all 44 distribution results and 26 structural checks on the archived V10 control. The [aggregate report](../outputs/final_round_20261128/receiver_history_report.json) records all three model manifests by hash, comparisons and gates. The [experiment code and commands](../scripts/final_round_20261128/receiver_history/) reproduce the trial from the frozen pooled V10 parent.
