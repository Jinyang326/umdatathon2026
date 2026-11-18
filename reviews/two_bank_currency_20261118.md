# V6 two-bank currency experiment — 18 November 2026

V5 improved three-bank routes but left a 33.35 percentage point currency-match gap on two-bank routes. V6 tests selecting currency using both endpoint banks without changing paths, duration, account or anomaly behaviour.

The candidate fits aggregate currency counts on **4,486,643 unlabelled pre-July two-bank payments** covering **680,067 ordered endpoint bank pairs**. Sparse bank pairs borrow from one bank and the other endpoint's country, then the country pair and V5. The method does not require the currency to match either endpoint. It redraws currency only for unlabelled two-bank payments and rewrites USD amounts only for payments whose currency changes, preserving the same latent amount and rounding draws.

## Pilot and choice of blend

The first matched 1M pilot raised the two-bank currency match from **40.34% to 71.45%** and the all-route match from **56.93% to 76.23%**. It passed the structural and isolation checks. Its overall foreign-currency incidence was **6.10%**, compared with **6.60%** in the source and **6.86%** in matched V5. The absolute error increased by **0.233 pp**, just above the predeclared **0.2 pp** guardrail. It was not taken forward as-is.

An earlier-period comparison fitted new currency counts before June. Among the four blends retaining 0%, 10%, 20% and 30% of V5 draws, **10%** minimised the larger of the two-bank and overall June incidence gaps while meeting both matching gain thresholds. The new count fit transfers beyond its fit window, but the frozen V5 fallback already includes June. July data were not used to choose the blend; the need for a follow-up was identified in the July pilot. Refit the same count model through June and keep the July guardrails unchanged.

The selected 1M pilot passed the original gates. Two-bank currency matching was **67.48%** and all-route matching was **73.95%**. Its overall foreign-currency incidence was **6.18%**; the absolute error increased by **0.154 pp** compared with V5. No protected fields differed. The blend retains 10% of V5's currency draws in addition to the support-based fallback for sparse corridors.

All July currency-match rates use unlabelled payments whose currency differs from the inferred home currency of the first visible bank. A match means that at least one visible bank's country has the payment currency as its inferred home currency. This is a routing and currency association, not evidence about bank holdings. The foreign-currency incidence uses mapped unlabelled payments as its denominator.

The comparisons use identical seeds, sizes and chunk boundaries. They mask currency and USD amount only on unlabelled two-bank payments, then compare the remaining rows as multisets in both directions. This checks that duration, paths and the full records outside the target cohort are unchanged. A separate check [reproduced the first 200,000 V5 rows](../outputs/generation_v6/v5_reproduction.json) exactly with the updated generator.

## Matched benchmark

All gates passed for **2026, 7 and 42**, with **10M fresh payments per seed**. All 26 structural checks passed on each run, and the exact protected-field comparisons found zero differences across the 30M rows. Three-seed two-bank matching is **67.09–67.31%** and all-route matching is **73.57–73.72%**. All 42 unit tests passed. V6 remains opt-in; V2 is still the default.

At 10M rows, seed 2026 passed every original gate, with zero differences in protected fields.

| July diagnostic | Source | V5 | V6 |
|---|---:|---:|---:|
| Two-bank visible currency match | 73.03% | 39.68% | 67.09% |
| All-route visible currency match | 80.79% | 56.31% | 73.57% |
| Two-bank foreign-currency incidence | 5.27% | 6.56% | 5.46% |
| All-route foreign-currency incidence | 6.60% | 6.86% | 6.16% |

V6 closes **17.25 pp, or about 70.5%, of the overall match gap**. Its overall incidence error is 0.180 pp larger than V5's despite the closer two-bank incidence; V5's excess two-bank incidence had partly offset too few foreign-currency payments on longer routes. The currency marginal gap over the full period also grows by 0.169 pp. These changes remain within their declared guardrails.

The largest conditional match gap by visible length is now on **four-or-more-bank routes: 77.31% versus 92.38%**. That cohort's foreign-currency incidence is also underrepresented: **6.58% versus 10.57%**. Test both quantities on longer routes before changing the generation model again. The two-bank match still falls about 5.95 pp short, and V6 does not address the remaining duration gaps.

Evidence: full matched comparisons [2026](../outputs/generation_v6/seed-2026.json), [7](../outputs/generation_v6/seed-7.json), [42](../outputs/generation_v6/seed-42.json); [initial pilot](../outputs/generation_v6/pilot_unblended.json); [June blend selection](../outputs/generation_v6/june_transfer.json); and [selected pilot](../outputs/generation_v6/pilot_selected.json). The [source fingerprint](../outputs/generation_v6/source_after.json) is unchanged. See the [reproduction commands](../GENERATION.md#isolated-v6-two-bank-currency-experiment).
