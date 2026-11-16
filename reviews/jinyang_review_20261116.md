# Review and representation follow-up — Jinyang, 16 November 2026

## Scope and decision

Reviewed GitHub main 74b6560 and the shared Docs. This review does not change another author's notebooks and does not commit or push. Checked means the stated checks were completed; it is not a claim that every notebook was independently rerun. The complete synthetic text generator is not recovered.

## Own research

- R009/R010: added `R009_R010_format_followup.ipynb`, executed end to end on the unchanged original ZIP. The original notebook retains all earlier source cells and adds a dated follow-up.
- Structured name blocks: 851,993 eligible records, including 244,780 later July records outside the first-100,000-row preview, satisfy the single marked cut at payload position 33 / segment-edge trimming compatibility constraints. Literal concatenated lengths fail on 47,497 of these cases. Wrong widths fail (32: 804,267 matches; 34: 838,606; 35: 800,559).
- Structured addresses immediately followed by a country/city token line: 1,885,225 eligible records, including 540,811 later July records, satisfy the corresponding constraints; 3,855 have shorter visible lengths after trimming. Wrong widths fail (32: 1,845,891; 34: 1,845,184; 35: 1,843,610).
- Zero failures in those explicit scopes, across roles and the reported periods/label splits. Name/address scopes overlap and are not summed as unique party coverage. Compatibility with padding does not uniquely recover the stripped whitespace.
- The earlier repeated-cut model was rejected. This final candidate is not a blind discovery test; the history is recorded in the notebook. Unstructured 35/70/105 breaks, numerical zero fields, dictionary choices and full-message regeneration remain open.
- Supported / High is justified for the stated conditional representation constraints and original exact account/city/country checks, not for an unknown complete generator.
- R002: additional matched-cell replication on the previously exported May/July table: 177 jointly eligible comparison cells; 173 May-positive, of which 167 remain positive in July and six reverse (96.53% confirmation). Retains full-file 394/417 and 34.05% coverage; this does not imply causal or per-payment effects. Eligibility in July was required, and comparisons may share banks.

## Independent full-file core checks

Separate read-only scan of 10,000,000 payments (results saved under outputs/reviews_20261116/).

| Study | Independent check | Result |
|---|---|---|
| R003 | Direct iff two participants; any start/end pair with both multi-bank types; July lookup from earlier records | 0 Direct inconsistencies; 0 mixed pairs; 957,725/957,725 correct among known-pair July multi-bank payments (1,065,699 total) |
| R004 | Shared currency zones learned before July from direct zero-conversion edges, applied to July | 14 mismatching July payments, consistent with the final notebook; a pre-July-only map is not identical to the full-file mapping |
| R018 | Sender/receiver bank absence rates, label-free records split before July / July | Before: 4.960285% / 4.974744%; July: 4.974817% / 4.958663%; matches reported rounding |
| R019 | Majority currency by first-route-bank country, learned before July on unlabelled payments | 2,705,987 / 2,897,152 July matches (93.4%) |

These reproduce the main numeric relationships, not proofs of physical causality or universal independence. The independent R004 script includes all direct records rather than only no-gap records; with exactly two visible banks this preserves the zero-conversion edge definition, and the scope is explicit. No raw data was extracted or changed.

## Source and saved-output review (not fresh full reruns)

R005, R006, R007, R008, R016, R017, R020, R021 and amounts_rebuild_test: inspected the relevant calculations, training/test filters, stored results and assertions. No new blocking arithmetic issue was identified within that review scope. Retain conditionality: approximate type factors, log-scale amount variation, rate scale ambiguity, retrospective versus arrival-time anomaly checks, inferred mixture weights, and unknown labels. R014's current full-data review is the same version previously rerun by Jinyang and its labelled counts remain consistent.

## Issues requiring approval before editing others

1. **Runtime compatibility:** R018, R019 and final_rules_rebuild use old DuckDB `x -> expression` lambdas. DuckDB 2.0.0 in the current environment raises a BinderException without an explicit compatibility setting. Their automatic unpinned installation makes this a reproducibility problem, not evidence that saved results are false. Proposed fix: modern lambda syntax or a tested pinned dependency, with a clean-kernel test. Original code must be retained/commented if replaced.
2. **Final notebook scope/wording:** time validation uses actual July week/country totals to check conditional shapes; learned shifts are not externally verified time zones. All-file representation checks and retrospective anomaly groups must not be described as wholly blind prospective reconstruction. Proposed fix: qualify the summary, captions and interpretation; no numerical rewrite without a recomputation.
3. **Documentation mapping:** Docs uses shifted R015–R020 identifiers while GitHub filenames remain R016–R021; Tasks includes names not present in the repository. The header count still mentions 21 IDs and an in-progress record that is no longer displayed. Proposed fix: agree one mapping and update cross-references/counts, preserving other authors' wording and adding dated remarks.
4. **README:** research is described as not yet validated; dependencies and the running guide only cover the initial inspection. Proposed fix: an accurate project status, study index and reproducible dependency guidance.

Do not interpret Checked as unconditional approval of every historical sentence or as Ready. Final notebook agreement is held pending the listed scope issues. No corrections to another author's study were applied.
