# Package 9: the teammate's s10, built on package 8 (2 December 2026)

`submission/PEARSEN_generator.zip`, SHA-256 `a0f45e998958702620c26251660d0cdd1e623ea41f3a8c617e7813775b269658`,
4,744,539 bytes uncompressed, 16 files: the teammate's ZIP as sent. Twelve files are package 8's; `party_text.py`,
`synthetic_generator.py`, `notebook_support.py` and `model.pkl` changed. `main.py` is package 8's (durations as whole
seconds). Record: [outputs/final_round_20261202/package_9/](../outputs/final_round_20261202/package_9/). The checks
below were run before this note was written; no test card was committed before them.

## What s10 adds (fit record in the model, cut-off 1 July 2023)
- TOKENS mark a line break wherever a cut splits two characters that are not spaces; the first line of a numbered
  layout keeps an unnumbered piece in the right place.
- Sender layouts follow the customer type and whether the account is an IBAN (four groups).
- Countries are written with Swift's own names (for example UNITED GREAT BRITAIN AND NORTHERN IRELAND).
- The receiver's country follows the receiving bank's country and the receiver's customer type.
- Round amounts: a leading figure under 3.25 rounds to 1, under 7.55 to 5 (were 3 and 7.5).
- Romance victims bank at the 215 banks of the 341 romance series before July and pay in their home currency in
  94.7% of series.

## Results (our scale; seeds 2026, 7, 42; two Swift samples 94.32)
| | Total | Text | Features | Graph | Theil's U mean gap | Rule checks |
|---|---|---|---|---|---|---|
| Package 8 | 93.74, 93.74, 93.70 | 97.59 | 91.19 | 99.14 | 0.0009, 0.0008, 0.0009 | 0.0129, 0.0125 |
| Package 9 | 93.80, 93.79, 93.75 | 97.93 | 91.19 | 99.14 | 0.0009, 0.0008, 0.0009 | 0.0126, 0.0123, 0.0125 |
Groups for seed 2026. Party text family 0.032 to 0.028; targeted party text 0.018 to 0.014; anomaly type by sender
type and currency 0.0107 to 0.0093. Worse (seed 2026): sender token uppercase +0.0105, sender detail other characters
+0.0083, receiver uppercase +0.0049.
Romance trade: anomaly type given CURRENCY_CODE gap 0.043-0.055 to 0.005-0.015 (two Swift samples 0.010), anomaly type
given ORDERING_BIC8 gap 0.002-0.021 to 0.036-0.052 (two Swift samples 0.006); the mean over 182 pairs is unchanged.

## Checks
- Judging image with Unidecode, network off: 56.2, 72.5, 69.0 seconds; peak memory 824 MB; three ways of calling and
  `python main.py` from another folder give the same bytes (`4999f1e0`); unpacked as root and run as jovyan, exit 0.
- Five libraries only, 2 processor cores, 2 GB: exit 0. Cloud Linux gives the same bytes on the three seeds.
- All 20 column types equal to the Swift file's; stacking, joining and reading with the Swift types succeed.
- No record equal to a Swift record on the three seeds (the whole file, all 20 columns as text).
- `scripts/build_final_zip.py` builds `b6ddbff6` from the same files (different compression); the ZIP kept is the one
  that was run.

## Leaderboard
Package 8 was uploaded at 1:18:37 PM and failed within about ten minutes, like the four uploads of the morning. It
passes every check above, so the cause is not known; the organisers have been asked for the error.
