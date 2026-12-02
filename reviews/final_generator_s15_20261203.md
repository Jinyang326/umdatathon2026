# s15: accounts shared between roles, sender text punctuation, one exchange rate per day

s15 is the package of the second scored upload (2 December 2026, 11:15:15 PM): **95.94 on the leaderboard** (graph 88.2,
features 97.5, text 99.2). It was second when scored; since 11:39 PM it is third, 0.31 behind TEMPEH GEPREK (96.25: graph
88.4, features 97.8, text 99.9) and 0.15 behind Frogger (96.09). The first scored upload, S11 with the entry point that
writes output.csv directly (SHA-256 e2356757), had 95.83 (graph 87.7, features 97.5, text 99.2).

## What changed after S11

| Version | Change | Fitted | Our total, seed 2026 |
|---|---|---|---:|
| S11, scored entry point | `main.py` writes output.csv directly: no temporary file, no bytecode, SQLite sorts in memory | | 93.806 |
| s13 | A bank's receiver accounts include its sender accounts, coupled by rank: its busiest senders are its busiest receivers (`rank_coupled_accounts`) | before July, by a teammate (fit record `pkg10_s13_fit`) | 93.822 |
| s14 | Business names keep their punctuation; numbered pieces, fixed characters and the third detail line as in the file (`party_text.preserve_business_punct`, `exact_t3_index`, `fix_numbered_ow1`) | before July, by a teammate (fit record `pkg10_s14_fit`) | 93.877 |
| s15 | One exchange rate per currency and day: `fx_row_jitter` 0, was 0.002 | | 93.869 |

Two Swift samples: 94.319. s15 on seeds 7 and 42: 93.848 and 93.831. Our total is 100 × (1 − mean Jensen-Shannon
distance) per group, weighted 65% features, 20% graph and 15% text; the leaderboard's own formula is not published.

Our graph check rated S11 at 99.14 while the leaderboard gave 87.7. The leaderboard measures the joined account network;
our checks did not, and the account change of s13 is the one that moved the leaderboard's graph score (87.7 to 88.2).

## Why one rate per day was kept

Removing the 0.2% spread lowered our total by 0.008 (cents of USD_AMOUNT 0.0088 to 0.0113; two samples 0.0060), but it
brought back a pattern of the file that the spread had removed:

| Check, one million payments | Swift samples | With the spread | One rate per day |
|---|---:|---:|---:|
| Payments by how often their exact USD amount occurs, distance to a Swift sample | 0.0045 | 0.1044 | 0.0272 |
| EUR payments above USD 1,000 sharing an exact USD amount with another that day | 14.85%, 14.99% | 0.76% | 14.51% |
| Distinct USD amounts | 631,610, 631,092 | 671,588 | 627,020 |

## Tested and not kept

- One-payment bank pairs drawn among partners of their partners. The rule holds in the file: one-off partners share 80.3
  stored partners on average, against 67.5 for a draw by weight. Two builds brought clustering closer but the number of
  sending banks per receiving bank further from the file; our total 93.839 and 93.856, against 93.877.
- Middle banks: no change needed. In the whole file a middle bank is a stored partner of the first bank in 73.6% of
  three-bank payments, of the last in 75.3%, of either in 88.1%; a draw by how busy the bank is gives 73.6%, 75.2% and
  88.1%, and the package 73.5%, 75.1% and 88.0%.

## Release checks

- 4,894,207 bytes uncompressed, 16 files in the ZIP root, all rw-r--r--.
- One million rows in 98 to 102 seconds on two cores with the organisers' library versions; peak memory 882 MB.
- Writes output.csv and nothing else. A repeat run gives the same output (cf927768cb15137d).
- No Swift record of 10,000,000 shares its time, sender account and receiver account with a generated record.
- 111 unit tests pass.
- `scripts/build_final_zip.py` with the model from the ZIP gives the same 16 files with the same bytes. The ZIP itself
  differs in compression (SHA-256 1a827f98), so the committed ZIP is the uploaded one.
- `model.pkl` comes from the teammates' s13 and s14 builds; it carries their fit records, and their fit scripts are not
  in this repository.

[Submission package](../submission/README.md) · [Verification](../outputs/final_round_20261203/s15/verification.json) ·
[Generator rules](../PACKAGE_RULE_MAP.md) · Our checks: [seed 2026](../outputs/final_round_20261203/s15/main-2026.json),
[seed 7](../outputs/final_round_20261203/s15/main-7.json), [seed 42](../outputs/final_round_20261203/s15/main-42.json)
