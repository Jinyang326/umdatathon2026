# The six digits that end an IBAN account: check of 1 December 2026

No generator change. This note records a check of the Swift file and of the submitted package
(SHA-256 beginning `215e7f8f`).

Script: [`scripts/account_number_check.py`](../scripts/account_number_check.py). Record:
[`outputs/final_round_20261201/submitted/account_numbers.json`](../outputs/final_round_20261201/submitted/account_numbers.json)
(counts and shares only). Swift file: all 10,000,000 payments. Package: 1,000,000 payments, seed 2026.

## What the package does

An IBAN account is `_FAKE_`, the country, two check digits, the bank's four digits, eight zeros and six digits.
The package takes the six digits from a hash of the account's identity. The number stays the same every time the
account appears and is spread evenly from 000000 to 999999.

## What the file does

| Measure | Swift file | Submitted package |
|---|---:|---:|
| IBAN accounts | 1,380,259 | 303,500 |
| Six-digit values in use, of 1,000,000 possible | 297,376 | 261,481 |
| Banks sharing one six-digit value: median, 90th and 99th percentile, most | 1, 7, 64, 1,347 | 1, 2, 3, 5 |
| Accounts sharing the bank's four digits and the six digits with another account | 260,423 (18.9%) | 745 (0.2%) |
| Share of accounts whose six digits start with 0 to 9 (%) | 14.4, 4.9, 9.2, 15.4, 4.9, 4.2, 13.7, 7.8, 13.2, 12.4 | 9.9 to 10.1 |
| Share of account places (one per payment side) by that first digit (%) | 24.6, 0.7, 11.7, 27.0, 2.4, 0.6, 16.4, 4.8, 8.3, 3.5 | 9.5 to 10.4 |
| Share of accounts by last digit (%) | 9.5 to 10.4 | 9.9 to 10.2 |

In bins of 10,000 values the file shows two kinds of range:

- 48 of the 100 bins hold accounts with fewer than 1.2 payments each. Each of these bins holds 0.4% to 0.5% of the
  accounts; together 22.7%.
- 24 bins hold accounts with 5 or more payments each on average, together 44.5% of the accounts. The highest is
  090000 to 099999 with 35.5 payments per account.

Accounts that send at least once, by first digit of the six digits: 7.8, 0.0, 11.2, 15.4, 2.9, 1.1, 8.2, 3.9, 12.4
and 2.4%. No sending account has six digits from 100000 to 199999.

The six digits are not a running number, and the busiest account of each bank does not carry one common value:
4,284 different values across 4,294 banks.

## Reading

Accounts used once have numbers spread evenly. Accounts used many times take their numbers from particular
ranges, and the same value appears at many banks. At the second workshop (30 November 2026, recording 01:21:04)
the organisers described the account ID as random with a logic behind it; this pattern fits that remark.

## Limits

- The rule that picks the ranges is not known yet.
- Whether the leaderboard scores the values of the digits is not known. Our 70 checks count the digits of an
  account and do not see this difference.
- The package figures come from one million payments and the file figures from ten million. The share of accounts
  that share bank digits and six digits would stay near zero for evenly spread numbers at either size.

## Next step

Item 4 of the [plan for the next update](final_generator_next_update_plan_20261201.md): find the rule, write a
test card, then test it on a package.
