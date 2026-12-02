# Final-round submission package

| | |
|---|---|
| Package | s15, the second scored upload: **95.94 on the leaderboard**, third, 0.31 behind first (board as of 2 December 2026, 11:39 PM) |
| SHA-256 | `7ca0170f952656deceff986b3f371f74951581667e84aadfeb61db0b1dbf0f47` |
| Size | 4,894,207 bytes uncompressed, 2,245,017 bytes compressed |
| Files | 16, all in the ZIP root |
| Output | 1,000,000 rows, 20 columns; writes output.csv and nothing else |
| Local Linux run | 98 to 102 seconds on two cores, peak memory 882 MB |
| Exact Swift record matches | None share even time, sender account and receiver account |

s15 is S11 with the scored entry point, accounts shared between roles and coupled by rank, sender text punctuation and
numbers as in the file, and one exchange rate per currency and day. Local scores on seeds 2026, 7 and 42 are 93.87,
93.85, 93.83.

[Results](../reviews/final_generator_s15_20261203.md) · [Verification](../outputs/final_round_20261203/s15/verification.json) · [Generator rules](../PACKAGE_RULE_MAP.md)

## Keep this repository private

`model.pkl` inside the ZIP holds the bank codes of the Swift file, which the generator needs to write the bank
fields. The competition handbook prohibits sharing the dataset with non-participants. Remove this ZIP from the
history before the repository is opened to anyone outside the team.

## Contents

| File | Purpose |
|---|---|
| `main.py` | Entry point: `__main__()` loads `model.pkl` and writes `output.csv` beside it, directly, with no temporary file; `main` is the same function |
| `model.pkl` | Every fitted table (4,563,456 bytes), including the Swift bank list, each bank's account format and middle-bank weight, the receivers and senders of each bank, and the party-text layouts |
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

`model.pkl` of s15 comes from the teammates' s13 and s14 builds, which start from S11 (the build below), with
`fx_row_jitter` set to 0. Their fit records are in the model; their fit scripts are not in this repository.

```bash
unzip -p PEARSEN_generator.zip model.pkl > s15.pkl
python scripts/build_final_zip.py s15.pkl rebuilt.zip
```

This gives the same 16 files with the same bytes; the ZIP itself differs in compression, so the committed ZIP is the
uploaded one.

S11 was built from the Package 9 ZIP at commit `60c41ba` (its `model.pkl` saved as `s10.pkl`) on the local Swift
Parquet file:

```bash
python scripts/fit_sender_rank_shapes.py swift.parquet s10.pkl s11.pkl
python scripts/build_final_zip.py s11.pkl PEARSEN_generator.zip
```
