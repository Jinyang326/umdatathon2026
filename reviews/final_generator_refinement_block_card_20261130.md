# Test card: the refinement block the 5 MB model never reaches (30 November 2026)

Written before any run of the candidate.

## What was observed in the submitted package

Package `submission/PEARSEN_generator.zip` (SHA-256 beginning `c89f9464`). In `PaymentGenerator.chunk` of
`synthetic_generator.py`, the refinement of unlabelled payments is written inside the condition that the two-bank
currency tables are in the model:

```
if 'two_bank_currency_tables' in m:
    ... currency of two-bank payments ...
    if 'v7_fit' in m:
        currency by route      (needs v7_currency)
        duration calibration   (needs v7_duration)
        amount refinement      (needs v7_amount_offset, v7_cent, v7_rates)
```

The 5 MB model leaves out `two_bank_currency_tables` (84 MB) and `v7_currency` (9 MB) but keeps `v7_duration`,
`v7_amount_offset`, `v7_cent` and `v7_rates`; `scripts/compact_final_model.py` names them among the tables to keep.
A traced run of 20,000 rows of the package shows that `calibrate_duration`, `reprice_ordinary` and `route_currency`
are never called. So three parts of the first-round generator do not act in the package:

- the calibration of durations by route length;
- the amount refinement: the offset by sender country and customer types, one exchange rate per currency and day,
  and the share of one-cent amounts;
- the currency by route (its table is not in the model, so it cannot run in 5 MB).

## Change under test

Run the refinement whenever `v7_fit` is in the model, each part only when its own table is there. A model that
carries the two-bank currency tables follows exactly the same calls as before. No table is added: the package stays
at the same size.

## Why it might not help

The calibration curves and the amount offsets were fitted against the first-round model's own durations and
amounts. The 5 MB model has smaller timing tables, so the curves may be applied to a different starting
distribution and miss.

## Runs (each 1,000,000 rows, seed 2026, scored with `scripts/score_like_leaderboard.py`)

| Run | Duration calibration | Amount refinement |
|---|---|---|
| Submitted package | off | off |
| A | on | off |
| B | off | on |
| C | on | on |

Only `USD_AMOUNT` and `TOTAL_DURATION` of unlabelled payments can change: the refinement draws nothing from the
generator's random stream. The run must confirm that every other column is the same as in the submitted output.

## Reading the result

- A part is kept if the mean distance of the features of its column falls (`TOTAL_DURATION` for A, `USD_AMOUNT` for
  B) and the mean over all 70 features does not rise.
- The candidate (the kept parts together) must then hold on seeds 7 and 42 and pass the conditions of the alignment
  card: no record equal to a Swift record on all 20 fields, unit tests, at most 5 MB, 1,000,000 rows within
  60 minutes in the judging image with the network off, and the release rule of the earlier evaluator
  (`scripts/summarize_final_comparison.py`) with no failed check.
- If neither part is kept, the package stays as submitted and the rule map states that these parts are off.

The ZIP in `submission/` changes only after the team confirms.

## Added after runs A to C, before run D

Run C raised one column pair: Theil's U of `ANOMALY_TYPE` given the duration band went from 0.0113 to 0.0292, where
the Swift sample has 0.0130. The calibration acts on unlabelled payments only, so labelled payments keep the
uncalibrated durations and the duration band starts to give the label away.

In the Swift file, labelled payments without a hidden route part follow the durations of their route like
everyone else: with two banks, the median duration is 39 seconds for unlabelled payments, 40 for typing mistakes
and 43 for recalls; the three scam types are slower (434 to 1,051 seconds), as their receiving banks are.

| Run | Duration calibration | Amount refinement |
|---|---|---|
| D | on, for labelled payments too | on |

D is kept over C if Theil's U of `ANOMALY_TYPE` given the duration band moves back towards the Swift value and the
mean over all 70 features does not rise against C. Payments of one duplicate or romance group keep equal durations,
because the calibration is the same function of the duration for a given route length.

## Added after run D, before run E

Runs A to D leave `TOTAL_DURATION` at 0.0791 (floor 0.0034). The calibration curves in the model were fitted in
the first round against the durations of that round's parent model. The size reduction then kept the fixed delays
only for the bank pairs left in the route catalogue, so the 5 MB model starts from other durations than the curves
expect.

| Run | Duration calibration | Amount refinement |
|---|---|---|
| E | on for every payment, with curves fitted again for the 5 MB model | on |

The new curves are fitted exactly as in the first round (`payment_fidelity.duration_quantiles` and `fit_curves`):
1,001 quantiles of the duration by number of banks, unlabelled payments before July, Swift file against the
model's own uncalibrated output. The uncalibrated output is 4,000,000 rows from seeds 11 to 14, which are not the
seeds used for scoring. The table replaces the old one; the size of the package must stay within 5 MB.

E is kept over D if the distance of `TOTAL_DURATION` falls, the mean over all 70 features does not rise and the mean
gap of Theil's U does not rise. July is not used for the fit, so the score against the whole file also checks the
curves on a month they did not see.
