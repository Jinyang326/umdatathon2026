# Findings, interpretation and generation: updated flow

**Status (20 November 2026):** superseded by the submission. The dashboards and slides that were submitted are in `dashboard/v4/` and `slides/v4/`; the generator steps and the rules they use are in [BUSINESS_RULE_MAP.md](BUSINESS_RULE_MAP.md). The text below is the plan of 18 November as written.

18 November 2026. Based on the supplied workshop, organiser clarifications and the refutation of snapshot `21311ed`. This is an implementation plan, not a claim that the production notebooks, dashboards, slides or generator have already been amended.

## One evidence chain

**Business question → mechanism hypothesis → observable test and rivals → scoped finding → business interpretation and limits.**

The notebook establishes this chain. The dashboard and slide communicate the same result at different levels of detail. The generator implements supported dependencies and explicitly labelled approximations, then tests their joint consequences. A mismatch feeds back into the hypothesis; it does not automatically justify overwriting a supported notebook finding.

Keep three statements distinct in every topic:

1. **Observed:** the relationship demonstrated in the supplied data, with period, cohort, denominator and metric.
2. **Interpreted:** the business process that could explain it, supported by workshop/paper references where appropriate.
3. **Simulated:** the dependency or fitted approximation used to generate new records, including alternatives and unresolved choices.

## Notebook: the complete evidence

Each rule should make its question, initial hypothesis, rival explanations, method, result, interpretation and limitations easy to find. This need not become a rigid seven-section template. Preserve each author's useful analysis and existing rule IDs.

Add a small mechanism diagram before the detailed evidence when it explains the hypothesis. Follow it with the comparison that could refute the mechanism. For every reported score, identify the target scale, sample and denominator, training/calibration information, evaluation split, supplied inputs and coverage. Distinguish a temporal check, account-held-out contemporaneous reconstruction, full-file identity and retrospective event signature. July has been explored.

Consolidate source loading around the fingerprinted loader; remove stale temporary-CSV preference. Make the paired FX comparison runnable in the active notebook and export it. Synchronise or explicitly supersede old review-copy conclusions, especially R006's zero-variance proof. A missing effect in tested models does not prove that no further mechanism exists.

## Dashboard: the business explanation with evidence

Retain the ten overlapping business topics. A column may appear in more than one topic; this is not extra independent evidence. Keep one principal message per page and only the supporting findings that help explain it.

Use the workshop's visual rhythm: **a simple mechanism diagram, a main comparison chart, a short business rationale and a compact method/limits note**. For a dense topic, use small multiples or secondary charts only where they answer a distinct question. Keep measured values, schematic examples and hypothesised processes visibly identifiable.

Build charts and number labels from canonical aggregates. Carry the rule's cohort and caveat with the result rather than leaving them in the notebook. Preserve the corrected Time caption, paired FX cohort and Institutions coverage disclosure. A reference citation explains context; the provided data establishes our result.

## Slides: one clear visual argument per business topic

A topic slide should answer: **what happens, what evidence supports it, and what might explain it?** Use one main graphic or an integrated diagram-and-chart composition, a concise interpretation, a short method sentence, scope and source. Use the notebook as evidence, not as a screenshot to read during judging.

The workshop explicitly permits a separate shared-methodology slide. Keep per-experiment exceptions visible: the shared slide must not say all rules/parameters were fitted before July. Keep the generator validation separate from conditional prediction and rule-recovery metrics. Cite sources beside the relevant claim as well as in the reference list.

Visual candidates:

| Topic | Mechanism visual | Evidence visual |
|---|---|---|
| Parties | One anonymous account, observed attributes and bank affiliations | Consistency/coverage comparison |
| Party details | An abstract text block with its supported cut/format boundary | Observed layouts versus candidate cuts; no private party text |
| Time | UTC profiles shifted along a clock/week | Common versus shifted versus country-specific profiles on identical cohorts |
| Routing | Serial/cover teaching schematic with message/settlement meanings distinguished | Endpoint-pair grouping versus random baseline; July coverage |
| Institutions | Customer-bank fields beside the separately recorded route | Endpoint-omission rates and tested-bank coverage |
| Currency | Abstract route labelled with inferred currency zones | Recorded conversion-count comparison and paired daily-rate test |
| Amounts | Type/country/bank contributions feeding a log-amount model | Nested-model scores and amount/rounding distributions |
| Duration | Several bank contributions accumulating along a route | Sum versus largest contribution on payments with multiple slow banks |
| Scams | Receiver-history network and an event timeline | Earlier-list coverage, label share of flags and detection timing |
| Payment errors | Duplicate event group and decimal-shift alternatives | Signature agreement and mixture/rival comparison |

No graphic should imply observed settlement balances, per-bank timestamps, completed refunds or customer motives absent from the schema. Schematic examples must be labelled and use anonymous placeholders.

## Corrections to carry through all three layers

| Finding | Updated wording/logic |
|---|---|
| Method split | State each experiment's actual design; daily FX reconstruction includes contemporaneous calibration data. |
| Amount score | Types + country: 35.18%; adding sender-bank effect: 38.33%, both R² for log10 amounts on the audited July cohort. |
| Duration | Contributions accumulate; the largest contribution alone is a rejected rival on the multi-slow-bank cohort. Fitted contributions are not measured service times. |
| Currency | Zone crossings reproduce the recorded count; they do not establish a separately observed FX trade at every crossing. |
| Time | Country shifts are fitted UTC shifts. Local working hours remain a plausible interpretation pending independent clock/calendar checks. |
| Repeated pairs | Existing 23.67%/22.60% values describe payments belonging to pairs observed at least twice, including first payments. Use a different, explicitly chronological calculation for prior-history reuse. |
| R006 and alerts | Retain uncertainty about residual mechanisms. Unlabelled exceedance is not a guaranteed false-warning rate. |
| Provenance | Put supporting audit code and safe aggregates into the reproducible handoff; copied numbers must have available evidence. |

The scores above are existing audit results, not newly run calculations in this planning pass.

## Generator: an implementation and a feedback test

Retain the current multi-feature construction and inherited supported rules. **V2 remains the default; V3 is an opt-in population candidate.** The existing 60M matched benchmark is historical evidence. Neither workshop review nor this plan regenerates records.

Separate three evaluation modes:

- **Conditional reconstruction:** supply original context such as routes or country totals and check the model's corresponding output.
- **Fresh-population generation:** sample actors, relationships, timing and routes too, then evaluate joint distributions and complete events.
- **Controlled scenarios:** optional requested counts/types/labels, allocating complete events and preserving dependency constraints. A requested class quota is not an inferred natural prevalence.

Priority order for the next implementation:

1. **Source-supported account consistency.** Diagnose account-template/body country versus customer-bank country by role and account family. The audited source has zero IBAN-shaped body mismatches; V3 seed 2026 has 154,763 among 1,430,018 receiver accounts in that family. Add a versioned check and corruption control, then correct rendering/affiliations without globally splitting otherwise valid multi-bank identities. The source's observed IBAN-shaped family has no multi-bank identities; preserve family-specific relationships rather than enforcing one rule on every format. This is a synthetic representation constraint, not legal IBAN/checksum validation.
2. **Relationships and activity.** Retain V3's improved counts, while improving receiver concentration, recurring pairs, first-observation profiles and supported bank affiliations. Do not confuse repeated-pair membership with chronological familiarity.
3. **Calendar volume and routes/duration.** Test earlier chronological candidates for monthly/weekly volume; keep the rejected weekly calendar unpromoted. Separately diagnose whether generated duration error comes from bank/route selection, pair delays or residuals before changing the strong conditional bank-time model. V3 primary median remains 86 seconds versus 56 in the source.
4. **Amounts, FX and anomaly events.** Improve small amounts, conditional rounding, coherent per-currency/day rates and event selection/evolution where earlier data support a change. Preserve full duplicate/romance groups and sender-type constraints. CUSTOMER_RECALL remains a customer request with an unobserved reason/outcome; assess observable selection without inventing its cause.
5. **Party text and optional scenario controls.** Improve supported templates, locale/length mixtures and rendering consistency. Faker supplies fresh placeholder text; agreement in a few fields does not identify the organisers' lexical generator. Add class quotas later, with event integrity preserved.

Develop and select candidates on pre-July splits, compare against preserved V2/V3 baselines, and use all fixed seeds rather than choosing the best seed. July comparisons remain explored consistency checks. Promote a candidate only after the new and existing invariants, relevant joint/cohort metrics and documented trade-offs have been evaluated.

## Delivery order and completion checks

1. Repair executable/source/provenance issues and freeze canonical results.
2. Update notebook interpretations and diagrams, then derive dashboard and slide numbers from those results.
3. Use a reusable visual layout, piloted with Duration; check numbers, schematic labels, readability and limits before rolling it across topics.
4. Implement generator changes in separately measured stages. Use generation mismatches to motivate targeted investigations; avoid replacing evidence with visually convincing simulation.
5. Run the complete current notebook inventory in clean kernels, track review copies separately, reconcile aggregates across all outputs, and perform the relevant matched generator benchmark after model changes. Verify that the source file is unchanged.

Implementation status: [all 26 active notebooks passed](reviews/notebook_audit_20261118.md). R021 captures the route, currency and scoped account evidence, and the standalone notebook shows the [V4 experiment](reviews/route_candidate_20261118.md) against frozen V3. The dashboard and deck pass remains deferred. R022 supplies the weekly volume rule for priority 3, and the opt-in [V8 generator](reviews/payment_fidelity_v8_20261118.md) applies it: round weekly totals that add up to the file size.

Sources: 17 November workshop and review of revision `21311ed`, [generator plan](GENERATOR_UPGRADE_PLAN.md), [population experiment](reviews/population_upgrade_20261117.md).
