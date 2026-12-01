# Results: the bank network (1 December 2026)

[Test card](final_generator_bank_network_card_20261201.md), written and committed before the runs. Records:
[`outputs/final_round_20261201/bank_network/`](../outputs/final_round_20261201/bank_network/). Seeds 2026, 7 and
42, one million payments each, on the Mac outside a container.

## Result

Version 3 is kept: every pair of first and last bank with two or more payments in the Swift file is stored with
its number of payments, and a rule draws the pairs with one payment. On our 100-point scale the package moves
from 89.8 to 91.5 (two Swift samples of the same size: 94.3).

| Version | Seed 2026 | Seed 7 | Seed 42 | Model bytes |
|---|---:|---:|---:|---:|
| Submitted package | 89.77 | 89.72 | 89.72 | 4,026,503 |
| 1: every listed pair known to the new-pair step | 89.79 | 89.75 | 89.75 | 4,026,528 |
| 2: stored pairs alone | 91.29 | 91.27 | 91.26 | 4,096,266 |
| 3: stored pairs and the rule, plain weights | 91.47 | 91.40 | 91.42 | 4,203,074 |
| 3: stored pairs and the rule, balanced weights | 91.51 | 91.50 | 91.47 | 4,269,395 |
| 3, balanced, duration calibration fitted again (kept) | 91.52 | 91.51 | 91.47 | 4,268,787 |
| 3 with pairs stored from ten payments | 91.27 | 91.20 | 91.16 | 3,287,402 |

Groups of the kept version, seed 2026 (submitted, then kept; two Swift samples): features 89.14, 90.78 (91.54);
graph 90.55, 93.98 (99.36); text 91.44, 91.46 (99.65). The scale is ours: 100 times one minus the mean
Jensen-Shannon distance of a group, weighted 0.65, 0.20 and 0.15. It is not the leaderboard's scale.

## What changed in the understanding

1. **The list was limited by its layout, not by the number of pairs.** The plan said a list of 964,733 pairs does
   not fit in 5 MB. That holds for plain tables (9 bytes per list entry, 5 per stored payment type). Sorted by
   first bank, a pair takes the step to the next last bank and its number of payments, one byte each, and two
   bits for the payment type. The 571,656 pairs with two or more payments take 1,380,061 bytes; the tables they
   replace took 1,311,237 bytes for 82,914 pairs.
2. **New pairs in July need no step of their own.** In the whole file 5.11% of July payments fall on a pair with
   no earlier payment. If days were drawn independently of the pair, the pairs' sizes alone give 5.08%. July
   holds 28.9% to 29.0% of the payments of pairs of every size. With the stored pairs and the rule, and the
   new-pair step off, a run of one million has 21.1% of July payments on a new pair (Swift samples 21.8% to
   22.0%; submitted 13.5%).
3. **Each pair keeps one payment type.** 618,954 pairs have a payment on three or more banks; none has both
   Covered and Indirect.

## Network measures (seed 2026; the other seeds agree, see `network.json`)

| Measure | Swift sample | Submitted | Version 2 | Version 3 (kept) |
|---|---:|---:|---:|---:|
| Banks at either end of a route | 7,449 | 6,675 | 6,621 | 7,398 |
| Sending banks | 6,886 | 5,023 | 6,247 | 6,866 |
| Receiving banks | 6,754 | 6,326 | 5,591 | 6,724 |
| Directed pairs of different end banks | 310,531 | 214,394 | 269,980 | 303,605 |
| Pairs with one payment: share of pairs | 58.4% | 60.3% | 50.0% | 56.8% |
| Pairs with one payment: share of payments | 18.1% | 12.9% | 13.5% | 17.2% |
| Banks in the largest group where every bank reaches every other | 82.9% | 69.7% | 78.1% | 83.4% |
| Linked triples of banks that are closed | 24.6% | 19.9% | 27.2% | 24.8% |
| Pairs with a payment in the other direction | 23.6% | 19.5% | 26.1% | 23.6% |
| Sending banks with 1 to 9 payments: banks, median partners | 2,735, 2 | 839, 1 | 2,287, 2 | 2,726, 2 |
| With 10 to 99 payments | 2,617, 10 | 2,616, 7 | 2,420, 9 | 2,605, 10 |
| With 100 to 999 payments | 1,321, 35 | 1,348, 46 | 1,325, 31 | 1,321, 34 |
| With 1,000 or more payments | 213, 652 | 220, 360.5 | 215, 576 | 214, 635 |
| July payments on a pair with no earlier payment | 21.84% | 13.5% | 17.43% | 21.05% |

Two honest samples differ by about 70 sending banks, 30 receiving banks and 400 pairs (seeds 2026, 7 and 42).
The kept version stays about 2% short on pairs: it draws each payment on its own from the pairs' shares, while a
sample of the file takes payments without putting them back, which leaves slightly more distinct pairs.

## Checks of the 70 (seed 2026; two Swift samples, submitted, kept)

| Check | Two Swift samples | Submitted | Kept |
|---|---:|---:|---:|
| Payments per bank pair | 0.0018 | 0.1986 | 0.0169 |
| Receiving banks per sending bank | 0.0068 | 0.0957 | 0.0187 |
| Sending banks per receiving bank | 0.0080 | 0.0604 | 0.0165 |
| ORDERING_BIC8 | 0.0525 | 0.0962 | 0.0535 |
| BENEFICIARY_BIC8 | 0.0518 | 0.1106 | 0.0532 |
| BIC8_PATH | 0.7033 | 0.7894 | 0.7358 |
| Bank pair, by code | 0.4803 | 0.6208 | 0.4936 |
| Route step, by code | 0.4822 | 0.5446 | 0.5054 |
| Bank anywhere on the route, by code | 0.0327 | 0.0647 | 0.0336 |
| TRANSACTION_TYPE_CODE | 0.0024 | 0.0040 | 0.0015 |
| CURRENCY_CODE | 0.0076 | 0.0132 | 0.0072 |
| TOTAL_DURATION | 0.0034 | 0.0420 | 0.0408 |

Theil's U, gap to the Swift sample (seed 2026, submitted then kept): sending bank given receiving bank 0.0517,
0.0068; receiving bank given sending bank 0.0446, 0.0064; currency given receiving bank 0.0232, 0.0002; duration
given sending bank 0.0275, 0.0165. Column pairs over three times the floor: 55, 56 and 55 before; 41, 38 and 37
after. Mean gap over the 182 pairs: 0.0027 before, 0.0016 after (two Swift samples 0.0004). Currency given the
sending bank stays at 0.068.

Three checks of the accounts rose while their family, graph shape, fell from 0.0945 to 0.0602: share of a
bank's payments to its busiest receiver 0.1985 to 0.2059 (two Swift samples 0.0296), payments per sender and
receiver pair 0.0469 to 0.0522 (0.0006), payments per receiver account 0.0409 to 0.0439 (0.0015). The accounts
are the next step of the plan.
The targeted scorer's "banks and routes" group falls from 0.063 to 0.010; no targeted value rises by more than
0.004.

## Each card

- **N0.** Baseline on three seeds: `network.json`, entry "Submitted".
- **N1, version 1.** July payments on a new pair rise from 13.5% to 14.3% or 14.4% on the three seeds; total
  +0.03. Passes, and is made unnecessary by version 3.
- **N2, version 2.** Passes every rule; as expected it lacks the pairs with one payment (50.0% of pairs against
  58.4%) and 1,106 first banks.
- **N3, version 3.** Passes. First run with plain weights: receiving banks 6,936, 6,873 and 6,893 against 6,754,
  6,753 and 6,784. After the addendum (weights balanced until each last bank and each pair of countries is
  expected to receive its share; largest relative error 0.81 before, below 0.000001 after): 6,724, 6,688 and
  6,681, and the total rises on all three seeds.
- **N3b, pairs stored from ten payments.** 0.2 to 0.3 points below version 3 with all pairs of two or more
  payments; too many pairs with one payment (64.2% of pairs, 20.8% of payments). Not kept. It is 0.98 MB smaller.
- **Duration.** TOTAL_DURATION stood at 0.0437 before the calibration was fitted again and at 0.0408 after
  (submitted 0.0420).

## One check per rule inside its condition (new, `rule_checks.json`)

Mean of 13 checks: two Swift samples 0.0107; submitted 0.0216; kept version 0.0216. The network change does not
touch these rules. Largest: duration by number of banks 0.053 (two Swift samples 0.006), duration by payment type
0.054 (0.005), weekday by country of the sending bank 0.032 (0.012), amount by currency 0.031 (0.024), currency
by country of the first bank 0.041 (0.036).

## Package facts of the kept version

- Bytes of the candidate (code and model): 4,507,939 of 5,000,000.
- One million payments in 34 to 38 seconds on the Mac.
- No record equals a Swift record on seeds 2026, 7 and 42 (10,000,000 Swift records read each time).
- The candidate code with the submitted model writes the submitted output (SHA-256 `a6fc7654...`, seed 2026).
- Not done yet: the run in the judging image with the network off, the three ways of calling `main.py`, the rule
  map, and the ZIP. They belong to the next package.

## How to repeat

```bash
python scripts/candidate_code/bank_network_lines.py PACKAGE_FOLDER . CODE_FOLDER
python scripts/fit_bank_network.py PACKAGE_FOLDER/model.pkl network.pkl --version 3 --source SWIFT.parquet
python scripts/run_package_seeds.py CANDIDATE_FOLDER RUNS 11 12 13 14 --without v7_duration
python scripts/fit_duration_calibration.py quantiles uncalibrated.json RUNS/output-1?.csv
python scripts/fit_duration_calibration.py fit SOURCE_PROFILES.duckdb network.pkl uncalibrated.json timed.pkl
python scripts/network_measures.py SWIFT.parquet network.json NAME:SEED=FILE.csv
python scripts/rule_checks.py SWIFT.parquet rules.json NAME:SEED=FILE.csv
```

The generator calls the module from four lines in `synthetic_generator.py`; version 1 needs one line in
`endpoint_novelty.py`. Both are in
[`scripts/candidate_code/bank_network_lines.py`](../scripts/candidate_code/bank_network_lines.py) and are applied
to a copy of the package code, because the repository's generator files must equal the submitted ZIP until a new
package is built.
