# Plan for the next generator update (1 December 2026, detailed)

Starting point: package `215e7f8f` ([results](final_generator_targeted_changes_results_20261201.md)).
Grand Finale: Friday 4 December 2026. Three leaderboard uploads; none used yet.

## 1. Where the package stands

| Measure | Package `215e7f8f` | Two Swift samples |
|---|---:|---:|
| Mean distance over our 70 checks, seeds 2026, 7 and 42 | 0.0941, 0.0946, 0.0943 | 0.0294 |
| Our conversion to a 100-point scale, same seeds | 89.8, 89.7, 89.7 | 94.3 |
| By group on seed 2026: features, graph, text | 89.1, 90.6, 91.4 | 91.5, 99.4, 99.7 |

18 of the 70 checks are within 0.01 of the distance between two Swift samples. The 4.55 points that remain on
seed 2026:

| Area | Points open | Largest checks (points) |
|---|---:|---|
| Banks and bank pairs | 2.01 | Bank pair by code 0.41; payments per bank pair 0.39; BIC8_PATH 0.25; route step by code 0.18; receiving banks per sending bank 0.18; BENEFICIARY_BIC8 0.17; ORDERING_BIC8 0.13 |
| Party text | 1.10 | Characters 0.39; uppercase letters 0.21; digits 0.21; words, lines and other characters 0.20 |
| Accounts in the payment graph | 1.08 | Sender accounts 0.42; busiest receiver's share by bank 0.34; receiver accounts 0.32 |
| Ordinary fields | 0.21 | TOTAL_DURATION 0.11 |
| Account text | 0.13 | Length of the formats that are not IBANs |

The first three areas hold 4.19 of the 4.55 points (92%).

## 2. How we measure, and what we do not know

From the final-round case study: the generated file is scored against the original with Jensen-Shannon distance
and Theil's U; free-text columns are first turned into numeric measures; the scoring is indifferent to the seed.
From the second workshop (30 November 2026): feature value distributions weigh 65%, graph properties 20% and
text 15%; distributions are compared after ranking (accounts from most to least active); some comparisons are
made inside a specific group of records; text is compared by how often and in which order keywords appear; the
graph measures were not named.

Our points use those two measures and those three weights. The rest is our own: which checks exist, their bins,
which check belongs to which group, equal weight for each check inside a group, and the conversion
100 × (1 − mean distance). On the leaderboard page of 26 November 2026 the organisers' own entry ("Swift example
submission, ignore") stood at 79.67 (graph 88.0, features 74.5, text 91.0). On our scale two Swift samples are
at 94.3 (99.4, 91.5, 99.7). The two scales are not the same, and what that entry contains was not stated.

So our points rank the work; they do not predict the leaderboard's number. A leaderboard result overrides them.

Not priced by our 70 checks, and scored according to the workshop:

- Dependence between columns. Of 182 column pairs, 32 have a Theil's U gap over three times the gap between two
  Swift samples. Largest: currency given the sending bank 0.068; anomaly type given the currency 0.056; sending
  bank given receiving bank 0.052; duration given the sending bank 0.028.
- Order of the pieces of party text: kinds of piece 0.074, pairs of consecutive kinds 0.118, pieces per field
  0.097 (two Swift samples 0.001 to 0.003).
- Shape of the bank network (section 5).
- The values of the six digits that end an account
  ([check of 1 December](account_six_digit_numbers_check_20261201.md)).

## 3. Rules of work

1. A test card is committed before each test. It names the change, the first measure and its target, the other
   checks, and the rule for keeping the change.
2. New rules are fitted on payments before July where possible; July is the later check.
3. Every test runs on seeds 2026, 7 and 42, one million payments each, against Swift samples of one million
   payments. Figures that depend on the size of a file are never compared with the whole file.
4. A change is kept only if its first measure improves and no other check gets worse by more than the distance
   between two Swift samples.
5. A kept change then passes the package checks: at most 5,000,000 bytes uncompressed, run time in the judging
   image with the network off, three ways of calling `main.py`, no record equal to a Swift record on three
   seeds, unit tests, rule map rebuilt.
6. GitHub and the Submission folder change only on Eugene's word. Uploads are the team's decision.

## 4. Step 0: measures added before the work (no package change, about 1.5 hours)

| Measure | State |
|---|---|
| Bank network: end banks, directed pairs, largest group in which every bank reaches every other, partners by size of bank, pairs with one payment | Measured on seed 2026 (section 5); to be scripted and run on three seeds |
| The 182 column pairs listed by gap | In the package records; to be shown in every results table |
| Order of the pieces of party text | In `scripts/score_targeted.py`; to be shown beside the 70 checks |
| One check per reconstructed rule inside its own condition (hour by country of the sending bank, currency by country of the first bank, payment type by bank count, duration by bank count, amount by customer types, anomaly type by customer type and currency) | To be built while the first tests run |

The network measures are of the kind the runner-up of challenge 2 of the Swift Hackathon 2021 compared (Novikov
et al., 2021). Swift has not named its own.

## 5. Step 1: known pairs of every route length (about 45 minutes)

- Fact: the new-pair step treats as known only the listed pairs that appear with three or more banks
  ([`endpoint_novelty.py`](../endpoint_novelty.py), lines 52 to 55). The list in the package has 82,914 pairs;
  46,235 of them appear on two-bank entries only, so the step can draw one of those as "new".
- Change: build the known set from every listed pair.
- First measure: share of July payments that go to a pair with no earlier payment, in one million payments.
  Now 13.5%; Swift sample 22.0%. A first trial outside the test rules gave 14.3%.
- Expected: 0 to 0.05 points.

## 6. Step 2: the bank network (about 6 hours)

### What the file shows

| Fact | Whole Swift file |
|---|---|
| Pairs of first and last bank | 964,733 pairs, 8,386 first banks, 8,268 last banks, 24,017 pairs of countries |
| The same pairs serve short and long routes | 448,925 pairs on both; 345,779 on two-bank routes only; 170,029 on longer routes only |
| Pairs are not drawn independently | Two-bank payments: 776,784 pairs; 1,270,036 if receiving banks are shuffled inside each pair of countries |
| Partners grow with size | Slope 0.56 of log partners on log payments sent |
| Payments follow partner rank | Banks sending 10,000 or more: rank 1 gets 6.0%, rank 2 3.3%, rank 10 1.0%, rank 100 0.18% (slope -0.85 on logarithms) |
| Partners are busy receivers | The busiest partner is at the 96th percentile of last banks by payments received |
| Few pairs carry most payments | 40.7% of pairs carry one payment (3.9% of payments); 1.45% carry 100 or more (40.9% of payments) |

As plain tables a list of 964,733 pairs does not fit in 5 MB: the package stores 104,068 list entries (82,914
pairs, 5,023 first banks) at 9 bytes each, and a payment type for 74,793 pairs at 5 bytes each, 1.31 MB together.
Sorted by first bank, a pair needs about 2.2 bytes, so the 571,658 pairs with two or more payments fit in about
the same space ([test card](final_generator_bank_network_card_20261201.md)). The organisers said that everything
they used that is not generated by rule fits in far less than 5 MB.

### Where the package differs (one million payments, seed 2026)

| Measure | Swift sample | Package |
|---|---:|---:|
| Banks at either end of a route | 7,449 | 6,675 |
| Sending banks | 6,894 | 5,202 |
| Directed pairs of different end banks | 310,531 | 214,394 |
| Banks in the largest group where every bank reaches every other | 82.9% | 69.7% |
| Pairs with one payment: share of pairs, share of payments | 58.4%, 18.1% | 60.3%, 12.9% |
| Sending banks with 1 to 9 payments: banks, median partners | 2,735, 2 | 839, 1 |
| Sending banks with 10 to 99 payments | 2,617, 10 | 2,616, 7 |
| Sending banks with 100 to 999 payments | 1,321, 35 | 1,348, 46 |
| Sending banks with 1,000 or more payments | 213, 652 | 220, 360.5 |

The package lacks about 1,900 small sending banks, its largest banks have about half the partners, and its
mid-size banks have too many.

### Two variants, selected by one number in the model

`bank_network_version` selects the behaviour ([test card](final_generator_bank_network_card_20261201.md)).

- **A, the stored pairs alone (version 2).** Every pair with two or more payments in the whole file, with its
  number of payments, packed. The new-pair step is off: with days drawn independently of the pair, 5.08% of July
  payments in the whole file would fall on a new pair, and the file has 5.11%.
- **B, the stored pairs and a rule for the rest (version 3).** The 393,075 pairs with one payment carry 3.93% of
  payments. For that share the rule draws the first bank by how much it sends on such pairs, the country of the
  last bank by the mix of the first bank's country, and the last bank by how much it receives on such pairs in
  that country, never a stored partner. Tables: two counts per bank and the counts by pair of countries.
- **The rule carrying more.** Version 3 with pairs stored from ten payments (164,511 pairs, 80.5% of payments):
  the earlier design of this plan, recorded for comparison.

A stored pair takes its payment type on three or more banks from the file (no pair has both types); another pair
takes the first bank's share of Covered pairs, as now. Fixed delays between two banks of a route stay as they
are. Step 1 is version 1, on the submitted list.

### Measures

- First measure: directed pairs of different end banks. Target 310,531; now 214,394.
- Targets beside it: every row of the table above; July payments on new pairs 22.0% (13.5%); payments per bank
  pair 0.199; receiving banks per sending bank 0.096; ORDERING_BIC8 0.096; BENEFICIARY_BIC8 0.111.
- Must not get worse: payment type 0.004, conversions 0.001, duration 0.042, currency 0.013, and Theil's U of
  currency and of duration given the sending bank.
- Recorded as the cost of variant B: bank pair by code (0.621; two Swift samples 0.480). A generated pair is
  not the file's pair.

### Decision

The variant with the better total over the 70 checks and the network measures is kept. If B wins on shape and A
on exact pairs, both packages are built and Eugene decides which goes up, with the group scores of upload 1 in
hand.

- Code: [`bank_network.py`](../bank_network.py) (new), [`scripts/fit_bank_network.py`](../scripts/fit_bank_network.py)
  (new), four lines in [`synthetic_generator.py`](../synthetic_generator.py) and one in `endpoint_novelty.py`.
- Expected: 0.4 to 0.9 points for the mixed design. A network generated by rule alone could come out near zero
  or below on our scale, because of the exact-pair checks.

## 7. Step 3: length of names and addresses (4 to 5 hours, independent of step 2)

- Fact: the four party-text columns stand at 0.155 to 0.209 in characters (two Swift samples 0.007 to 0.010).
  The longest line has exactly 35 characters in 65.0% of generated records and 53.3% of Swift records, so our
  text is too long.
- Change: for each kind of piece (name, street, town, post code) and party type, a table of the lengths in the
  file; draw a length, then take a Faker value of that length from the pools the package already builds
  ([`party_text.py`](../party_text.py), lines 62 and 164). DETAILS and TOKENS are written from the same text.
- First measure: characters of ORDERING_TOKENS, 0.209 now.
- Beside it: characters, uppercase letters, digits and words of the four columns; share of records whose
  longest line is 35 characters; kinds of piece, consecutive kinds and pieces per field must not get worse;
  numbered lines 17.3% (15.5%); first line an account 92.6% (94.1%).
- Risks: run time (46 seconds of 3,600 now) and the Faker release of the judging image.
- Size: a few kilobytes. Expected: 0.3 to 0.6 points.

## 8. Step 4: accounts, on the network chosen in step 2 (about 4 hours)

- **Senders.** 182,864 sender accounts against 150,891 in a Swift sample, so each sends too rarely. Change: how
  often a sender account is reused, by size of bank and customer type (`synthetic_generator.py`, line 514).
  First measure: payment share by sender account rank, 0.159 now. Beside it: payments per sender account 0.086,
  receivers per sender account 0.085.
- **Receivers, a separate test.** 443,251 receiver accounts against 414,240. The busiest receiver's share is
  right on average (17.1% against 18.1%) and wrong bank by bank (0.199). Change: the receiver numbers fitted on
  the file by size of bank instead of set by trial (line 531). First measure: busiest receiver's share by bank.
  The average share and the share of repeat payees (3.8% against 8.3%) must not get worse.
- Expected: 0.3 to 0.5 points.

## 9. Step 5: recompute, then the small areas (Thursday morning, only if upload 2 moved as our checks predicted)

- All areas are computed again on the combined package, so that a gain from bank coverage is not counted twice.
- Durations under 25 seconds, by bank count and anomaly label (0.042 against 0.003).
- Lengths of the account formats that are not IBANs, inside the same bank and side (0.095 and 0.103).
- Six-digit account numbers: find the rule first; its own test, apart from step 4.
- Not planned: the currency rule, whose card failed.

Expected for step 5: 0 to 0.1 points. Expected for steps 1 to 4 together: 1 to 2 points on our scale.

## 10. Packages and uploads

| Upload | Package | When (Malaysian time) | Purpose |
|---|---|---|---|
| 1 | `215e7f8f`, already verified | As soon as the token arrives | The real group scores, set beside our 89.1, 90.6 and 91.4 |
| 2 | Steps 1 to 3, and step 4 if ready | Wednesday 2 December, evening | Shows whether the leaderboard moves the way our checks do |
| 3 | The best verified package | Thursday 3 December, by 18:00 | The final one in the written brief |

If upload 2 scores below upload 1, the package of upload 1 goes up again as upload 3 unless a later package
beats it. No generator change after Thursday 15:00. The organisers named about 3 a.m. on Friday as the latest
upload time; a score takes 60 to 120 minutes and uploads are scored one at a time.

## 11. Pitch

- `slides/v5/finale.py` reads the package records. Each kept package needs both pitch files rebuilt, every page
  checked, and the wording checked again (sample against file, names of generator versions).
- If step 2 is kept, the routing slides gain the partner rule (partners grow with a bank's size; payments
  follow partner rank). The scores slide takes the real leaderboard scores once they exist.
- Thursday evening: two timed rehearsals of about ten minutes, and the question list.

## 12. Timetable (Malaysian time)

| When | Work |
|---|---|
| Tuesday 1 December, morning | Step 0 measures; cards for steps 1 and 2 committed; step 1 |
| Tuesday, midday to evening | Step 2, both variants on three seeds; card for step 3 |
| Wednesday 2 December, morning | Step 3 |
| Wednesday, midday to 16:00 | Step 4, senders then receivers |
| Wednesday, 16:00 to 18:00 | Second package built and verified; ready for Eugene's word |
| Wednesday, evening | Upload 2 by the team |
| Thursday 3 December, morning | Read the result of upload 2; step 5 if it moved as predicted |
| Thursday, 15:00 | No further generator change; final verification |
| Thursday, by 18:00 | Upload 3; pitch rebuilt; rehearsals in the evening |
| Friday 4 December | Pitch |

## 13. Risks

| Risk | What we do |
|---|---|
| The leaderboard scores exact bank pairs more than shape, or the reverse | Step 2 builds both variants; uploads 1 and 2 show which way it moves |
| A step fails its card | It is dropped; the earlier package stays intact |
| The Mac restarts and loses the Parquet copy of the Swift file | Rebuilt from the CSV on the external drive |
| The judging image has another Faker release | Only names in under 0.1% of payments change; ask for the requirements file |
| The token arrives late | Uploads 1 and 2 move later; upload 3 keeps its Thursday time |

## 14. Needed from the team

- Upload 1 when the token arrives.
- On Discord: the requirements file of the judging image; which upload counts, in writing; the judging sheet.
- The Mac stays on with the Claude desktop app open and the external drive connected.

## Reference

Novikov, A., Kolesnikov, E., Konnova, L., Silenok, Y., Fomin, D., Vorontsova, K., & Degtyarenko, D. (2021,
November 27). *An approach for creating a synthetic financial transactions dataset based on NDA-protected
dataset* [Conference presentation, TMPA 2021]. Speaker Deck.
https://speakerdeck.com/exactpro/tmpa-2021-an-approach-to-create-a-synthetic-financial-transactions-dataset-based-on-nda-protected-dataset
