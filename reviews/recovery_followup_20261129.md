# Payment reconstruction follow-up

Earlier payment frequencies give a practical target for the number of new bank pairs and bank–receiver links. The tests supply the later payment volume and compare predictions with June and July 2023. July was previously explored. The comparisons measure temporal stability on this file.

The count method comes from published statistics. The patterns and results come from the synthetic payment file.
The route composition features are tested hypotheses using fields in that file. The banking-practice sources in
the slides and dashboards provide separate context for why routes, currencies and customer relationships can matter.

## New bank pairs and receivers

| Later period | New links | Estimate from earlier counts | File | Estimate of new links used once | File |
|---|---|---:|---:|---:|---:|
| 16–30 June | Endpoint bank pairs, routes of three or more banks | 96,055 | 96,236 | 85,163 | 85,416 |
| July | Endpoint bank pairs, routes of three or more banks | 95,956 | 95,890 | 85,974 | 85,902 |
| 16–30 June | Bank–receiver links on unlabelled payments | 543,069 | 544,556 | 521,790 | 523,397 |
| July | Bank–receiver links on unlabelled payments | 634,147 | 633,762 | 611,843 | 611,313 |

The bank-pair estimate was within **0.87%** in all ten seven-day windows starting from 22 May to 24 July. For each window, the fit counts how often a pair appeared before the window and uses its observed payment volume. The [Good–Toulmin method](https://doi.org/10.1093/biomet/43.1-2.45) estimates how many unseen pairs appear at that exposure. Taking the derivative with respect to the exposure ratio and multiplying by the ratio estimates how many of those pairs appear once. The method assumes stable sampling frequencies. The payment windows here offer an empirical check of that assumption.

V10 generates **40,995–41,489** new July bank pairs at comparable route-length volumes. It generates **31,494–31,699** new pairs used once, versus **85,902** in the file. The single-use pair deficit accounts for about **99%** of the net new-pair deficit. Three-bank routes alone contain 63,133 new pairs in the file, versus 26,332–26,784 in V10. Route-length counts already align closely. This points to a limited catalogue of endpoint combinations and excessive reuse of emerging pairs.

The receiver count concerns the beneficiary bank and receiver account together. A receiver could have appeared at another bank. **22.76%** of unlabelled July payments go to a receiver absent from the beneficiary bank's earlier records. Ranking the bank's receivers by frequency for the sender's country reduced top-pick accuracy from **17.00% to 16.75%** in July and from **16.92% to 16.49%** in June. The narrower ranking helps top-ten accuracy among repeat payees, a cohort determined using the observed receiver. A usable model needs a probability of returning to a previous payee estimated from inputs available before selecting the receiver.

[Counts and projections](../outputs/final_round_20261128/recovery_pair_occupancy.json) · [Receiver ranking](../outputs/final_round_20261128/recovery_followup_receivers.json)

## Currency choice and Covered on new pairs

- **Currency choice.** First-bank country and bank count give July log loss of **0.2308**. Adding how many countries the route visits and whether the endpoint currencies differ lowers it to **0.2293**. June also improves, from **0.2305 to 0.2290**. Lower log loss means better estimated probabilities. **99.84%** of July payments fall in groups with both switched and unchanged currencies, so these inputs support a conditional draw.
- **Covered on new pairs.** Fitting on June new pairs and evaluating July gives **0.831 AUC** from five earlier endpoint features. Adding the observed first route raises AUC to **0.843**. Of the 1,979 top-ranked July pairs, **485 were Covered (24.5%)**, compared with **447 (22.6%)** before adding route features. The test uses length, countries visited, whether the endpoint countries match, and the hidden-path marker. The observed route is a supplied input. A generator can test an analogous score after constructing its own route and must assign a consistent type to recurring pairs.

[Currency probabilities](../outputs/final_round_20261128/recovery_followup_currency.json) · [Covered ranking](../outputs/final_round_20261128/recovery_followup_covered.json)

## Implications for recovering a whole file

1. **Extend endpoint support first.** The pair-count estimates provide targets indexed by payment exposure. Test a generator that uses historical endpoint pairs for recurring traffic and draws novel endpoints within country corridors. Give the newly drawn pairs a separate frequency distribution, beginning with the large single-use component. Fit corridor weights and test them on earlier windows. Compare generated one-offs, new pairs, route lengths, country corridors, Covered shares, conversion counts and durations across the three V10 seeds.
2. **Separate novel bank–receiver links from returning payees.** Use the count estimate to size the new-link population. Jointly check the busiest receiver, the busiest ten, sender repeats and country distributions. Earlier receiver-country repairs improved concentration while worsening those other scores.
3. **Use conditional probability checks for stochastic fields.** Test the currency and Covered refinements on generated routes and distinguish that result from scoring with the observed route. Amount dispersion, weekly target ordering and CEO victim selection still need evidence. Recall reasons, recall outcomes and individual bank timestamps are absent from the provided fields.

The follow-up estimates population counts using a supplied volume and tests conditional choices using supplied fields. V10 supplies the existing end-to-end rebuild benchmark. The exact account, route, timestamp and anomaly choices for individual original rows remain unidentified.

## Reproduce

Run with the project environment. Set `PEARSEN_DB` to the local calibration database. The occupancy comparison also reads the three saved V10 runs. It writes aggregate JSON only.

```bash
for test in currency receivers covered; do
  .venv/bin/python scripts/final_round_20261128/recovery_followup.py "$test"
done
.venv/bin/python scripts/final_round_20261128/recovery_pair_occupancy.py /Volumes/Backup/Datathon-v10-20261119
```
