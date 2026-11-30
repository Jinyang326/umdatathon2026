# Plan for the next generator update (written 1 December 2026)

Starting point: package `215e7f8f` ([results](final_generator_targeted_changes_results_20261201.md)). Mean
distance over our 70 checks 0.0941 on seed 2026, where two Swift samples are 0.0294 apart.

## Where the remaining distance is

Our conversion to the leaderboard's scale is an assumption: group score = 100 × (1 − mean distance of the group),
with the weights given at the second workshop (feature distributions 65%, graph properties 20%, text 15%) and
equal weight for every check inside a group. Which of our checks Swift counts in which group is not published.
On that conversion the package is at 89.8 and two Swift samples are at 94.3. The 4.55 points between them
(seed 2026):

| Area | Points open | Largest checks (points) |
|---|---:|---|
| Banks and bank pairs | 2.01 | Bank pair by code 0.41; payments per bank pair 0.39; BIC8_PATH 0.25; route step by code 0.18; receiving banks per sending bank 0.18; BENEFICIARY_BIC8 0.17; ORDERING_BIC8 0.13 |
| Party text | 1.10 | Characters 0.39; uppercase letters 0.21; digits 0.21; words, lines and other characters 0.20 |
| Accounts in the payment graph | 1.08 | Sender accounts 0.42; busiest receiver's share by bank 0.34; receiver accounts 0.32 |
| Ordinary fields | 0.21 | TOTAL_DURATION 0.11 |
| Account text | 0.13 | Length of the formats that are not IBANs |

The real effect of a change is known only after an upload.

## Work items, in order

Each item gets a test card committed before its test, runs on seeds 2026, 7 and 42, and is kept only if its own
target improves and no other check gets worse by more than the distance between two Swift samples. A kept item
then passes the package checks: at most 5 MB, run time, no record equal to a Swift record, unit tests, same
bytes in the judging image.

1. **Longer bank-pair list, and known pairs of every route length.** The package uses 5,202 sending banks where
   a Swift sample has 6,894, because the route list was cut to 128,000 entries. The ZIP has 0.74 MB free. Target:
   sending banks, ORDERING_BIC8, bank pair by code, payments per bank pair. Low risk: the same mechanism with more
   entries. In the same item: the new-pair step treats as known only the listed pairs with three or more banks
   ([`endpoint_novelty.py`](../endpoint_novelty.py)), so a pair it draws as new can already be a listed two-bank
   pair. Test the known set built from every listed pair on its own, then together with the longer list, because
   a longer list changes that set.
2. **Sender accounts by rank.** The package has 182,864 sender accounts where a Swift sample has 150,891, so each
   sends too rarely. At the second workshop the organisers named the activity of accounts ranked from most to
   least active as a scored item. Target: payment share by sender account rank (0.159 now), payments per sender
   account, receivers per sender account.
3. **Length of names and addresses.** Draw the length of each piece of party text from the file's lengths for
   that kind of piece, and pick a Faker value of that length. Target: characters, uppercase letters and digits of
   the four party-text columns (up to 0.21 now).
4. **Six-digit account numbers.** [Check of 1 December](account_six_digit_numbers_check_20261201.md): in the file
   the numbers of busy accounts come from particular ranges and recur across banks; ours are spread evenly. First
   find the rule, then a small table. Our 70 checks do not see it and its weight on the leaderboard is unknown.
   It is also a finding for the accounts slide of the pitch. Kept apart from item 2, so that a change in the
   printed number can be checked for accounts merged or split by accident.
5. **Receivers bank by bank.** The busiest receiver's share is right on average (17% against 18%) and wrong bank
   by bank (0.199). Fit the six receiver numbers on the file by bank size.
6. **Share of new bank pairs.** 13.5% of July payments go to a new pair, against 22.0% in a Swift sample of one
   million payments. The whole file is at 5.1%, because ten million payments have seen more pairs before July;
   a generated file of one million payments is compared with the sample.

Not planned: the currency rule (its card failed), durations under 25 seconds (0.11 points; the duration
curves were fitted twice already), the mix of account formats that are not IBANs (0.13 points).

Check without a package change: degree, connected components and triangles of the bank graph, for a Swift sample
and the package. Swift scores graph properties with measures it did not name, and the runner-up of challenge 2
of the Swift Hackathon 2021 compared such measures (Novikov et al., 2021).

## Timetable (Malaysian time)

| Day | Work |
|---|---|
| Tuesday 1 December | Upload 1 with package `215e7f8f` when the token arrives (the team decides). Items 1 and 2. |
| Wednesday 2 December | Items 3 and 4. Build and verify the second package. Upload 2 in the evening. Compare the leaderboard's change with the change on our checks. |
| Thursday 3 December | Items 5 and 6 only if upload 2 moved as our checks predicted. No generator change after 15:00. Final verification, upload 3 by 18:00, pitch numbers rebuilt from the records, two timed rehearsals. |
| Friday 4 December | Pitch. The organisers named about 3 a.m. as the latest upload time; a score takes 60 to 120 minutes. |

Upload rule: the written brief counts the third upload as final, so the third upload is the best verified
package. If upload 2 scores below upload 1, the package of upload 1 goes up again as upload 3 unless a later
package beats it.

## Pitch

`slides/v5/finale.py` reads the package records, so each kept package needs a rebuild of the two pitch files and
a check of every page. If item 4 is kept, the accounts slide gets the six-digit rule. The talk stays at about
ten minutes.

## Still open with the organisers

The requirements file of the judging image; which upload counts, in writing; the judging sheet.

## Reference

Novikov, A., Kolesnikov, E., Konnova, L., Silenok, Y., Fomin, D., Vorontsova, K., & Degtyarenko, D. (2021,
November 27). *An approach for creating a synthetic financial transactions dataset based on NDA-protected
dataset* [Conference presentation, TMPA 2021]. Speaker Deck.
https://speakerdeck.com/exactpro/tmpa-2021-an-approach-to-create-a-synthetic-financial-transactions-dataset-based-on-nda-protected-dataset
