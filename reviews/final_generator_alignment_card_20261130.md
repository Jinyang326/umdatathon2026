# Final generator: scoring every column (card written before the runs, 30 November 2026)

**Why.** The checks used so far compare derived features: 26 structure checks, 44 comparisons in percentage points, and a
36-feature script that reads only the country out of each bank code. The final-round case study says the leaderboard
scores the generated file against the original with Jensen-Shannon distance and Theil's U, on individual features
(free text first turned into basic numeric metrics), on statistical relationships and on graph relationships. A first
look at the raw columns of the packaged output (clock-corrected ZIP, seed 2026) found values no derived feature sees:
none of its bank codes exists in the Swift file, every Swift account starts with `_FAKE_` and none of ours does, and
durations are written without the decimal the file has.

**Scorer.** [`scripts/score_like_leaderboard.py`](../scripts/score_like_leaderboard.py): Jensen-Shannon distance on 70
features in five families (ordinary fields, bank codes, account text, party text, graph shape) and Theil's U on the
182 ordered pairs of 14 column views. The floor is the distance between two samples of 1,000,000 rows of the Swift
file (seeds 2026 and 2027). The leaderboard's own features and weights are not published, so the panel is our reading
of the case study, not a copy of it.

**Changes, in this order, each measured on its own:**

1. Bank codes of the Swift file in place of invented codes (`ORDERING_BIC8`, `BENEFICIARY_BIC8`, `BIC8_PATH`).
2. Account strings start with `_FAKE_`.
3. `TOTAL_DURATION` written with one decimal.
4. Daily volumes of the whole file in place of the calendar fitted before July.
5. Party text: uppercase, one string cut every 35 characters, person names for consumers, token layouts drawn from the file.

**A change is kept if,** at 1,000,000 rows on seed 2026, the mean distance of the family it targets falls and the mean
over all 70 features does not rise. The final candidate must hold on seeds 2026, 7 and 42, and must also: have zero
records equal to a Swift record on all 20 fields, pass the unit tests, stay within 5 MB uncompressed, and write
1,000,000 rows within 60 minutes in the judging image with the network off.

**Bank codes and accounts.** The fitted model file is built on the team's computer and is not committed; the
repository keeps holding aggregate results only.
