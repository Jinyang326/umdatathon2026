# Package 4: results of the gap-closing changes (1 December 2026)

`submission/PEARSEN_generator.zip`: SHA-256 `70574dd6f92ab0d032423a6ff64743e875929df2539b95a2dedafa398bde59ef`,
4,777,994 bytes uncompressed (limit 5,000,000), 16 files. Card: [gap-closing card](final_generator_gap_closing_card_20261201.md).
Records: [`outputs/final_round_20261201/package_4/`](../outputs/final_round_20261201/package_4/).

## Scores on our scale

| | Seed 2026 | Seed 7 | Seed 42 |
|---|---:|---:|---:|
| Two Swift samples | 94.32 | | |
| Package 4 | 92.95 | 92.97 | 92.90 |
| Package 3 | 92.33 | 92.30 | 92.26 |

| Family (mean Jensen-Shannon distance, seed 2026) | Two Swift samples | Package 3 | Package 4 |
|---|---:|---:|---:|
| Ordinary fields (14) | 0.0036 | 0.0055 | 0.0054 |
| Bank codes (8) | 0.2265 | 0.2395 | 0.2354 |
| Account text (10) | 0.0016 | 0.0331 | 0.0023 |
| Party text (28) | 0.0042 | 0.0746 | 0.0624 |
| Graph shape (10) | 0.0064 | 0.0413 | 0.0281 |
| All 70 | 0.0294 | 0.0689 | 0.0573 |

Theil's U, mean gap over 182 column pairs: 0.0018, 0.0019, 0.0018 in package 3; 0.0013, 0.0012, 0.0013 in package 4
(two Swift samples 0.0004). The largest gap was currency given ORDERING_BIC8 (0.069); it is now 0.0025, and the
largest gap is anomaly type given currency (0.046). The scale is ours, not the leaderboard's.

## The six changes

Each is switched on by its own entry in the model; with the entries absent the code writes what package 3 wrote.

1. **Short account formats written as they stand** (`account_mask_as_written`, card G1). A short mask used to be
   widened to nine digits. Account text 0.0331 to 0.0023 (floor 0.0016).
2. **Sender and receiver reuse fitted on the seven account checks** (card G2, `scripts/fit_account_reuse.py`, seed 7).
   Payments per sender account 0.052 to 0.013; receivers per sender account 0.052 to 0.012; busiest receiver's share
   0.093 to 0.079; senders per receiver account 0.056 to 0.040. Seeds 2026 and 42, which the fit did not see, move
   the same way. Receiver accounts 315,721 to 347,204 (Swift sample 414,240); sender accounts 145,108 (150,891).
3. **More text layouts** (card G3): 4,000 per side and customer type, counted on 3,000,000 payments (before: 1,200
   on 600,000; they cover 93% to 96% of texts instead of 83% to 90%). 6,000 layouts scored lower than 4,000 on seed 7
   (92.55 against 92.57), because the rarer layouts are filled with pieces of the wrong length.
4. **Piece lengths from the file** (`party_text["piece_lengths"]`). Business names, company keywords and free words
   take one of 128 lengths of the file for their side and customer type, then the Faker value of the nearest length.
   Receiver business names were 17.3 characters on average against 12.8 in the file. Names, streets, towns and post
   codes keep Faker's lengths: with them too, texts of five lines fell further (seed 7: 92.68 against 92.69).
5. **Hidden parts repeat** (`hidden_repeat_share`). In the file a hidden place on a route hides a further bank
   again with the same chance: of 789,558 hidden steps, 39,632 hide two banks or more, written `;...;...;`.
   BIC8_PATH characters 0.0352 to 0.0049 (floor 0.0046).
6. **The missing customer bank drawn on its own** (`missing_customer_bank_weights`). In the file 5.0% of payments
   name a customer bank that is not on the route; 95.2% of those banks are in another country than the first bank.
   On those payments the currency and the hour follow the first bank on the route (Theil's U of the currency given
   the first bank's country 0.889, given the customer bank's country 0.008); the amount and the account follow the customer's bank. Package 3 drew
   that bank in the first bank's country every time.

Changes 4 to 6 were added during the work, after the card; each was kept only after the same three-seed check.

## Currency: the two Swift figures

| Seed 7 | Home currency of the first bank's country | Home currency of ORDERING_BIC8's country | Customer bank in another country |
|---|---:|---:|---:|
| Swift file | 93.42% | 89.45% | 95.2% |
| Package 3 | 93.41% | 93.41% | 0% |
| A teammate's currency package (SHA-256 `e547927f`) | 89.37% | 89.37% | 0% |
| Package 4 | 93.42% | 89.46% | 95.0% |

The teammate's package matches the second figure by spreading each country over more currencies; it adds nothing on
our 70 checks (seed 7: 92.297 against 92.295) and raises other Theil's U gaps (currency given BENEFICIARY_BIC8
0.0004 to 0.0091). Package 4 matches both figures. Home currency: the majority currency of each country in the
whole file.

## Checks inside a condition (`scripts/rule_checks.py`, seed 2026)

Mean of 13 checks: package 3 0.0147, package 4 0.0149 (two Swift samples 0.0107). Currency by country of the first
bank 0.0406 (Swift samples 0.0358). Hour by country of the sending bank 0.0263 to 0.0303 (0.0241): the hour table was
fitted by the sending bank's country, and now follows the first bank's.

## Package checks

- Judging image, network off, 4 cores and 5 GB: 47.2, 46.3 and 46.8 seconds for one million rows (seeds 2026, 7, 42).
- `python main.py` from another folder, `main.__main__()` and `main.main()`: the same output (`708adc01...`).
- Linux x86-64 with NumPy 2.5.3 and pandas 3.0.5: the same bytes on all three seeds.
- No generated record equal to a Swift record on all 20 fields, on each of the three seeds (10,000,000 compared).
- Rule map rebuilt from the ZIP, tracing 50,000 rows (20,000 before, which missed the rare romance step):
  48 entries on, 7 replaced, 13 off.

## What is left (seed 2026, 1.37 points on our scale)

Party text (0.062 against 0.004): lines of DETAILS (sender texts of five lines 2.3% against 4.7% in the file; package 3
2.9%) and characters of TOKENS.
Graph shape (0.028 against 0.006): busiest receiver's share, senders per receiver account, receiver accounts per
bank. Bank codes: the whole route and its steps, which two Swift samples share little of. Theil's U: anomaly type
given currency (0.046) and given BENEFICIARY_BIC8.

## How to rebuild

```bash
python scripts/package_4_tables.py SWIFT.parquet PACKAGE_3_MODEL.pkl STEP.pkl
python scripts/fit_account_reuse.py PACKAGE_DIR CACHE_DIR OUTPUT.pkl --seed 7   # PACKAGE_DIR holds the code and STEP.pkl as model.pkl
python scripts/build_final_zip.py OUTPUT.pkl submission/PEARSEN_generator.zip
```
