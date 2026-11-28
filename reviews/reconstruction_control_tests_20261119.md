# Control tests for new Covered pairs and payee choice

## New Covered pairs

The test ranks new directed endpoint pairs with at least three visible banks. Historical features stop at the start of the score month. The rules were assessed on the same July cohort of 95,890 pairs, including 1,979 Covered pairs. The shortlist size is 959, the top 1% of candidates. Ties use a seeded random order.

| June evidence → July test | Covered in top 959 | Precision | Recall |
|---|---:|---:|---:|
| Historical country-pair rate | 61 | 6.36% | 3.08% |
| Geometric mean of smoothed sender-bank, receiving-bank and country-pair rates | 205 | 21.38% | 10.36% |
| Depth-three tree on the same three histories | 205 | 21.38% | 10.36% |
| Boosted ranking on earlier bank relationships | 270 | 28.15% | 13.64% |

For each of 999 controls, Covered labels were redistributed inside each country corridor without changing its number of labels or the number of pairs shortlisted from it. The controls averaged **74.2 Covered pairs** on the same shortlist, with a middle 95% range of **61–87** and a maximum of **106**. The bank-network ranking’s enrichment extends beyond the country mix of its shortlist. The comparable May-to-June network fit identified **593 out of the top 1,916 (30.95%)**. The July shortlist omits most Covered pairs, so the exact assignment remains open.

## Payee choice given the visible route

The test uses unlabelled payments from known senders. Each list ranks the recipients seen at that last visible bank in pre-month unlabelled traffic. No beneficiary-bank field or recipient identifier from the target payment is used to build the list. The beneficiary-bank field is used only in a separate comparison and to measure endpoint mismatches.

| Period | Test payments | Top 1 | Top 3 | Top 10 | Top 1 if given actual beneficiary bank |
|---|---:|---:|---:|---:|---:|
| June | 3,909,161 | 16.13% | 27.38% | 39.42% | 16.91% |
| July | 2,847,043 | 16.22% | 27.56% | 39.74% | 17.00% |

In July the top-ten list retrieved **1,131,539** payees. Where the recorded route ended at a different bank, it found **1 of 141,835**. So it depends heavily on whether the visible route reaches the beneficiary’s own bank. This is conditional reconstruction given the recorded route. It does not recover how the sender originally selected the payee.

## Hybrid ten-name shortlist

We compared fixed mixtures of route and sender history. The best June variant inserts up to two of the sender’s prior payees at that visible bank that are absent from the bank’s ten-name list, replacing its lowest-ranked names. All history stops before the comparison month. This keeps the same ten-candidate budget.

| Period | Visible bank alone | Visible bank plus sender history | Additional correct |
|---|---:|---:|---:|
| June, variant selection | 39.42% | 42.16% | 106,938 |
| July, later-period check | 39.74% | 43.61% | 109,987 |

The combined list contained the actual recipient on **1,241,526 of 2,847,043** July payments. When the route ended at a different bank, it contained the recipient on **4 of 141,835**. The larger candidate list improves conditional retrieval and still leaves individual selection unresolved. June and July comparisons are retrospective.

[Reproduction scripts](../scripts/open_gaps_20261119/control-tests/) · [aggregate outputs](../outputs/open_gaps_20261119/control-tests/)
