# Follow-up on the two largest reconstruction gaps

## New Covered pairs

The ordered endpoint pair determines the recorded type on a known pair. To test a new pair, we ranked pairs with at least three visible banks using earlier endpoint-bank and country-pair histories, prior direct traffic, and the reverse relationship. Each row represents one new directed endpoint pair. All histories stop before the test month. The fixed histogram gradient boosting model used 120 boosting iterations, 15 leaves per tree, at least 80 samples per leaf, L2 of 2 and seed 13. June and July were available in the broader project, so these are retrospective comparisons.

| Fit → score | Baseline Covered share | Covered in top 1% | Precision | Recall |
|---|---:|---:|---:|---:|
| Later May → June | 2.47% | 592 / 1,916 | 30.90% | 12.52% |
| Later May → July | 2.06% | 279 / 959 | 29.09% | 14.10% |
| June → July | 2.06% | 270 / 959 | 28.15% | 13.64% |

The July cohort has **1,979 Covered pairs out of 95,890**. Reverse-route copying alone was right on **2 of 182** flags. For the June-to-July fit, the top 10% found **1,132/1,979** Covered pairs with **11.81% precision**. At a 0.5 score cutoff the model gave 13 positive predictions, of which nine were correct. Endpoint-bank histories alone reached **24.61%** precision in the top 1%, versus **11.05%** for the country-pair-only model. Supplying the first recorded route in addition to the pair’s history raised top-1% precision to **32.01%** and recall to **15.51%**. Earlier endpoint relationships help prioritise new pairs. The exact rule for assigning a Covered route remains open.

## Payee choice

The comparison covers **2,847,043** unlabelled July payments from senders with earlier unlabelled history. Each predictor uses a history fixed at the start of the month. Counts are payment-weighted. The best candidate without the actual beneficiary bank was the most frequent prior payee of the ordering bank. The shared-payee test selected the other recipient most often used by senders with the same historical favourite. The currency and amount-band tests used the observed currency and USD amount band.

| Choice | June | July |
|---|---:|---:|
| Sender’s most frequent payee | 2.38% | 2.65% |
| Ordering bank’s most frequent payee | 2.86% | 2.94% |
| Sender history split by currency and amount band, then sender favourite | 1.96% | 2.30% |
| Ordering bank split by customer type, currency and amount band, then bank favourite | 2.63% | 2.88% |
| Shared-payee neighbourhood | 0.83% | 0.90% |
| Most frequent historical recipient at the **given actual beneficiary bank** | 16.91% | 17.00% |

For July, **611,970** payments (**21.49%**) went to someone already on that sender’s pre-July payee list. The true recipient’s identifier had appeared somewhere earlier in either role for **2,250,815** payments (**79.06%**). It had yet to appear for **596,228** (**20.94%**). Those cases fall outside a candidate list drawn exclusively from pre-July identifiers. A supplied beneficiary bank helps narrow the recipient search, while choosing the exact payee from the sender’s information remains unresolved.

[Aggregate outputs](../outputs/open_gaps_20261119/) · [reproduction scripts](../scripts/open_gaps_20261119/)
