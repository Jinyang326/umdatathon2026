# Final-round submission package

| | |
|---|---|
| Package | Package 10 (S11) |
| SHA-256 | `637c556a0688c1b6584535493b9e9169c69b5d37febb425f107e25920ce1cceb` |
| Size | 4,756,098 bytes uncompressed, 2,226,760 bytes compressed |
| Files | 16, all in the ZIP root |
| Output | 1,000,000 rows, 20 columns |
| Local Linux run | 82 seconds through the default entry point |
| Exact Swift record matches | Zero on all three seeds |

S11 fits text layouts and piece lengths by bank and activity rank for frequent business senders with non-IBAN accounts. Local scores on seeds 2026, 7 and 42 are 93.81, 93.79, 93.77. The worker error for the failed S9 upload remains unknown in the team's release record.

[Results](../reviews/final_generator_s11_20261202.md) · [Verification](../outputs/final_round_20261202/package_10/verification.json) · [Generator rules](../PACKAGE_RULE_MAP.md)

## Keep this repository private

`model.pkl` inside the ZIP holds the bank codes of the Swift file, which the generator needs to write the bank
fields. The competition handbook prohibits sharing the dataset with non-participants. Remove this ZIP from the
history before the repository is opened to anyone outside the team.

## Contents

| File | Purpose |
|---|---|
| `main.py` | Entry point: `__main__()` loads `model.pkl` and writes `output.csv` beside it; `main` is the same function |
| `model.pkl` | Every fitted table (4,454,293 bytes), including the Swift bank list, each bank's account format and middle-bank weight, the receivers and senders of each bank, and the party-text layouts |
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

The runtime uses NumPy, pandas, SciPy, Faker, Pycountry and either Unidecode or AnyAscii. It runs offline. DuckDB is used to fit the layout table.

## Run it as the judges do

```bash
unzip PEARSEN_generator.zip -d run && cd run
python -c "import main; main.__main__()"   # writes output.csv in the same folder
```

The verified default entry point is `python main.py`. It writes `output.csv` beside the script and also exposes `main()` and `__main__()`.

## Rebuild

Extract `model.pkl` from the Package 9 ZIP at commit `60c41ba` as `s10.pkl`. Then run these commands on the local Swift Parquet file.

```bash
python scripts/fit_sender_rank_shapes.py swift.parquet s10.pkl s11.pkl
python scripts/build_final_zip.py s11.pkl PEARSEN_generator.zip
```

Repeating the build reproduced the release ZIP byte for byte.
