# Final generator: results of scoring every column (30 November 2026)

Card: [final_generator_alignment_card_20261130.md](final_generator_alignment_card_20261130.md), committed before the runs.
Scorer: [`scripts/score_like_leaderboard.py`](../scripts/score_like_leaderboard.py). Reports for every step and seed:
[`outputs/final_round_20261130/aligned/`](../outputs/final_round_20261130/aligned/).

The scorer is our reading of the final-round case study, not the leaderboard: Swift has not published its features or
weights. Every distance below is a Jensen-Shannon distance between a generated file of 1,000,000 rows and a sample of
1,000,000 rows of the Swift file. The floor is the same distance between two samples of the Swift file.

## Result

| Mean distance, seed 2026 | Floor | Package before | Package after |
|---|---:|---:|---:|
| All 70 features | 0.0294 | 0.4521 | **0.1043** |
| Ordinary fields (14) | 0.0036 | 0.0318 | 0.0182 |
| Bank codes (8) | 0.2265 | 0.8774 | 0.3221 |
| Account text (10) | 0.0016 | 0.5224 | 0.0581 |
| Party text (28) | 0.0042 | 0.6026 | 0.1048 |
| Graph shape (10) | 0.0064 | 0.2085 | 0.0955 |
| Theil's U, mean gap over 182 column pairs | 0.0004 | 0.0084 | 0.0057 |
| Theil's U, largest gap | 0.0222 | 0.1135 | 0.0678 |

"Package before" is the clock-corrected package of commit `348dce9`. The bank-code floor is high because two samples
of the Swift file share few whole routes: `BIC8_PATH` alone differs by 0.7033 between them.

## What the raw columns showed

The earlier checks compared derived features (country of a bank, length of a route, share of a currency). Read as
written, the Swift columns follow rules the package did not:

- **Bank codes.** Every code is a four-digit number, the bank's country and a two-character ending. The package
  invented letter codes, so none of its 8,281 sending banks existed in the Swift file.
- **Accounts.** Every account starts with `_FAKE_`. An International Bank Account Number (IBAN) is the country,
  two check digits, the bank's four-digit number, eight zeros and a six-digit serial number.
- **Party text.** All uppercase and transliterated to plain Latin letters. The text runs on and is cut every 35
  characters (33 after a numbered prefix), with the cut marked in the token column. Consumers carry a first and a
  last name, businesses a business name. In about 92% of records the first line is a slash and the account without
  its prefix.
- **Duration.** Written with one decimal.
- **Days.** The package was fitted on payments before July, so its July weeks carried the wrong weights.
- **Receivers.** Receiver accounts repeat: 1,000,000 Swift payments use 414,240 receiver accounts. The package
  used 718,359; it now uses 443,145.

## Steps, each measured at 1,000,000 rows on seed 2026

| Step | All 70 | Ordinary | Bank codes | Account text | Party text | Graph | Kept |
|---|---:|---:|---:|---:|---:|---:|---|
| Package before | 0.4521 | 0.0318 | 0.8774 | 0.5224 | 0.6026 | 0.2085 | |
| 1 to 4. Swift bank codes, `_FAKE_` prefix, one-decimal duration, daily volumes of the whole file | 0.3471 | 0.0184 | 0.3504 | 0.2281 | 0.6026 | 0.2085 | yes |
| Trial: the same without the step that adds new bank pairs | 0.3478 | 0.0183 | 0.3292 | 0.2278 | 0.6025 | 0.2307 | no: the mean rises |
| 5. Party text written in the Swift format | 0.1614 | 0.0184 | 0.3504 | 0.2281 | 0.1382 | 0.2085 | yes |
| 6. Account formats by the bank's country; new pairs end at banks by how much they receive | 0.1208 | 0.0181 | 0.3324 | 0.0579 | 0.1046 | 0.2037 | yes |
| 7. Receivers: a few regulars by rank, the rest spread over the bank's accounts | 0.1057 | 0.0182 | 0.3241 | 0.0581 | 0.1048 | 0.1034 | yes |
| 8. Left-out and renamed banks drawn by how busy they are | 0.1043 | 0.0182 | 0.3221 | 0.0581 | 0.1048 | 0.0955 | yes |

Steps 1 to 4 were measured together, not one by one as the card says. Steps 6 to 8 are not on the card: they were
chosen from the feature table after step 5 and judged by the same rule. The six numbers of the receiver model in
step 7 (share to regulars 0.6, rank exponent 0.9 and four numbers for the spread between banks) were set by trial
against the graph features of this scorer on the Swift sample of seed 2026; they are not estimated from the file by
a stated method. In steps 7 and 8 account text and party text rise by 0.0002 (0.0579 to 0.0581 and 0.1046 to
0.1048); the rule of the card looks at the family a step targets, here graph shape, and at the mean, and both fall.

## Final package on three seeds

| Mean distance | Floor | Seed 2026 | Seed 7 | Seed 42 |
|---|---:|---:|---:|---:|
| All 70 features | 0.0294 | 0.1043 | 0.1045 | 0.1043 |
| Ordinary fields | 0.0036 | 0.0182 | 0.0182 | 0.0182 |
| Bank codes | 0.2265 | 0.3221 | 0.3221 | 0.3220 |
| Account text | 0.0016 | 0.0581 | 0.0580 | 0.0590 |
| Party text | 0.0042 | 0.1048 | 0.1049 | 0.1041 |
| Graph shape | 0.0064 | 0.0955 | 0.0962 | 0.0965 |
| Theil's U, mean gap | 0.0004 | 0.0057 | 0.0057 | 0.0055 |
| Theil's U, largest gap (`CURRENCY_CODE` given `ORDERING_BIC8`) | 0.0222 | 0.0678 | 0.0681 | 0.0684 |

The three seeds change the generator only; all three are compared with the same Swift sample.

## Conditions of the card

| Condition | Result |
|---|---|
| Holds on seeds 2026, 7 and 42 | Yes (table above) |
| No record equal to a Swift record on all 20 fields | 0 of 10,000,000 Swift records share a digest with any of the 1,000,000 generated records, on each of the three seeds ([`scripts/record_digests.py`](../scripts/record_digests.py); numbers compared as numbers). The join on all 20 fields in the evaluator of the release notes also finds 0 on each seed |
| Unit tests | 83 pass (Python 3.13.18, DuckDB 1.5.4, AnyAscii 0.3.3, pycountry 26.2.16). With DuckDB 2.0.1 three older tests of the research export stop on a syntax change; the package does not use DuckDB |
| At most 5 MB uncompressed | 4,870,367 bytes in 19 files; the model file is 4,605,109 bytes |
| 1,000,000 rows within 60 minutes in the judging image, network off | 43.0 seconds on an Apple-silicon laptop with 4 processor cores and 5 GB given to the container; seeds 7 and 42 took 43.8 seconds each |

Package: `PEARSEN_generator_aligned.zip`, SHA-256
`ed89f1aeca7a33156cc21d0d1aa88acc2f42d4273b395a18dea2b81d578be3d2`. Its output for the packaged seed, SHA-256
`c4f5f24938288c447e5a4997d54a5e08e6b299ae7438de231f30b97b1fac24ad`, has 1,000,000 rows and the 20 columns in the
order of the Swift file. Three runs gave the same bytes: two on Linux x86-64 with NumPy 2.5.3 and pandas 3.0.5, one
in the judging image on ARM with NumPy 2.5.5 and pandas 3.1.1. The outputs of seeds 7 and 42 also match between the
two environments.

Judging image: `quay.io/jupyter/scipy-notebook`
(`sha256:21b93d2df02daa665b11442282d01f96d5a639e8ca9045cfd296e2896709b2fc`) with AnyAscii, Faker, Geopandas,
Polars and Pycountry installed by `pip`. Swift's own image may carry other versions of the five additions.

## The same package on the evaluator of the release notes

[`scripts/evaluate_final_generator.py`](../scripts/evaluate_final_generator.py), with the three reference samples the
[release notes](final_generator_release_20261130.md) use. Medians over seeds 2026, 7 and 42; reports in
[`outputs/final_round_20261130/`](../outputs/final_round_20261130/) (`aligned-*.json`).

| Measure | Swift sample | Compact V12 of the release notes | Aligned package |
|---|---:|---:|---:|
| New July endpoint pairs, routes of three or more banks | 34,727 | 39,330 | 40,797 |
| Of those, used once in July | 32,293 | 38,712 | 40,082 |
| July unlabelled payments going to each bank's most-used receiver, payment-weighted across banks | 18.13% | 8.35% | 17.16% |
| Median Jensen-Shannon distance across 36 features | | 0.1055 | 0.0200 |
| Median absolute gap across directional Theil's U comparisons | | 0.00247 | 0.00129 |

The release rule holds on every seed: both new-pair errors are below the compact baseline's, the seven protected
route distances are inside their limits, no row is invalid and no record equals a Swift record. The aligned package
makes 6,024 to 6,327 more new pairs than the Swift sample on the three seeds (about 17%); compact V12 made 4,209 to
10,678 more. The full pooled V10 model, which does not fit in 5 MB, is at a median distance of 0.0090.

Three of the protected distances stay far from the full model because the 5 MB model dropped their tables: route
profile 0.165 (full model 0.018), corridor 0.147 (0.085; two Swift samples are 0.083 apart) and duration band 0.105
(0.004). Conversions are at 0.022 (0.002).

## Largest gaps that remain (seed 2026; floor in brackets)

| Feature | Distance |
|---|---:|
| `ORDERING_TOKENS`, characters | 0.2109 (0.0101) |
| `ORDERING_DETAILS`, characters | 0.2026 (0.0083) |
| Share of a bank's payments to its busiest receiver | 0.2014 (0.0296) |
| Payments per bank pair | 0.1992 (0.0018) |
| `BENEFICIARY_TOKENS`, characters | 0.1948 (0.0098) |
| Bank anywhere on the route, by code | 0.1934 (0.0327) |
| `BENEFICIARY_TOKENS` and `ORDERING_TOKENS`, digits | 0.1645 and 0.1627 (0.0042 and 0.0038) |
| `TOTAL_DURATION`, bins of a tenth of a power of ten | 0.1159 (0.0034) |
| `BENEFICIARY_ACCOUNT`, characters | 0.1103 (0.0026) |
| `USD_AMOUNT`, cents | 0.0524 (0.0060) |

Known causes: the package uses 5,181 sending banks where the Swift sample has 6,894 (receiving: 6,325 against
6,746); IBAN bodies are random digits, not the bank number, zeros and a serial number; names and addresses come from
Faker, whose lengths differ from the file's; AnyAscii writes some scripts differently from the file; the duration
tables lost detail when the model was reduced to 5 MB.

## Limits

- The leaderboard's features and weights are not published. A lower score here does not guarantee a lower score
  there.
- The party-text layouts, the bank list and the daily volumes are counted from the whole file, July included. The
  remaining tables are still the fit on payments before July.
- The model file now holds the list of Swift bank codes. It is built on the team's computer. Until the evening of
  30 November 2026 it was kept out of this repository; the submission ZIP that contains it was then added at
  [`submission/`](../submission/README.md) by the team's decision, and the repository stays private.

## Renamed package (30 November 2026, evening)

The submission package is now `PEARSEN_generator.zip`, SHA-256
`c89f9464edd023b09a5bfc63213e3e6fb57c5c661bbd4b09200f616406585c67`, 4,830,719 bytes in 15 files. Same model file and
same code as the package above, with three changes: `v8_fidelity.py`, `v9_fidelity.py` and `v10_fidelity.py` renamed
`weekly_targets_and_scam_routes.py`, `scam_senders.py` and `romance_first_payment.py`; version names and rule codes
removed from the first lines of the packaged modules and from the message in `main.py`; and four modules the model
never loads left out (`population_refinements.py`, `supported_fidelity.py`, `receiver_affiliations.py`,
`scam_senders.py`). A trace of a run showed those four are not imported. In the judging image the output is the same,
byte for byte, on seeds 2026, 7 and 42 (43.3, 44.1 and 43.2 seconds), so every score and check above holds for it.
83 unit tests pass.

The 5 MB model leaves out the large tables of the first-round model, which switches their rules off: three-bank
route tables (119 MB pickled), receiver tables (119 MB and 69 MB), two-bank currency tables (84 MB), the sender roster
(21 MB) that the scam-sender rule needs, and bank-and-next-bank timing (9 MB). Sizes in
[`outputs/final_round_20261130/aligned/model_budget.json`](../outputs/final_round_20261130/aligned/model_budget.json).

The ZIP is in the repository at [`submission/PEARSEN_generator.zip`](../submission/README.md).
`tests/test_submission_package.py` checks it against the verification record and against the code in the repository.

## Superseded the same evening

The package above (`c89f9464`) skipped the duration calibration and the amount refinement of the first round. The
package in `submission/` since then (`14008a8a`) runs them: all 70 features 0.1027, ordinary fields 0.0100,
`TOTAL_DURATION` 0.0391. See [final_generator_refinement_block_results_20261130.md](final_generator_refinement_block_results_20261130.md).
