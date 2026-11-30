# The six digits that end an IBAN account: check of 1 December 2026

No generator change. This note records a check of the Swift file and of the submitted package
(SHA-256 beginning `215e7f8f`).

Script: [`scripts/account_number_check.py`](../scripts/account_number_check.py). Record:
[`outputs/final_round_20261201/submitted/account_numbers.json`](../outputs/final_round_20261201/submitted/account_numbers.json)
(counts and shares only). The Swift file is described twice: whole (10,000,000 payments) and as a sample of
1,000,000 payments, the size of a generated file. Package: 1,000,000 payments, seed 2026. Counts that grow with
the size of a file are compared between the sample and the package.

## What the package does

An IBAN account is `_FAKE_`, the country, two check digits, the bank's four digits, eight zeros and six digits.
The package takes the six digits from a hash of the account's identity. The number stays the same every time the
account appears and is spread evenly from 000000 to 999999.

## What the file does

| Measure | Swift file | Swift sample, one million payments | Submitted package |
|---|---:|---:|---:|
| IBAN accounts | 1,380,259 | 232,172 | 303,500 |
| Six-digit values in use, of 1,000,000 possible | 297,376 | 112,596 | 261,481 |
| Most banks sharing one six-digit value | 1,347 | 478 | 5 |
| Accounts sharing the bank's four digits and the six digits with another account | 260,423 (18.9%) | 15,414 (6.6%) | 745 (0.2%) |

Share of accounts whose six digits start with 0 to 9 (%):

| Accounts | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Swift file, all | 14.4 | 4.9 | 9.2 | 15.4 | 4.9 | 4.2 | 13.7 | 7.8 | 13.2 | 12.4 |
| Swift file, used once (1,088,289) | 13.8 | 6.0 | 9.0 | 13.7 | 5.6 | 5.1 | 13.2 | 8.3 | 12.5 | 12.9 |
| Swift file, used more than once (291,970) | 16.5 | 1.1 | 10.0 | 21.8 | 2.2 | 0.7 | 15.7 | 5.8 | 15.9 | 10.3 |
| Swift sample, all | 14.9 | 3.2 | 10.6 | 20.0 | 3.8 | 2.6 | 14.2 | 6.8 | 13.6 | 10.2 |
| Submitted package, all | 10.0 | 9.9 | 10.0 | 9.9 | 10.0 | 10.1 | 10.0 | 9.9 | 10.1 | 10.0 |

Share of account places (one per payment side) by that first digit, Swift file: 24.6, 0.7, 11.7, 27.0, 2.4, 0.6,
16.4, 4.8, 8.3 and 3.5%. The sample gives the same shares within 0.1 points. Package: 9.5 to 10.4%.

Accounts that send at least once, by first digit, Swift file: 7.8, 0.0, 11.2, 15.4, 2.9, 1.1, 8.2, 3.9, 12.4 and
2.4%. No sending account has six digits from 100000 to 199999, in the whole file or in the sample. In the package
22.0% to 22.8% of the accounts send, whatever the first digit.

In bins of 10,000 values of the whole file, 48 of the 100 bins hold accounts with fewer than 1.2 payments each
(together 22.7% of the accounts), and 24 bins hold accounts with 5 or more payments each on average (44.5% of the
accounts). The highest is 090000 to 099999 with 35.5 payments per account.

The last digit is close to even (9.5% to 10.4%). The six digits are not a running number, and the busiest account
of each bank does not carry one common value: 4,284 different values across 4,294 banks.

## Reading

The six digits are not spread evenly for any kind of account. Accounts used once range from 5.1% to 13.8% by
first digit; accounts used more than once range from 0.7% to 21.8%, and the same value appears at many banks.
Whether an account sends, and how often it is used, both go with the range its number comes from. At the second
workshop (30 November 2026, recording 01:21:04) the organisers described the account ID as random with a logic
behind it; this pattern fits that remark.

## Limits

- The rule that gives an account its number is not known yet.
- Whether the leaderboard scores the values of the digits is not known. Our 70 checks count the digits of an
  account and do not see this difference.

## Next step

Item 4 of the [plan for the next update](final_generator_next_update_plan_20261201.md): find the rule, write a
test card, then test it on a package. It stays a separate test from the sender-account item, so that a change in
the printed account number can be checked for accounts merged or split by accident.
