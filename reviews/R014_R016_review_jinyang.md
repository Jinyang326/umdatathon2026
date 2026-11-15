# R014 and R016 review — Jinyang

Reviewed on 15 November 2026. Original authors' contributions are retained. The original dataset was read only; no raw CSV was extracted, changed or committed.

## R014

- Retained the original exploratory Markdown as explicitly superseded history and commented out its code, rather than deleting it. The smaller CSV input's origin is unconfirmed.
- Ran the replacement analysis on the full original ZIP: 10,000,000 rows, 7,006 labelled anomalies.
- Verified sender-role constraints in both pre-July and July records; no contradictions for ROMANCE_SCAM/Consumer or CEO_SCAM/Business.
- Added actual amount-by-period checks and a July comparison against pre-July unlabelled currency/flow reference groups (at least 100 records each). Exclusions are reported.
- Corrected the interpretations: observed maxima are not fixed ceilings; participant means do not establish that every payment is indirect; roles and amounts do not constitute an exact detector. Unlabelled is not equivalent to verified normal.
- After currency/flow matching, eligible July romance amounts have a median reference ratio of 0.77, compared with 101.79 for fat-finger mistakes. Only 46.86% of eligible fat-finger mistakes exceed the reference 99th percentile.
- Review tables, figures and JSON are in `outputs/r014/review_jinyang/`. Original figures were not overwritten.

## R016

- Retained the original model estimation. The old extracting loader and mixed-cohort comparison presentation are kept as comments; the active loader streams the ZIP read-only.
- Re-ran the notebook and added common-cohort comparisons, absolute errors, coverage and length/type slices. All coefficients and reference means use pre-July records.
- On identical 2,884,030 July payments across route lengths, count-only R² is 2.19% versus 98.16% for the bank model. This replaces the inappropriate direct comparison of an all-length baseline with a two-bank result.
- The known-pair comparison covers 1,013,598 records, or 55.32% of two-bank July payments. Pair residuals increase within-30-second precision from 84.75% to 98.59% on that same subset.
- The longer-route formula subtracts `(participant_count - 2) * 5.15968 seconds` from the bank sum. This calibration improves median absolute error but slightly lowers R²; both results are retained.
- Counted all July unlabelled records independently for coverage: 2,897,152. The original baseline join excluded three rows with participant counts absent in training. The fair all-length comparison excludes missing training references explicitly.
- Qualified causal and operational claims. Fitted contributions are not independently measured physical service times; fast/slow class agreement does not establish identical seconds at every position; prospective use requires route availability.
- Review tables, figures and JSON are in `outputs/r016/review_jinyang/`.

## Verification and shared record

Both notebooks executed in fresh kernels on the full ZIP without errors. Row totals, common comparison sizes, export reconciliation and source preservation checks passed. Notebook structure and Git whitespace checks passed. Review figures were inspected. The original ZIP SHA-256 is `5c7a6164e3be2508f49f8ec2163004eed443fcd18f166147ac0cc34ae2e86d96`.

The shared Google Doc's Rules tracker, R014/R016 detailed records, related R002 comparison clarification and Feature Discovery entries were updated with the review findings and attribution. Other detailed rule records and the Reference tab were preserved. The edited records were exported to PDF and visually inspected.

Shared record: https://docs.google.com/document/d/1aNUEiRKlZCNz4h9MghW2RvuvreEEU3GgSNuaEB6fglU/edit

## Remaining limits

R014's original exploration was not blind; currency/flow references do not control every possible account/country difference, and series rows are not independent. R016 remains a strong predictive approximation, with uneven tail errors and lower precision for Covered/long routes. Neither study establishes a uniquely identified causal generator or validates real-bank fraud screening.
