# UMDAC Datathon 2026 — Swift Payment Analysis

## Project Overview

This project investigates a synthetic cross-border payment dataset
provided for the UMDAC Datathon 2026.

Our objective is to reconstruct the business rules and relationships
used to generate the data, support our findings with evidence,
and explain the economic behaviour these rules may represent.

The dataset is artificial and does not represent actual Swift
payment transactions or real-world market distributions.

## Analysis Goals

We aim to investigate:

- Payment amounts, currencies, and transaction timing.
- Differences between business and consumer payments.
- Bank routing, currency conversions, and payment duration.
- Account relationships and party-detail patterns.
- Anomaly types and their underlying mechanisms.

For each proposed rule, we will document its scope, supporting
evidence, exceptions, and limitations.

The organiser confirms that feature groups are **overlapping business topics**
chosen by the team. A column can appear on multiple dashboards/slides for its
structure, meaning or relationships. The analysis ledger combines anomalies in
one of nine groups; the submitted dashboards and slides split Scams and Payment
errors into ten groups. Both are our data-model/presentation choices. See
[organiser clarifications](ORGANISER_CLARIFICATIONS.md).

## Competition Deliverables

**Submitted on 19 November 2026, before the 11:59 PM deadline**, through the organisers' form:

| File | Content | Repository copy | SHA-256 (first 16 characters) |
|---|---|---|---|
| `PEARSEN_slides.pdf` | 19 slides: headline, hypotheses, method, data preparation, one slide per feature group (10), rebuild check, limits, conclusion, tools and references | [`slides/v4/out/UMDAC_2026_PEARSEN_slides.pdf`](slides/v4/out/UMDAC_2026_PEARSEN_slides.pdf) | c6c74d2d717dbf22 |
| `PEARSEN_dashboard.pdf` | 11 dashboard pages, one feature group each (Amounts on two pages), each with the business rule and three charts against a baseline or rival | [`dashboard/v4/out/UMDAC_2026_PEARSEN_dashboards.pdf`](dashboard/v4/out/UMDAC_2026_PEARSEN_dashboards.pdf) | 2d9e95b93b2e1f17 |

Both files are the build of commit `374400a`; their full fingerprints are in
[`outputs/generation_v10/verification.json`](outputs/generation_v10/verification.json).
The editable `.pptx` is next to the slides PDF. See [dashboard/v4/README.md](dashboard/v4/README.md) and [slides/v4/README.md](slides/v4/README.md).

## Final Round

Team PEARSEN is one of the 10 finalist teams in the Swift case (announced on 28 November 2026). Dates and
rules below are from the Datathon 2026 Official Handbook (copy received on 28 November 2026; section numbers in
brackets). The handbook itself is not stored in this repository.

### Final-round deliverables

| Deliverable | File | State on 3 December 2026 |
|---|---|---|
| Generator ZIP | [`submission/PEARSEN_generator.zip`](submission/README.md) | s21, the third and final upload, scored **96.05** on the leaderboard on 3 December 2026 (second upload, s15: 95.94; first scored upload: 95.83). SHA-256 beginning `c11f11ed`, 4,950,690 of 5,000,000 bytes. Scores on our own scale, seeds 2026, 7 and 42: 93.93, 93.91, 93.89 (s20: 93.92, 93.90, 93.87; s15: 93.87, 93.85, 93.83). [Results](reviews/final_generator_s21_20261203.md) · [Verification](outputs/final_round_20261203/s21/verification.json). |
| What the generator applies | [PACKAGE_RULE_MAP.md](PACKAGE_RULE_MAP.md) | Rebuilt from s21: 20 of 21 numbered rules act, one replaced; 53 of 62 final-round additions act. |
| Pitch: 10 minutes of talk, 5 minutes of questions | [Script by speaker](slides/v5/out/UMDAC_2026_PEARSEN_pitch_script.md), [slides](slides/v5/out/UMDAC_2026_PEARSEN_final_pitch.pdf) ([PowerPoint](slides/v5/out/UMDAC_2026_PEARSEN_final_pitch.pptx)), [copy without speaker notes](slides/v5/out/UMDAC_2026_PEARSEN_final_pitch_talk.pdf) | Cover, 16 numbered slides, thank-you slide, references. Rebuilt on s21 on 3 December 2026; every number is read from the records of s21 and the earlier packages ([sources by slide](slides/v5/README.md)). Submitted as `PEARSEN.pdf`. |
| Test cards and results | [bank network](reviews/final_generator_bank_network_results_20261201.md), [party text](reviews/final_generator_party_text_results_20261201.md), [package 2](reviews/final_generator_package_2_20261201.md), [package 3](reviews/final_generator_package_3_20261201.md), [package 4](reviews/final_generator_package_4_20261201.md) with its [card](reviews/final_generator_gap_closing_card_20261201.md), [package 5](reviews/final_generator_package_5_20261201.md), [package 6](reviews/final_generator_package_6_20261201.md) with its [card](reviews/final_generator_package_6_card_20261201.md), [package 7](reviews/final_generator_package_7_20261201.md) with its [card](reviews/final_generator_teammate_s5_card_20261201.md), [first scored upload](reviews/final_generator_s11_20261202.md), [second scored upload, s15](reviews/final_generator_s15_20261203.md), s16 ([card](reviews/final_generator_s16_card_20261203.md), [results](reviews/final_generator_s16_results_20261203.md)), s17 ([card](reviews/final_generator_s17_card_20261203.md), [results](reviews/final_generator_s17_results_20261203.md)), [s18](reviews/final_generator_s18_20261203.md), [s19](reviews/final_generator_s19_20261203.md), [s20](reviews/final_generator_s20_20261203.md), [s21](reviews/final_generator_s21_20261203.md) | Each change tested on seeds 2026, 7 and 42 before it was kept. |
| How to rebuild | [GENERATION.md](GENERATION.md) | Early build chain and fit scripts. See the [submission README](submission/README.md#rebuild) for the s21 package. |

The preliminary-round PDFs are listed under [Competition Deliverables](#competition-deliverables).

| Date | Event |
|---|---|
| Saturday 28 November 2026 | Finalist announcement and online finalist briefing (2.3.4, 2.4.2) |
| Monday 30 November 2026 | Workshop 2, online, to prepare the finalists (2.2.2). The schedule table gives Tuesday; 30 November 2026 is a Monday |
| Friday 4 December 2026 | Final Round and Closing Ceremony: a physical, closed-door 15-minute pitch to the judging panel in Dewan Kuliah 1 (DK1) and The Cube, Faculty of Computer Science and Information Technology, Universiti Malaya (2.4.3; FAQ 6, 7, 13). Winners are announced at the Closing Ceremony (section 4) |

- **Deliverables.** Swift’s final-round case study and the finalists’ briefing specify a Python generator ZIP
  (5 MB uncompressed including reference data) and a 15-minute pitch with no slide limit. The generator
  must produce one million rows in 60 minutes or less. The finalists' briefing statement sets the upload deadline
  at 4 December 2026, 12 AM. At the second workshop (30 November 2026) the organisers had spoken of about 3 a.m.
  Malaysian time; the written deadline is the one we follow. The talk is 10 minutes and questions take the other 5.
  The [generator and pitch work plan](reviews/final_generator_and_pitch_plan_20261130.md) covers packaging,
  similarity tests, the proposed routing experiment and the live presentation.
  See the [release and verification notes](reviews/final_generator_release_20261130.md) and
  the [pitch for presenting](slides/v5/out/UMDAC_2026_PEARSEN_final_pitch.pdf) (now 17 slides and two backup slides,
  with speaker notes in the PowerPoint file) and the [talk copy](slides/v5/out/UMDAC_2026_PEARSEN_final_pitch_talk.pdf)
  for handing over (no backup slides, no speaker notes).
  Scored on every column as written (70 features and 182 column pairs), the package of those notes is 0.4521
  from a Swift sample of the same size, where two Swift samples are 0.0294 apart: its bank codes, account
  prefix and party text did not follow the file. The [aligned package](reviews/final_generator_alignment_results_20261130.md)
  is at 0.1043 on three seeds, with no record equal to a Swift record and 43 seconds in the judging image. Since
  30 November 2026 it is the team's submission package, [`submission/PEARSEN_generator.zip`](submission/README.md)
  (s21, SHA-256 beginning `c11f11ed`, since 3 December 2026).
  Its `main.py`
  answers to `python main.py`, `main.__main__()` and `main.main()` with the same output. On 1 December the
  [targeted changes](reviews/final_generator_targeted_changes_results_20261201.md) added the IBAN body, one
  account format per bank, zero-padded account digits, the bank count by one probability, middle banks by how busy
  they are, and the Covered share by first bank: 0.0943 on the 70 features (three seeds), Theil's U mean gap 0.0028.
  [Package 2](reviews/final_generator_package_2_20261201.md) stores every bank pair with two or more payments
  with its number of payments, draws the pairs with one payment by rule, cuts long lines of party text as the
  file does and writes a party that is one code as its own bank code: 0.0726 to 0.0734 on the 70 features,
  Theil's U mean gap 0.0016 to 0.0020, 44.8 seconds in the judging image, no record equal to a Swift record.
  [Package 3](reviews/final_generator_package_3_20261201.md) adds four changes from the team (short durations by
  number of banks, sender business name lengths, reuse of sender accounts, fitted numbers for regular receivers):
  0.0689 to 0.0696 on the 70 features, 45 seconds in the judging image, no record equal to a Swift record.
  [Package 4](reviews/final_generator_package_4_20261201.md) writes short account formats as the file does, fits
  the reuse of sender and receiver accounts on the seven account checks, keeps 4,000 text layouts per party type
  with business-name lengths from the file, repeats hidden route parts, and draws a customer's bank that is missing
  from the route on its own (in the file 95% of those banks are abroad while the currency follows the first bank):
  0.0567 to 0.0584 on the 70 features, Theil's U mean gap 0.0012 to 0.0013, 47 seconds in the judging image, no
  record equal to a Swift record.
  [Package 5](reviews/final_generator_package_5_20261201.md) drew romance victims by country and fitted the hour
  by the first bank's country (not pushed as a package). [Package 6](reviews/final_generator_package_6_20261201.md)
  takes a teammate's model built on package 4: receivers and senders drawn by bank and customer type, account
  numbers in the range of the bank's country and a third detail line in the party text. It spells names with
  Unidecode, as the Swift file does (IAROSLAV 836 times in the file, YAROSLAV never): 93.38 to 93.40 on our scale,
  Theil's U mean gap 0.0011 to 0.0013, 49 seconds in the judging image, no record equal to a Swift record.
  [Package 7](reviews/final_generator_package_7_20261201.md) takes the teammate's next model (s5): the day by the
  weekday profile of the first bank's country, romance victims by country, a bank's second account format never on
  its first account, cents, rates and durations fitted again, and post codes, street words and free words by country:
  93.49 to 93.51 on our scale, Theil's U mean gap 0.0011 to 0.0012, 52 seconds in the judging image, no record equal
  to a Swift record.
  After package 7: the [first scored upload](reviews/final_generator_s11_20261202.md) of 2 December scored 95.83
  on the leaderboard (five earlier uploads had crashed because the entry point wrote a temporary file; the scoring
  sandbox allows only `output.csv`). [s15](reviews/final_generator_s15_20261203.md), the second scored upload, has
  accounts that both send and receive, coupled by rank, sender text by account rank and one exchange rate per
  currency and day: 95.94. [s18](reviews/final_generator_s18_20261203.md) adds the text shapes of the busiest
  senders, rounded USD amounts, receivers' countries, a receiver swap that matches payments back, and one-payment
  bank pairs that close triangles. [s19](reviews/final_generator_s19_20261203.md) writes text lengths exactly and
  reads July's exchange rates from July. [s20](reviews/final_generator_s20_20261203.md) writes company keywords at
  their fitted length: 93.92, 93.90 and 93.87 on our scale.
  The [plan for the next update](reviews/final_generator_next_update_plan_20261201.md) ranks what is left; a
  [check of the six digits that end an IBAN](reviews/account_six_digit_numbers_check_20261201.md) found that the
  file does not spread them evenly. The model inside the ZIP holds the Swift
  bank list, so this repository stays private. That package also runs the duration calibration and the amount
  refinement of the first round, which the 5 MB model had skipped
  ([results](reviews/final_generator_refinement_block_results_20261130.md)): 0.1027 on three seeds.
  [PACKAGE_RULE_MAP.md](PACKAGE_RULE_MAP.md) lists what each of the 13 generator steps applies in the package and
  which first-round tables did not fit in 5 MB.
- **Data.** Only the organisers' dataset may be used for the analysis; no external primary dataset (3.2).
  External reference statistics from credible sources, such as research papers, government reports and
  industry publications, may be used to calibrate, justify and scale the analysis (3.3). In this repository
  outside sources only explain or read a finding: the time-zone comparison of T7 uses the IANA time zone
  database as such a reference, and nothing is fitted on it.
- **Citations.** References in APA format, with the URL of any web-searched content in the citation (3.4).
- **Own work.** Work must be created by the registered team members during the Datathon period; pre-existing
  code, models or analysis must be cited and used under their licences (2.5.1).

The final-round work started on the `final-round` branch and was merged into `main` on 28 November 2026; the
branch is kept. Drafts for the final round: [slides/v5](slides/v5/README.md) and [dashboard/v5](dashboard/v5/README.md),
which change only the sentences the final-round tests made out of date. Queued work on weak explanations and partly
explained findings: [reviews/final_round_queue_20261128.md](reviews/final_round_queue_20261128.md). The tag `preliminary-submission` marks commit `374400a`, the build of the two submitted PDFs.
Queue results of 29 November (cards written first; results in [reviews/final_round_results_20261128.md](reviews/final_round_results_20261128.md)):
no bank holidays in the file (H1); the share of payments in another currency rises with the number of banks, 6.0% with two
to 11.9% with five or more (P1, passed); information known before a new pair's first payment ranks Covered pairs better but
finds no exact rule (P2, not passed); account replacement victims with an ordinary payment look drawn in proportion to their
payments, but with every labelled payment the business result fails narrowly, and CEO victims are not explained (P4). The generator receiver repair (P5) raises a bank's busiest receiver from 10.1% to 12.4% of its July
payments (file 17.0%) but makes four receiver-country comparisons worse by up to 0.45 points, so it is not adopted.
A second version (P5b) gives 12.2% and worsens those comparisons by up to 1.09 points. The receiver-history version gives 14.9% to 15.0% and worsens them by up to 2.04 points. Reviews of `bb46dde` and `a0171ca` corrected 14 points in version 5. [Audit](reviews/final_round_audit_20261129.md)
Generator version 10 stays the reference (table below).

The [recovery follow-up](reviews/recovery_followup_20261129.md) estimates 95,956 new July bank pairs and
634,147 new bank–receiver links from earlier frequencies at July's volume. The file has 95,890 and 633,762.
The [15-slide pitch](slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf) gives the main tests and their limits.

## Remaining Gaps to Close

### Generator: what the package does not yet match

The uploaded package is s21: 93.93, 93.91 and 93.89 on our scale on seeds 2026, 7 and 42, and 96.05 on the leaderboard. The figures of this section were measured on s20, the package before it; s21 closes the IBAN check digits and brings the account network closer, and the other gaps stand ([s21 review](reviews/final_generator_s21_20261203.md)).

On our 100-point scale s20 stands at 93.92 (seeds 2026, 7 and 42: 93.92, 93.90, 93.87). Two samples of the Swift
file compared with each other score 94.32, so 0.40 points are still open on seed 2026. Earlier packages on seed 2026:
the second scored upload (s15) 93.87, the first scored upload 93.81, package 7 93.51, package 4 93.0 and package 2
91.8. The scale is ours: 70 Jensen-Shannon checks on one million payments, weighted 65% features, 20% graph and 15%
text. The leaderboard weights its three groups 64%, 20% and 16%; its own list of checks is not published, so its
scores differ from these.

| Area | Points still open | What is behind it |
|---|---:|---|
| Whole routes and route steps | 0.18 | The full route (BIC8_PATH) 0.735 against 0.703 for two Swift samples, the single steps 0.503 against 0.482, the pair of end banks 0.490 against 0.480. A table of three-bank routes does not fit in 5 MB. The middle bank is a stored partner of either end bank for 88% of three-bank payments, in the file and in the package |
| Sender text | 0.09 | Characters 0.040 against 0.008, digits 0.030 against 0.004, uppercase letters 0.032 against 0.006 |
| Receiver text | 0.05 | Uppercase letters of the tokens 0.023 against 0.003 |
| Ordinary fields | 0.03 | 14 checks; the cents of the amounts 0.0095 against 0.0060 |
| Accounts (graph) | 0.03 | Payments per sender account 0.010 against 0.003: about 5% too many accounts with 4 to 7 payments |
| Account text | 0.00 | At the floor |
| Total | 0.40 | Seed 2026: 94.32 minus 93.92 |

18 of the 70 checks are at or under the floor and 38 are within twice the floor.

Not part of those points:

- **Theil's U** (how far one column predicts another): mean gap 0.00085 over 182 pairs, two Swift samples 0.00041;
  22 pairs are over three times the floor. The largest is the anomaly type given the sending bank (0.036; two Swift
  samples 0.006): a generated million keeps scam series whole (184 romance payments from 38 victims), while a tenth of
  the file splits them (246 payments from 200 victims).
- **Keyword values in the party text** (measured on 3 December 2026). Counting every token with its value, such as a
  city with its country and length, s20 is 0.070 (sender) and 0.086 (receiver) from a Swift sample; two Swift samples
  are 0.019 and 0.018 apart. Token types and their order are near the floor (0.003 to 0.015). City length by country
  is 35% of the sender gap and 57% of the receiver gap; post-code length by country is 25% of the sender gap. One
  cause is found: Faker's list of Indian cities has no name of 14 to 21 characters, so cities of 14 to 17 characters
  are written with 13 (cities of 13 characters are 0.003% of receiver tokens in the file and 0.074% in s20).
- **IBAN check digits (closed in s21).** In the file the two check digits of an IBAN equal its last six digits modulo 97,
  in all 10,847,666 IBAN places. s20 drew them evenly from 00 to 96 (0.64% of its sender IBAN places agreed); s21 writes
  them from the serial, one number per account, and all 1,085,343 IBAN places of its seed 2026 output agree.
- **A sender's reference line** is on every payment of a sender or on none in the file. The package has it come and
  go; the fix is built and switched off because the digits of the sender text moved away
  ([s20 review](reviews/final_generator_s20_20261203.md)).
- **Account network.** 526,805 triangles against 588,227 and 590,957 in two tenths of the file.

**Leaderboard against our scale.** First scored upload 95.83 (features 97.5, graph 87.7, text 99.2); second 95.94
(97.5, 88.2, 99.2); first place on 3 December 2026, 6:10 PM: 96.51 (97.9, 89.5, 99.9). On our scale the gain between
the two uploads was in text (98.01 to 98.48); on the leaderboard it was in graph, and it came from the accounts that
both send and receive (212 in the first upload, 77,614 in the second, 75,397 in a Swift sample), which our ten graph
checks do not measure. Our total rejects changes that make a check worse; it does not predict the leaderboard score.

Third upload, s21: 96.05; its three group scores are not recorded here.

Records: [s21](outputs/final_round_20261203/s21/), [review](reviews/final_generator_s21_20261203.md); [s20](outputs/final_round_20261203/s20/), [review](reviews/final_generator_s20_20261203.md).

### Analysis: what the final-round work answered, and what is still open

State on 3 December 2026 of the gaps listed on 28 November (the list itself follows as a record). Building the
generator tested the rules again: a generator that follows a wrong rule shows it at once.

| # | Gap | State on 3 December 2026 |
|---|---|---|
| 1 | Who pays whom | Largely answered and built. Receivers are drawn by bank and customer type; a bank's busiest receiver takes 18.1% of its payments in a Swift sample and 18.1% in the package. 253,120 of the file's 391,132 sender accounts (64.7%) also receive, almost always at the same bank (99.9%), and their ranks by payments sent and by payments received correlate at 0.71 (package 0.70). Payments back are 0.83% of account pairs (package 0.82%). A sender returns to an earlier payee for 8.3% of payments in a sample (package 8.2%) |
| 2 | Covered routes on new bank pairs | Partly. The pair of end banks fixes the payment type (R003), and new pairs are not a July event: in a Swift sample of one million, 21.8% of July payments are on pairs without an earlier payment, in the package 22.0%. Which new pair is Covered is still open; the package uses the Covered share of the first bank |
| 3 | Weekly volume targets | Replaced. Round weekly totals do not say on which day a payment falls, so the package uses the file's daily volumes. R022 is the one numbered rule that does not act in the package |
| 4 | Scam victims | Partly. Romance victims follow bank volume (their numbers by bank correlate with the banks' volume at 0.98 for India and 0.96 for China) and 94.7% pay in their home currency. Account replacement scams fall on senders in proportion to their payments (T4). A scam series opens at an amount of its own. Still open: who becomes a CEO-scam victim |
| 5 | Amounts | Partly. One rate per currency and day holds: 21.3% of EUR payments above 1,000 share their exact amount with another payment of the same day, 0.85% with one of the next day. Whole USD amounts are rounded to tens and hundreds at rates that depend on their size. Still open: which payment is round. The scatter of the amounts (61.7% of the variation in log amounts) is drawn at random |
| 6 | Currency | Answered on 28 November (T6) |
| 7 | Time | Answered on 28 November (T7). In the package the weekday follows the first bank's country |
| 8 | Duration | Stated limit: each bank adds its own time, and why a bank is slow is not in the file |
| 9 | Recalls | Stated limit: the file records no reason or outcome |
| 11 | Deliverables | Done: the [pitch](slides/v5/out/UMDAC_2026_PEARSEN_final_pitch.pdf) and its [script](slides/v5/out/UMDAC_2026_PEARSEN_pitch_script.md) |

Found during the final round and not in the list of 28 November:

- **Text is cut every 35 characters** in 84% of the party texts; only numbered lines use 33 (R010 revised).
- **One main account format per bank.** 94.6% of the 8,686 banks use a single format, and 99.6% of account places
  are in the bank's main format.
- **A route adds a further bank with one probability**, 0.368, which gives the file's share of every route length
  to within a tenth of a percentage point.
- **IBAN check digits** equal the last six digits modulo 97 (found on 3 December; not yet in the package).
- **A sender's reference line** is on all of a sender's payments or on none (found, built, switched off).
- **Company keywords** are up to 29 characters long; the package wrote at most 18 before s20.

Sources: [`final_facts.json`](outputs/final_round_20261203/s20/final_facts.json),
[`receivers.json`](outputs/final_round_20261203/s20/receivers.json),
[`route_and_formats.json`](outputs/final_round_20261203/s20/route_and_formats.json),
[`new_pairs_by_route_length.json`](outputs/final_round_20261203/s20/new_pairs_by_route_length.json),
[PACKAGE_RULE_MAP.md](PACKAGE_RULE_MAP.md) and the [sources by slide](slides/v5/README.md).

### Analysis gaps as listed on 28 November 2026 (record)


What the submitted analysis does not yet explain. The table gives the final-round decision for each gap
(proposed on 28 November 2026; owners are not assigned yet). A test is listed only for what the rule notebooks
have not already tested. The list under it gives the measured state of each
gap and the tests already run.

The first two gaps were followed up on 19 November, after the PDFs were final, so these results are not in the
submission: [open gaps follow-up](reviews/open_gaps_follow_up_20261119.md),
[control tests](reviews/reconstruction_control_tests_20261119.md) and
[banking hypothesis tests](reviews/banking_hypothesis_tests_20261119.md), with their scripts in
[`scripts/open_gaps_20261119/`](scripts/open_gaps_20261119/) and aggregate results in
[`outputs/open_gaps_20261119/`](outputs/open_gaps_20261119/).

Every new test is written down before it runs (the rule, what it predicts and the pass mark). It is found on
the payments before June, confirmed on June and reported on July last. Each gap ends as a new rule, a rejected
hypothesis or a stated limit. A real-world rule counts only when it predicts something the file then shows.

| # | Gap | Decision | Next test | Pass mark | Owner | Result |
|---|---|---|---|---|---|---|
| 1 | Who pays whom | Full work | Account-network patterns. Fit on earlier payments, then simulate the later month, with four ways of drawing the receiver at the beneficiary's bank: evenly; in proportion to earlier payments received; by a fixed hidden popularity of each account; from each sender's own payee pool plus a share of new payees. Measure how new accounts appear (how often, at which banks). | The simulated July is within one percentage point of the file on the repeat-payee share (21.49%), the new-account share (20.94%), the match at the last visible bank (16.22%) and the shares of sender country against receiver country. | Eugene | T1: none of the three ways passes. An even draw is ruled out (0.2% against 17.0% for a bank's busiest receiver). A bank's busy accounts keep their share (0.97 times the earlier share). Senders return to their own payees more than popularity gives (21.3% against 11.6% in July). The sender's country matters beyond the bank (11.9 points against 2.0 by chance). Stated limit. Generator change V11 tested and rejected (the bank's busiest receiver gets 10.7% against 17.0% in the file). |
| 2 | Covered routes on new bank pairs | Full work | (a) Direct link: before the test month, did the two end banks ever pay each other on a two-bank route? Compare the Covered share with and without one. (b) One Covered tendency for each sending bank and each receiving bank, fitted on known pairs; expected against observed Covered counts on new pairs, in ten groups ordered by score. | (a) The difference is larger than in 999 shuffles inside each country pair. (b) Observed counts lie within the expected range in all ten groups. Fallback: the simple ranking (205 of the top 959). | Eugene | T2a rejected: pairs with a direct link are Covered more often (2.46% against 1.72% in July; R003 had counted the July clue). T2b not passed: 1 and 2 of 10 groups inside the range (5 and 9 on the logit scale). Only the start bank's own Covered share tells anything. Stated limit. |
| 3 | Weekly volume targets | Stated limit | None | None | None | No order found |
| 4 | Scam victims | Quick test | Account replacement scams: does the payment carry the name of a payee the sender paid before, with a different account? Are victims drawn in proportion to their activity? | The name match holds for nearly all labelled payments in June and in July, and is rare among unlabelled payments. | Eugene | T4: name rule rejected. Names are written again for every payment (0.44% of receiver accounts keep one text; R012 had found that the text changes); 0 of 649 scam payments go to an account paid before. New: these scams fall on senders in proportion to their payments (victims' median 20 earlier payments; 23 for a random payment's sender; 1 for a random account). |
| 5 | Amounts | Small check | Only the untested part: an own amount level for each pair of sender and receiver, on payments to an earlier payee. The levels of the sender's bank and the sender's account are already tested (R006). | On these payments, the July variation explained rises from 38.3% by at least 5 percentage points; otherwise a stated limit. | Eugene | T5 rejected: the pair's earlier level and the payment's distance from its expected amount have correlation 0.003 (June) and -0.001 (July). Stated limit. |
| 6 | Currency | Small check | Only the untested part: compare the 80.7% of other-currency payments that pass a bank of that currency's country (R021) with the share when routes are shuffled among payments of the same sender country. Which currency is used is already answered (R018). | The share is clearly above the shuffled share in June and in July; only then test whether the route tells which payments get another currency. | Eugene | T6 passed: 80.7% against 34.7% by chance in June, 80.8% against 34.7% in July. 57.7% take the currency of the last bank's country. |
| 7 | Time | Small check | From the country profiles of R013: list each country's hour shift and its two quietest days, and check whether the shift accounts for the 19 countries. Real time zones stay a stated limit. | The same shift and the same two days in May, June and July. | Eugene | T7 passed: 102 of 102 countries keep their shift and their two quietest days. The shifts equal January time zones for 100 of 102 countries (June time zones: 50). |
| 8 | Duration | Quick test | At the slowest banks: do durations bunch at regular values, and does the error grow with the bank's time? The hour of the day is already rejected (R015). | The same bunching in May, June and July, and none at fast banks. | Eugene | T8 rejected: no bunching at slow pairs (0.95 to 0.97 and 1.00 times chance). Half of the payments on a known pair are within 4 seconds of its earlier median time, as R015 describes. |
| 9 | Recalls | Stated limit | None | None | None | The file records no reason or outcome |
| 10 | Validation | Rule for every new test | Written down first; found before June, confirmed on June, July last. | None | None | Applies to gaps 1, 2 and 4 to 8 |
| 11 | Deliverables | After the briefing | Explanation and source fixes; fewer words per page; the two lone words; the Tableau layout. | None | Not assigned | Replaced by the final-round pitch (see the table above) |

Results of 28 November 2026: [reviews/final_round_results_20261128.md](reviews/final_round_results_20261128.md).
The cards, written before the tests: [reviews/final_round_test_cards_20261128.md](reviews/final_round_test_cards_20261128.md).
Scripts and aggregate results: [scripts/final_round_20261128/](scripts/final_round_20261128/) and
[outputs/final_round_20261128/](outputs/final_round_20261128/).

Two files drawn from the same rules also differ. On the two comparisons reported as the largest gaps of
version 10, chance alone gives 2.58 and 2.30 points, against 2.99 and 2.66 for version 10; 15 of the 44
comparisons are within chance. What version 10 misses is elsewhere: a bank's busiest receiver gets 17.0% of
its July payments in the file and 10.2% in version 10. One cause is found: 18.3% of receiver addresses show
no country, the calibration database fills them with the bank's country, and version 10 gives those payments
accounts of their own. Generator changes V11 and P5 (the receiver repair, 12.4%) were tested and not adopted;
version 10 stays the reference.

### Measured state and tests already run

1. **Who pays whom (payee choice).** Of 2,847,043 unlabelled July payments from senders seen before July,
   611,970 (21.49%) went to a payee already in that sender's history, and 20.94% went to a payee never seen
   before in either role. The sender's most frequent payee is right 2.65% of the time and the sending bank's
   2.94%. Weekly or monthly payment cadence (1.37%), payees shared by similar senders (0.90%) and splitting by
   sender type (43.40% against 43.61%) add nothing. Given the route's last visible bank, a ten-name list holds
   the payee 39.74% of the time, or 43.61% with the sender's history, but that uses the route, which comes after
   the payee is chosen. The rebuild's two largest comparisons are here: July sender country against receiver
   country (2.99 points) and against receiver-bank country (2.66 points). Two files drawn from the same rules
   differ by 2.58 and 2.30 points on these comparisons, so about 0.4 points of each is a real difference.
2. **Covered routes on new bank pairs.** 1,979 of 95,890 new July pairs (2.06%) are Covered. Copying the reverse
   route gets 2 of 182 right. Ranking new pairs by the earlier Covered rates of their two banks and their country
   pair puts 205 Covered pairs in the top 959 (21.4%, about 10 times the base rate); a boosted ranking reaches 270
   (28.2%) but finds only 13.6% of them. With Covered labels shuffled inside each country pair, the same shortlist
   averages 74 Covered pairs (highest of 999 shuffles: 106), so the signal comes from the banks. Earlier
   same-currency paths add nothing (265 against 270); pairs with a common intermediary are Covered less often
   (1.90% against 2.86% in July). The exact rule is still open.
3. **Weekly volume targets.** Each week lies within 0.19% of a round total in July, but which total a week gets
   follows no order we found.
4. **Scam victims.** The receiver list finds 57.2% of July scam payments and 72.7% of its flags carry no scam
   label. How victims are chosen is unknown; CEO and account replacement scams have no mark besides the receiver.
   Already tested: the receiver side (R019) and the sender types (R014). Not tested: the sender side, that is,
   who becomes a victim.
5. **Amounts.** 61.7% of the variation in log amounts is unexplained, and nothing we tested tells which payment
   is chosen round.
   Already tested (R006): the route, the payment type, the weekday, the hour, the receiver's country and the
   currency explain none of it; the sender's bank raises the July share explained from 35.2% to 38.3%; beyond
   its bank, the sender's account adds nothing (the remaining scatter grows by 0.5%). Not tested: a level for
   each pair of sender and receiver.
6. **Currency.** Why 6.6% of payments use a currency other than the first bank's home currency.
   Already tested: the other payments are mostly in euro (3.7% of payments) or US dollars (1.7%); the receiver
   country's home currency matches only 18.9% of payments; each country has its own stable share of other
   currencies, from 1.7% to 27.1% (R018). 80.7% of other-currency payments before July, and 80.8% in July, pass
   a bank of that currency's country, with no comparison against chance (R021). Not known: which payments of a
   country get another currency.
7. **Time.** The hour shifts are worked out from the payments, not checked against time zones; for 19 of 97
   countries, 12:00 to 18:00 is not the busier window.
   Already tested (R013): each sender country's own weekly profile improves all 97 country groups, and one
   whole-hour shift for each country reproduces the July hours almost as well (2.815 against 2.713 percentage
   points). Not done: a list, country by country, of the shift and the two quietest days. Real time zones
   would need outside data.
8. **Duration.** Bank times are estimated, not measured; 16.1% of July payments are more than 30 seconds off,
   and why a bank is slow is not in the file.
   Already tested (R015): the position of a bank on the route does not matter; a currency conversion or the
   hour of the day each explains less than 0.1%; a missing customer bank adds no time. Not tested: whether
   durations at slow banks bunch at regular values.
9. **Recalls.** The 317 customer recall requests record no reason or outcome; the file cannot answer this.
10. **Validation.** July was seen while the rules were found, so the July results show stability, not a blind
    test. A period not seen during discovery would be the stronger test.
11. **Existing presentation materials.** The [15-slide pitch](slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf)
    uses one main chart per feature slide. The full deck and dashboard PDFs contain the detailed evidence.
    [Tableau V6](tableau/workbook_v6/README.md) packages the lookup and audit with both aggregate CSVs.

## Current Status

The analysis of the preliminary round is complete; the submitted files are listed above. The final-round
generator, pitch and open gaps are under [Final Round](#final-round) and
[Remaining Gaps to Close](#remaining-gaps-to-close). The bullets below describe the preliminary round.

- **Data checks.** `read_data.ipynb` checks structure, blank values, numbers, timestamps, categories,
  surrounding spaces and the agreement between route gaps and the continuity flag on all 10,000,000
  records. No cleaning was needed and the original data was not modified.
- **Rules.** 21 rules (R001 to R020 and R022) in ten feature groups, each studied in its own notebook
  (table below). [BUSINESS_RULE_MAP.md](BUSINESS_RULE_MAP.md) lists every rule, its group, its dashboard
  page and slide, and the step of the generator that uses it, with the results of the final-round tests
  of 28 November. Those tests change eight statements; [business_rule_map/FINAL_ROUND_CHANGES.md](business_rule_map/FINAL_ROUND_CHANGES.md)
  sets each beside the one submitted on 19 November, and each changed notebook ends with a dated
  "Final-round check" section.
- **Reconstruction.** `final_rules_rebuild.ipynb` re-creates every feature group from its rules and scores
  it on July; `amounts_rebuild_test.ipynb` does the same for the amount rules. Both use
  `notebook_support.py`. See [RECONSTRUCTION.md](RECONSTRUCTION.md).
- **Generator.** The final-round package is s21 (see [Final Round](#final-round)). Version 10 is the standalone
  generator of the preliminary round (761 MB): it writes all 21 columns from a model fitted
  on the payments before July, with NumPy draws and Faker placeholder names and addresses. Three files of
  10,000,000 payments (seeds 2026, 7 and 42) pass all 26 structural checks, and 39 of 44 distribution
  comparisons stay below one point in every run (slide 15). For the two largest comparisons, chance alone
  gives 2.58 and 2.30 of the 2.99 and 2.66 points (final-round checks in [GENERATION.md](GENERATION.md)).
  Evidence: `outputs/generation_v10/`; method and
  the earlier versions 1 to 9: [GENERATION.md](GENERATION.md) and `standalone_regeneration.ipynb`. Generated
  rows and fitted models stay local. Party types and anomaly labels are separate axes; unlabelled payments
  are not certified normal.
- **Audits.** The latest notebook check (19 November) covers all 27 notebooks: six ran again in fresh
  kernels (R003, R007, R019, R021, R022 and the standalone notebook), and the other 21 have the same source
  as their earlier successful run; see `outputs/generation_v10/verification.json`, the
  [19 November review](reviews/refutation_b0b0516_20261119.md) and the
  [V10 review](reviews/v10_20261119.md). Earlier records: [16 November rerun](reviews/local_rerun_20261116.md)
  (23 notebooks) and [18 November audit](reviews/notebook_audit_20261118.md) (26 notebooks). On 28 November,
  R003, R006, R012, R013, R014, R015, R018 and R021 gained a final section; its cell was run on its own in a
  fresh kernel, and the earlier cells are unchanged and were not run again.

## Notebooks

R001 to R020 are the original rule numbers used in the team's records. R021 is the later generator evidence check; R022 (weekly volume) was added on 19 November.

| Notebook | Rules | Feature group | What it shows |
|---|---|---|---|
| `read_data.ipynb` | – | All | Structure and quality checks on all records. |
| `R001_payment_amounts.ipynb` | R001 | Amounts | Payments between two businesses are the largest, payments between two individuals the smallest. |
| `R002_payment_duration.ipynb` | R002 | Duration | With more banks on the route, the typical duration is usually longer (a direction, with exceptions). |
| `R003_covered_or_indirect.ipynb` | R003 | Routing | With three or more banks, the first and the last bank together decide whether a payment is Covered or Indirect. |
| `R004_currency_conversions.ipynb` | R004 | Currency | The number of conversions is the number of times the route crosses from one currency zone into another. |
| `R005_sender_country_level.ipynb` | R005 | Amounts | Each sender country has its own typical amount; a business sender or receiver multiplies it by about 7.4. |
| `R006_random_remainder.ipynb` | R006 | Amounts | Around the expected amount, the real amounts are scattered in one bell curve on a logarithmic scale. |
| `R007_rate_of_the_day.ipynb` | R007 | Currency | Amounts are chosen in the currency of the payment and converted with one rate per currency and day. |
| `R008_round_numbers.ipynb` | R008 | Amounts | In the currency of the payment, many amounts have no cents or are round amounts. |
| `R009_R010_party_text_patterns.ipynb`, `R009_R010_format_followup.ipynb` | R009, R010 | Party details | `TOKENS` states the account pattern, the IBAN length and the city length of the party texts; a limit of 35 characters per line does not hold; structured names and addresses fit one cut after 33 characters. |
| `R011_route_gaps.ipynb` | R011 | Routing | The mark `...` in a route is not a bank; the flag is N exactly when a route has a mark. |
| `R012_account_profiles.ipynb` | R012 | Parties | An account keeps its customer type and its country when it appears again in the same role. |
| `R013_arrival_timing.ipynb` | R013 | Time | Weekdays are busier than weekends, and each sender country has its own busy hours. |
| `R014_anomaly_rules.ipynb` | R014 | Anomalies | Romance scams are sent by individuals and CEO scams by businesses; typing mistakes have the largest amounts. |
| `R015_duration_bank_times.ipynb` | R015 | Duration | A fitted time for each bank on the route explains the duration (and the trend of R002). |
| `R016_duplicate_and_romance_series.ipynb` | R016 | Anomalies | Duplicate payments and romance scams are groups of payments that can be found without the label once a group is complete. |
| `R017_missing_customer_bank.ipynb` | R017 | Institutions | In about 5% of payments the customer's own bank is missing from the route, at each end and by chance. |
| `R018_currency_of_first_bank.ipynb` | R018 | Currency | The currency is the home currency of the country of the first bank on the route (93.4% of payments). |
| `R019_scam_receiver_pool.ipynb` | R019 | Anomalies | The three scam types send their money to one shared pool of receiver accounts. |
| `R020_typing_mistakes_power_of_ten.ipynb` | R020 | Anomalies | A typing mistake moves the decimal point of an ordinary amount. |
| `R021_route_currency_and_account_checks.ipynb` | Follow-up to R003/R015/R018 and the Parties study | Routing, currency, accounts | Compares earlier and July visible-route currency matches and bank positions, and checks synthetic account-body prefixes against customer-bank country. |
| `R022_weekly_volume.ipynb` | R022 | Time | Each of the 13 weekly counts lies within 0.39% of a round target (500,000 to 1,200,000, a multiple of 50,000); the 13 targets add up to exactly 10,000,000, and the 8 largest sender countries (51.1% of payments) follow the same weekly level. The week boundary is chosen before July and checked on July. |
| `amounts_rebuild_test.ipynb` | R001, R005 to R008 | Amounts | Re-creates the July amounts from the amount rules. |
| `final_rules_rebuild.ipynb` | All | All | Re-creates every feature group from its rules, checks each on July, and lists what is not explained. |
| `standalone_regeneration.ipynb` | All, with explicit approximations | Full generated dataset | Reviews fresh 21-column populations, structural checks, joint-distribution gaps and unresolved account/text mechanisms. |

Charts are saved in `outputs/`, one folder per rule (`outputs/r001/` to
`outputs/r022/`), plus `outputs/final/` for the ten charts of the final notebook.

## Project Structure

```text
umdatathon2026/
├── README.md                      this file: deliverables, remaining gaps, status, setup
├── BUSINESS_RULE_MAP.md           every rule and how the rules link the feature groups
├── RECONSTRUCTION.md              how to re-run the reconstruction and what each output means
├── GENERATION.md                  the standalone generator (rebuild of the file from the rules)
├── GENERATOR_UPGRADE_PLAN.md      planned generator stages and their targets
├── FINDINGS_TO_GENERATION_PLAN.md how each finding maps to a generator step
├── ORGANISER_CLARIFICATIONS.md    answers from the organisers and the developer
├── requirements.txt               analysis environment
├── requirements-generator.txt     extra packages for the generator
├── requirements-lock.txt          pinned versions
├── requirements-deliverables.txt  packages to rebuild the submitted PDFs
│
├── read_data.ipynb                data quality checks on all 10,000,000 rows
├── R001_…ipynb to R022_…ipynb     one notebook per rule study (R009/R010 share two notebooks)
├── amounts_rebuild_test.ipynb     the amount rules R001 and R005 to R008 together
├── final_rules_rebuild.ipynb      every feature group re-created from its rules, one score each
├── rival_tests_and_column_sweep.ipynb   rival explanations and the 20-column coverage check
├── standalone_regeneration.ipynb  generator versions compared with the file
├── notebook_support.py            shared loader and helpers for the notebooks
│
├── synthetic_generator.py         the generator; the *_fidelity.py, *_refinements.py,
│   …                              three_bank_routes.py, two_bank_currency.py and
│                                  receiver_affiliations.py modules add its later steps
├── scripts/                       run, audit and report scripts (run_all_notebooks.py,
│                                  run_reconstruction.py, report_v*.py, audit_*.py, refute_*.py);
│                                  open_gaps_20261119/ holds the 19 Nov follow-up tests on the open gaps
├── tests/                         unit tests: python -m unittest discover -s tests
│
├── outputs/                       aggregate results only, no payment rows
│   ├── r001/ … r022/              per-rule tables and charts
│   ├── final/                     results of final_rules_rebuild.ipynb
│   ├── generation/ … generation_v10/   generator runs; generation_v10/verification.json
│   │                              holds the fingerprints of the submitted PDFs
│   └── refutation_*/, validation/, reviews_20261116/, open_gaps_20261119/   review evidence
│
├── dashboard/
│   ├── v4/                        the submitted dashboards: build_dashboards.py,
│   │                              pages.py, pages_more.py, layout_v4.py;
│   │                              out/UMDAC_2026_PEARSEN_dashboards.pdf
│   ├── layout.py                  page drawing and text-fit checks, used by v4
│   ├── amounts/, currency/, …     one data/ folder per feature group, read by v4
│   │                              (overview/data/ feeds the optional overview page)
│   └── by jinyang/                Jinyang's draft screenshots
│
├── slides/
│   └── v4/                        the submitted deck: slides.py, slides_more.py,
│                                  slide_kit.py; out/UMDAC_2026_PEARSEN_slides.pdf and .pptx
│
├── business_rule_map/             the rule map diagram (index.html, PNG, SVG) and its data
├── archive/                       earlier drafts: the 16–17 Nov dashboard pages and the
│                                  version 3 deck (see archive/README.md)
├── reviews/                       dated review notes; RULE_NUMBERS.md explains the
│                                  16 Nov renumbering
└── data/raw/                      the official dataset ZIP; not in Git (see Dataset Setup)
```

The submitted files are built from `dashboard/v4/` and `slides/v4/`. The slides import the dashboard
numbers, so build the dashboards first. The packaged Tableau workbook is in [`tableau/workbook_v6/`](tableau/workbook_v6/).
The source payment file and generated payment rows are kept locally.

## Dataset Setup

Each team member must obtain the official dataset separately.

Place the inner dataset ZIP at:

```text
data/raw/swift_umdac_datathon_2026_fictitious_payment_data.zip
```

This ZIP must contain a single CSV file. Do not use the outer archive
containing both competition documents and the dataset ZIP.

Raw data is excluded from Git through `.gitignore`.
Keep the original dataset unchanged.

The reconstruction notebooks also accept `DATATHON_DATA` pointing to the official
CSV or ZIP. Set `DATATHON_WORK_DIR` to a scratch drive if necessary. Their shared
loader fingerprints the source and verifies ZIP caches instead of silently using
an old temporary CSV. Start those notebooks at the repository root.

## Environment Setup

Open a terminal in the project directory.

### macOS / Linux

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the pinned dependencies (the reconstruction run is tested with Python 3.14.0rc2):

```bash
python -m pip install -r requirements.txt
```

### Windows PowerShell

Create a virtual environment:

```powershell
py -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Running the Project

### Jupyter Notebooks

Install JupyterLab in the project environment if it is not already available:

```bash
python -m pip install jupyterlab ipykernel
```

On Windows PowerShell, use `.\.venv\Scripts\python.exe` in place of `python`.

From the project folder, launch JupyterLab:

```bash
python -m jupyter lab
```

Alternatively, open the notebooks in VS Code with its Jupyter extension and
select the project's `.venv` Python environment as the kernel.

1. Open `read_data.ipynb` to inspect the full dataset.
2. Run each code cell in order with **Shift+Enter**, waiting for it to finish.
3. After running the setup cell in section 1, sections 4–5 can be run
   independently of the earlier blank-value scan.

The notebook reads every record in batches of 100,000. It reports:

- Total records, total columns, and blank counts and percentages.
- Numeric parsing failures, nonfinite values, negative values, and fractional counts.
- Numeric ranges and the timestamp range in UTC.
- Party types, continuity flags, routing categories, and anomaly labels.
- Surrounding spaces in the checked numeric and categorical fields.
- Disagreements between continuity flags and `...` in the route.

Zero currency conversions are valid and require no cleaning.
The organiser has clarified `CUSTOMER_RECALL`: the ordering customer requested
recall and reimbursement, without having to disclose a reason. The label alone
does not establish fraud, an input mistake or completed reimbursement. See
[the recorded clarification](ORGANISER_CLARIFICATIONS.md#customer_recall-is-a-customer-requested-recall).

The initial audit does not establish that every record is correct. Later rule
notebooks investigate duplicate groups and account/text consistency; their scopes
and exclusions are documented separately. Large values, repeated payments and
anomaly labels are retained. Source data is not modified.

The project now uses notebooks in place of the original Python script.
Summary outputs can be retained to document findings. Review outputs before
committing to avoid including raw record previews unintentionally.

### Building the submitted PDFs

```bash
cd dashboard/v4 && python build_dashboards.py      # 11 pages and their links -> out/UMDAC_2026_PEARSEN_dashboards.pdf
cd ../../slides/v4 && python slides_more.py       # 19 slides -> out/UMDAC_2026_PEARSEN_slides.pptx
cd out && soffice --headless --convert-to pdf UMDAC_2026_PEARSEN_slides.pptx
python ../../../dashboard/v4/link_urls.py UMDAC_2026_PEARSEN_slides.pdf   # run once: makes the web addresses clickable
```

Run with `FIT_REPORT=1` to list any text that does not fit its box. Install `requirements-deliverables.txt` first (ReportLab, pypdf and pdfplumber for the dashboards; python-pptx and Pillow for the slides) and LibreOffice for the slides PDF. Run `python -m unittest discover -s tests` before committing. Do not run `link_urls.py` on the dashboards: `build_dashboards.py` adds their links itself.

## Team Workflow

- Share code and documentation through this repository.
- Keep raw datasets on each team member's own computer.
- Use consistent project-relative paths.
- Check staged changes before committing.
- Document the evidence behind each finding.
- Distinguish observations, proposed rules, and economic interpretations.
- Review important findings with another team member.
- Do final-round work on the `final-round` branch; the tag `preliminary-submission` marks the submitted build.
