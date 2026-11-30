# Results: account numbers, route rule, payment type and currency (night of 30 November to 1 December 2026)

Card: [final_generator_targeted_changes_card_20261130.md](final_generator_targeted_changes_card_20261130.md),
with the addenda A2, B2, B3, C and A3, each committed before its run. Baseline: the submitted package (SHA-256
beginning `7a9fa966`). Every run: seeds 2026, 7 and 42, one million payments, on the Mac outside a container
(Faker 40.54.0), scored by `scripts/score_like_leaderboard.py` (70 features, 182 column pairs, against a Swift
sample; floor: two Swift samples) and `scripts/score_targeted.py` (the checks named at the second workshop;
reference: every tenth Swift payment, floor: another tenth). Lower is better. With the new tables absent, the
changed code writes the same bytes as the submitted package (checked three times, SHA-256 `a99bf225…` on the Mac).
Fits: `scripts/candidate_model.py` on the whole Swift file; duration curves: `scripts/fit_duration_calibration.py`.

## Verdicts

| Run | Change | Verdict |
|---|---|---|
| A1 | IBAN body: bank's four digits, eight zeros, six digits | Kept |
| A2 | Each bank writes its accounts in one format | Kept; own target fell 34% and 39%, not half (see below) |
| B | Bank count by rule, middle banks by busyness | Not kept as run: graph shape and duration worse |
| B2a | B, with the new-pair step on its old eligibility | Graph shape restored; duration still worse |
| B2b | B2a, duration curves fitted again | Kept, except payment type 0.0005 over the limit |
| B3 | B2b, pairs without a stored type use their first bank's Covered share | Kept |
| C | Currency from one bank on the route or one list | Dropped: currency distribution worse |
| A3 | Account digits are one zero-padded number; IBAN check digits 02 to 98 | See below |

## Main scorer: mean distance by family (seeds 2026, 7, 42)

| Run | All 70 features | Bank codes | Account text | Graph shape | Theil's U mean gap |
|---|---|---|---|---|---|
| Base | 0.1027, 0.1028, 0.1026 | 0.3221 | 0.0581 to 0.0590 | 0.0955, 0.0962, 0.0965 | 0.0046, 0.0047, 0.0044 |
| A1 | unchanged | unchanged | unchanged | unchanged | unchanged |
| A2 | 0.0990, 0.0993, 0.0988 | 0.3221 | 0.0340 to 0.0341 | unchanged | unchanged |
| B | 0.0986, 0.0989, 0.0987 | 0.2817 | unchanged | 0.0983, 0.0998, 0.1005 | 0.0034 to 0.0036 |
| B2a | 0.0982, 0.0986, 0.0984 | 0.2833 | unchanged | 0.0945, 0.0961, 0.0970 | 0.0033 to 0.0036 |
| B2b | 0.0978, 0.0981, 0.0980 | 0.2833 | unchanged | 0.0945, 0.0961, 0.0970 | 0.0028 to 0.0030 |
| B3 | 0.0978, 0.0981, 0.0979 | 0.2833 | unchanged | 0.0945, 0.0961, 0.0970 | 0.0027 to 0.0029 |
| C (on B3) | 0.0978, 0.0982, 0.0980 | 0.2833 | unchanged | unchanged | 0.0027 to 0.0029 |
| A1 + A2 + B3 + C | 0.0941, 0.0947, 0.0943 | 0.2833 | 0.0337 to 0.0343 | 0.0945, 0.0961, 0.0970 | 0.0027 to 0.0029 |
| Floor | 0.0294 | 0.2265 | 0.0016 | 0.0064 | 0.0004 |

## A1: IBAN body

"Account kind" (IBAN with the bank's digits, other IBAN, other format) fell from 0.738 to 0.0002 (sender) and from
0.735 to 0.0009 (beneficiary); floor 0.0004 and 0.0005. "Zeros in the account" fell from 0.745 to 0.346. IBAN share,
payments per account and payment share by account rank: identical. The local scorer's account features count
characters by class and did not move. Passes.

## A2: one account format per bank

Main scorer: account text 0.058 to 0.034 (floor 0.0016), all features 0.1027 to 0.0990; no family worse.
Targeted: "length of other account formats" 0.145 to 0.095 (sender) and 0.167 to 0.102 (beneficiary), floor 0.003.
The card asked for a fall by half; it fell by 34% and 39%. The format is now exact for each bank, so what is left
comes from which banks send and receive (5,202 sending banks used against 6,958 in a Swift sample), not from the
format rule. Kept on the strength of the main scorer and of the exact rule; the shortfall is recorded here.

## B: route rule

Fitted on the whole file: probability of a further bank 0.3677 (two-bank share 0.6323, mean 2.58 banks, at most 22),
one weight per bank for 7,482 middle banks (26 of 5,815,715 middle places at banks outside the model's list).
The model fell from 4,614,893 to 3,930,739 bytes.

| Check (mean of three seeds) | Base | B to B3 | Floor or Swift |
|---|---|---|---|
| Payments per bank, middle | 0.225 | 0.018 | 0.009 |
| Payment share by bank rank, middle | 0.710 | 0.003 | 0.003 |
| Distinct middle banks (seed 2026) | 898 | 5,297 | 5,362 |
| Share of middle traffic at the 50 busiest middle banks | 98.9% | 40.1% | 40.1% |
| Bank count | 0.0041 | 0.0016 | 0.0014 |
| Theil's U, bank count given the sending bank | 0.0651 | 0.0139 | Swift 0.0160 |
| Theil's U, middle bank given the first bank | 0.2055 | 0.2814 | Swift 0.2832 |
| CURRENCY_CONVERSION_COUNT | 0.022 | 0.002 | 0.002 |

B alone made graph shape worse by 0.0028 to 0.0040 (limit 0.003): the new-pair step then fired on 37% of every
pair's payments. B2a gave it back its old eligibility: graph shape within 0.001 of the base. B alone also made
TOTAL_DURATION worse (0.039 to 0.071); B2b fitted the duration curves again (four runs without calibration, seeds 11
to 14): 0.042, 0.042, 0.042 against 0.039, 0.040, 0.039, within the limit. B2b left TRANSACTION_TYPE_CODE at 0.0064
to 0.0068 against 0.0029 to 0.0032. B3: every pair keeps one type in the file and the first bank removes 37.6% of the
type's uncertainty; a pair without a stored type is now Covered with its first bank's share of Covered pairs (7,844
banks; overall share 3.46%). TRANSACTION_TYPE_CODE 0.0037 to 0.0040; Theil's U gap of the type given ORDERING_BIC8
0.0146 to 0.0042, below the base (0.0108). B3 passes card B and the general rule.

## C: currency

The fit (unlabelled payments with the route in full, 9,226,331): share of first bank, last bank, a middle bank and the
list, for 0, 1, 2 and 3 or more middle banks: 93.4/3.1/0/3.5, 90.1/2.2/2.4/5.3, 87.7/1.7/3.6/7.1, 85.0/1.3/5.9/7.8 (%);
the list is EUR 73%, USD 21%, GBP, CNY, CHF, JPY. CURRENCY_CODE got worse (0.013 to 0.020, limit 0.002) and the gap of
Theil's U of CURRENCY_CODE given ORDERING_BIC8 fell only from 0.068 to 0.058 (card: by half). One home currency per
country and one list for all countries lose the countries' own currency mixes. Dropped.

## A3 and A3b: account digits

Finding: the digits of every account are one six-digit number, right-aligned and padded with zeros on the left
(all 1,107,458 accounts of the other formats with seven or more digit places). A3 wrote them so; "zeros in the
account" fell from 0.346 to 0.083 (sender) and from 0.351 to 0.063 (beneficiary), floor 0.002; the main scorer's
account features count characters by class and did not move. Passes. A3 also drew the IBAN check digits from 02
to 98; the file uses 00 to 96 (97, 98 and 99 never occur). A3b corrected that, and its runs are the package runs
below: zeros 0.082 and 0.062, every other account check within 0.002 of A3. In the file 1.23% of IBANs pass the
MOD 97-10 test; in the package 0.99%.

## The package (A1, A2, A3b, B, B2a, B2b, B3; C left out)

`submission/PEARSEN_generator.zip`, SHA-256 `215e7f8fa6b0aa0f3ef98a9980fffbe84b456be1a1ece14372f24d2039fae263`,
4,257,210 bytes uncompressed (model 4,026,503 bytes; routes and bank pairs 2.13 MB to 1.48 MB), 15 files, built
from the code in this repository. In the judging image, network off: seed 2026 in 45.7 seconds; `python main.py`
from another folder, `main.__main__()` and `main.main()` give the same bytes; seeds 2026, 7 and 42 give the same
bytes on Linux x86-64. No record equals one of the 10,000,000 Swift records (digests of 20 fields, three seeds);
each output has 1,000,000 distinct records. 95 unit tests pass, among them `tests/test_package_rules.py`, which runs
30,000 rows from the ZIP and checks the IBAN layout, one format per bank, the bank-count probability, the spread of
middle banks and one payment type per bank pair.

| Measure (seeds 2026, 7, 42) | Package before | This package | Floor |
|---|---|---|---|
| All 70 features | 0.1027, 0.1028, 0.1026 | 0.0941, 0.0946, 0.0943 | 0.0294 |
| Ordinary fields | 0.0100, 0.0101, 0.0100 | 0.0087, 0.0089, 0.0088 | 0.0036 |
| Bank codes | 0.3221 | 0.2834, 0.2833, 0.2832 | 0.2265 |
| Account text | 0.0581, 0.0580, 0.0590 | 0.0337, 0.0342, 0.0343 | 0.0016 |
| Party text | 0.1048, 0.1049, 0.1041 | 0.1041, 0.1046, 0.1035 | 0.0042 |
| Graph shape | 0.0955, 0.0962, 0.0965 | 0.0945, 0.0961, 0.0970 | 0.0064 |
| Theil's U mean gap | 0.0046, 0.0047, 0.0044 | 0.0027, 0.0029, 0.0028 | 0.0004 |
| New checks: accounts (mean of 10) | 0.362 | 0.070 | 0.002 |
| New checks: banks and routes (mean of 10) | 0.196 | 0.064 | 0.007 |
| New checks: party text (mean of 6) | 0.097 | 0.097 | 0.002 |

Records: [verification](../outputs/final_round_20261201/submitted/verification.json),
[scores](../outputs/final_round_20261201/submitted/), [rule map](../PACKAGE_RULE_MAP.md).

## Left as they are

- Sending banks: 5,202 used against 6,958 in a Swift sample (payments per bank, sender: 0.266, floor 0.017). The
  route catalogue keeps the busiest end pairs only. The space the route rule freed (0.74 MB under the limit) could
  hold a larger catalogue; not tested.
- Party text: token types 0.075, pairs of consecutive token types 0.12, tokens per field 0.10 (floor about 0.002).
- Currency given the sending bank: Theil's U 0.891 against 0.822 in the file (card C, dropped).
- Payment share by account rank, sender: 0.160 (floor 0.003); the package writes 182,864 sender accounts against
  150,839 in a Swift sample.
