# The refinement block the 5 MB model never reached: results (30 November 2026)

Card: [final_generator_refinement_block_card_20261130.md](final_generator_refinement_block_card_20261130.md); every
run was written on it before it was made. Reports:
[`outputs/final_round_20261130/refinement_block/`](../outputs/final_round_20261130/refinement_block/) (runs A to D) and
[`outputs/final_round_20261130/submitted/`](../outputs/final_round_20261130/submitted/) (run E, now the package).

## Result

The package of the same morning (SHA-256 beginning `c89f9464`) skipped the calibration of durations and the amount
refinement of the first round: their code sat inside the condition that the two-bank currency tables are in the
model, and the 5 MB model has no such tables. With the block opened and the duration curves fitted again for the
5 MB model, the package is closer to the Swift file on every seed. It replaces the earlier one in
[`submission/`](../submission/README.md) (SHA-256 beginning `14008a8a`).

| Mean Jensen-Shannon distance, 1,000,000 rows | Floor | Before, seeds 2026 / 7 / 42 | After, seeds 2026 / 7 / 42 |
|---|---:|---:|---:|
| All 70 features | 0.0294 | 0.1043 / 0.1045 / 0.1043 | 0.1027 / 0.1028 / 0.1026 |
| Ordinary fields (14) | 0.0036 | 0.0182 / 0.0182 / 0.0182 | 0.0100 / 0.0101 / 0.0100 |
| `TOTAL_DURATION` | 0.0034 | 0.1159 / 0.1166 / 0.1173 | 0.0391 / 0.0397 / 0.0394 |
| `USD_AMOUNT`, cents | 0.0060 | 0.0524 / 0.0526 / 0.0527 | 0.0150 / 0.0162 / 0.0162 |
| `USD_AMOUNT`, amount bins | 0.0059 | 0.0102 / 0.0111 / 0.0110 | 0.0093 / 0.0102 / 0.0102 |
| Theil's U, mean gap over 182 column pairs | 0.0004 | 0.0057 / 0.0057 / 0.0055 | 0.0046 / 0.0047 / 0.0044 |

Bank codes, account text, party text and graph shape are unchanged to the last digit: only `USD_AMOUNT` and
`TOTAL_DURATION` differ between the two outputs.

## Runs on seed 2026

| Run | Duration calibration | Amount refinement | All 70 | Ordinary fields | `TOTAL_DURATION` | Cents | Theil mean gap | Kept |
|---|---|---|---:|---:|---:|---:|---:|---|
| Package before | off | off | 0.1043 | 0.0182 | 0.1159 | 0.0524 | 0.00570 | |
| A | on, unlabelled payments | off | 0.1038 | 0.0156 | 0.0791 | 0.0524 | 0.00571 | yes |
| B | off | on | 0.1038 | 0.0155 | 0.1159 | 0.0150 | 0.00570 | yes |
| C | on, unlabelled payments | on | 0.1032 | 0.0128 | 0.0791 | 0.0150 | 0.00571 | |
| D | on, every payment | on | 0.1032 | 0.0128 | 0.0791 | 0.0150 | 0.00564 | over C |
| E | on, every payment, curves fitted again | on | 0.1027 | 0.0100 | 0.0391 | 0.0150 | 0.00463 | over D |

- **A and B change one column each.** A changed 849,335 durations and nothing else; B changed 961,371 amounts and
  nothing else; no labelled payment changed in either.
- **C to D.** With the calibration on unlabelled payments only, Theil's U of `ANOMALY_TYPE` given the duration band
  rose from 0.0113 to 0.0292 (Swift sample 0.0130): the duration started to give the label away. Calibrating every
  payment brings it to 0.0108; 522 labelled durations changed.
- **D to E.** The curves in the model were fitted in the first round against that round's durations. Fitted again
  for the 5 MB model, on 2,838,848 unlabelled payments before July from seeds 11 to 14, they halve the remaining
  distance. Against the package before, the largest gains among column pairs are `PARTICIPANT_COUNT` given the
  duration band (gap down by 0.049), `TRANSACTION_TYPE_CODE` given the duration band (0.045) and
  `CURRENCY_CONVERSION_COUNT` given the duration band (0.032). The largest loss is the duration band given
  `BENEFICIARY_BIC8` (gap up by 0.0015).

What is left of the duration distance sits under 25 seconds: durations of 2 and 3 seconds are 0.17% of the Swift
sample and absent from the output, and equal short durations cannot be split by a curve.

## Conditions of the card

| Condition | Result |
|---|---|
| Holds on seeds 7 and 42 | Yes (first table) |
| No record equal to a Swift record on all 20 fields | 0 of 10,000,000 on seeds 2026, 7 and 42 by the join on 20 fields; 0 by digests on seeds 2026 and 7. The digest run for seed 42 stopped when the external drive with the Swift file was disconnected |
| Unit tests | 90 pass (Python 3.13.18, DuckDB 1.5.4), with a new test that fails on the earlier code |
| At most 5 MB uncompressed | 4,840,873 bytes in 15 files; the model file is 4,614,893 bytes |
| 1,000,000 rows within 60 minutes in the judging image, network off | 44.7 seconds; seeds 7 and 42: 44.1 and 45.5 |
| Same output elsewhere | Same bytes on Linux x86-64 with NumPy 2.5.3 and pandas 3.0.5, for the three seeds |
| Release rule of the earlier evaluator | No failed check |

On the earlier evaluator (medians of three seeds), the duration band moved from 0.105 to 0.029 (full first-round
model 0.004) and the median gap of Theil's U from 0.00129 to 0.00066. New July pairs, the busiest-receiver share and
the median distance over its 36 features (0.0200) are unchanged.

## What changed in the code and the model

- `synthetic_generator.py`: the refinement of unlabelled payments runs whenever `v7_fit` is in the model, each part
  when its own table is there. A model with the two-bank currency tables makes the same calls as before.
- `scripts/fit_duration_calibration.py`: fits the curves for a reduced model from its own uncalibrated output and the
  calibration database, with the functions of the first round. The model gains the switch that calibrates labelled
  payments too. The model file grew by 9,784 bytes.
- `scripts/run_final_candidate.py --without TABLE`: output with a table left out, used for the uncalibrated run.

## Limits

- The currency refinement by route and the two-bank currency tables stay off: their tables (9 MB and 84 MB) are not
  in the model.
- The amount offsets were fitted in the first round against that round's amounts and are used as they are.
- The scorer is our reading of the case study; Swift has not published its features or weights.
