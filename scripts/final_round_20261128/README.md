# Final-round tests (28 November 2026)

One script for each test card in [`reviews/final_round_test_cards_20261128.md`](../../reviews/final_round_test_cards_20261128.md).
Results: [`reviews/final_round_results_20261128.md`](../../reviews/final_round_results_20261128.md).

The scripts read a local DuckDB database built from the payment file (table `pay`, one row for each payment)
and save aggregate results only to `outputs/final_round_20261128/`. No payment row, bank code or account number
is written. Set `PEARSEN_DB` to the database path. `t4_scam_victims.py` also reads the organisers' CSV for the
beneficiary text (`PEARSEN_CSV`) and keeps a working copy outside the repository (`PEARSEN_T4_WORK`).

| Script | Card | What it measures |
|---|---|---|
| `t1_receiver_at_bank.py` | T1 | Three ways of drawing the receiver at the beneficiary's bank, against the file |
| `t1b_country_links.py` | none | How the sender's country is linked to the receiver's country and bank |
| `t2_covered_on_new_pairs.py` | T2a, T2b | Covered share of new bank pairs: direct link, and one tendency for each bank |
| `t4_scam_victims.py` | T4 | Account replacement scams: name match and how active the victims are |
| `t5_pair_amount_level.py` | T5 | An amount level for each pair of sender and receiver |
| `t6_currency_against_chance.py` | T6 | Other-currency payments and the banks on their route, against chance |
| `t7_hour_shift_by_country.py` | T7 | Hour shift and quietest days for each country |
| `t7b_shift_against_time_zones.py` | none | The shifts against the IANA time zone database (run after T7) |
| `t8_duration_bunching.py` | T8 | Bunching of durations and completion times at slow bank pairs |
| `generated_checks.py` | none | The same facts on the payment file and on generated files |
| `comparison_noise_floor.py` | none | The chance distance for each of the 44 comparisons of version 10 |
| `v11_report.py` | V11 | Version 11 against version 10: structural checks, the 44 comparisons, S1 to S4 |
| `v11_rejected/` | V11 | The rejected generator change: code, unit tests and the patch for the generator |
| `t9_address_country.py` | none | Which country an address shows, for senders and receivers (reads the CSV) |
| `receiver_concentration.py` | none | How concentrated receivers are in the payment file and in generated files |
| `p5_report.py` | P5 | The receiver repair against version 10: structural checks, the 44 comparisons, S1 to S4 |
| `impact_numbers.py` | none | Expected impact of the scam review list in July: flags, scam payments and their US dollar value (slide 18) |
| `p5_receiver_repair/` | P5 | The repair that did not pass: code and the patch for the generator and the validator |
| `p5b_report.py` | P5b | The second receiver repair against version 10, as `p5_report.py` |
| `p5b_receiver_repair/` | P5b | The second repair, which did not pass: code and patch |

Run from this folder with the project's Python, for example `../../.venv/bin/python t6_currency_against_chance.py`.
`generated_checks.py` takes an output name and one `label=folder` for each generated file.
