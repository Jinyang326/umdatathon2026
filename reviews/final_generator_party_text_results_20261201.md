# Results: party text, cards T1 and T2 (1 December 2026)

[Test card](final_generator_party_text_card_20261201.md), written and committed before the runs. Baseline: the
kept bank network candidate ([results](final_generator_bank_network_results_20261201.md)). Records:
`outputs/final_round_20261201/bank_network/text_rules_on_version_3/` and `party_text_rules_fit.json`.

## Result

T1 and T2 together pass and are kept.

| | Seed 2026 | Seed 7 | Seed 42 |
|---|---:|---:|---:|
| Bank network candidate | 91.52 | 91.51 | 91.47 |
| With both text rules | 91.83 | 91.81 | 91.79 |

Text group, seed 2026: 91.46 to 93.54 (two Swift samples 99.65). Mean distance of the 28 party-text checks:
0.1040 to 0.0757. Every other column is written as before.

## What the whole file shows

- **A text that is one short code is always the party's own bank code.** Senders: 435,331 texts of one code
  (247,440 with an account line, 187,891 without); receivers: 432,650. Every one equals the party's bank column.
  The first count on the card (3.37% and 3.17%) used one pattern of bank code and missed the second (four digits,
  two letters, two digits); the rule itself is exact, so the fitted share is 1.
- **Cut.** As on the card: a line is cut every 35 characters, the spaces at the cut are dropped, and TOKENS
  carries a line break only for a cut inside a piece.

## First measures (seed 2026, one million payments)

| Measure | Swift sample | Submitted | With both rules |
|---|---:|---:|---:|
| Last line of the text is the party's bank code, senders | 4.98% | 0.00% | 4.97% |
| The same, receivers | 5.01% | 0.00% | 5.18% |
| No line break in TOKENS, senders | 53.4% | 34.4% | 46.0% |
| The same, receivers | 53.0% | 37.7% | 50.0% |

## Checks (seed 2026; two Swift samples, before, after)

| Check | Two Swift samples | Before | After |
|---|---:|---:|---:|
| BENEFICIARY_DETAILS, characters | 0.0074 | 0.1555 | 0.0294 |
| BENEFICIARY_DETAILS, uppercase letters | 0.0059 | 0.1447 | 0.0501 |
| BENEFICIARY_TOKENS, characters | 0.0098 | 0.1949 | 0.1083 |
| ORDERING_DETAILS, characters | 0.0083 | 0.2006 | 0.1298 |
| ORDERING_TOKENS, characters | 0.0101 | 0.2093 | 0.1220 |
| ORDERING_DETAILS, lines | 0.0017 | 0.0471 | 0.0521 |
| BENEFICIARY_DETAILS, lines | 0.0012 | 0.0685 | 0.0737 |

The two "lines" checks rise by 0.005 each: a part that is empty after its spaces are dropped is no longer
written as a line. The family as a whole falls.

## What is left in the text

Sender texts stay further off than receiver texts (characters of DETAILS 0.130 against 0.029), because 79% of
senders are businesses and business names are too long (mean 15.8 characters against 11.4). The mix of name
forms differs by country (United States: "X, Y AND Z" in 10.4% of names in the file and 24.3% in the package;
China: median length 4 against 33). Texts of five lines are 4.7% of sender texts in the file and 2.7% in the
package. Both are open.

## How to repeat

```bash
python scripts/candidate_model.py timed.pkl text.pkl --party-text-rules SWIFT.parquet
```

The tests ran on a copy of the package code. Since package 2
([release note](final_generator_package_2_20261201.md)) both rules are in `party_text.py`, switched on by two
entries of the party text table. With the entries absent the code writes the same output as before (SHA-256
`fbda5d15...`, seed 2026).
