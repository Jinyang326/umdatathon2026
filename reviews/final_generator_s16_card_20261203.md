# Card for s16: the busiest receiver of each bank keeps its own country

Written on 3 December 2026 before any s16 run.

## Finding (whole Swift file, unlabelled payments)

- Each bank and customer type has one busiest receiver before July: 15,217 of them, taking 21.5% of July payments.
- Of the 14,100 that carry an explicit country marker (a country code, else the city's country), every marker before July
  names the same country, and so does every marker in July (100% in both periods).
- Only 5.9% of these receivers live in their bank's country. At the Isle of Man banks the busiest receivers live in India.
- s15 draws each receiver's country from the payment-weighted mix of its bank's country and customer type. A busiest
  receiver takes one draw for all its payments. On seed 2026, 7,084 of 11,454 busiest receivers matched to Swift's get a
  different country, on 115,611 payments (11.6% of the output); the three busiest at Isle of Man banks get CI, CM and ML.
- The mix counts the busiest receivers' payments, so every other receiver of that bank country draws their countries too
  often (Isle of Man, individuals: India 67% of payments, 9% of receivers).

## Change

1. A table `top_receiver_residence` (bank × customer type, one byte each): the country of the busiest receiver before
   July, where it has an explicit marker; 255 elsewhere.
2. The generator's busiest receiver of a bank and customer type (receiver slot 0) takes that country. Scam receivers keep
   their pool's country.
3. `residence_by_type` is fitted again before July without the busiest receivers' payments, with the same construction as
   the model's (explicit markers, payment-weighted, values with at least five payments). A key left with nothing keeps its
   old table.

Nothing else changes: banks, accounts, amounts, times and the account graph are drawn as in s15. The receiver's country
changes its account string where the account is not shared with a sender, its names and address, and its country markers.

## Checks

- July: the stored countries against July markers of the same receivers; the refitted mix against July payments of the
  other receivers.
- Our 70 distribution checks and 182 column pairs on seeds 2026, 7 and 42, against the cached Swift sample.
- Targeted, seed 2026: receiver country-code and country-name markers, apostrophes in BENEFICIARY_DETAILS, the busiest
  receivers' countries against Swift's, and which columns differ cell by cell from s15.
- Package: under 5,000,000 bytes, writes only output.csv, same output twice, no Swift record repeated, 111 unit tests.

## Keep rule

Keep s16 only if our total improves on all three seeds and no check gets worse by more than two Swift samples differ on
that check. Otherwise s15 stays the package.

Uploading s16 as the third upload is a separate decision for the team: the third upload counts whatever it scores.
