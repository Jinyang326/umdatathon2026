# s16 results: the busiest receivers keep their own country; not kept by the card

[Card](final_generator_s16_card_20261203.md), written before the runs. s16 is s15 with the busiest receiver of each
bank and customer type given the country of Swift's busiest receiver there (14,100 banks and customer types), and the
receiver country mix fitted again before July without those receivers' payments (420 of 458 keys; 38 keep their table).
Built by `scripts/make_s16_model.py`; the code change is `outputs/final_round_20261203/s16/synthetic_generator.diff`.

## July check

- The busiest receivers before July: every explicit country marker of their 508,376 July payments names the stored country.
- The other receivers' July country mix is closer to the mix fitted without the busiest receivers (Jensen-Shannon 0.050)
  than to the mix with them (0.091), weighted by July payments.

## Our checks, one million payments

| Seed | s15 total | s16 total | Change | Text, s15 → s16 | Graph, s15 → s16 | Features |
|---|---:|---:|---:|---|---|---|
| 2026 | 93.869 | 93.873 | +0.0036 | 98.477 → 98.498 | 99.143 → 99.145 | 91.183, unchanged |
| 7 | 93.848 | 93.847 | −0.0005 | 98.407 → 98.406 | 99.029 → 99.027 | 91.201, unchanged |
| 42 | 93.831 | 93.835 | +0.0037 | 98.458 → 98.482 | 98.934 → 98.934 | 91.193, unchanged |

No check and no column pair gets worse by more than two Swift samples differ. Theil's U mean gap unchanged on every seed.
On seed 2026, eight receiver text checks come closer (uppercase letters of BENEFICIARY_DETAILS 0.0219 to 0.0190, floor
0.0059) and two move away slightly (characters of BENEFICIARY_TOKENS 0.0208 to 0.0216, floor 0.0098).

## Seed 2026, cell by cell against s15

Only BENEFICIARY_ACCOUNT (237,734 cells), BENEFICIARY_DETAILS (613,400) and BENEFICIARY_TOKENS (603,487) change. The
three busiest receivers at Isle of Man banks now carry India, as in Swift (CI, CM and ML in s15). Accounts in both roles
77,616 (s15 77,614); distinct receivers 421,573 (421,604). The package is 4,904,563 bytes, runs in 107 seconds and writes
only output.csv.

## Decision by the card

Not kept: the total drops on seed 7 (−0.0005). s15 stays the package. The gain on the seed the judges run is +0.004 on our
scale (text +0.021 points); the leaderboard rounds each group to one decimal.
