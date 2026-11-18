# V5 three-bank experiment — 18 November 2026

V4 already models two-bank duration closely, but three-bank payments are too slow. This experiment tests whether a better choice of the middle bank and currency fixes both currency matching and duration. It keeps the V4 model frozen and evaluates an opt-in refinement.

## Fit and pilot

The fit counts middle-bank/currency choices among **1,649,757 unlabelled three-bank payments before July**, covering **411,126 endpoint bank pairs**. It keeps the original V4 endpoint and route-length draws. The exact endpoint pair has weight proportional to its support; sparse pairs fall back through one known bank and the other endpoint's country, the country corridor, and V4. The fit uses aggregate counts and permits currencies without a visible matching bank. June showed why backoff was necessary: of 941,206 eligible three-bank payments, 735,196 used an earlier-seen endpoint pair, but only 233,997 had at least 20 earlier examples.

The four 1M populations use seed 2026 and the same chunk size. Currency match means a visible bank is in a country whose inferred home currency matches the payment. The denominator is unlabelled foreign-currency July payments with three visible banks; the median uses all unlabelled July payments with three visible banks.

| Pilot | Three-bank currency match | Three-bank median duration | Full-run gates |
|---|---:|---:|---|
| Source | 85.86% | 124 s | Reference |
| Frozen V4 | 62.20% | 242 s | Baseline |
| Middle bank only | 62.46% | 243 s | Missed currency and duration targets |
| Joint middle bank and currency | 84.12% | 243 s | Missed duration target |
| Joint choice plus revised duration | 84.12% | 170 s | Passed |

## Why the duration change is separate

[The observed-route audit](../outputs/generation_v5/observed_duration.json) applies the frozen V4 duration model to the same source routes. On 941,206 June three-bank payments, the source median is 125 s. V4 gives 242 s when it guesses a delay for an unseen bank pair and 169 s when it retains only fitted pair delays. R² rises from about 97.7% to 98.6% on the same routes. July shows the same direction. The bank and pair fits include June, so this is a diagnostic of a simulation choice on observed routes, not independent forecast validation or proof that unseen legs have zero delays.

The extra variant makes this one change on three-bank routes: retain fitted pair delays, but do not guess a delay for a pair absent from that table. It retains the fitted bank contributions, length correction and noise. Comparing the two joint 1M pilots as multisets found zero changes outside total duration and zero changes to any other route length, even including duration. The first 200,000 V4 records also regenerate exactly at the original 10M configuration using the updated code.

## Matched benchmark

The joint choice plus revised duration passed every gate for **2026, 7 and 42**, with **10M new payments per seed**, compared with the saved matched V4 runs. All 26 structural checks passed on each run. Across seeds, three-bank currency matching is **84.05–84.12%** and median duration is **167–171 seconds**. The overall median is **65 seconds** at every seed. V5 remains opt-in and V2 remains the default.

At seed 2026, the candidate passes all gates against the frozen 10M V4 run. On these unlabelled July cohorts:

| Diagnostic | Source | V4 | V5 candidate |
|---|---:|---:|---:|
| Three-bank visible currency matching | 85.86% | 61.49% | 84.05% |
| Three-bank median duration | 124 s | 243 s | 169 s |
| Three-bank 90th percentile duration | 2,696 s | 2,725 s | 2,683 s |
| Visible currency matching across all route lengths | 80.79% | 49.86% | 56.31% |
| Median duration across all route lengths | 56 s | 73 s | 65 s |
| Two-bank median duration | 39 s | 41 s | 41 s |

The three-bank duration gap is still 45 seconds; the all-route visible currency gap is still 24.48 percentage points. The all-route hub share also moves slightly away from the source (47.62% to 47.56%, versus 47.92%). The largest increase in an existing distribution gap at the primary seed is 0.022 pp for July conversion counts. Some associations improve sharply while certain margins move slightly; see the individual comparisons for all measured gaps.

The [currency breakdown by length](../outputs/generation_v5/currency_by_length_2026.json) points to the next test. Three-bank matching is close, while two-bank matching remains **39.68% versus 73.03%** and matching on routes with at least four banks remains **77.31% versus 92.38%**. The two-bank group has the largest match gap and the most foreign-currency records. Test currency against both endpoints there while preserving off-route support and the otherwise good duration fit. The breakdown groups R021's visible route lengths into 2, 3 and 4+ and uses the same source pre-July home-currency mapping in all populations.

Evidence: matched full runs [2026](../outputs/generation_v5/seed-2026.json), [7](../outputs/generation_v5/seed-7.json), [42](../outputs/generation_v5/seed-42.json); [earlier pair support](../outputs/generation_v5/earlier_support.json); [middle-only pilot](../outputs/generation_v5/pilot_middle.json); [joint-choice pilot](../outputs/generation_v5/pilot_joint.json); [joint-choice and duration pilot](../outputs/generation_v5/pilot_joint_known_delays.json); and [isolation checks](../outputs/generation_v5/isolation_checks.json). All 40 unit tests passed. See the [reproduction commands](../GENERATION.md#isolated-v5-three-bank-experiment).
