# Package 2 (1 December 2026)

[`submission/PEARSEN_generator.zip`](../submission/README.md) since 1 December 2026, SHA-256 beginning `d0b2de49`.
The package before it (`215e7f8f`) stays in the history of the repository; its records are in
`outputs/final_round_20261201/submitted/`. Package 2 has not been uploaded to the leaderboard at the time of this
note.

## What changed

| Change | Card | Result |
|---|---|---|
| Every pair of first and last bank with two or more payments is stored with its number of payments and payment type; a rule draws the pairs with one payment; the sampled route list and the new-pair step leave the model | [bank network](final_generator_bank_network_card_20261201.md) | [results](final_generator_bank_network_results_20261201.md) |
| Duration curves fitted again | the same card | the same results |
| A long line of party text is cut as the file cuts it; a text that is one short code is the party's own bank code | [party text](final_generator_party_text_card_20261201.md) | [results](final_generator_party_text_results_20261201.md) |

## Verification ([record](../outputs/final_round_20261201/package_2/verification.json))

| Check | Result |
|---|---|
| Size | 4,510,331 bytes uncompressed in 16 files, limit 5,000,000 (2,135,043 bytes as a ZIP) |
| Run in the judging image, network off, 4 processor cores and 5 GB | 44.8 seconds for one million payments, limit 3,600 |
| `python main.py` from another folder, `main.__main__()`, `main.main()` | the same output, SHA-256 beginning `37642d2c` |
| Linux x86-64 outside the image (NumPy 2.5.3, pandas 3.0.5, Faker 40.63.0) | the same output bytes, seed 2026 |
| Records equal to a Swift record | 0 of 10,000,000, on seeds 2026, 7 and 42 |
| Output | 1,000,000 rows, 20 columns |
| Code in the ZIP | the files of the repository (`tests/test_submission_package.py`) |
| Rule map | rebuilt from this ZIP: 43 entries on, 5 replaced, 13 off ([PACKAGE_RULE_MAP.md](../PACKAGE_RULE_MAP.md)) |
| Unit tests | 104 pass on the Mac |

The run from the ZIP on the Mac writes the output of the tested candidate (SHA-256 beginning `928e6e2c`, seed
2026). The Mac has an older Faker release (40.54.0), which changes party text only, so its output differs from the
image's.

## Scores (outputs written in the judging image)

| | Seed 2026 | Seed 7 | Seed 42 |
|---|---:|---:|---:|
| Package before, our 100-point scale | 89.77 | 89.72 | 89.72 |
| Package 2 | 91.83 | 91.81 | 91.79 |
| Mean distance of the 70 checks, package 2 | 0.0726 | 0.0734 | 0.0729 |
| Theil's U, mean gap over 182 column pairs | 0.0016 | 0.0020 | 0.0019 |

Two Swift samples of the same size: 94.32, 0.0294 and 0.0004. Groups of package 2, seed 2026: features 90.78
(two Swift samples 91.54), graph 93.98 (99.36), text 93.54 (99.65). The scale is ours, not the leaderboard's.

## Bytes ([budget](../outputs/final_round_20261201/package_2/model_budget.json))

Model 4,269,340, code 240,991. Routes and bank pairs 1,722,576; customers, accounts and receivers 857,378;
processing time 751,875; currency and amounts 385,782; calendar and clock 212,883; Swift bank list 130,465; party
text 119,512; scams and payment errors 50,208. 489,669 bytes are free.

## Not part of this package

Business names (too long, forms differ by country), texts of five lines, the accounts (how payments spread over
sender and receiver accounts), duration inside the number of banks. The pitch slides still describe the package
before.
