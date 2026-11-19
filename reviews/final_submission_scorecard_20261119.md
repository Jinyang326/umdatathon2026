# PEARSEN preliminary-round submission scorecard

**My estimate is 81.6 of the 91 points that can be assessed from the submission.** The organisers reserve nine points for comparison with their private rule key. If they award seven of those points, the overall mark would be **88.6/100**. A private-key award of six to eight points would put the total at **87.6–89.6/100**. These are conditional estimates on the published rubric.

## How we answered the challenge

Swift asked teams to infer the logic that generated its synthetic payment file. We tested 21 business rules across ten topics and used all 20 analytical fields. Slide 2 shows how four early hypotheses changed under testing. Slides 3–4 explain the test design and data preparation. Slides 5–14 show the hypothesis, baseline, test, July check and rule for each topic. Slide 15 tests a generator correction, slide 16 gives two measured reconstruction failures, slide 17 shows how the rules could be used, and slide 18 explains the limits of the data.

We fitted most rules before July, tested their later stability, and compared each with a simpler explanation on the same eligible records. Depending on the question, we used full-file identities, a separate sender-account split for exchange rates, or a matched July cohort. Three independent seeds checked whether the V10 simulator could reproduce a specific source pattern. July informed discovery, which limits the strength of any generalisation claim.

## How much we recovered

| Feature and evidence | Reconstruction result | Boundary |
|---|---|---|
| **Parties** · Slide 5, dashboard 1 | Type and observable country stayed stable across repeated role-specific profiles. A country lookup was correct on **1,640,094 of 1,640,094** July receiver records in the matched comparison. | The matched country comparison covers **56.6%** of all July receivers. The broader country lookup reached **58.6%**, and the separate type lookup reached **73.0%**. |
| **Party details** · Slide 6, dashboard 2 | All **6,084,595** identifiable sender texts name the sending bank’s country. A **33-character** cut fits every checked structured block, including **244,780** July name blocks. | The cut has a defined layout scope. The receiver-country alphabet pattern is evidence of an association with bank country. |
| **Routing** · Slide 7, dashboard 3 | Endpoint-pair lookup recovered **957,725 of 957,725** eligible July route types. Those payments were **89.9%** of July routes with at least three visible banks. Route markers also reproduce the bank count and continuity flag. | **1,979 of 95,890** new ordered pairs were Covered. The reverse-pair test flagged **182**, with **2** correct. |
| **Institutions** · Slide 8, dashboard 4 | Each customer bank was absent on about **5%** of unlabelled routes. Both were absent in **0.245%**, close to **0.247%** under independence. All **4,070** labelled scam payments kept the beneficiary bank on the route. | This recovers the frequencies. The files give no reason for individual omissions. |
| **Currency** · Slide 9, dashboard 5 | Home-currency changes predict **2,899,265 of 2,899,279** July conversion counts (**99.9995%**). The first route bank’s home currency matches the payment currency **93.4%** of the time. | The conversion rule has 14 exceptions. The choice of foreign payment currency remains only partly understood. |
| **Amounts** · Slide 10, dashboards 6–7 | A business on either side raises the typical amount about **7.4-fold**. The amount model explains **38.3%** of eligible July log-amount variation versus **21.8%** for customer types alone. The same-day exchange rate recovers round amounts in **13.0%** versus **0.5%** using the previous day’s rate on the same records. | The remaining **61.7%** of log-amount variation is unexplained. Exchange-rate inference depends on the covered currencies and accounts. |
| **Time** · Slide 11, dashboard 8 | Local shifts explain **99.9%** of variation in country-hour counts with July country totals supplied (**102** countries). A separate test compares weekly placements across **97** countries. Complete July weeks are within **0.19%** of round volume targets. | The timing fit is conditional on country totals. The order of future weekly targets remains unresolved. |
| **Duration** · Slide 12, dashboard 9 | Adding bank-specific fitted times explains **98.2%** of duration variation versus **2.2%** for bank count alone. **83.9%** of predictions are within **30 seconds** on the same **2,884,030** July payments. | The file gives end-to-end duration, so the constituent times and reasons for delay are inferred. |
| **Scams** · Slide 13, dashboard 10 | The pre-July receiver list found **715 of 1,251** July scam payments (**57.2% recall**) at **27.3% precision**, versus a **0.043%** base rate. The completed-group romance signature found **785 of 785** with **99.7% precision**. | Selecting future victims or finding the first payment as it arrives remains harder. Most flags from the receiver list carry no scam label. |
| **Payment errors** · Slide 14, dashboard 11 | Matching account pair, amount, currency, route and duration found **198 of 198** July duplicates in completed groups at **98.0% precision**. The earlier-record check found **147 of 198**. A five-factor decimal-shift mixture fits the July amount bands within **3.2 percentage points**. | Completed route and duration are needed for the quoted earlier-record test. The file supplies no reason or outcome for **317** recalls. |

**Two broader tests show the depth and limits of recovery.** V10 brought the simulated median opening payment for romance scams from **USD 289–349** to **USD 37–53** across three matched seeds, compared with **USD 40.87** in the source. The largest cumulative-distribution gap fell from **42.3–45.6** to **7.2–9.0 percentage points**. By contrast, only **21.49%** of July payments from known senders went to someone in their pre-July payee lists. Picking the sender’s most frequent payee got **2.65%** right, versus **2.94%** for the bank’s most frequent payee.

We recovered several near-deterministic behaviours within their stated populations and useful approximations elsewhere. The submission uses accuracy, coverage, explained variance, precision, recall and distribution distance for different claims. The 21 investigated rules and 20 fields describe the breadth of the work. A single percentage of Swift’s generator recovered would require the organisers’ private reference rules.

## Deliverables

| Requirement | Evidence in the final export |
|---|---|
| Slide PDF, **10–20** slides | `PEARSEN_slides.pdf` has **19** slides. It leads with the findings, describes the methodology and data decisions, gives one main slide per feature topic, and references supporting dashboard pages and banking context. |
| Dashboard PDF, **5–15** pages | `PEARSEN_dashboard.pdf` has **11** pages and **33** chart panels. Each page covers one feature and provides an explicit rule, comparison, July test where applicable, and limitation. The two amount pages address size and rounding as distinct features. |
| File naming and readability | The staged names match the team’s required pattern. All **30** pages rendered. Chart values, references, and the 10 feature-slide references to supporting dashboard pages were checked. |
| Data, tools and disclosure | The submitted findings and fitted models use the provided Swift data. Real-world references support interpretation. Slide 18 identifies the software and AI assistance, avoids disclosing individual records, and qualifies representativeness and the July test. |

## Marks by criterion

| Criterion | Score /20 | Mark | Why |
|---|---:|---:|---|
| **1.1 Task understanding and hypotheses** | 19 | **4.75/5** | Slide 2 shows four hypotheses revised by evidence. Slides 5–14 make the discovery sequence visible. |
| **1.2 Rule reconstruction** | 18 | **10.80/12** | The strongest rules specify conditions, effect and coverage. Individual payees and new Covered routes remain unresolved. |
| **1.3 Explanatory depth** | 18 | **12.60/14** | Competing explanations cover endpoint roles, bank counts, the slowest bank, prior-day rates and reverse routing. Consequential failures are measured. |
| **1.4 Specificity** | 18 | **4.50/5** | Headline claims carry a cohort, comparison or scale. Some qualifications are in chart notes and rule bands. |
| **1.5 Match to the organisers’ rules** | — | **Pending /9** | Only the organisers can compare the recovered feature, direction, magnitude and scope with their reference rules. |
| **2.1 Economic explanation** | 17 | **4.25/5** | Banking examples explain the logic of currency zones, routing arrangements, local-currency rounding and fraud. Several interpretations remain plausible hypotheses. |
| **2.2 Consistency with evidence** | 17 | **3.40/4** | Separate interpretation and limitations boxes distinguish supported patterns from mechanisms. Customer motives and internal bank steps are unobserved. |
| **2.3 Coverage and prioritisation** | 18 | **2.70/3** | The report covers all analytical fields, leads with the broad structural results, and quantifies major unresolved relationships. |
| **3.1 Data preparation** | 18 | **4.50/5** | Slide 4 states how blanks, tails, repeated payments, hidden route sections and comparison groups were handled and what those choices affect. |
| **3.2 Claim–evidence linkage** | 19 | **6.65/7** | Feature slides reference numbered dashboard pages and name baselines. The generator comparisons show matched seeds and scope. |
| **3.3 Method appropriateness** | 17 | **6.80/8** | The comparison designs suit their respective questions. A genuinely unseen period would strengthen inference. |
| **3.4 Responsible data use** | 19 | **2.85/3** | Swift data only for the analysis, aggregate-only reporting, tools and AI use disclosed, and limits on representativeness stated. |
| **4.1 Slide narrative** | 18 | **5.40/6** | Headline, hypotheses, method, results, limits and uses form a coherent narrative. Detailed feature slides can take a second read. |
| **4.2 Dashboard** | 19 | **7.60/8** | The rule bands, comparison charts and captions make the dashboards usable on their own. |
| **4.3 Visual clarity** | 16 | **4.80/6** | Takeaway titles and chart order are clear. Some notes and source lines require full-size viewing. |

| Pillar | Mark |
|---|---:|
| Insight quality | **32.65/36 assessed**, plus nine private-key points |
| Interpretation and economic reasoning | **10.35/12** |
| Evidence, method and data integrity | **20.80/23** |
| Communication | **17.80/20** |
| **Total** | **81.60/91 assessed** |

[Final numerical verification](../outputs/generation_v10/verification.json) · [Detailed V10 refutation](v10_20261119.md) · [Organiser clarifications](../ORGANISER_CLARIFICATIONS.md) · [Analysis ledger](../outputs/final/results_ledger.csv)
