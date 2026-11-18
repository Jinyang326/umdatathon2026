# V4 route and account candidate, 18 November 2026

The isolated V4 candidate passed the scoped comparison at **10 million newly generated payments per seed**, for **2026, 7 and 42**. All 26 structural checks passed on each run. The 30M new rows were compared against the saved matched V3 runs. V2 remains the default; V4 is available as an explicit refinement of V3. Passing the comparison does not mean the generator has recovered the original process.

[R021](../R021_route_currency_and_account_checks.ipynb) reproduces the source evidence. On the supplied file, among the 191,165 unlabelled July payments in a currency other than the first bank country’s inferred home currency, 154,445 have a visible bank in a country mapped to the payment currency. Currency holdings and hidden hops are unobserved. The busiest 1% of banks, ranked by visible appearances before July, account for 807,610 of 1,685,286 middle steps in July. This concentration is higher than at either endpoint. In the account audit, none of the 111,194 ordering and 1,355,669 beneficiary accounts in the audited body shape has a country mismatch or multiple observed customer banks.

| Diagnostic | Source | V3, seed 2026 | V4, seed 2026 | V4 range across 3 seeds |
|---|---:|---:|---:|---:|
| Foreign payments with a visible bank in a matching currency country | 80.79% | 30.40% | 49.86% | 49.86–50.02% |
| Foreign payments whose second bank matches the currency | 58.54% | 22.43% | 37.65% | See seed reports |
| Foreign payments with a first hop to another inferred home currency | 94.82% | 89.70% | 89.97% | See seed reports |
| Busiest 1% share of visible middle steps | 47.92% | 38.82% | 47.62% | 47.52–47.62% |
| Payments with a repeated visible bank | 0.59% | 2.06% | 0.58% | See seed reports |
| Median duration | 56 s | 86 s | 73 s | 72–73 s |
| 90th percentile duration | 2,543 s | 2,689 s | 2,576 s | See seed reports |
| Ordering account-body country mismatches | 0 | 16 | 0 | 0 |
| Beneficiary account-body country mismatches | 0 | 154,763 | 0 | 0 |

The route and duration rows use unlabelled July payments. The bank ranking uses each population's pre-July appearances; the currency mapping always comes from the supplied pre-July data. The first-hop metric uses the mapped second bank and measures a change from the first bank country’s inferred home currency. It is explicitly different from the previously reported nesting percentage. Account counts use all records and only the stated synthetic IBAN-shaped body after stripping the six-character context prefix. They do not test checksum validity. The number of shaped ordering and receiver accounts is unchanged from V3 at the primary seed (141,380 and 1,430,018, respectively).

The 1M matched pilots isolate the changes. The currency-only pilot raises the visible match from 31.03% to 50.28%. The middle-only pilot raises hub share from 36.46% to 45.18%, reduces repeated-bank routes from 2.08% to 0.61%, and drops the July median duration from 88 to 74 seconds with the duration parameters fixed. The accounts-only pilot fixes the scoped prefix violations without moving the route and currency diagnostics. At the matched 10M configuration, the first 200,000 V3 rows regenerated exactly as a multiset using the modified code with the V3 frozen model.

At full size, the route-length × conversion-count gap falls from 1.150 to 0.107 percentage points in July at seed 2026, and the duration CDF gap falls from 2.983 to 2.392 pp. Some gaps increase: the largest worsening across the three seeds is **0.198 pp** for the all-period sender-country × currency distribution, within the defined **0.5 pp** guardrail. The reports retain every gap, including increases. Account counts, pair reuse, calendar assignments and the earlier-scam-receiver share are unchanged at the primary seed. The renderer retains residence fields.

About 31 percentage points of the visible currency match gap remain, and the median duration is still 16–17 seconds above the supplied data. The proposal does not model daily FX, the remaining population/calendar gaps, or unobserved scam/recall causes. July was previously explored; the comparisons check consistency, not blind predictive performance. Keep the existing dashboard and slides for the separate presentation pass.

Evidence: [R021 source counts](../outputs/r021/source_evidence.json), [1M ablations](../outputs/generation_v4/pilot_comparison.json), and matched comparisons for [seed 2026](../outputs/generation_v4/seed-2026.json), [seed 7](../outputs/generation_v4/seed-7.json) and [seed 42](../outputs/generation_v4/seed-42.json). The [run manifest summary](../outputs/generation_v4/benchmark_provenance.json) records model/code hashes, source identity, package versions and structural checks. See [reproduction instructions](../GENERATION.md#isolated-v4-route-and-account-experiment). Raw rows and frozen models remain outside the repository.
