# Test card: the bank network (1 December 2026, written before any run)

Baseline: the submitted package (`submission/PEARSEN_generator.zip`, SHA-256 beginning `215e7f8f`), seeds 2026, 7
and 42, one million payments each, run on the Mac outside a container (Faker 40.54.0). Every candidate runs on
the same machine with the same seeds.

## One number in the model

`bank_network_version` selects the behaviour, so the same code runs every variant.

| Version | Bank pairs | New-pair step |
|---:|---|---|
| 0 (absent) | The submitted list: 104,068 entries, 82,914 pairs, a weighted sample of the pairs before July | On; knows only the pairs listed with three or more banks |
| 1 | The same list | On; knows every listed pair |
| 2 | Every pair with at least two payments in the whole file, with its number of payments, packed | Off |
| 3 | As 2, and a rule draws the pairs that are not stored | Off |

## Measures

- [`scripts/score_like_leaderboard.py`](../scripts/score_like_leaderboard.py): 70 Jensen-Shannon checks in five
  families and Theil's U on 182 column pairs, against a Swift sample of one million payments, with two Swift
  samples as the floor.
- [`scripts/score_targeted.py`](../scripts/score_targeted.py): the checks named at the second workshop.
- [`scripts/network_measures.py`](../scripts/network_measures.py) (new): banks at either end, sending and
  receiving banks, directed pairs, pairs by payments carried, pairs with a payment in the other direction, pairs
  inside one country, the largest group of banks in which every bank reaches every other, closed triples, and
  partners by size of bank. Each generated file is measured beside the Swift sample of the same seed.
- [`scripts/new_pairs_by_route_length.py`](../scripts/new_pairs_by_route_length.py): share of July payments on a
  pair with no earlier payment.

Rules for every card:
- A version is kept only if its first measure moves toward the Swift sample on all three seeds and no family of
  the 70 checks or of the targeted checks gets worse by more than the distance between two Swift samples of that
  family. The result is recorded whether the version is kept or not.
- Figures that depend on the size of a file are compared with Swift samples of one million payments.
- A kept version then passes the package checks: at most 5,000,000 bytes uncompressed, run time in the judging
  image with the network off, three ways of calling `main.py`, no record equal to a Swift record on three seeds,
  unit tests, rule map rebuilt.

## Card N0: network measures of the submitted package

No change. The measures taken on seed 2026 (plan, section 6) are run on all three seeds by the new script and
recorded as the baseline.

## Card N1: known pairs of every route length (version 1)

Finding: the new-pair step treats as known only the listed pairs that appear with three or more banks
([`endpoint_novelty.py`](../endpoint_novelty.py), lines 52 to 55). Of the 82,914 listed pairs, 46,235 appear on
two-bank entries only, so the step can draw one of them as "new".

Change: every listed pair is known.

First measure: share of July payments on a pair with no earlier payment. Submitted 13.5%; Swift samples 21.8% to
22.0%.

Pass: the share moves toward the Swift sample on all three seeds.

## Findings before cards N2 and N3 (whole Swift file)

| Fact | Value |
|---|---|
| Pairs of first and last bank | 964,733, on 10,000,000 payments |
| Pairs with two or more payments | 571,658 pairs, 96.07% of payments, 7,219 first banks, 6,556 last banks |
| Pairs with one payment | 393,075 pairs, 3.93% of payments; 1,167 first banks have no other pair |
| Payments on the largest pair | 22,145; 4,128 pairs carry 255 or more |
| Payment type on three or more banks | 618,954 pairs have such a payment; none has both types; 21,435 are Covered |
| A bank sending to itself | 2 pairs, 6 payments |
| July payments on a pair with no earlier payment | 148,109 of 2,899,279, 5.11% |
| The same share if days were drawn independently of the pair | 5.08% |
| Share of payments in July, by size of pair | 28.9% (one payment), 29.0% (2 to 9), 29.0% (10 or more) |
| Pairs with one payment: reverse pair exists, same country | 8.3%, 4.9% (all pairs 20.9%; pairs with two or more 6.1%) |

Two readings follow.

1. New pairs in July need no step of their own. A pair's payments fall on days independently of the pair, and a
   pair with one payment in July is new by definition. The submitted list is a weighted sample: 66,329 of its
   pairs stand for one list position each, which is 7.8 payments in a run of one million, whatever the pair
   carries in the file. Small pairs are therefore too heavy, and the new-pair step makes up for it.
2. The list did not fit because of its layout, not because of the number of pairs. A list entry takes 9 bytes and
   a stored payment type 5. Sorted by first bank, a pair needs the step to the next last bank and its number of
   payments, one byte each, and two bits for the payment type.

## Card N2: every pair with two or more payments (version 2)

Change: the list, the stored payment types and the new-pair step are replaced by the packed pairs
([`bank_network.py`](../bank_network.py), fitted by [`scripts/fit_bank_network.py`](../scripts/fit_bank_network.py)
on the whole file, as the route rule and the daily volumes are). A pair is drawn by its number of payments. Its
payment type on three or more banks is the file's where the file shows one, and otherwise the first bank's share
of Covered pairs, as now. Fixed delays between two banks of a route stay as they are.

First measure: directed pairs of different end banks. Swift sample 310,531; submitted 214,394 (seed 2026).

Pass on every seed: the first measure rises toward the Swift sample; "payments per bank pair" (0.199; floor
0.002) and "receiving banks per sending bank" (0.096; floor 0.007) each lose at least half of their distance to
the floor; ORDERING_BIC8, BENEFICIARY_BIC8 and "bank pair, by code" do not rise; the gap of Theil's U of the
sending bank given the receiving bank (0.052) falls.

Expected weakness: no pair with one payment in the file is drawn, so pairs with one payment in a run and the
1,167 first banks without another pair stay short.

## Card N3: a rule for the pairs that are not stored (version 3)

Change: a payment falls on a pair that is not stored with the file's share of such payments (3.93%). The rule
draws the first bank by how much it sends on such pairs, the country of the last bank by the mix of the first
bank's country, and the last bank by how much it receives on such pairs in that country. A stored partner of the
first bank and the first bank itself are drawn again. Tables: two counts per bank and the counts by pair of
countries.

First measure: as N2.

Pass on every seed: as N2; sending banks (Swift sample 6,894; submitted 5,202) and the share of pairs with one
payment (58.4% of pairs, 18.1% of payments) are closer to the Swift sample than under version 2; the share of
July payments on a pair with no earlier payment is within 1.5 percentage points of the Swift sample with the
new-pair step off.

### Addendum to card N3, written after its first run and before the next

First run of version 3: the first measure and every pass rule hold on the three seeds. Receiving banks stand at
6,936, 6,873 and 6,893 against 6,754, 6,753 and 6,784 in the Swift samples. Cause: the rule never draws a stored
partner. The stored partners of a large first bank are the large last banks, so its draws move to small banks and
to countries where it has few partners.

Change, in the fit only: the weight of each last bank and of each pair of countries is scaled in turn until the
payments each is expected to receive under the rule equal its payments in the file.

First measure: receiving banks. Pass: closer to the Swift sample on all three seeds, no family worse by more than
the floor, and the total of the 70 checks not lower than in the first run.

## Card N3b: the rule carrying more (version 3, pairs stored from ten payments)

The plan's "list for the busiest pairs and a rule for the rest": 164,511 stored pairs carry 80.5% of payments and
the rule draws 19.5%. The rule draws each payment on its own, so it cannot repeat a pair on purpose; pairs with
two to nine payments in the file would repeat in a run of one million.

Recorded to show what the rule does when it carries those pairs. Kept only if it beats version 3 with all pairs
of two or more payments on the 70 checks and on the network measures.

## For every version

- Must not get worse by more than the floor: TRANSACTION_TYPE_CODE, CURRENCY_CONVERSION_COUNT, TOTAL_DURATION,
  CURRENCY_CODE, and Theil's U of the currency and of the duration given the sending bank.
- Recorded: bytes of the tables added and removed, bytes of the package, run time.
- The duration calibration was fitted with the submitted list. If a version is kept, it is fitted again before
  the package is built, and the duration check is reported before and after.

## Decision

The version with the best total over the 70 checks on our 100-point scale, with the network measures closest to
the Swift samples, is kept. If two versions are within 0.1 points, the smaller model is kept.

## Code

The packing, the expansion and the rule are in `bank_network.py` with unit tests. The generator calls them from
four lines in `synthetic_generator.py` and one in `endpoint_novelty.py`. The repository's generator files must
equal the submitted ZIP, so until a package is built these lines are applied to a copy of the package code; the
results note carries the exact lines.
