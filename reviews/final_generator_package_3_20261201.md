# Package 3 (1 December 2026)

[`submission/PEARSEN_generator.zip`](../submission/README.md) since 1 December 2026, SHA-256 beginning `707027cd`.
It is [package 2](final_generator_package_2_20261201.md) with four changes from the team. Not uploaded to the
leaderboard at the time of this note.

## What changed

| Change | From | Effect (seed 2026, package 2 then package 3) |
|---|---|---|
| Durations of 1 to 60 seconds without an anomaly label are spread as in the file, by number of banks | Jinyang, branch `jinyang/short-duration-candidate` | TOTAL_DURATION 0.0408 to 0.0049 (two Swift samples 0.0034); duration by number of banks 0.054 to 0.008 |
| A sender's business name is drawn to one of 128 observed lengths, keeping the lines and cuts of the text | Jinyang, branch `jinyang/sender-company-length-candidate` | party text 0.0757 to 0.0746 |
| Sender accounts are reused like receiver accounts (`sender_popularity`, two lines of code) | package sent by a teammate | sender accounts 186,147 to 153,733 (Swift sample 150,891); payments per sender account 0.0825 to 0.0524 |
| Six fitted numbers for the regular receivers (`receiver_popularity`) | the same package | share of a bank's payments to its busiest receiver 0.206 to 0.093 |

Left out of that package: its currency table. On the same accounts it adds nothing to the total, and it lowers
the share of payments in the home currency of the first bank's country from 93.4% to 89.5% (Swift 93.4%).

## What was checked before taking them

- Each of Jinyang's candidates and both teammate packages were run on seeds 2026, 7 and 42 with our reference
  samples; the gains they report hold. The teammate package was also run on seed 314, used by nobody for fitting:
  91.81 for package 2, 92.20 for it.
- The short-duration curves in this package are fitted by
  [`scripts/fit_short_duration_curves.py`](../scripts/fit_short_duration_curves.py) from four runs of this
  package without them. The observed curves equal Jinyang's; the generated curves differ from his by 0.001 to
  0.012.
- [`scripts/business_name_lengths.py`](../scripts/business_name_lengths.py) rebuilds 109 of the 128 lengths of
  the name table; the definition behind the table was not recorded.

## Known costs

- Receiver accounts: 315,721 against 414,240 in the Swift sample (package 2: 442,918). Payment share by receiver
  account rank 0.051 to 0.149; receiver accounts per receiving bank 0.031 to 0.054. The fitted numbers buy the
  busiest receiver's share with too few accounts. A fit with both as targets is the next step.
- The scripts that fitted the six sender and six receiver numbers are not in the repository.
- Sender text: ORDERING_TOKENS characters +0.007, digits +0.007 (the sender accounts changed).
- Theil's U, mean gap over 182 column pairs: 0.0018, 0.0019, 0.0018 (package 2: 0.0016, 0.0020, 0.0019). The
  gap of currency given the sending bank stays at 0.069.

## Verification ([record](../outputs/final_round_20261201/package_3/verification.json))

| Check | Result |
|---|---|
| Size | 4,520,590 bytes uncompressed in 16 files, limit 5,000,000 (2,140,716 bytes as a ZIP) |
| Run in the judging image, network off, 4 processor cores and 5 GB | 45.2, 44.3 and 44.8 seconds (seeds 2026, 7, 42), limit 3,600 |
| `python main.py` from another folder, `main.__main__()`, `main.main()` | the same output, SHA-256 beginning `54550e7c` |
| Linux x86-64 outside the image | the same output bytes, seed 2026 |
| Records equal to a Swift record | 0 of 10,000,000, on seeds 2026, 7 and 42 |
| Rule map | rebuilt from this ZIP: 46 entries on, 5 replaced, 13 off |

## Scores (outputs written in the judging image)

| | Seed 2026 | Seed 7 | Seed 42 |
|---|---:|---:|---:|
| Package 2, our 100-point scale | 91.83 | 91.81 | 91.79 |
| Package 3 | 92.33 | 92.30 | 92.26 |
| Mean distance of the 70 checks, package 3 | 0.0689 | 0.0696 | 0.0692 |

Two Swift samples of the same size: 94.32 and 0.0294. Groups of package 3, seed 2026: features 90.94 (two Swift
samples 91.54), graph 95.87 (99.36), text 93.63 (99.65). One check per rule inside its condition, mean of 13:
0.0147 (package 2: 0.0216; two Swift samples 0.0107). The scale is ours, not the leaderboard's.

## Still open

Receivers fitted with the number of accounts as a target; business names by country; texts of five lines; the
route string; currency given the sending bank. The pitch slides were rebuilt on this package on
1 December 2026 (`slides/v5/finale.py`, records in `outputs/final_round_20261201/package_3/`).
