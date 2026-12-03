# Slides, version 5 (final round, drafts of 28 and 29 November 2026)

The full deck keeps the detailed evidence. The live pitch uses the same rule and chart data in a shorter layout.

| File | Slides | Contents |
|---|---|---|
| `out/UMDAC_2026_PEARSEN_final_pitch.pdf` (and `.pptx`) | 19 | Grand Finale talk on the s20 package, the third upload (leaderboard numbers are the second upload's, 95.94, until s20 is scored): opening, what building the generator changed in the preliminary rules, real banking practice, the test method, how it builds a payment, six rules (bank codes and accounts, party text with the busiest senders' shapes, routing, romance scams, senders and receivers with accounts shared between roles and receivers swapped for payments back, new bank pairs), the size limit, scores with the leaderboard, distance step by step, what directed each change, gaps left; references; two backup slides (rule map of the package, package checks). Speaker notes: a script of 9 minutes 25 seconds at 135 words a minute (10 minutes of talk, 5 of questions), with short answers for questions under each slide |
| `out/UMDAC_2026_PEARSEN_pitch_script.md` | | The same script on one page for the three speakers, with the speaker of each part, the answers for questions and the lines that change with the package; written by `python3 pitch_script.py` from the notes of the deck |
| `out/UMDAC_2026_PEARSEN_final_pitch_talk.pdf` (and `.pptx`) | 17 | The same talk without the two backup slides and without speaker notes |
| `out/UMDAC_2026_PEARSEN_slides_v5.pdf` (and `.pptx`) | 20 | All slides, one per feature group, with the implementation slide (18) |
| `out/UMDAC_2026_PEARSEN_slides_v5_15.pdf` (and `.pptx`) | 15 | One main chart per feature slide, with the rule, how it was tested and why it matters. Slides 11–13 give V10 validation, the recovery follow-up and the scam review workload. |
| `out/UMDAC_2026_PEARSEN_slides_v5_backup.pdf` (and `.pptx`) | 6 | Those five slides, numbered B1 to B5, for questions, and their references (B6) |
 Version 4 in `slides/v4/` is the
preliminary-round submission. Version 5 adds the final-round tests and a compact pitch.
The final-round brief gives teams 15 minutes to present their generator and sets no slide limit.
The [generator and pitch work plan](../../reviews/final_generator_and_pitch_plan_20261130.md) maps these drafts to the final talk.

| Slide | Change |
|---|---|
| 7 Routing | "Differs from reality": cover payments are typically used when the two banks cannot settle directly (Basel Committee, 2009), yet new pairs with an earlier two-bank route between the same banks are Covered more often (2.46% against 1.72%). "Limits": the start bank's earlier Covered share ranks new pairs (0.77% to 16.79%). The claim that the sending bank chooses the method for each payment is removed. |
| 9 Currency | "Limits": 80.8% of other-currency payments pass a bank of that currency's country, against 34.7% by chance. |
| 11 Time | "Differs from reality": Saudi Arabia's weekend is Friday and Saturday (Arab News, 2013); in the file every country is quiet on Saturday and Sunday. "Limits": the shifts match January time zones for 100 of 102 countries (IANA, 2026), so there is no summer time. |
| 13 Scams | "Our reading" cites the FDIC Office of Inspector General for mule accounts instead of UK Finance. "Limits": account replacement victims are active senders; how they are chosen is unknown. |
| 15 Rebuild | The two largest July gaps are set beside what chance alone gives (2.58 and 2.30); the clearest miss is the bank's busiest receiver (17.0% in the file, 10.1% in the rebuild). |
| 16 Limits | New pairs and scam victims: what the tests found. |
| 17 Conclusion | Next tests. |
| 18 Tools | The IANA time zone database was used only to read the hour shifts. |
| 19 References | Adds Arab News, the Basel Committee, the FDIC Office of Inspector General and IANA. Removes the references that no slide cites any more: Fedwire, FFIEC, PMPG 2026 and World Bank (the dashboards still cite Fedwire, PMPG 2026 and World Bank). |

## Build

```bash
cd slides/v5
for deck in 20 15 backup finale finale12; do python slides_more.py $deck; done   # finale12 writes the talk-only deck, out/UMDAC_2026_PEARSEN_final_pitch_talk.pptx
for f in out/UMDAC_2026_PEARSEN_slides_v5 out/UMDAC_2026_PEARSEN_slides_v5_15 out/UMDAC_2026_PEARSEN_slides_v5_backup out/UMDAC_2026_PEARSEN_final_pitch out/UMDAC_2026_PEARSEN_final_pitch_talk; do
  soffice --headless --convert-to pdf $f.pptx --outdir out
  python ../../dashboard/v5/link_urls.py $f.pdf
done
```

The build checks topic coverage across the 15-slide deck and backup and checks the rebuild and limits slide numbers.

The new numbers are read from `outputs/final_round_20261128/` by `dashboard/v5/final_round_numbers.py`, which checks each of
them; a changed result stops the build.
Slide 12 also reads the outputs of the [recovery follow-up](../../reviews/recovery_followup_20261129.md).
Slide 16 in the full deck gives the same count estimates and their scope. Both decks cite Good & Toulmin
(1956) as the source of the statistical method. Routing and Currency distinguish the conditional checks from the recovered rules.

## Changes on 29 November 2026 (Codex review and queue results)

- Slide 5: shares of July sender and receiver records. Slide 7: the comparison names an earlier two-bank route; "Our reading" names the saving of a standing arrangement; "Limits" gives the P2 ranking (area under the curve 0.83, start bank alone 0.78).
- Slide 10: "Differs from reality" compares the file's factor of 7.4 with US business and consumer cheques in 2021 (2.9 times; Board of Governors of the Federal Reserve System).
- Slide 11: Saudi banks work Sunday to Thursday (Saudi Central Bank rulebook) and the volume ignores Saudi and US bank holidays (test H1).
- Slides 13 and 16: account replacement victims are drawn in proportion to their payments (test P4); CEO victims are not explained. Slide 17: the next test is the receiver repair.
- Slide 19: Arab News replaced by the Saudi Central Bank; the Federal Reserve Payments Study added.

## Changes on 29 November 2026 (implementation slide and receiver repair)

- New slide 18 (slide 13 of the 15-slide deck), "Implementation and expected impact": the scam review list flags 2,622 July payments, 715 of them scam payments
  (27.3%; all payments 0.043%), 57.2% of July scam payments and USD 211.5 million of USD 353.7 million; the duplicate check, the expected
  duration and the consistency checks with their July results; three rollout steps with owners. Numbers from
  `outputs/final_round_20261128/impact_numbers.json` (`scripts/final_round_20261128/impact_numbers.py`, which first reproduces the Scams dashboard's counts).
- Slide 15 (rebuild): the receiver repair gives 12.4% for the busiest receiver (file 17.0%, version 10 10.1%) but four receiver-country
  gaps grow by up to 0.45 points, so it is not adopted. The romance box moves under the table.
- Slide 17 (conclusion): the next-test line is removed; the test has run.
- Slide 1 names the rebuild and limits slides by their number in each deck.
- Sentence audit of the three decks and the dashboards (29 November): slide 15 says "percentage points"; slide 16 "is not known"
  instead of a second "is unresolved"; slide 18 names the denominator of the dollar figure, says how the 147 duplicates are
  found, gives the duration result in the measure of slide 12 (83.9% within 30 seconds; number of banks alone 0.7%) and
  one payment in ten more than 250 seconds off, adds the baselines of the consistency checks (87.7% and 77.8%) and drops
  "provided" from the footer. Each deck lists only the works its own slides cite (20 slides: 17; 15 slides: 12; backup: 5 on B6).
  The dashboard header no longer repeats "fictitious" on every page.

## Changes on 29 November 2026 (Codex audit of a0171ca)

- Scams slide and slide 16 (20-slide deck): account replacement victims with an ordinary payment look drawn in proportion to their
  payments; with all 508 business victims the test fails narrowly (distance 0.0617 against 0.0603, `p4_victim_choice_all_victims.json`).
- Time slide: the Saudi rule names banks' remittance centres; "the volume ignores Saudi and US bank holidays" becomes "On the eight
  holiday dates tested, no country dips more than the others" (on 4 July US payments ran at 0.561 of nearby weeks, other countries 0.570).
- Rebuild slide: the two largest gaps are 0.41 and 0.36 "above the simulated average"; the simulation draws payments
  independently, so the difference is not a measure of model error.
- Party details slide: the 100% result names its scope, the 6,084,595 sender texts with one identified country.
- Implementation slide: the flags "cover" USD 211.5 million of July scam value; the workload cell adds the 1,907 flags that are not
  scams; rollout step 2 reviews flagged payments instead of holding them.
- Dashboard page 1 names the file once: 10,000,000 fictitious payments, 30 April to 31 July 2023.

## Final pitch of 1 December 2026 (submitted package)

`finale.py` builds 12 slides and two backup slides on the package in [`submission/`](../../submission/README.md)
(package 7, SHA-256 beginning `bd5a1bce`). Every number is read from a result file and the build stops if the files
disagree. Records of this package are in `outputs/final_round_20261201/package_7/`, with the same file names as the
records of package 3 listed below (`environments.json` adds the Unidecode check; `bank_network_fit.json` adds the
fitted receiver and sender structure, read on slide 7; the rows of the preliminary-round generator in
`format_checks.json` and `route_and_formats.json`, and `new_pairs_expected.json`, are carried over from package 4);
package 4 keeps its records in `outputs/final_round_20261201/package_4/`, package 3 in `outputs/final_round_20261201/package_3/`, the
first package of 1 December (`215e7f8f`) in `outputs/final_round_20261201/submitted/`, and earlier models and
packages theirs in `outputs/final_round_20261130/`.

| Slides | Numbers from |
|---|---|
| 3 Bank codes and accounts, 4 Party text | `package_3/format_checks.json` (`scripts/format_checks.py`, 300,000 records per file), `package_3/account_formats.json` (`scripts/account_layout_check.py`) and `package_3/route_and_formats.json` (`scripts/route_and_format_check.py`, the bank's main account format); slide 4 also `bank_network/party_text_rules_fit.json` (texts of one short code) and `package_3/text_lines.json` (lines per text, in the notes) |
| 5 Routing | `package_3/route_and_formats.json` (bank count, whole Swift file), `package_3/targeted.json` and `previous/targeted.json` (`scripts/score_targeted.py`: Theil's U of the bank count, middle places), `outputs/final_round_20261128/recovery_pair_occupancy.json` and `outputs/final/results_ledger.json` (payments on known bank pairs, no error), `package_3/bank_network_fit.json` (pairs with a payment on three or more banks, none with both types), `s20/final_facts.json` (`payment_type_pairs`: the 322,631 pairs with two or more such payments, counted on the whole file) |
| 7 Senders and receivers | `outputs/final_round_20261130/{v10,v12-exposure}-*.json` and `package_3/evaluator-*.json` (`scripts/evaluate_final_generator.py`, three seeds), `package_3/main-2026.json` for account counts, `package_3/bank_network_fit.json` for the shares of regular receivers and senders (package 6: the median share of the busiest receiver and the share of payments back to an earlier receiver) |
| 8 New bank pairs | `package_3/new_pairs_by_route_length.json` (`scripts/new_pairs_by_route_length.py`, three seeds; new pair: first and last bank with no payment before July, at any route length), `package_3/new_pairs_expected.json` (whole file: share observed, share expected if the day is independent of the pair) and `package_3/bank_network_fit.json` (stored pairs and pairs drawn by rule) |
| 9 Size limit | `package_3/model_budget.json` (`scripts/model_budget.py`), `package_3/bank_network_fit.json` (bytes of the packed pairs and of the tables they replace) and `package_3/evaluator-*.json`; sizes of the tables left out from `submitted/model_budget.json` |
| 1 Opening, 10 Scores, 11 What remains | `outputs/final_round_20261130/aligned/step0-packaged-clock-corrected-2026.json` and `package_3/main-*.json` (`scripts/score_like_leaderboard.py`); 10 also `package_3/verification.json` (the weighted score); 11 also `package_3/targeted.json` and `package_3/text_lines.json` |
| 14 Package checks (backup) | `package_3/verification.json` and `package_3/environments.json` |
| 6 Romance scams | as in the nine-slide pitch; version names and rule codes removed from the slides |

Sources: Swift's BIC page and IBAN Registry (Release 103) for the code layouts, and Deutsche Bank's payments
formatting guide (June 2022) for the MT103 customer fields. Speaker notes allocate 9 minutes 45 seconds, which leaves
about five minutes of the 15 for questions.
The scoring weights on slide 10 (65% feature distributions, 20% graph properties, 15% text) were given at the second workshop on 30 November 2026.

Changes against the pitch of 30 November: slide 3 shows the IBAN layout and the bank's main account format in the
package; slide 5 adds the bank count (two banks plus each further bank with probability 0.37) and middle banks by
how busy they are; slide 8 counts new pairs at every route length, where a Swift sample of one million payments sends
22% of July payments to a new pair on short and long routes alike, and the package 13.5% (the whole file: 5.1%, because
ten million payments have seen more pairs before July); slides 9 to 11 carry the numbers of this package.

Changes for package 3 (1 December 2026): the opening and slide 10 give the distance 0.07 (0.45 for the preliminary
generator cut to 5 MB) and slide 10 adds the weighted score, 92.3 against 94.3 for two Swift samples. Slide 2 draws
the rules of package 3 from the rule register. Slide 4 adds that a text of one short code is always the party's own
bank code. Slide 5 adds that no pair has both payment types in the whole file. Slide 7 covers senders as well: 75% of
a bank's payments go to regular receivers and 59% come from regular senders; it names the cost, 315,721 receiver
accounts against 414,240. Slide 8 is rewritten: the package stores the 571,656 pairs with two or more payments and
draws the others by rule, with no separate new-pair step, and reaches 21% of July payments on a new pair (Swift sample
22%); in the whole file 5.11% of July payments fall on a new pair and 5.08% are expected if the day does not depend on
the pair. Slide 9 explains the packed pair list (about 2.7 bytes a pair) and reports that the package uses 6,886
sending banks against 6,894. Slide 11 names the gaps of package 3: party text, receiver accounts and whole routes.

Changes for package 4 (1 December 2026): distance 0.06, "nearly eight times closer", score 93.0 against 94.3.
Slide 2 adds the missing customer bank drawn on its own, repeated hidden parts, short account formats as written and
piece lengths from the file. Slide 7 gives the fitted shares (68% of a bank's payments to regular receivers, 92% from
regular senders) and 347,204 receiver accounts. The routing notes add the customer bank that is missing from the
route. Slide 11 names the next steps: receivers by size of bank, address lengths by country, and the anomaly type
given the currency, now the largest Theil's U gap.

Figures that grow or shrink with the size of a file (new pairs, repeat payees, Theil's U given a bank, counts of banks
and accounts) are quoted from a Swift sample of one million payments and named as such on the slides. The home-currency
share on slides 1 and 9 is the July check in `outputs/final/results_ledger.json` (93.4% of 2,897,152 payments).

Names on the slides since 1 December: the preliminary-round generator appears as "Preliminary generator, 761 MB" and,
cut to fit the size limit before it wrote codes, accounts and text as the file does, as "Preliminary generator, 5 MB"
(distance 0.45). Earlier packages are not named: slide 5 says "before this rule", and slide 8 "Familiar pairs only" and
"With a separate new-pair step" (the first package of 1 December). "Preliminary round" replaces "first round". The record files keep their own keys
("Earlier package", "Previous package").

Slide 2 lists the rules each of six generator steps applies and slide 13 (backup) the full 13-step map; both read
`business_rule_map/package_rules.json`, which `business_rule_map/package_map.py` builds from the submitted ZIP.

## Changes on 3 December 2026 (pitch on s15)

- Records of s15 in `outputs/final_round_20261203/s15/`, built by `scripts/pitch_s15_records.py` from the s15 output (seed 2026)
  with the definitions of `format_checks.py`, `route_and_format_check.py`, `new_pairs_by_route_length.py`,
  `evaluate_final_generator.py` and `model_budget.py`; Swift-side values stay those of the package 7 records. Our 70 checks for
  seeds 2026, 7 and 42 by `score_like_leaderboard.py` against the cached references. `final_facts.json` holds the leaderboard
  results, the account network, the exact-USD-amount check, the bank-pair test that was not kept and the step-by-step distances.
- The rule register of s15 (`package_rules.json`), a copy of `business_rule_map/package_rules.json` that `business_rule_map/package_map.py`
  builds from the s15 ZIP by a traced run of 50,000 rows; a switch set to zero in the model, such as the exchange-rate spread, marks its entry off.
- New slides: what building the generator changed (02), method (03), distance step by step (13). Routing and romance slides
  carry a "differs from reality" line (PMPG, 2026; UK Finance, 2026). The design slide joins closely related field entries on one line.
- Shorter slide text for speaking: short phrases with the key words and numbers in bold, detail in the speaker notes; table cells
  take the same `**bold**` markup and are checked for fit. Slide 02 has a column for the kind of change (corrected, replaced,
  answered, answered in part). New slides: real banking practice (11), from `final_facts.json` → `real_practice` (Deutsche Bank,
  ECB, BIS, PMPG, UK Finance, Swift IBAN Registry), which takes over the "differs from reality" lines of routing and romance; and
  what directed each change (15), from the leaderboard, our checks and the bank-pair and exchange-rate tests. Notes run 0:00 to 13:20.
  `dashboard/v5/link_urls.py` now also reads the addresses in `finale.py`.
