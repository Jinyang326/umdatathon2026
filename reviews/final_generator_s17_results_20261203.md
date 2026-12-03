# s17 results: receiver countries, business-name punctuation, unused table dropped

[Card](final_generator_s17_card_20261203.md), written at 08:10 MYT before any run.

## What s17 is

s15 with:

- **A (s16):** the busiest receiver of each bank and customer type keeps the country of Swift's busiest receiver there;
  the receiver country mix fitted again without those receivers.
- **B:** business names drawn in the file's punctuation shares. For each name length, `party_text.by_length` reweights
  the same-length names of each language's pool by punctuation class, with weight = the class's share in Swift over its
  share in s15. Shares come from business name pieces of senders and receivers, whole Swift file before July (a seventh
  of the payments by hash), cut into pieces with the token recipe (`scripts/pieces.py`):

  | Class | Swift | s15 | Weight |
  |---|---:|---:|---:|
  | plain | 69.4% | 71.2% | 0.98 |
  | hyphen | 11.8% | 6.5% | 1.82 |
  | trailing comma ("MASON,") | 8.7% | 4.7% | 1.86 |
  | comma inside | 4.2% | 11.8% | 0.35 |
  | dot (S.A.R.L.) | 4.1% | 2.9% | 1.42 |
  | ampersand | 1.5% | 2.6% | 0.59 |
  | apostrophe | 0.3% | 0.4% | 0.77 |

  On the sender side, Swift's shares before July and in July agree within 0.2 points for every class. A first version that imposed one mix
  on every language lost the dotted legal forms of French and Spanish names and made "other characters" worse; it was
  replaced by the reweighting above before any other seed was run.
- **C:** `v7_text` removed: the s15 output is byte-identical without it (cf927768), 27 KB smaller.

Tried and not kept: drawing the busiest senders' names again until their count of capital letters matched Swift's.
Only a quarter of them found a match of the same length, and the uppercase-letter distance moved from 0.0475 to 0.0471.

## Our checks, one million payments

| Seed | s15 | s17 | Change | Text, s15 → s17 |
|---|---:|---:|---:|---|
| 2026 | 93.869 | 93.877 | +0.0075 | 98.477 → 98.524 |
| 7 | 93.848 | 93.855 | +0.0074 | 98.407 → 98.458 |
| 42 | 93.831 | 93.837 | +0.0062 | 98.458 → 98.500 |

B alone on seed 2026: +0.0037. Features unchanged on every seed; graph within ±0.002. No check and no column pair gets
worse by more than two Swift samples differ. On seed 2026, ORDERING_DETAILS words 0.0327 → 0.0265 and other characters
0.0323 → 0.0303; BENEFICIARY_DETAILS other characters 0.0120 → 0.0089 and uppercase letters 0.0219 → 0.0193 (floors
0.0032, 0.0028, 0.0027, 0.0059).

## Package checks

ZIP SHA-256 02281977193b7db3afb7f4fb35d0ab1870b9e9e05928ad59bb2a8855ef9467ad, 4,879,876 bytes uncompressed. Run from
the extracted ZIP: 122 seconds, writes only output.csv, the same output as the build folder's run (f5763b120af3ebd9).
No Swift record of 10,000,000 shares even its time and sender account with an s17 record.

## Decision by the card

Not uploaded by the card: the gain is +0.006 to +0.008 on each seed, below the +0.02 the card asks for the last upload.
