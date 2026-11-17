# Latest-commit review — 17 November 2026

Reviewed the seven commits after `660d2f7`, through `3aac2b7`: the rival-tests/column-sweep notebook, the dashboard additions and shared-layout rebuild, the overview's ten-topic presentation, and the R001 review copy. Four more teammate commits arrived during the work; they were fetched and reviewed before integration. The separate business-rule-map work appearing in the workspace is outside this change.

## Findings and corrections

1. **[P1] The follow-up cache could silently use another source.** Its extracted CSV was reused whenever a fixed temporary filename existed, and the database/sweep cache was identified only by CSV byte count. A different file of the same size, or a changed ZIP beside an old extracted CSV, could retain earlier results. The notebook now uses the shared ZIP CRC/size-checked loader, fingerprints the actual CSV, and namespaces the database and resumable sweep counts by source SHA-256 and transformation version. Its setup was executed against the official 10-million-record source in a new local cache.
2. **[P2] The sweep did not prove that no exact rule was missing.** Two-column candidates are screened on a sample and restricted to a selected set of fields. Statements of completeness were replaced with the scoped finding: no new exact dependency among the screened candidates. The numerical sweep results and its alternative-explanation comparisons were retained.
3. **[P2] An undisclosed recall reason does not imply random selection.** The recall explanation now separates the organiser's definition from the empirical null comparisons. Failure to identify a matching reverse-account/amount trace does not establish that reimbursement is absent from the file. The observed counts, random-draw results and low-power caveat remain unchanged.
4. **[P2] Overview scores needed clearer denominators.** The Scams row now identifies both earlier-pool recall (715/1,251 scam-labelled July payments) and labelled-scam share among flags (715/2,622 flagged payments). Its wording flags a payment for review rather than establishing a scam. The Payment errors bar explicitly identifies duplicate labels; 198/198 does not measure typing-mistake detection. These values already existed in the results ledger. No new detection result was calculated.
5. **[P2] The new Routing and Parties headline cards omitted eligibility.** Routing's 100% applies to the 957,725 July routes with three or more banks whose endpoint pair was seen earlier, not all 1,065,699 such routes. Parties' 100% country result requires earlier account-country observations; receiver-country coverage is 58.6% of July payments. These conditions are now in the cards themselves, as well as in the figures/limits. The one-in-nine multi-bank statement now names receiver accounts seen at least twice. All three changed pages preserve the team's new shared layout.
6. **The new R001 review's main counts hold.** Independent SQL over the fingerprinted full source cache confirms 120 eligible currencies, 480/480 directional median comparisons, 9,975,098 uniquely covered payments, and 2,629/2,629 bank-pair/currency comparisons covering 1,404,685 payments. Its distinction between conditional association and causal/exact-multiplier claims is appropriate. The full review copy was not executed end to end.

Overview comparison markers are retained only for a common scope. Sender-versus-receiver and recall-versus-unlabelled-flag comparisons remain prose. Routing's 87.7% baseline was independently verified on the same 957,725 eligible July records (839,836 Indirect), so that marker remains.

The analysis ledger's nine groups and the overview's ten topics are both valid team-defined presentations: the latter separates Scams and Payment errors. README, reconstruction guidance and the organiser clarification now explain that mapping.

## Review dimensions

| Dimension | Assessment |
|---|---|
| Security/source handling | No new source identifiers found in the reviewed dashboard exports; source-content cache binding corrected. Fitted actor/network models remain local. |
| Correctness | Claim scope and overview denominators corrected; original numeric evidence preserved. The new duration and typing-mistake rivals strengthen the comparison against simpler explanations. |
| Performance | The resumable sweep is useful for a large search. Content-keyed caching preserves resumption for the same source; the full search remains expensive. |
| Maintainability | Per-page aggregate inputs and reproducible builders are useful. The default audit inventory now includes the follow-up and standalone notebook, bringing the top-level list to 25. The separate R001 review copy is an additional file, outside that default inventory. |

The duration rival test is particularly informative on routes with multiple slow banks, where the sum and maximum make different predictions. The recall comparisons support retaining a simple rate-based baseline without asserting independence. The scam-route comparison also supports preserving the observed receiver-bank constraint; it does not identify every route-selection mechanism.

## Verification scope

- Rebuilt and visually checked the Overview, Routing and Parties pages; their numeric inputs are unchanged. The displayed scores now state their different populations more clearly.
- Executed the revised follow-up setup on the fingerprinted official source. The expensive full sweep and full notebook inventory were **not rerun** for the cache/wording corrections; no claim of a new complete notebook audit is made.
- Independent R001 headline and routing-baseline checks are saved in `outputs/validation/latest_remote_headline_checks_20261117.json`.
- The committed follow-up aggregate JSON and numeric formulas were preserved. Textual statuses in saved notebook displays were reconciled with the revised scope.
- Generator execution and validation are reported separately in the population-upgrade report, including retained failed attempts and the calendar experiment that was not promoted.
