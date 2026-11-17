# Generator upgrade plan

Baseline: commit `6db2258`, v2 generator and frozen model. Scope: improve fidelity to the supplied synthetic payment dataset and strengthen the evidence for the recovered mechanisms. This document is a plan; the changes and targets below are not completed results.

Planning also incorporates the receiver-country follow-up added in commit `3adb903`; its new cells need to be included in the next complete audit.

The subsequent [organiser clarifications](ORGANISER_CLARIFICATIONS.md) confirm that feature groups can overlap and that CUSTOMER_RECALL means an ordering customer's recall/reimbursement request with no required explanation. The definition is resolved. The plan tests observable selection patterns without assigning an unobserved cause or requiring a reason-specific recall mechanism.

## Progress — 17 November 2026

The [population candidate report](reviews/population_upgrade_20261117.md) records the implemented first-stage experiment. V2 and v3 each ran three fixed seeds at 10M rows: 60M generated records, 22 structural checks passed per run, and 34 tests passed. Both 5% account-count targets pass; pair and receiver reuse miss their 1 pp targets. Receiver concentration and scam-pool fidelity remain imperfect. The weekly calendar experiment was not promoted. V3 is opt-in and v2 remains the default. This does not mark the full upgrade plan complete.

The latest follow-up and standalone notebook bring the top-level audit inventory to **25**. The runner now includes them; a new complete audit remains outstanding. There is also a separate R001 review copy under `reviews/`, outside that default inventory. The standalone review is refreshed, and the revised follow-up setup was tested separately.

## What can be closed

The supplied fields support further work on global account populations, payment relationships, calendar shapes, route/duration dependencies, amount writing, anomaly event patterns and text representations. These gaps can be measured and potentially reduced without copying original transaction rows.

Some limits require additional evidence: the original random seed and algorithm, original lexical dictionaries, intended amounts before typing mistakes, causal victim selection, independently measured bank service times, true customer-recall reasons and a unique absolute scale for ambiguous currencies. A close fitted simulation will not, by itself, establish these facts. Where several mechanisms fit equally well, retain the alternatives and label the result as an approximation.

## 0. Freeze measurement before changing the model

- Preserve v1 and v2 outputs, code and fitted-model hashes. Use `outputs/generation_v2/` as the published baseline; keep raw data, fitted models and generated rows local.
- Establish a common scorecard covering our nine chosen, overlapping business-topic groups. Reuse columns across groups where logically useful; keep representation accuracy, numerical prediction, distribution gaps, retrospective label agreement and fresh-generation fidelity separate, without double-counting reused evidence.
- Record each metric's period, label filter, role, unit of analysis, denominator, coverage and uncertainty. Use complete event groups for sequence metrics and account/group resampling where dependence matters. Small anomaly counts need intervals, not just point estimates.
- Fit and select candidates using chronological development splits before July, with cutoff assertions on every fit. Freeze the selected parameters before the July consistency comparison. Those development periods and July have already been explored; neither becomes a new blind test by changing the split.
- First compare candidates on 1M-row pilots. For final evaluation, run v2 and the candidate at **10M rows for each of seeds 2026, 7 and 42**, with matched configuration and no best-seed selection. The historical 1M secondary runs remain historical evidence.
- Keep record-count-conditioned simulation separate from prediction of future volume. Matching a monthly share after choosing total N does not establish that the model can forecast N.
- Keep the notebook audit inventory aligned with the workspace. It now includes both the follow-up and standalone notebook (25 top-level files); review copies are tracked separately. Compare a new full rerun separately from the historical 23-notebook audit.

Deliverable: a frozen evaluation configuration, denominator-aware scorecard and repeatable v2/candidate comparison. Proposed targets below are engineering objectives, not statistical guarantees or discovered business rules.

## 1. Global actors and calendar activity — first implementation

### Global actor identities and recurring relationships

Current evidence: 523,909 generated senders versus 391,132 original; 3,237,074 receivers versus 2,590,877. Repeated-pair payment share is 20.56% versus 23.67%, and repeated-receiver share is 73.70% versus 79.77%. These are equal-size full-population comparisons.

Implementation:

1. Profile exact account identities within each role before July, separating account identity from bank affiliation. Quantify multi-bank accounts, first/last observation, repeat activity, distinct counterparties and transitions between bank contexts. Treat first observation as an observation boundary, not proof of account creation.
2. Create fresh global actor rosters with stable type and observable country. Fit bank-affiliation distributions separately; remove bank-context multiplication from canonical identity construction where the source supports shared identities.
3. Fit activity and new-observation probabilities jointly with account counts, singleton counts, degree distributions, concentration and observed active spans. Use bank/type/residence contexts as conditions on actor selection rather than always as distinct actors.
4. Replace the single preferred-payee anchor with a small fitted distribution of recurring counterparties per sender, plus a fitted exploration component. Validate both payment-weighted and entity-weighted reuse; matching only one share is insufficient.
5. Preserve event-level identities through duplicate/romance construction and maintain canonical identity when token presentation changes.

Additional candidate from the new [receiver-country follow-up](outputs/r009_r010/receiver_country_followup.json): test the exploratory alignment between reversed bank-country alphabetical positions and tag-country positions jointly with actor activity. Its reported correlation is about 0.981 for accounts with 51+ observed records and 0.080 for singletons, within the stated country-tag scope. Compare a pre-July-fitted rank-based candidate against the existing empirical residence conditional, stratify by activity and first-observation cohort, and preserve exact per-account country consistency. The follow-up was chosen after inspecting the full file; these associations do not yet identify a deterministic allocation algorithm or verified residence.

Proposed primary targets: sender and receiver unique-count relative error at most **5%**; repeated-pair and repeated-receiver share gaps at most **1 pp**. Also report singleton rates, degree quantiles, top-account/top-pair concentration, country/type breakdowns and active spans so these headline targets cannot conceal a distorted network.

### Calendar activity

Current evidence: July receives 32.47% of generated payments versus 28.99% of original payments. V2 uses repeating weekday weights and country/hour profiles across its calendar.

Implementation:

1. Fit separate weekday, hour and slow-changing weekly intensity components before July, with partial-day/week exposure handled explicitly.
2. Compare a stationary weekday baseline, a simple trend and a regularized country/type activity model on earlier chronological splits. Use the simplest model that improves those comparisons; do not add a July-specific correction.
3. Connect actor activity to the calendar after the global roster is stable. Test whether recurring counterparties, active spans and first observations remain consistent across time.

Proposed objective: reduce the retrospective monthly-share gap below **1 pp** and improve complete-week daily-count error against the stationary baseline. Publish uncertainty for extrapolated volume; the short observation period may prevent this objective from being reached reliably.

Affected studies: R012, R013, the receiver-country follow-up in R009/R010 and the account/time sections of both combined reconstruction and standalone evaluation.

## 2. Route construction and duration together

Current evidence: route-length mix is close, but July standalone duration CDF gap is 2.959 pp, median duration is 85 seconds versus 56, and route-length/duration-band joint gap is 3.876 pp. The conditional duration model is much stronger when the original route is supplied.

Implementation:

- Diagnose duration error using matched route-length, endpoint-country, routing-type and bank-role cohorts. Separate errors from bank-time estimates, unseen-pair delays, intermediate route construction and clipping/noise.
- Evaluate endpoint-conditioned intermediate paths, route motifs and repeat-bank frequencies against the current Markov walk. Learn only dependencies supported before July; avoid transplanting complete original transaction paths.
- Fit pair-delay incidence and residual distributions by supported route contexts, with explicit fallback for sparse/unseen pairs. Compare changes to routes and duration separately, then together.
- Examine customer-bank substitution and hidden-route markers conditionally. Preserve route-derived counts and known endpoint-type consistency.
- Test any proposed unseen-endpoint routing-type model against simple baselines. If endpoint features offer no useful signal, retain a stochastic fallback and report the unresolved coverage.

Proposed primary targets: standalone duration CDF gap at most **1.5 pp**, duration median relative error at most **10%**, and improved route/duration joint gap. Require no material regression in the original matched-cohort conditional duration checks. These targets apply to distributions; fitted times remain estimates rather than measured service times.

Affected studies: R002–R004, R011, R015, R017 and R018.

## 3. Amount writing, rounding and coherent daily FX

Current evidence: standalone amount CDF gap is 0.803 pp; 403/444 eligible country/type medians are within 25%; one-cent payments are underrepresented. Conditional reconstruction is closer because it supplies observed payment context and contemporaneously inferred rate information.

Implementation:

- Diagnose amount gaps by country, party types, currency, magnitude and date. Separate base-level/scatter errors from writing and FX errors.
- Compare pre-July-fitted rounding mixtures by magnitude/currency with the existing USD rounding recipe. Model the small-amount mass explicitly only if earlier data support it; preserve amount tails and report rare counts with sampling intervals.
- Give each simulated currency/day one coherent latent rate. Compare simple pre-July dynamics with the current median-rate approximation using earlier chronological splits.
- Retain power-of-ten equivalence classes for ambiguous currencies. Report mantissa-invariant results separately from claims requiring absolute local-currency scale; published FX data alone would not prove which scale this synthetic generator used.
- Reassess missing-country/rate fallbacks, clearly marking low-support predictions and preserving coverage denominators.

Proposed primary targets: standalone amount CDF gap at most **0.6 pp** and more eligible country/type medians within the existing 25% band, with no material deterioration in supported conditional reconstruction, tails or round-value spikes. Do not force exactly matching rare counts across seeds.

Affected studies: R001, R005–R008, R020 and `amounts_rebuild_test.ipynb`.

## 4. Anomaly event mechanisms

Current evidence: duplicate/romance signatures are strong and prior scam-receiver reuse is close. Victim selection, some within-event timing and recall-request selection remain approximate. CUSTOMER_RECALL is a defined customer request with an unobserved reason, not a fourth scam type or an unexplained label.

Implementation:

- Estimate duplicate selection and within-window timing from earlier complete events. Evaluate copied-field consistency using latent event IDs locally, including negative controls with corrupted amounts, routes and timestamps.
- Fit romance event starts, gap distributions, amount-growth residuals, receiver reuse and previously observed sender/receiver histories. Separate the first event from subsequent payments and avoid selection based on future group membership.
- Compare shared scam-receiver activity/first-observation models using complete events, with uncertainty for sparse contexts. Preserve the individual-sender romance and business-sender CEO constraints.
- For CEO/account replacement, compare selection models using features observable before the event. An association with labels is evidence for a fitted selection model, not identification of why that particular victim was selected.
- Model CUSTOMER_RECALL as a customer-requested recall/reimbursement label. Keep the fitted pre-July rate as the baseline and assess observable type/amount/calendar associations only where sample sizes permit. The definition supplies no required cause; do not force a link to mistakes or scams. Use a conditional selection model only if earlier/later comparisons support it. Keep true reasons latent and do not invent a recall-request timestamp or completed-reimbursement outcome absent from the schema. The remaining question is selection/dependence, not the label's meaning.
- Keep label-recovery metrics, synthetic event fidelity and proposed early-monitoring metrics separate. Continue treating unlabelled payments as unknown status.

Acceptance: preserve supported sender and event constraints; improve held-later event-shape/timing diagnostics against v2 where sample sizes support a conclusion. Report results for every anomaly type, including null or inconclusive results. Do not impose a guaranteed detection-recall target or silently redefine an unresolved label.

Affected studies: R014, R016, R019 and R020.

## 5. Party-text grammar and lexical approximation

Current evidence: account-format coverage is close, but lexical pools, detail-length distributions, exceptional line widths and some token semantics are incomplete.

Implementation:

- Inventory supported DETAILS/TOKENS template families before July and freeze exclusions. Fit family mixtures and lengths by role, type, observable country and presentation style.
- Build template-specific rendering and validation for supported token semantics, including trimming and the scoped 33-character structured cuts. Learn optional/missing fields and formatting variation where observed.
- Extend locale/lexical-shape sampling using fresh text. Keep source names, addresses and account identifiers out of published artifacts. Matching lexical patterns will not establish the original dictionary or library.
- Preserve stable account identity and attributes across presentation changes. Test account format, city lengths, layout transitions and structured/unstructured cases independently.
- Version the validator: the current universal generated 35-character check is an implementation contract. Source-supported longer layouts require template-specific checks and a separate overlong-line fidelity diagnostic. Preserve the historical v2 result and add corruption controls for the new rules.

Proposed objectives: zero token/identity consistency errors in supported generated templates; structured and IBAN-family share gaps at most **0.25 pp**; median/p90 detail-length errors at most **2 characters**. Publish unsupported-template mass and line-width exceptions. These targets do not establish complete free-text recovery.

Affected studies: R009/R010 and R012.

## 6. Integrate, rerun and reconcile the project

- Integrate independently accepted changes in dependency order: global actors → calendar → routes/duration → amounts/FX → anomaly events → text. Evaluate each component against the frozen baseline and its immediate predecessor; include simple ablations to show which relationships it improves.
- Expand integrity checks only when new contracts require them. Preserve existing invariants and source protection. Any intentionally changed validator contract needs a version, rationale, denominator and negative control.
- Rerun all **25 top-level notebooks** in fresh kernels with an explicit complete inventory, and track the separate R001 review copy. Compare aggregate numbers and table outputs, investigate every change, and fingerprint the unchanged source before/after.
- Update the overview, both reconstruction notebooks, standalone notebook, README, methods and dashboard content from the same aggregate results. Describe historical lookups, supplied routes/totals and contemporary FX assumptions wherever they apply.
- Publish the common-size three-seed comparison, improvement/regression table, cohort counts, remaining gaps and run provenance. Do not publish raw generated rows, fitted models or original identifiers.
- Keep arbitrary class quotas as a later usability feature. If added, allocate complete events before generating rows so class targets cannot split duplicate/romance groups or violate sender-type constraints.

Release condition: structural checks pass; source identity is unchanged; improvements survive the fixed seeds and relevant subgroups; material regressions are fixed or explicitly accepted as documented tradeoffs; every stated claim points to a reproducible result. A stage remains partial if the proposed fidelity targets cannot be supported without tuning to July or inventing missing information.

## Execution boundary

The first separately reviewable actor/calendar experiment is now implemented and evaluated, with unresolved targets recorded above. It remains an opt-in candidate. Further actor concentration/affiliation work, route/duration refinements and the later stages remain necessary before claiming completion. Changes to the actor population and calendar affect amount, duration and anomaly cohorts, so each stage retains the matched comparison and regression checks. The plan aims to close measurable fidelity gaps and make unresolved mechanisms explicit; it does not promise exact recovery of an unobserved original program.
