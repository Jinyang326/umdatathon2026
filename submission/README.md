# Final-round submission package

`PEARSEN_generator.zip` is the generator the team uploads to the leaderboard.

| | |
|---|---|
| SHA-256 | `14008a8ab6cabaf726ec15dcf44f4e98057884613ed6d034765f9d9632fca057` |
| Size | 4,840,873 bytes uncompressed, against a limit of 5 MB (1,835,515 bytes as a ZIP) |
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
| `main.py` | Entry point: `__main__()` loads `model.pkl` and writes `output.csv` beside it |
| `model.pkl` | Every fitted table (4,605,109 bytes), including the Swift bank list and the party-text layouts |
| `synthetic_generator.py` | Builds each payment: route, parties, currency, amount, time and events |
| `party_text.py` | Writes the DETAILS and TOKENS columns the way the Swift file writes them |
| `endpoint_novelty.py` | Draws bank pairs outside the fitted route catalogue |
| `generation_refinements.py` | Activity, recurring payees and account formats |
| `route_refinements.py` | Route and currency tables |
| `three_bank_routes.py` | Three-bank routes |
| `two_bank_currency.py` | Currency of two-bank payments |
| `payment_fidelity.py` | Amounts, cents, durations and text patterns |
| `additive_fidelity.py` | Clock hours and the shared pool of scam receivers |
| `party_city_fidelity.py` | City and address layouts |
| `weekly_targets_and_scam_routes.py` | Weekly round-number targets and scam routes |
| `romance_first_payment.py` | First payment of a romance-scam series |
| `notebook_support.py` | Shared calculations the other modules import |

## Run it as the judges do

```bash
unzip PEARSEN_generator.zip -d run && cd run
python -c "import main; main.__main__()"   # writes output.csv in the same folder
```

It needs the Jupyter SciPy image with AnyAscii, Faker and Pycountry.

## Rebuild

The commands are in [GENERATION.md](../GENERATION.md). A rebuild from the same model and code gives the same
`output.csv`; the ZIP's own SHA-256 changes with the build time stored in it.
