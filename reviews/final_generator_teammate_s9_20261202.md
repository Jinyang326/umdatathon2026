# Package 8: the teammate's s9 with whole-second durations (2 December 2026)

`submission/PEARSEN_generator.zip`, SHA-256 `628ed21539ca96f6df8c4551450ae0fe5a5dd83e4305bda34aa59602d4238932`,
4,611,021 bytes uncompressed, 16 files. The teammate's s9 code and model, with this repository's `main.py` and the
AnyAscii fallback in `party_text.py`. Record: [outputs/final_round_20261202/package_8/](../outputs/final_round_20261202/package_8/).

The checks below were run before this note was written; no test card was committed before them. The card for the
duration change is [final_generator_duration_format_card_20261202.md](final_generator_duration_format_card_20261202.md).

## Why the duration changed
Three uploads of package 7 showed "failed" (`bd5a1bce`, `803142b3`, `1136cd3d`). The Swift file writes TOTAL_DURATION
as a whole number in all 10,000,000 records ("34"); package 7 wrote "34.0" in every record. Read with Polars 2.2.0 or
pandas 3.1.1 (the organisers' versions), the column is an integer in the Swift file and a decimal in output.csv, so
stacking the two files, joining them on all columns and reading output.csv with the Swift file's column types all
fail. `main.py` now writes `CAST(dur AS INTEGER)`; every duration was already a whole number, so no value changes.

## What s7 to s9 add (fit records in the model, cut-off 1 July 2023)
- s7: senders of banks in Arab countries carry Arabic-script names; company names from the full pool; a share of
  one-time senders.
- s8: bank pairs drawn by binomial counts of the stored pairs; a pair outside the list used once.
- s9: receiver repeats split into the busiest receivers and the tail; words between pieces of party text placed by
  the pieces beside them; amount offsets fitted again and a 0.2% spread of exchange rates.

Left out: package 7's romance victims by country. With it, anomaly type given currency 0.043 to 0.035, but anomaly
type given ORDERING_BIC8 0.002 to 0.059 (seed 7), and the total 93.724 to 93.723. In the Swift file romance counts
follow bank volume within the victim's country (correlation 0.98 in India, 0.96 in China).

## Results (our scale; seeds 2026, 7, 42; two Swift samples 94.32)
| | Total | Features | Graph | Text | Theil's U mean gap | Rule checks |
|---|---|---|---|---|---|---|
| Package 7 | 93.51, 93.51, 93.49 | 91.15 | 98.55 | 97.04 | 0.0012, 0.0011, 0.0011 | 0.0128, 0.0131 |
| Package 8 | 93.74, 93.74, 93.70 | 91.19 | 99.14 | 97.59 | 0.0009, 0.0008, 0.0009 | 0.0129, 0.0125, 0.0127 |
Groups for seed 2026. Larger moves: payments per bank pair 0.011 to 0.001; receiver accounts per receiving bank 0.025
to 0.015; uppercase letters in receiver text down 0.044; anomaly type given BENEFICIARY_BIC8 0.034 to 0.005.
Worse: anomaly type by sender type and currency 0.008 to 0.009-0.011; sender words up 0.003.
Receiver texts with "@" per million: Swift 16,568, package 8 16,887 (package 7 1,520); sender texts 19,741 and 19,458; the receivers' countries differ
(the Swift file: banks in MR, MQ, MO, MK, MM, MU, GW, MT).

## Checks
- Judging image with Unidecode, network off: 51.3, 50.9, 51.9 seconds; peak memory 819 MB; three ways of calling and
  `python main.py` from another folder give the same bytes (`3f41b403`); unpacked as root and run as jovyan, exit 0.
- Five libraries only, 2 processor cores, 2 GB: exit 0.
- Cloud Linux gives the same records on the three seeds.
- All 20 column types equal to the Swift file's; stacking, joining and reading with the Swift types succeed; no value
  shape outside the Swift file.
- No record equal to a Swift record on the three seeds (the whole file, all 20 columns as text).
- `scripts/build_final_zip.py` builds the tested bytes from this repository.

## Still open
Romance currency (above); "@" receivers by country; sender party text (the largest gap, about 0.3 points); graph shape
0.009 to 0.011 against 0.006.

## Addendum, 2 December 2026: the upload failed
Package 8 was uploaded at 1:18:37 PM (Malaysian time) and showed "failed" about ten minutes later, as the four uploads
of the morning did. Whole-second durations did not make it score; the cause is not known. Package 9
([s10](final_generator_teammate_s10_20261202.md)) replaces it in `submission/`.
