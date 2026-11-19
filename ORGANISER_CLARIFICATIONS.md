# Organiser clarifications

Source: organiser/developer answers forwarded by the user in this project conversation after commit `3961fec`. The original external FAQ link was not supplied. These are competition definitions supplied by the organiser, separate from rules inferred from the payment data. The recall wording below is recorded for this dataset; it is not a general statement about payment law in every jurisdiction.

## Feature groups are overlapping business topics

The organiser asks teams to define logically coherent groups of business topics or related business rules. There are no predefined feature groups and no requirement that a dataset column belong to only one group. The same column can appear on multiple dashboards/slides when each use addresses a distinct aspect, such as representation versus content or relationships.

The analysis ledger uses nine groups with anomalies combined; the submitted dashboards and slides use ten groups with Scams and Payment errors separate. These are team choices, not official categories. Reuse columns where the question requires it, while keeping the same definitions, populations and denominators across pages. Do not add repeated evidence together as if each appearance were an independent discovery.

| Dataset feature | Examples of coherent overlapping uses |
|---|---|
| `BIC8_PATH` | Routing structure; currency-zone crossings; duration contributions; anomaly group signatures |
| `EPOCH_SECONDS` | Activity profiles; daily FX/amount writing; duplicate and romance event chronology |
| `USD_AMOUNT` | Country/type amount distributions; decimal-shift mistakes; romance amount growth |
| Party accounts | Account stability and activity; account formatting; recurring counterparties and shared scam receivers |
| Party `TOKENS` and `DETAILS` | Text grammar and lengths; observable party-country attributes and their relationships |
| `ANOMALY_TYPE` | Scam mechanisms; payment mistakes; customer-requested recalls; clearly defined evaluation cohorts |

## CUSTOMER_RECALL is a customer-requested recall

The organiser supplied the following description to correct the oversight in Appendix A.1:

> The party that ordered the payment, has requested their bank to recall the payment and reimburse them. This is a legal right where they do not need to give a specific justification for recalling, so banks are usually blind to the true reason.

Consequences for this project:

- The label records a request by the ordering customer to recall the payment and obtain reimbursement. It does not, by itself, establish that reimbursement completed.
- The reason can remain unknown to the bank. A recall label alone does not establish a scam, typing mistake or duplicate payment.
- The supplied payment schema does not give a separate recall-request timestamp, reason or reimbursement outcome. Do not manufacture those observed fields or a reason-specific lifecycle from this label.
- The source has 317 recall-labelled payments, including 89 in July, as recorded in the existing analysis. These are label counts, not counts of explained causes or confirmed refunds.
- The standalone generator currently uses the fitted pre-July recall-label rate on otherwise base-generated payments. This is an empirical baseline for customer recall requests. Its selection assumptions and any possible feature dependencies remain to be assessed; the organiser's definition does not establish independent random selection.
- Further work should compare rate and observable cohort/timing patterns where sample sizes permit, using earlier fits and later checks. No recovered feature rule or strong recall-detection score is required merely because the label exists. Retain uncertainty and do not force a connection to mistakes or the scam-receiver pool.

The definition is resolved. The customer's true reason and the original generator's choice of recalled payments remain unobserved.
