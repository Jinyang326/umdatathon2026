# Package 6: the teammate's account and party-text changes, with the Unidecode spelling (1 December 2026)

Card: [final_generator_package_6_card_20261201.md](final_generator_package_6_card_20261201.md) (written before the
checks on the Mac) and [final_generator_unidecode_card_20261201.md](final_generator_unidecode_card_20261201.md).

## What package 6 is
`submission/PEARSEN_generator.zip`, SHA-256 `93c2eae49d4948ff448c43ef0d3ba20d27571c19ca23639387d66654d19fa0af`,
4,538,721 bytes uncompressed, 16 files. The code of this repository; the model is the teammate's model from
`PEARSEN_generator_pkg4_s3.zip` as he built it (4,272,248 bytes). Against package 4 it adds:

- Receivers by bank and customer type: the busiest receiver takes its own share of the bank's payments, the others
  follow a long tail, and a sender often goes back to a receiver it paid before (`receiver_structure`).
- Senders by bank and customer type: a fitted number of senders per bank, the busy ones sending most of its
  payments (`sender_structure`).
- The six-digit account number lies within the range seen for the bank's country (`country_serial_lo`, `country_serial_hi`).
- Party text: 2,500 layouts per side and customer type and 1,000 for a third detail line, fitted on 3,000,000
  payments before July.
- Names and places spelled with Unidecode (this repository), the spelling of the Swift file.

With the teammate's model, the code of this repository writes the same bytes as his package (seed 7, SHA-256
beginning `5ad8f865` in both), so his package's results carry over to the code here.

## The spelling
The organisers' library list of 1 December 2026 adds Unidecode 1.4.0. In the Swift file, non-Latin names are always
spelled the Unidecode way: IAROSLAV 836 against YAROSLAV 0, IULIIA 61 against YULIYA 0, NATAL'IA 138 against
NATAL'YA 0, ATHENA 691 against ATHINA 0, TIAN ZHONG 42,423 against TIANZHONG 0. Characters only Unidecode writes are
common in the file (per million payments, both party-text columns): `@` 48,960 (AnyAscii 0, Unidecode 9,153 in our
output), `~` 5,858 (0 and 937), `"` 3,275 (259 and 1,809), backtick 75,432 (24,959 and 30,759). Every count moves
toward the file with Unidecode. The `@` comes from Arabic names (ة) and is far too rare in ours: senders of banks in
the United Arab Emirates, Bahrain, Egypt, Jordan, Libya, Syria and Yemen have it in about half of their texts in the
file and in none of our output: Faker 40.63.0 writes English names for `ar_AE`, `ar_BH`, `ar_EG` and `ar_JO` (the
locales we use there), and we use British English for Libya, Syria and Yemen. Arabic-script names for those countries
are the next text change to test.

On our scale the spelling costs 0.006 points (package 6h against 6hu, three seeds), within the card's 0.02: our
text checks count characters, not words.

## Variants (Mac, judging image with Unidecode added, seeds 2026, 7, 42)
| Variant | Our scale | Mean | Theil's U mean gap | Rule checks (mean distance) |
|---|---|---|---|---|
| Package 5b | 92.958, 92.978, 92.946 | 92.960 | 0.00111 | |
| Teammate's package as sent | 93.388, 93.409, 93.389 | 93.395 | 0.00125 | 0.0147, 0.0149, 0.0148 |
| 6h: with package 5's hour tables | 93.385, 93.406, 93.385 | 93.392 | 0.00116 | 0.0144, 0.0145, 0.0145 |
| 6hu: 6h with Unidecode | 93.379, 93.399, 93.378 | 93.386 | 0.00116 | 0.0144, 0.0145, 0.0145 |
| 6u: 6hu with romance victims by country | 93.378, 93.399, 93.378 | 93.385 | 0.00132 | 0.0142, 0.0144, 0.0143 |
| **Package 6**: teammate's model with Unidecode | 93.382, 93.403, 93.382 | 93.389 | 0.00125 | 0.0147, 0.0149, 0.0148 |

Two Swift samples: 94.32 on our scale, Theil's U floor 0.0004, rule checks 0.0107.

By the card, the teammate's model has the highest mean total and its Theil's U gap is within 0.0002 of the best
(0.00125 against 0.00116), so package 5's hour tables and romance victims stay out; Unidecode costs under 0.02
points and stays in. The hour tables lower Theil's U (hour given ORDERING_BIC8 0.0059 to 0.0015, currency given hour
0.0050 to 0.0006 on seed 7) and the rule checks, and cost 0.003 points through the hour-of-week check; the romance
victims lower anomaly type given currency (0.045 to 0.018 on seed 7) and raise anomaly type given ORDERING_BIC8
(0.002 to 0.059). `scripts/package_6_tables.py` adds either with one option.

## Checks
- Judging image (`pearsen-scipy:verification` with Unidecode 1.4.0 added, network off, 4 processor cores, 5 GB):
  49.0, 49.4 and 50.0 seconds for seeds 2026, 7 and 42; `python main.py` from another folder, `main.__main__()`
  and `main.main()` give the bytes of seed 2026 (SHA-256 beginning `e3670b9d`); 20 columns.
- Linux x86-64 in the cloud (NumPy 2.5.3, pandas 3.0.5, Faker 40.63.0, Unidecode 1.4.0): the same bytes on all
  three seeds (`e3670b9d`, `ec49e6cc`, `f86dd43f`), 93 to 94 seconds.
- No output record equal to a Swift record on the three seeds (0 of 10,000,000), nor for the four variants.
- Accounts on seed 2026: 151,321 senders and 418,961 receivers (a Swift sample of the same size: 150,891 and 414,240).
- Unit tests: see the verification record.

## Where the 0.94 points left on seed 2026 sit (94.32 minus 93.38)
| Area | Points | Largest checks |
|---|---:|---|
| Party text | 0.48 | Digits, uppercase letters and characters of ORDERING_DETAILS; characters and lowercase letters of ORDERING_TOKENS |
| Bank codes | 0.21 | The full route (BIC8_PATH), route steps and bank pairs by code |
| Graph | 0.16 | Receiver accounts per receiving bank, senders per receiver account |
| Ordinary fields | 0.08 | Cents of USD_AMOUNT (0.016 against 0.006) |
| Account text | 0.00 | |

Theil's U, largest gaps on seed 2026: anomaly type given currency 0.053, given the receiving bank 0.034, duration
band given the sending bank 0.020.

Records: [outputs/final_round_20261201/package_6/](../outputs/final_round_20261201/package_6/).
