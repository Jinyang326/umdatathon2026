# Review notes — Eugene, 16 November 2026

Base: `main` at `84f15c9`. All checks below read all 10,000,000 payments. No raw record was exported.

## 1. Changes to my own notebooks

| Notebook | Change | Effect on the results |
|---|---|---|
| `R017_missing_customer_bank.ipynb` | List function written as `lambda x: ...` (DuckDB 2.0 refuses `x -> ...`). Accounts and banks are numbered with the first 64 bits of their MD5 value, not with DuckDB's `hash()`. | Sender accounts 391,132 (was 391,130); accounts with 20 payments or more 56,380 (was 56,379); 92,562 of 206,819 accounts with 3 payments or more have more than one first bank (was 92,561 of 206,817). All shares and the opening figures are unchanged. |
| `R018_currency_of_first_bank.ipynb` | `lambda x: ...` | None. |
| `R016_duplicate_and_romance_series.ipynb` | MD5 numbering in place of `hash()` | 2,366,980 payments go to a receiver that the sender pays twice or more (was 2,366,991). Every other figure is unchanged, including 785 of 785 and 198 of 198 in July. |
| `R019_scam_receiver_pool.ipynb` | MD5 numbering in place of `hash()` | None. |
| `R020_typing_mistakes_power_of_ten.ipynb` | The share of marked payments that are typing mistakes now counts every marked payment, also the ones with another anomaly label (80, 57 and 41 payments at the three limits). | At 1,000 times the expected amount: 12.7% (was 13.1%, which left out the 41). At 100 times 0.8% and at about 300 times 2.9%, as before. `final_rules_rebuild.ipynb` already counts every marked payment (12.7% in chart `09_anomalies.png`). |

Why `hash()` was replaced: on the whole file it gives 391,130 different numbers for 391,132 sender accounts, 2,590,842 for 2,590,877 receiver accounts, and 8,262,428 for 8,262,434 pairs of sender and receiver account. The MD5 numbering gives 391,132, 2,590,877 and 8,262,434. `R005` to `R008` retain their earlier `hash()` expressions: `R005` and `R008` do not use the account number, `R007` uses it only to split the accounts into two halves, and `R006` uses it for a tested account-level adjustment that adds no material explanatory power. Correction after checking commit `84f15c9`: the rebuilt `amounts_rebuild_test` already uses 128-bit `md5_number(ORDERING_ACCOUNT)`; it should not have been included in the earlier list.

DuckDB: R017 and R018 were run again on DuckDB 1.5.6, once normally and once with `SET lambda_syntax='DISABLE_SINGLE_ARROW'`, which is the DuckDB 2.0 default. The list expression was also run on DuckDB 2.0.0 with made-up values. The notebooks were not run in full on DuckDB 2.0.0. `final_rules_rebuild.ipynb` in `main` already uses the `lambda x: ...` form.

## 2. Independent re-check of `R009_R010_format_followup.ipynb`

Own code: DuckDB reads the file, and a separate Python function applies the rule as the notebook states it.

| | Structured names | Structured addresses |
|---|---|---|
| Eligible (sender + receiver) | 851,993 (612,999 + 238,994) | 1,885,225 (949,354 + 935,871) |
| Fit one cut after 33 characters | 851,993 | 1,885,225 |
| Fit a cut after 32 / 34 / 35 | 804,267 / 838,606 / 800,559 | 1,845,891 / 1,845,184 / 1,843,610 |
| Visible length equals the declared length | 804,496 | 1,881,370 |

Every number equals the follow-up notebook.

Added detail, not in the notebook:

- Only 57,833 names (6.8%) and 41,615 addresses (2.2%) carry the mark `line_break:33`. For all the others the check is that the visible length equals the declared length exactly.
- In the names with a mark, the first part has exactly 33 characters in 47,726 cases (82.5%). 0 characters are missing in 10,336 cases, 1 in 34,042 and 2 in 13,455; never more than 2.
- In the addresses with a mark, 0 characters are missing in 37,760 cases and 1 in 3,855.

Reading: the cut after 33 characters is well supported. The removal of spaces at the cut agrees with the data, because never more than two characters are missing, but it cannot be seen directly: the removed characters are not in the file. In the names, the second part is shorter than its room in 44,446 of 57,833 cases (76.9%), which is more often than a space would fall there by chance, so why a character is missing so often stays open. The scoped statement of the follow-up holds on the whole file.

## 3. Independent re-check of R002

Own DuckDB query with the controls of the notebook (payment type, number of conversions, flag, currency; groups of 100 payments or more; neighbouring bank counts).

- Whole file: 417 comparisons, 394 with a higher typical duration at the larger bank count (94.48%); 3,404,716 payments in the compared groups (34.05%).
- By month: May 182 of 186, June 219 of 225, July 173 of 179.
- The same 177 comparisons in May and in July: 173 rise in May, 171 rise in July, 167 rise in both, 6 rise in May and not in July.

Every number equals the notebook and `outputs/r002/matched_replication_20261116.json`. The rule is a direction: on the same 2,884,030 July payments the number of banks explains 2.19% of the differences between durations (`R015_duration_bank_times.ipynb`).

## 4. R013

Commit `38c27cc` changes only the notebook's metadata (the Python version). No result changed.
