# Package 7: the teammate's package s5 with the Unidecode spelling (1 December 2026)

Card: [final_generator_teammate_s5_card_20261201.md](final_generator_teammate_s5_card_20261201.md), written before the runs.

## What package 7 is
`submission/PEARSEN_generator.zip`, SHA-256 `bd5a1bce8d5a12f61661de40751998ac3eb9640089720a4a1419429aa67f31f5`,
4,575,865 bytes uncompressed, 16 files. The code of this repository (the teammate's three s5 files merged with the
code of package 6, and the Unidecode spelling); the model is the teammate's model from `PEARSEN_generator_pkg4_s5.zip`
(SHA-256 fae216cd..., model 4,302,958 bytes) as he built it. Against package 6 it adds, all fitted on payments before
July:

- The day of a payment follows the weekday profile of the first bank's country, matched to the file's daily volumes
  (`country_weekday_calendar`).
- Romance victims by country: the country of the first bank is drawn from 341 series in 80 countries, then a bank of
  that country, with its home currency in 95% of series (`romance_sender_country`).
- A bank's second account format is never its first account (`second_format_tail_only`, 465 banks).
- Cents, rates and the share of whole amounts fitted again; duration tables fitted again (`step5_fit`).
- Party text: post codes, words next to the street and free words follow the masks and lengths of the party's
  country (`party_text_v3_fit`, 1,500,000 payments).

With the s5 model, the code of this repository writes the same bytes as the tested s5 with Unidecode (seed 7,
SHA-256 beginning `6910da8a` in both).

## Results (Mac, judging image with Unidecode added, seeds 2026, 7, 42)
| Version | Our scale | Mean | Theil's U mean gap | Rule checks (mean distance) |
|---|---|---|---|---|
| Package 6 | 93.382, 93.403, 93.382 | 93.389 | 0.00125 | 0.0147, 0.0149, 0.0148 |
| s5 as sent | 93.517, 93.515, 93.496 | 93.509 | 0.00114 | 0.0128, 0.0131, 0.0130 |
| **Package 7** (s5 with Unidecode) | 93.514, 93.513, 93.492 | 93.506 | 0.00114 | 0.0128, 0.0131, 0.0130 |

Two Swift samples: 94.32 on our scale, Theil's U floor 0.0004, rule checks 0.0107.

Against package 6 the text group gains 0.47 to 0.62 points by seed, features 0.06, graph within 0.001. Largest moves
(seed 2026): digits of ORDERING_DETAILS and BENEFICIARY_DETAILS, uppercase letters of ORDERING_TOKENS and
ORDERING_DETAILS. Theil's U: duration band given the sending bank 0.020 to 0.007, given the receiving bank 0.008 to
0.002, anomaly type given currency 0.053 to 0.039, weekday given ORDERING_BIC8 to zero (seed 7); anomaly type given
ORDERING_BIC8 rises from 0.018 to 0.048, the same cost the romance-victim rule of package 5 showed.

The card's rules hold for both: mean above package 6, Theil's U better, no group worse by over 0.05 points on any
seed. Unidecode costs 0.003 points (under the 0.02 kept for package 6), so package 7 keeps the spelling of the file.

## Checks
- Judging image (network off, 4 processor cores, 5 GB): 51 to 52 seconds per seed; the three ways of calling
  `main.py` give the bytes of seed 2026; 20 columns; peak memory 813 MB (seed 7, 47 seconds).
- Linux x86-64 in the cloud: the same bytes as the judging image on the three seeds.
- No output record equal to a Swift record on the three seeds (0 of 10,000,000), for s5 and for package 7.

## Still open
On seed 2026, 0.81 points (94.32 minus 93.51): party text 0.39, bank codes 0.21, graph 0.16, ordinary fields 0.04,
account text 0.00.
Arabic-script names: banks in the United Arab Emirates, Bahrain, Egypt, Jordan, Libya, Syria and Yemen write `@`
in no sender text of package 7 (about half in the file). The teammate's fitting scripts for s3 and s5 are not in this
repository; the fit records inside the model give the cut-off and the counts.

Records: [outputs/final_round_20261201/package_7/](../outputs/final_round_20261201/package_7/).

## Addendum, 2 December 2026: the upload failed; robust ZIP `803142b3`
The leaderboard showed "failed" for `bd5a1bce` and gives teams no details; its page code says failed and timed-out
uploads do not count. Two ways that ZIP stops, both run in the judging image with the network off:
`ModuleNotFoundError: No module named 'unidecode'` when only the five libraries named in the case study are
installed, and `ModuleNotFoundError: No module named 'synthetic_generator'` when `main.py` is loaded by its path from
another folder. `803142b3` (4,576,604 bytes) falls back to AnyAscii and puts its folder on `sys.path`:
- five libraries only, `python main.py`: exit 0, the bytes of s5 as sent (`c9411f9a`);
- the organisers' list, loaded by path from another folder: exit 0, the bytes of package 7 (`fc43095c`);
- 2 processor cores with 2 GB, and with 1 GB: exit 0, `fc43095c`, 53.5 seconds with 2 GB.

## Addendum, 2 December 2026: the second upload failed too; ZIP `1136cd3d`
`803142b3` also showed "failed". Every file in both ZIPs was stored with the permissions rw------- (`ZipFile.writestr`
with a bare name stores them so), and `output.csv` was written rw------- through a temporary file. Unpacked with
`unzip` as root and run as another user, `803142b3` stops at once: `PermissionError: [Errno 13] Permission denied:
'.../main.py'` (cloud Linux, user `nobody`). `1136cd3d` (4,576,807 bytes) stores every file rw-r--r-- with a fixed
date, so the same files always give the same ZIP, and gives `output.csv` the permissions a plain `open()` gives. In
the same test it exits 0 with the bytes of package 7 (`fc43095c`) and an `output.csv` of rw-r--r--.
In the judging image, unpacked as root with `unzip` and run as its normal user (`jovyan`) with `python main.py`:
`bd5a1bce` and `803142b3` exit 2 ("can't open file '/submission/main.py': [Errno 13] Permission denied");
`1136cd3d` exits 0 with `fc43095c` and an `output.csv` of rw-r--r--.

## Addendum, 2 December 2026: the third upload failed; durations written as whole seconds
`1136cd3d` also showed "failed". The Swift file writes TOTAL_DURATION as a whole number in all 10,000,000 records;
package 7 wrote "34.0" in every record. With Polars 2.2.0 and pandas 3.1.1 the column is an integer in the Swift file
and a decimal in output.csv, so stacking the two files, joining them on all 20 columns and reading output.csv with the
Swift file's column types all stop ([card](final_generator_duration_format_card_20261202.md)). `main.py` now writes
whole seconds. Package 7 with that change (`2f21c0b1`) passed the card's checks but was not put in the repository:
[package 8](final_generator_teammate_s9_20261202.md), the teammate's s9 with the same `main.py`, replaced it.
