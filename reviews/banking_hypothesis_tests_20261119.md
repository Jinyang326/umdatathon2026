# Tests motivated by correspondent banking and recurring payments

Outside sources motivated these hypotheses. Every model input and score comes from the supplied Swift synthetic file. Histories stop before the scoring month. June and July had already been examined during project development.

## 1. Available settlement paths and new Covered pairs

Banks can send a serial payment through a chain of direct account relationships. In a cover payment, the customer instruction and the cover funding message can take separate paths. This suggests testing whether historic paths in the payment currency reveal a usable connection between two endpoint banks. A prior adjacent route step is an observable proxy for access. It does not establish a bilateral account contract, balance or separate settlement message. [BIS correspondent banking report](https://www.bis.org/publications/correspondent-banking-consultative-report.pdf) · [PMPG cover guidelines](https://www.swift.com/es/swift-resource/252248/download)

| New ordered endpoint pairs | June Covered | July Covered |
|---|---:|---:|
| At least one common intermediary through two earlier observed steps in the payment currency | 3,509 / 153,538 (2.29%) | 1,549 / 81,439 (1.90%) |
| Histories on both sides, with no common observed intermediary | 1,129 / 36,464 (3.10%) | 402 / 14,034 (2.86%) |
| One or both histories unavailable | 89 / 1,549 (5.75%) | 28 / 417 (6.71%) |

The shared route test uses the recorded payment currency and excludes steps that cross an explicit gap in the visible path. It does not use the current route’s intermediate banks. A narrower same-most-used-intermediary test gives the same direction. In July, 1.17% of pairs sharing a main intermediary were Covered versus 2.07% of pairs with different main intermediaries.

Adding earlier same-currency path features to the existing network model found **265 of the top 959** Covered candidates in July, versus **270** for the network model alone. In June it found **587 of the top 1,916**, versus **592**. The association is consistent with a serial path being more available, while the ranking test gives no evidence that the new features improve on the prior network model.

## 2. Recurring obligations and recipient choice

Recurring bills, payroll and supplier payments give a reason to look for steady timing and repeated amounts between the same two accounts. The Swift file has dates and amounts, with no explicit standing-order or invoice fields in the model. The weekly proxy uses an earlier gap of 6–8 days and predicts payments at seven-day intervals, with a one-day window. The monthly proxy uses an earlier gap of 27–33 days and a two-day window around 30-day multiples. Ties prioritise the strongest earlier cadence, the closest date and the most recent observation. [Nacha on recurring ACH payments](https://www.nacha.org/content/ach-payments-fact-sheet) · [Nacha business-payment guide](https://www.nacha.org/b2bquickstart)

| Score on payments for which a calendar candidate existed | June | July |
|---|---:|---:|
| Weekly or monthly cadence | 21,646 / 1,689,197 (1.28%) | 22,059 / 1,611,766 (1.37%) |
| Sending bank’s most frequent prior payee on the same cohort | 59,585 / 1,689,197 (3.53%) | 56,271 / 1,611,766 (3.49%) |

An identical historical USD amount for the sender was also weak. It identified **461 of 42,296** eligible July payees, versus **1,271** for the bank baseline on those same rows. These tests cover the stated proxies for regular obligations.

Finally we subdivided the visible endpoint bank’s ten-name list by sender type to test whether a bank’s business and consumer payment pools predict separate payees. With the existing sender-history overlay, the segmented list retrieved **41.80%** in June versus **42.16%** for the unsegmented shortlist, and **43.40%** in July versus **43.61%**. The best tested shortlist still uses the observed route endpoint and up to two of the sender’s earlier payees there. It answers a conditional reconstruction question given the route.

[Aggregate results](../outputs/open_gaps_20261119/banking-hypotheses/) · [reproduction scripts](../scripts/open_gaps_20261119/banking-hypotheses/)
