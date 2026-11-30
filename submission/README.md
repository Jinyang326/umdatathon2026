# Final-round submission package

`PEARSEN_generator.zip` is the generator the team uploads to the leaderboard.

| | |
|---|---|
| SHA-256 | `c89f9464edd023b09a5bfc63213e3e6fb57c5c661bbd4b09200f616406585c67` |
| Size | 4,830,719 bytes uncompressed, against a limit of 5 MB (1,832,721 bytes as a ZIP) |
| Files | 15, all in the root of the ZIP |
| Built | 30 November 2026 from commit `994f6d7`, with [`scripts/build_final_zip.py`](../scripts/build_final_zip.py) |
| Output | 1,000,000 rows, 20 columns; SHA-256 beginning `c4f5f249` |
| Run time | 43 to 44 seconds in the judging image, network off |
| Records equal to a Swift record | 0 of 10,000,000, on seeds 2026, 7 and 42 |

Scores and checks: [results](../reviews/final_generator_alignment_results_20261130.md) and
[verification record](../outputs/final_round_20261130/aligned/verification.json).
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
