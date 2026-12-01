# Final-round submission package

`PEARSEN_generator.zip` is the generator the team uploads to the leaderboard.

| | |
|---|---|
| SHA-256 | `1136cd3d06b0a2f1a08fe754145ba109b847947f33d2bbe149469ea95d68e12e` |
| Size | 4,576,807 bytes uncompressed, against a limit of 5 MB (2,197,116 bytes as a ZIP) |
| Files | 16, all in the root of the ZIP |
| Built | 1 December 2026 with [`scripts/build_final_zip.py`](../scripts/build_final_zip.py), from the code in this repository |
| Output | 1,000,000 rows, 20 columns; SHA-256 beginning `fc43095c` (seed 2026) |
| Run time | 52 seconds in the judging image with Unidecode added, network off; peak memory 813 MB |
| Records equal to a Swift record | 0 of 10,000,000, on seeds 2026, 7 and 42 |

This ZIP replaces `bd5a1bce` and `803142b3` (same tables and the same output), whose leaderboard uploads of
2 December 2026 failed; the page gives no reason. Both stored every file as rw-------, so a package unpacked by one
user and run by another cannot read `main.py`; this ZIP stores rw-r--r-- and gives `output.csv` normal permissions.
Earlier fixes in the same ZIP: That ZIP stops where Unidecode is not installed and where `main.py` is loaded by its path
without its folder on `sys.path`. This one spells with AnyAscii when Unidecode is missing (the bytes of the
teammate's s5) and puts its own folder on `sys.path`; both cases, and runs with 2 GB and 1 GB of memory, were run in
the judging image.

What changed against package 6 (`93c2eae4`): the day of a payment follows the weekday profile of the first bank's
country; romance victims are drawn by country with their home currency; a bank's second account format is never its
first account; cents, rates and durations are fitted again; post codes, street words and free words follow the masks
and lengths of the party's country. Package 6 had taken from package 4 receivers and senders drawn by bank and
customer type, account numbers in the range of the bank's country, a third detail line and the Unidecode spelling.
The tables come from a teammate's packages built on package 4; the code is this repository's. Each was run on three
seeds before it was taken.
[Results note](../reviews/final_generator_package_7_20261201.md), [package 6](../reviews/final_generator_package_6_20261201.md), [package 4](../reviews/final_generator_package_4_20261201.md),
[package 3](../reviews/final_generator_package_3_20261201.md),
[package 2](../reviews/final_generator_package_2_20261201.md),
[bank network results](../reviews/final_generator_bank_network_results_20261201.md),
[party text results](../reviews/final_generator_party_text_results_20261201.md),
[verification record](../outputs/final_round_20261201/package_7/verification.json).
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
