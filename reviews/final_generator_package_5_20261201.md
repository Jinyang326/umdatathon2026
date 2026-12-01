# Package 5: results (1 December 2026, evening)

`submission/PEARSEN_generator.zip`: SHA-256 `fab4033e6a6824e16af9d4410004223364cab93026992c38777e2736bfdcc8ec`,
4,943,611 bytes uncompressed (limit 5,000,000), 16 files. A verified variant, package 5b (`1d079750`, 4,943,678
bytes), adds the sender refit (C1) and is kept outside the repository. Card:
[package 5 card](final_generator_package_5_card_20261201.md). Records:
[`package_5/`](../outputs/final_round_20261201/package_5/), [`package_5b/`](../outputs/final_round_20261201/package_5b/).

## Scores (seeds 2026, 7, 42)

| | Our scale | Theil's U mean gap (182 pairs) | Pairs over three times the two-sample gap |
|---|---|---|---|
| Two Swift samples | 94.32 | 0.0004 | |
| Package 4 | 92.95, 92.97, 92.90 | 0.0013, 0.0012, 0.0013 | 37, 41, 34 |
| Package 5 | 92.96, 92.96, 92.92 | 0.0011, 0.0010, 0.0013 | 34, 38, 36 |
| Package 5b | 92.96, 92.98, 92.95 | 0.0011, 0.0010, 0.0013 | 34, 38, 36 |

On the 70 checks the gain is small. The changes act mostly on what the 70 checks do not price: dependence between
columns, keyword frequency and order, and ranked account activity.

## The changes, against their pass lines

| # | Change | First measure: package 4 against the new package | Pass |
|---|---|---|---|
| A | Romance victims by country | Anomaly type given currency, Theil's U gap: 0.046, 0.052, 0.054 to 0.002, 0.005, 0.013 | Yes. Mean Theil's U gap falls on all three seeds |
| B | Hour tables by the first bank's country | Hour given ORDERING_BIC8: 0.0054, 0.0058, 0.0059 to 0.0011, 0.0014, 0.0015 | Yes. Hour of the week rises by 0.0011 to 0.0013 (limit 0.002) |
| D | 6,000 text layouts | Party text family: 0.0624, 0.0611, 0.0644 to 0.0614, 0.0607, 0.0617 | Yes. Token types (sender) 0.037, 0.033, 0.034 to 0.031, 0.023, 0.027; pairs of consecutive token types 0.061, 0.060, 0.061 to 0.052, 0.048, 0.053 |
| C1 | Sender reuse with the ranked share and a slope by bank size (package 5b only) | Ranked share of sender accounts: 0.049, 0.041, 0.059 to 0.032, 0.010, 0.021 (two Swift samples 0.003); sender accounts 145,108 to 155,653 (Swift sample 150,891) | No, narrowly: the graph-shape family falls on seeds 7 and 42 and rises on seed 2026, 0.0281 to 0.0285. The written plan's rule (no check worse by more than the two-sample distance, 0.0064 for the family) is met |
| C2 | Receiver reuse fitted the same way | Receiver accounts 348,435 to 410,565 (Swift sample 414,240) in the fit's redraw; the busiest receiver's share 0.098 to 0.123 | No: the two must improve together. Not built |

Costs left by A: the anomaly type given ORDERING_BIC8 rises from 0.007, 0.001, 0.009 to 0.042, 0.024, 0.039 (two
Swift samples 0.006). In the file every romance payment's ORDERING_BIC8 is its first bank, as in the package. The
rise suggests the other anomaly types are spread over too few banks and currencies: in one million payments the
file has duplicate payments at 54 receiving banks and the package at 25. Not tested yet.

## Facts behind A and B (whole Swift file)

- Romance series by country of the first bank: India 96, China 86, United States 24, Nigeria 16, Indonesia 16,
  Pakistan 16, Brazil 14 of 500 (95 countries). Ordinary payments start in the United States (15.8%), Switzerland
  (7.9%) and the United Kingdom (6.6%). Romance currency: INR 17.3%, CNY 17.2%; home currency of the first bank's
  country in 94.8% of romance payments.
- Where ORDERING_BIC8 is not the first bank (498,399 payments), Theil's U of the hour given the first bank's
  country is 0.048 and given ORDERING_BIC8's country 0.002.

## Package checks (both packages)

- Judging image, network off: 47.5, 45.8, 46.7 seconds (5b: 48.0, 46.8, 49.5).
- Three ways of calling `main.py`: the same output (5: `dfebcf19...`; 5b: `fd9e2313...`).
- Linux x86-64 (NumPy 2.5.3, pandas 3.0.5): the same bytes on all three seeds.
- No record equal to a Swift record on 20 fields, on each seed.
- Package 4's model with the new code writes package 4's output (`708adc01...`): the new entries change nothing
  when they are absent.
- Rule map rebuilt from package 5: 50 entries on, 7 replaced, 13 off.

## Left

Text lines (DETAILS of five lines: 2.3% against 4.7% for senders), receiver reuse (a formula that keeps the busiest
receiver's share while adding one-off accounts), the spread of duplicates and other anomaly types, cents of the
amount (0.016 against 0.006) and hour of the week (0.016 against 0.007).
