# Reconstruction validation update — 16 November 2026

The final reconstruction and dedicated amount notebook now share one calculation
engine. They report conditional reconstruction, coverage and label agreement
separately. Jinyang's completed R009/R010 refinements retain **Supported / High
within their published scopes**. The full free-text renderer remains unresolved.

## Evidence and validation

Both notebooks execute in fresh kernels against the unchanged 10,000,000-payment
source. Eight focused tests cover exact empirical-CDF calculations, ledger counts
and the paired rate-comparison pipeline. Source identities, package versions,
seeds and source hashes are recorded in each output folder's run manifest.
The full combined notebook exports 38 ledger measurements.

CSV SHA-256: `86762a76473bf7ffede73bf794274e94663a84cc9254e5923578dbf4300d8363`.
The adjacent ZIP identity agrees with Jinyang's committed formatting artifact.
His complete name/address scan is included from that artifact; it was not
independently rerun as part of this update.

## Amount reconstruction

Both model variants use identical fitted levels, eligible payments and latent
draws. No best seed is selected. The exact CDF distance examines every empirical
jump, including ties and tails; it is not a hypothesis-test p-value.

| Measurement | Result |
|---|---:|
| Eligible conditional reconstruction | 2,800,320 / 2,897,152 unlabelled July payments (96.658%) |
| Simpler level/bank/scatter CDF gap, seed 2026 | 0.706 percentage points |
| Plus FX scaling/rounding CDF gap, seed 2026 | 0.381 percentage points |
| Integrated CDF gap across all three fixed seeds | 0.350–0.382 percentage points |
| Paired rate-robustness cohort | 1,326,063 / 1,413,445 account-half-1 payments |
| Half-0-calibrated rates: integrated CDF gap across seeds | 0.352–0.401 percentage points |
| Country/type groups with median within 25% | 364 / 379 eligible groups |
| Exactly one-cent amounts, observed / generated | 134 / 20 on the covered cohort |

Country/type eligibility requires 300 records. Unknown fitted country levels and
unsupported currency/day rates are exclusions. The dedicated notebook's former
global-country fallback is removed, so its historical headline uses a different
cohort and cannot be treated as a direct performance comparison.

Daily rates remain contemporaneous conditioning estimates. The paired check
estimates them from sender-account half 0 and scores half 1 on the intersection
supported by both rate estimates. It does not refit every model parameter using
only half 0. Whole-unit rounding is restricted to USD because absolute non-USD
unit scales are not fully identified. July had already been explored; none of
these checks establishes newly blind discovery or a unique generator.

## Other findings carried into the combined notebook

- Conversion counts have **14 errors among 2,899,279 July payments**. The chart
  and ledger retain the exception count despite percentage rounding.
- Known-pair transaction types have 100% agreement on 2,791,305 July payments,
  with coverage reported separately.
- The duration model explains 98.1625% of eligible July duration variation;
  83.8598% are within 30 seconds. These are different measurements, and fitted
  bank contributions are not independently measured service times.
- Jinyang's 33-cut compatibility checks cover 851,993 structured-name cases and
  1,885,225 structured-address cases. Alternative cut widths fail some cases.
- Completed groups recover all 785 romance and 198 duplicate July labels, with
  two and four additional marked payments respectively. Prefix variants use
  earlier group membership, retain the recorded route, and report versions
  with and without completed duration. Timestamp ties use amount then source
  row; actual within-timestamp order is unknown. These checks do not measure
  prevented loss.
- Weekly and hourly reconstructions condition on supplied July totals.
  Learned country shifts are not verified geographical time zones.

See [the execution and scope guide](../RECONSTRUCTION.md),
[the final results ledger](../outputs/final/results_ledger.json), and
[the amount diagnostics](../outputs/final/amount_validation.json).
Only aggregate outputs are committed; participant data and fitted bank/account
tables stay local.
