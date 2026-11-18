# V8 payment reconstruction: the weekly rule

V8 adds the weekly rule (R022) to the frozen V7 model and refits how often a scam payment on a long route keeps a Covered receiver. Each week of the generated file now holds a round number of payments, and the 13 weekly totals add up to the file size. Where July's payments fall is closer to the source: the total variation of the July weekday mix falls from 3.52–3.56 to 0.22–0.24 percentage points on the three seeds, and the day-by-day distance from 12.72–12.77 to 10.36–10.38. All 26 structural checks pass and all 44 distribution comparisons stay within their limits on every run. The benchmark compares **10 million fresh payments per seed**, with seeds 2026, 7 and 42, against V7 runs with the same seeds. All fitting uses payments before 1 July 2023. July was already explored, so July is a consistency check, not a blind test.

## What changed in fresh payments

| Measure | Source | V7, three seeds | V8, three seeds |
|---|---:|---:|---:|
| July share of all payments | 28.99% | 32.47–32.50% | 28.97–29.01% |
| July weekday mix: total variation | 0 pp | 3.52–3.56 pp | 0.22–0.24 pp |
| July day-by-day distance (total variation) | 0 pp | 12.72–12.77 pp | 10.36–10.38 pp |
| Day-by-day distance before July | 0 pp | 0.11–0.14 pp | 0.11–0.13 pp |
| July hour of day: largest gap | 0 pp | 0.61–0.64 pp | 0.50–0.54 pp |
| July hour of day within weekday and the sending bank's country (total variation) | 0 pp | 3.43–3.46 pp | 3.50–3.54 pp |
| Foreign payments with a matching currency on the visible route | 80.79% | 80.40–80.51% | 80.45–80.48% |
| Median payment duration | 56 s | 56 s | 56 s |
| July amounts: largest gap | 0 pp | 0.43–0.56 pp | 0.41–0.55 pp |
| July scam payments | 1,251 | 1,292–1,325 | 1,134–1,206 |
| July scams sent to an earlier scam account | 57.15% | 58.26–66.94% | 58.47–65.08% |
| Largest growth of any of the 44 distribution gaps | – | – | 0.047–0.075 pp (limit 0.5) |

The total variation distance is half the sum of the absolute differences between two distributions, in percentage points. July measures use the payments from 1 July. [Seed 2026](../outputs/generation_v8/report-final-2026.json) · [Seed 7](../outputs/generation_v8/report-final-7.json) · [Seed 42](../outputs/generation_v8/report-final-42.json) · [Scorecard](../outputs/generation_v8/scorecard.json)

**Reading the July share.** With the file size given, July's share is arithmetic: 10,000,000 payments minus the 7,100,721 observed before July leaves 2,899,279, exactly the source's July count. V7 could reach the same share only in a separate scenario that is told the full-period total. That V7 scenario still has a July weekday total variation of 3.53 points and a day-by-day distance of 12.76. The weekly rule brings these to 0.23 and 10.36 with the same total. The gain is therefore in where July's payments fall, not in how many there are. [V8 with a supplied total](../outputs/generation_v8/report-final-known-total.json)

## How the weekly rule is applied

- **Week boundary.** Sunday 23:00 UTC, the boundary that fits best on the 8 whole weeks before July. Those 8 weeks keep their observed days. Their counts lie within 2,850 payments of their round targets (750,000; 500,000; 500,000; 850,000; 850,000; 750,000; 850,000; 1,200,000), 1,194 on average.
- **Hours inside a week.** The hour-of-week profile of weeks 1 to 7 places each week's payments.
- **The week that crosses 1 July.** Its first 121 hours hold 848,816 payments, which is 89.27% of the week under the profile. That implies 950,000, a multiple of 50,000.
- **The four July weeks.** The 13 targets add up to the file size, so these weeks share 10,000,000 − 6,250,000 − 950,000 = 2,800,000, as 700,000 each. In the source they hold 500,000, 600,000, 750,000 and 950,000. Which round total a week gets follows no order found before July, so the equal split is the choice with the least expected error.
- **Smaller or larger files.** A different file size moves the July weeks; a remainder of 50,000 goes to weeks chosen by the seed. When the size is too small for the fitted earlier weeks, the later targets are drawn from the earlier ones.

## Scam payments on long routes

On routes of three or more banks, scam payments are rarely Covered in the source. V7 kept a Covered receiver too often. V8 lowers the share of Covered draws a scam keeps, by the ratio of the source rate to the V7 rate before July: CEO scams 0.256 to 0.145, account replacement scams 0.244 to 0.107, romance scams 0.041 to 0.005. Counts are pooled over the three seeds.

| Covered among long-route scams | Source before July | V7 before July | V8 before July | Source July | V7 July | V8 July |
|---|---:|---:|---:|---:|---:|---:|
| CEO scams | 6 of 251 | 30 of 725 | 26 of 757 | 1 of 102 | 19 of 370 | 10 of 338 |
| Account replacement scams | 3 of 150 | 21 of 469 | 17 of 495 | 0 of 56 | 6 of 222 | 2 of 196 |
| Romance scams | 3 of 658 | 62 of 1,754 | 62 of 1,864 | 0 of 324 | 6 of 859 | 4 of 749 |

CEO and account replacement scams move toward the source; romance scams do not. Their Covered routes do not come from the receiver choice that this refit controls. [Route audit](../outputs/generation_v8/scam_routes_audit.json)

## Tested and rejected

- **Drawing the July weeks at random among round totals.** A first version drew the four July targets uniformly among the multiples of 50,000 that add up to 2,800,000. The day-by-day distance was 10.38, 17.29 and 15.40 on the three seeds, against 12.72–12.77 for V7. The equal split replaced it. [Rejected runs](../outputs/generation_v8/rejected/)
- **Sender layouts spread by activity rank.** A low-discrepancy sequence over each sender's activity rank replaced the independent draw of its layout. The July share of sender records with a structured layout was 16.35%, 16.19% and 16.07%, against 15.34%, 15.85% and 16.08% for V7 and 15.52% in the source. Each sender keeps one layout in a run, and the largest sender alone writes 0.75% of July sender records. The expected spread between seeds is 0.54 points, 0.38 of it from the ten largest senders, so a target of 0.25 points is below what any seed can promise. [Spread audit](../outputs/generation_v8/layout_noise.json)
- **Raising the ten busiest receivers.** They carry 1.57% of payments against 2.03% in the source. Within each group (bank, party type and residence), the busiest account's share of the group already matches the source: for the first of them, 71.8% in the source and 72.0% in V7. The gap comes from the sizes of the groups, so the component changed nothing and was dropped. [Fit detail](../outputs/generation_v8/rejected/top_receivers_fit.json)

## Gaps that remain, and why some are not worth closing

- **Amounts by country and party type.** Under the paired measure of the V8 report, 397, 402 and 391 groups are within 25% of the source median, against 401, 403 and 398 for V7 (of 432, 436 and 435). The source before July predicts its own July median within 25% for only 421 of 441 groups, so part of the gap is the noise of small groups. [Limits audit](../outputs/generation_v8/limits_audit.json)
- **Country pairs.** V7's July distance to the source for sender and receiver country pairs (2.94 points) is smaller than the distance between the source's own two halves of July (3.67). It is at the noise floor.
- **Scam receiver reuse.** In June, V7 sends 37.18% of scams to an earlier scam account against 37.36% in the source. The July gap varies across seeds and is not a fitted error.
- **Event timing.** The July median gap inside duplicate groups is 906 s in the source, against 1,204 s in May and 1,101 s in June. V7 matches the earlier median (1,126 s against 1,125 s). The July value is a low draw from 147 gaps.
- **July hour of day within weekday and the sending bank's country** grows by 0.04–0.10 points, because July's payments now follow the weekly profile of weeks 1 to 7. All 44 guardrails still hold.
- **Still open:** which round total each July week gets, how a scam victim is chosen, why a customer recalls a payment, and the original party-text dictionary.

The V2 generator remains the default; V8 is opt-in. The [reproduction instructions](../GENERATION.md#v8-weekly-rule) list the commands. The official CSV, fitted models and payment rows stay outside the repository.
