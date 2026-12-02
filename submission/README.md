# Final-round submission package

`PEARSEN_generator.zip` is the generator the team uploads to the leaderboard.

| | |
|---|---|
| SHA-256 | `628ed21539ca96f6df8c4551450ae0fe5a5dd83e4305bda34aa59602d4238932` |
| Size | 4,611,021 bytes uncompressed, against a limit of 5 MB (2,203,647 bytes as a ZIP) |
| Files | 16, all in the root of the ZIP |
| Built | 2 December 2026 with [`scripts/build_final_zip.py`](../scripts/build_final_zip.py), from the code in this repository |
| Output | 1,000,000 rows, 20 columns; SHA-256 beginning `3f41b403` (seed 2026) |
| Run time | 51 seconds in the judging image with Unidecode added, network off; peak memory 819 MB |
| Records equal to a Swift record | 0 of 10,000,000, on seeds 2026, 7 and 42 |

Package 8 is the teammate's s9 (code and model) with this repository's `main.py`. Our scale: 93.74, 93.74, 93.70 on
seeds 2026, 7 and 42 (package 7: 93.51, 93.51, 93.49; two Swift samples 94.32).

It replaces package 7, whose three uploads of 2 December 2026 failed (`bd5a1bce`, `803142b3`, `1136cd3d`); the page
gives no reason. Package 7 wrote every duration as "34.0" where the Swift file writes "34", so a reader that takes
the column types from the Swift file, stacks the two files or joins them on all columns stops. This ZIP writes whole
seconds. It also keeps the earlier fixes: every file stored rw-r--r--, `output.csv` with normal permissions,
`main.py` puts its own folder on `sys.path`, and names are spelled with AnyAscii when Unidecode is missing.

What s7 to s9 add: Arabic-script sender names for banks in Arab countries; one-time senders; bank pairs drawn by
binomial counts, a new pair used once; receiver repeats split into the busiest receivers and the tail; words between
pieces of party text placed by their neighbours; amount offsets fitted again and a small spread of exchange rates.
Left out: package 7's romance victims by country (it fixes the currency of romance scams but moves them to the wrong
sending banks).
[Results note](../reviews/final_generator_teammate_s9_20261202.md), [package 7](../reviews/final_generator_package_7_20261201.md),
[package 6](../reviews/final_generator_package_6_20261201.md), [package 4](../reviews/final_generator_package_4_20261201.md),
[verification record](../outputs/final_round_20261202/package_8/verification.json).
What each generator step applies: [PACKAGE_RULE_MAP.md](../PACKAGE_RULE_MAP.md).
`tests/test_submission_package.py` fails if this ZIP differs from the record or from the code in the repository;
`tests/test_package_rules.py` runs 30,000 rows from the ZIP and checks the rules in its output.

## Keep this repository private

`model.pkl` inside the ZIP holds the bank codes of the Swift file, which the generator needs to write the bank
fields. The competition handbook prohibits sharing the dataset with non-participants. Remove this ZIP from the
history before the repository is opened to anyone outside the team.

## Contents

| File | Purpose |
|---|---|
| `main.py` | Entry point: `__main__()` loads `model.pkl` and writes `output.csv` beside it; `main` is the same function |
| `model.pkl` | Every fitted table (4,302,958 bytes), including the Swift bank list, each bank's account format and middle-bank weight, the receivers and senders of each bank, and the party-text layouts |
| `synthetic_generator.py` | Builds each payment: route, parties, currency, amount, time and events |
| `party_text.py` | Writes the DETAILS and TOKENS columns the way the Swift file writes them |
| `endpoint_novelty.py` | Draws bank pairs outside the fitted route catalogue (not called since package 2; it still gives the weight of each bank) |
| `bank_network.py` | The stored bank pairs, and the rule for pairs with one payment |
| `generation_refinements.py` | Activity, recurring payees and account numbers |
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

When it runs, the package imports NumPy, pandas, SciPy, Unidecode, Faker and Pycountry. All six are in the
organisers' library list of 1 December 2026 (Unidecode 1.4.0 was added to it that day; AnyAscii stays in the list
and is no longer imported); the runs have no network. DuckDB is not in that image: the package imports it only inside the functions that
fit the tables from the Swift file, and a run calls none of them. Geopandas and Polars are not used.

| Machine | Libraries | Seconds | Output |
|---|---|---|---|
| Judging image (Python 3.13.18, NumPy 2.5.5, pandas 3.1.1, Faker 40.63.0, Unidecode 1.4.0) | versions of the organisers' list | 52 | SHA-256 beginning `fc43095c` |
| Linux x86-64 (NumPy 2.5.3, pandas 3.0.5, Faker 40.63.0, Unidecode 1.4.0) | | 98 (seed 2026) | the same bytes on seeds 2026, 7 and 42 |

For an earlier package (`7a9fa966`), an older Faker release (40.54.0) changed the party text of 827 of one million payments and
nothing else. Record: [environments.json](../outputs/final_round_20261201/submitted/environments.json), made with
[`scripts/package_run_report.py`](../scripts/package_run_report.py).

## Code a run calls

Of the 230,707 bytes of Python in the ZIP, 143,792 (62%) sit in functions that a run of
`__main__()` never calls. Most of that code fits the tables from the Swift file and checks output against it;
the rest draws from first-round tables that are not in the 5 MB model.

| File | Bytes | Bytes in functions never called |
|---|---:|---:|
| `additive_fidelity.py` | 10,793 | 9,854 |
| `endpoint_novelty.py` | 4,207 | 0 |
| `generation_refinements.py` | 23,636 | 12,432 |
| `main.py` | 3,053 | 0 |
| `notebook_support.py` | 25,579 | 23,732 |
| `party_city_fidelity.py` | 6,918 | 6,438 |
| `party_text.py` | 13,752 | 0 |
| `payment_fidelity.py` | 20,036 | 14,364 |
| `romance_first_payment.py` | 1,360 | 986 |
| `route_refinements.py` | 9,370 | 8,007 |
| `synthetic_generator.py` | 87,285 | 49,433 |
| `three_bank_routes.py` | 5,635 | 5,360 |
| `two_bank_currency.py` | 4,207 | 3,960 |
| `weekly_targets_and_scam_routes.py` | 14,876 | 9,226 |

## Run it as the judges do

```bash
unzip PEARSEN_generator.zip -d run && cd run
python -c "import main; main.__main__()"   # writes output.csv in the same folder
```

At the second workshop the organisers said the entry point is the usual pattern of calling a Python file. The
package gives the same `output.csv` when it is run as `python main.py` from any folder, through `main.__main__()`
and through `main.main()`; all three were run in the judging image.

## Rebuild

The commands are in [GENERATION.md](../GENERATION.md). A rebuild from the same model and code gives the same
`output.csv`; the ZIP's own SHA-256 changes with the build time stored in it.
