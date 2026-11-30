# Final-round submission package

`PEARSEN_generator.zip` is the generator the team uploads to the leaderboard.

| | |
|---|---|
| SHA-256 | `7a9fa9664b9f09c378353954d57cd0c59378ed0c0f8a958663c27068aeef6cd6` |
| Size | 4,840,972 bytes uncompressed, against a limit of 5 MB (1,996,004 bytes as a ZIP) |
| Files | 15, all in the root of the ZIP |
| Built | 30 November 2026 with [`scripts/build_final_zip.py`](../scripts/build_final_zip.py), from the code in this repository |
| Output | 1,000,000 rows, 20 columns; SHA-256 beginning `1c17330c` |
| Run time | 44 to 46 seconds in the judging image, network off |
| Records equal to a Swift record | 0 of 10,000,000, on seeds 2026, 7 and 42 |

Scores and checks: [alignment results](../reviews/final_generator_alignment_results_20261130.md),
[refinement results](../reviews/final_generator_refinement_block_results_20261130.md) and the
[verification record](../outputs/final_round_20261130/submitted/verification.json).
What each generator step applies: [PACKAGE_RULE_MAP.md](../PACKAGE_RULE_MAP.md).
`tests/test_submission_package.py` fails if this ZIP differs from the record or from the code in the repository.

## Keep this repository private

`model.pkl` inside the ZIP holds the bank codes of the Swift file, which the generator needs to write the bank
fields. The competition handbook prohibits sharing the dataset with non-participants. Remove this ZIP from the
history before the repository is opened to anyone outside the team.

## Contents

| File | Purpose |
|---|---|
| `main.py` | Entry point: `__main__()` loads `model.pkl` and writes `output.csv` beside it; `main` is the same function |
| `model.pkl` | Every fitted table (4,614,893 bytes), including the Swift bank list and the party-text layouts |
| `synthetic_generator.py` | Builds each payment: route, parties, currency, amount, time and events |
| `party_text.py` | Writes the DETAILS and TOKENS columns the way the Swift file writes them |
| `endpoint_novelty.py` | Draws bank pairs outside the fitted route catalogue |
| `generation_refinements.py` | Activity, recurring payees and account formats |
| `route_refinements.py` | Route and currency tables |
| `three_bank_routes.py` | Three-bank routes as whole routes (their table is not in the 5 MB model, so the draw is not called) |
| `two_bank_currency.py` | Currency of two-bank payments (its table is not in the 5 MB model, so the draw is not called) |
| `payment_fidelity.py` | Amounts, cents, durations and text patterns |
| `additive_fidelity.py` | Clock hours and the shared pool of scam receivers |
| `party_city_fidelity.py` | City and address layouts |
| `weekly_targets_and_scam_routes.py` | Weekly round-number targets and scam routes |
| `romance_first_payment.py` | First payment of a romance-scam series |
| `notebook_support.py` | Shared calculations the other modules import |

## Libraries it loads

When it runs, the package imports NumPy, pandas, SciPy, AnyAscii, Faker and Pycountry. All six are in the judging
image; the run above has no network. DuckDB is not in that image: the package imports it only inside the
functions that fit the tables from the Swift file, and a run calls none of them. Geopandas and Polars are not used.

| Machine | Libraries | Seconds | Output |
|---|---|---|---|
| Judging image (Python 3.13.18, NumPy 2.5.5, pandas 3.1.1, Faker 40.63.0) | as published | 43.9 | SHA-256 beginning `1c17330c` |
| Linux x86-64 (NumPy 2.5.3, pandas 3.0.5, Faker 40.63.0) | | | the same bytes |
| Apple M4 laptop, no container (Python 3.14.0rc2, NumPy 2.3.3, pandas 2.3.2, Faker 40.54.0) | | 34.8 | 827 of 1,000,000 rows differ, in the four party-text columns only |

The 827 rows come from the older Faker release: with Faker 40.54.0 in place of 40.63.0 the Linux machine
writes the laptop's bytes. Record: [environments.json](../outputs/final_round_20261130/submitted/environments.json),
made with [`scripts/package_run_report.py`](../scripts/package_run_report.py).

## Code a run calls

Of the 226,079 bytes of Python in the ZIP, 143,792 (64%) sit in functions that a run of
`__main__()` never calls. Most of that code fits the tables from the Swift file and checks output against it;
the rest draws from first-round tables that are not in the 5 MB model.

| File | Bytes | Bytes in functions never called |
|---|---:|---:|
| `additive_fidelity.py` | 10,793 | 9,854 |
| `endpoint_novelty.py` | 4,207 | 0 |
| `generation_refinements.py` | 20,610 | 12,432 |
| `main.py` | 3,053 | 0 |
| `notebook_support.py` | 25,579 | 23,732 |
| `party_city_fidelity.py` | 6,918 | 6,438 |
| `party_text.py` | 13,752 | 0 |
| `payment_fidelity.py` | 20,036 | 14,364 |
| `romance_first_payment.py` | 1,360 | 986 |
| `route_refinements.py` | 9,370 | 8,007 |
| `synthetic_generator.py` | 85,683 | 49,433 |
| `three_bank_routes.py` | 5,635 | 5,360 |
| `two_bank_currency.py` | 4,207 | 3,960 |
| `weekly_targets_and_scam_routes.py` | 14,876 | 9,226 |

## Run it as the judges do

```bash
unzip PEARSEN_generator.zip -d run && cd run
python -c "import main; main.__main__()"   # writes output.csv in the same folder
```

At the second workshop the organisers said the entry point is the usual pattern of calling a Python file. The
package gives the same `output.csv` (SHA-256 beginning `1c17330c`) when it is run as `python main.py` from any
folder, through `main.__main__()` and through `main.main()`; all three were run in the judging image.

It needs the Jupyter SciPy image with AnyAscii, Faker and Pycountry.

## Rebuild

The commands are in [GENERATION.md](../GENERATION.md). A rebuild from the same model and code gives the same
`output.csv`; the ZIP's own SHA-256 changes with the build time stored in it.
