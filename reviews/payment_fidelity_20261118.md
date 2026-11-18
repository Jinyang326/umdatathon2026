# V7 payment reconstruction

V7 reproduces the source’s overall July currency-match rate to within 0.4 percentage points and its median duration to the second. It also brings total receivers, repeated payments and observed second-bank use close to the source. The benchmark compares **10 million fresh payments per seed**, with seeds 2026, 7 and 42. July was already explored. All model fitting uses earlier payments. The full-population size, fit windows and fixed seeds are part of the experiment.

## What changed in fresh payments

| Measure | Source | V6, seed 2026 | V7, seed 2026 | V7 across three seeds |
|---|---:|---:|---:|---:|
| Foreign payments with a matching currency on the visible route | 80.79% | 73.57% | 80.40% | 80.40–80.51% |
| Same match on routes with four or more banks | 92.38% | 77.31% | 92.25% | 92.25–92.35% |
| Foreign incidence on routes with four or more banks | 10.57% | 6.58% | 10.48% | 10.40–10.48% |
| Median payment duration | 56 s | 65 s | 56 s | 56 s |
| Three-bank median duration | 124 s | 169 s | 127 s | 125–129 s |
| Duration CDF gap | 0 pp | 1.759 pp | 0.174 pp | 0.169–0.175 pp |
| Amount CDF gap | 0 pp | 0.837 pp | 0.434 pp | 0.434–0.557 pp |
| Receiver accounts | 2,590,877 | 2,669,606 | 2,594,308 | 2,593,677–2,594,337 |
| Receivers seen at multiple banks | 61,606 | 23,699 | 63,261 | 63,261–63,498 |
| Payments on repeated sender–receiver pairs | 23.67% | 22.60% | 23.15% | 23.13–23.15% |
| Payments on repeated receivers | 79.77% | 78.13% | 79.25% | 79.25% to two decimal places across the seeds |
| Median time to first observation at a second bank | 23.67 days | 16.61 days | 24.00 days | 24.00–24.28 days |

Currency and timing comparisons use unlabelled July payments. A currency match requires a visible bank in a country whose inferred home currency matches the payment currency. The denominator is foreign-currency payments with a mapped first bank. Account counts and repeated-payment shares use the full population. A repeated pair is counted retrospectively. The CDF gap is the largest difference between cumulative distributions. [Machine-readable scorecard](../outputs/generation_v7/scorecard.json)

## Evidence behind the changes

**Routes and currencies.** V7 learns where V6 overproduces or underproduces home, second-bank, later-bank and off-route currencies by route length, first-hop geography and earlier observations. It changes only the excess share of draws. Applying a correction fitted before June to the June simulation produced an expected overall match of 80.42%. The frozen V6 model and the home-currency mapping already include June. The new fit retains off-route mass and preserves ordinary routes. [R021 notebook](../R021_route_currency_and_account_checks.ipynb) · [June transfer](../outputs/generation_v7/june_currency.json)

**Duration.** Direct quantile matching initially reproduced the population median while increasing median absolute error on actual June routes with four or more banks from 9 to 53 seconds. That variant was rejected for individual timing. The final timing model uses bank contributions, a middle-bank adjustment and directed adjacent-pair contributions learned from 7,095,842 unlabelled earlier payments. It fits 566,330 supported adjacent pairs, uses variation within repeated routes for noise and caps the final distribution correction at two seconds. On 180,792 actual July routes with known banks, conditional R² rose from 0.9851 to 0.9958 and median absolute error fell from 7 to 6 seconds. On the 24,504 four-or-more-bank routes, the median error fell from 9 to 7 seconds. These coefficients describe the synthetic file. [First variant audit](../outputs/generation_v7/timing_fx_audit.json) · [Final observed-route audit](../outputs/generation_v7/final_timing_fx.json)

**Accounts.** Calibration compares earlier source and simulated populations at the same expected number of payments. The generator assigns a canonical account slot after choosing its bank affiliations. A further component places a second observation for a fresh account in a historically supported bank-country corridor, preserving receiving bank, party type and residence. It preferentially redistributes surplus activity at existing secondary banks. The frequency comes from three earlier exposure windows. The primary run placed 36,431 such second observations. Payments outside a receiver’s most frequently observed bank account for 1.09% of V7 versus 1.00% of the source. The construction generates a batch of related payments. It does not establish when a customer opened a bank account. [Earlier actor comparison](../outputs/generation_v7/actor_growth.json) · [Primary affiliation ablation](../outputs/generation_v7/affiliation-2026.json)

**Amounts and FX.** The global amount distribution and the frequency of one-cent payments improve. The primary run gives 45.88 one-cent payments per million unlabelled July payments versus 50.74 in the source and 7.08 in V6. Earlier days use supported currency/day mantissas with a currency-level fallback. Future days draw seven-day blocks from earlier observations. On 2,378 common earlier currency-days, 74.77% of V7’s re-inferred mantissas are within 0.1% of the source versus 3.95% in V6. On 1,104 common July currency-days, the shares are 1.18% and 1.36%. Absolute FX scale is ambiguous for some currencies. [FX audit](../outputs/generation_v7/final_timing_fx.json)

**Calendar and anomalies.** Earlier daily activity and country/weekday-specific hours improve. The free simulation allocates 32.47–32.50% of payments to July versus 28.99% in the source. A separate scenario supplies the full-period total and uses the earlier count to allocate the remaining mass. Its score measures conditional allocation. V7 fits duplicate and romance spacing from complete earlier groups and reduces excess Covered routing among scam-labelled long routes. July reuse of an earlier scam receiver is 58.26–66.94% across runs versus 57.15% in the source. The source gives no ground truth for why a particular person became a victim or why a customer requested recall. [Primary report](../outputs/generation_v7/city-2026.json) · [Supplied-total scenario](../outputs/generation_v7/city-known-total.json)

**Party text.** Earlier template presence, lengths and presentation rates guide fresh Faker text. A verified long structured city may exceed 35 characters when its final country and city token match the rendered payload and its country/length combination was supported earlier. The earlier sample supplied 1,720 sender and 4,957 receiver examples under this strict fit definition. The validator checks this contract separately by role and flags other overlong lines. The comparison with the preceding V7 model checks every field outside the four DETAILS/TOKENS columns. Rare name-line constructions and original dictionaries remain unresolved. [Layout rates and protected-field comparisons](../outputs/generation_v7/city_layout_audit.json)

## Gaps that remain

- On the primary run, **409 of 442** eligible July country/type amount medians fall within 25% of their source medians, versus **413 of 442** in V6. The other seeds give 405/441 and 403/442. The whole-distribution gain does not extend to this subgroup metric. An extra multiplier fitted before June reduced the number of passing June groups from 435/437 to 393/437, so that adjustment was rejected. [Paired subgroup and transfer checks](../outputs/generation_v7/amount_median_transfer.json)
- The ten busiest receiver accounts carry **1.57%** in the primary run versus **2.03%** in the source. Distinct-account counts and reuse rates are closer than concentration at the top. Event timing and scam-pool evolution also vary across seeds. Some rare label/route combinations remain overrepresented.
- Standalone weekly volumes, actual future FX levels, the original party-text dictionary, individual victim selection and customer-recall reasons remain open. A quota for an arbitrary class mix is a separate scenario feature. The benchmark generates complete events at fitted rates.
- The 44 distribution guardrails allow an existing gap to grow by up to 0.5 pp. They measure regressions against V6. Passing them and the 26 integrity checks does not imply exact equality across all features.

The V2 generator remains the default. V7 is opt-in. The [standalone notebook](../standalone_regeneration.ipynb) reads the saved aggregates and the [reproduction instructions](../GENERATION.md#v7-payment-fidelity-benchmark) describe the intermediate fits and matched runs. The official CSV, fitted models and payment rows stay outside the repository.

