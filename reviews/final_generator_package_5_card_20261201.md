# Test card: package 5 (1 December 2026, evening)

Base: package 4 (`70574dd6`), 92.95, 92.97 and 92.90 on our scale (seeds 2026, 7 and 42; two Swift samples 94.32).
Written after the first seed-7 runs of each change, from the plan check of the same evening; every pass line below
is checked on seeds 2026 and 42 as well. Each change has its own entry in the model.

| # | Change | Fact in the Swift file | First measure | Pass |
|---|---|---|---|---|
| A | Romance victims by country (`romance_victim_countries`) | The first bank of a romance series is in India in 96 of 500 series and in China in 86; ordinary payments start mostly in the United States, Switzerland and the United Kingdom. Currency is INR 17.3% and CNY 17.2% of romance payments | Theil's U gap of the anomaly type given the currency (0.046 to 0.054) | Falls on all three seeds; the mean Theil's U gap does not rise |
| B | Hour tables by the first bank's country (`hour`, `weekday_hours`) | Where ORDERING_BIC8 is not the first bank, Theil's U of the hour given the first bank's country is 0.048 and given ORDERING_BIC8's country 0.002 | Theil's U gap of the hour given ORDERING_BIC8 (0.0054 to 0.0059) | Falls on all three seeds; hour of the week does not rise by more than 0.002 |
| D | 6,000 text layouts per side and customer type (4,000 before) | Layouts beyond the 4,000 hold 4% to 7% of texts, with 1.3 to 2.5 extra-word pieces each | Party text family | Falls on all three seeds |
| C1 | Sender reuse fitted on the seven account checks and the ranked share of sender accounts, with a slope by bank size (`sender_popularity` with `qs`, `ss`) | Payment share by sender account rank: 0.041 to 0.059 in package 4 (two Swift samples 0.003) | Ranked share of sender accounts | Falls; graph-shape family falls on all three seeds |
| C2 | Receiver reuse fitted the same way | 347,204 receiver accounts against 414,240; ranked share 0.106 | Receiver accounts and the busiest receiver's share | Both improve together (rule proposed in the Codex review of the plan) |

Not kept if its pass line fails. Package checks as before: at most 5,000,000 bytes; judging image with the network
off; three ways of calling `main.py`; no record equal to a Swift record on three seeds; unit tests; rule map.
