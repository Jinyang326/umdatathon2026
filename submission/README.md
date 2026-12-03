# Final-round submission package

| | |
|---|---|
| Package | s20, the third and final upload; not scored yet. The second upload, s15, scored **95.94**, fifth on the board of 3 December 2026 (6:10 PM), 0.57 behind first |
| SHA-256 | `bd803117ec557385bbdbcf0f225288797367b5be5e29609388bd5a2e6c3e5ce2` |
| Size | 4,988,396 bytes uncompressed, 2,275,015 bytes compressed |
| Files | 17, all in the ZIP root |
| Output | 1,000,000 rows, 20 columns; writes output.csv and nothing else |
| Local Linux run | 201 to 208 seconds on two cores, peak memory 1,183 MB |
| Exact Swift record matches | None share even time and sender account |

s18 is a teammate's pkg11_s16 (s15 with the busiest senders' text by rank, the country of the busiest receivers, USD
amounts rounded by size and CEO-scam amounts, fitted before July) plus two parts of candidate e1841de4: receivers swapped
between matching accounts for payments back, and one-payment bank pairs rewired to close triangles. Local scores on seeds
2026, 7 and 42 are 93.91, 93.89, 93.86 (s15: 93.87, 93.85, 93.83).

s19 adds to s18: July exchange rates read from July payments (daily rates are reference data of the file), fitted text
lengths written exactly when no name of that length exists, and drops the unused first-round text layouts. Local
scores 93.92, 93.90, 93.87. A higher share of one-time individual senders was tested and left out: it worsened the
payment share by account rank of senders.

s20 adds to s19: company keywords at their fitted length, a surname or two surnames joined by a hyphen when no word of
the pool is that long (the file writes them up to 29 characters; s19 wrote at most 18). Every other column is the same
as s19's. Local scores 93.92, 93.90, 93.87 (s19 +0.0007, +0.0001, +0.0003 unrounded). A sender's reference line on
every payment or none, as in the file, was tested and left out: sender digits moved away from the file.

[Results](../reviews/final_generator_s20_20261203.md) · [Verification](../outputs/final_round_20261203/s20/verification.json) · [Generator rules](../PACKAGE_RULE_MAP.md)

## Keep this repository private

`model.pkl` inside the ZIP holds the bank codes of the Swift file, which the generator needs to write the bank
fields. The competition handbook prohibits sharing the dataset with non-participants. Remove this ZIP from the
history before the repository is opened to anyone outside the team.

## Contents

| File | Purpose |
|---|---|
| `main.py` | Entry point: `__main__()` loads `model.pkl`, plans the receiver swap in a first pass without text, and writes `output.csv` beside it, directly, with no temporary file; `main` is the same function |
| `account_swap.py` | Plans swaps of receiver accounts between receivers of the same bank, customer types, country and account format |
| `model.pkl` | Every fitted table (4,615,281 bytes), including the Swift bank list, each bank's account format and middle-bank weight, the receivers and senders of each bank, and the party-text layouts |
| `synthetic_generator.py` | Builds each payment: route, parties, currency, amount, time and events |
| `party_text.py` | Writes the DETAILS and TOKENS columns the way the Swift file writes them |
| `endpoint_novelty.py` | Draws bank pairs outside the fitted route catalogue (not called since package 2; it still gives the weight of each bank) |
| `bank_network.py` | The stored bank pairs, the rule for pairs with one payment, and the rewiring of those pairs inside the same countries |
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

`model.pkl` of s20 is s19's model with the changes in record `s20_fit` (`scripts/make_s20_model.py`); s19's is s18's model with the changes in record `s19_fit`; s18's is pkg11_s16's model (a teammate's build
on s15, fit record `pkg11_s16_fit`) with two tables added: `account_swap_s16` and `bank_clustering_swap_s16` (record `s18_fit`). The teammates' fit scripts are not in this
repository. The ZIP rebuilds exactly from the root files of the repository:

```bash
mkdir rebuild && cp *.py rebuild/ && unzip -p submission/PEARSEN_generator.zip model.pkl > rebuild/model.pkl
python scripts/build_s18_zip.py rebuild rebuilt.zip   # SHA-256 bd803117..., the committed ZIP
```

s15 (the second upload) came from the teammates' s13 and s14 builds, which start from S11 (the build below), with
`fx_row_jitter` set to 0; `python scripts/build_final_zip.py s15.pkl rebuilt.zip` gives its 16 files.

S11 was built from the Package 9 ZIP at commit `60c41ba` (its `model.pkl` saved as `s10.pkl`) on the local Swift
Parquet file:

```bash
python scripts/fit_sender_rank_shapes.py swift.parquet s10.pkl s11.pkl
python scripts/build_final_zip.py s11.pkl PEARSEN_generator.zip
```
