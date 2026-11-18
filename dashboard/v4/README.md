# Dashboards, version 4 (18 November 2026)

The submission file is [`out/UMDAC_2026_PEARSEN_dashboards.pdf`](out/UMDAC_2026_PEARSEN_dashboards.pdf). It has 12 pages, one feature group per page, in the order of the slides and of the Overview numbering:

1. Overview
2. Parties (R012)
3. Party details (R009, R010)
4. Routing (R003, R011)
5. Institutions (R017)
6. Currency (R004, R018)
7. Amounts I (R001, R005, R006)
8. Amounts II (R007, R008)
9. Time (R013)
10. Duration (R002, R015)
11. Scams (R014, R016, R019)
12. Payment errors (R014, R016, R020)

## Page layout

Each page runs from top to bottom:

1. The business question.
2. The finding as the title, with its number.
3. The rule band: When, Then, July test, Baseline, and the confidence tags.
4. Three evidence charts. Each one compares the file with a baseline, a rival explanation or a random draw.
5. Three boxes: our reading (ending with another explanation), where the file differs from reality, and limits.
6. A footer with the definitions and the outside sources (APA, with URL); the data is stated once, on the Overview. The header carries the page number ("PAGE 9 OF 12") that the slide footers cite. No notebook or rule number is named on a page.

There are no icon graphics. The colours mean the same thing on every page and slide: blue is the provided file, orange is the recovered rule, and grey is the comparison.

**Sizes and margins (18 November):** body text is at least 13 pt and chart labels at least 11.5 pt on the 1600 × 900 pt page. The footer is 11.5 pt. At least 24 pt is left above the header and below the footer, and 48 pt at the sides. `layout_v4.FLOOR` raises any smaller size a chart asks for.

## Build

```bash
cd dashboard/v4
python build_dashboards.py
```

The build needs reportlab, pypdfium2, pypdf and pdfplumber. It writes one PDF, PNG and SVG for each page and each chart into `out/`, then merges the pages and makes every printed web address clickable (`link_urls.py`, rules 2.5: APA with the URL embedded). A text that does not fit its room stops the build.

## Where the numbers come from

Every number is read from saved aggregate files. No raw payment data is read.

| Pages | Source |
|---|---|
| Overview, Routing, Currency, Amounts I, Duration | `pages.py` reads `dashboard/<group>/data` |
| The other seven pages | `numbers_more.py`, which keeps the numbers sections and checks of the version 3 page builds unchanged |
| Duration and Payment errors (rival tests) | `outputs/rival_tests_and_column_sweep/summary.json` |
| The bell curve (Amounts I) and the country scatter (Currency) | `data/r006_chart_numbers.json` and `data/r018_chart_numbers.json`, re-created by `dump_chart_numbers.py` from R006 cell 6 and R018 cell 10, run unchanged |

The outside sources were read again on 18 November 2026. They only explain a rule or say where the file differs from reality; no outside number is evidence for a rule.

## Corrections against version 3

- **Scams:** the simpler comparison is now like for like: 27.3% of July payments to a listed account are scams, against 0.043% of all July payments.
- **Duplicates:** 98.0% of flags are right, against 0.63% for the receiver and the time alone.
- **Amounts:** the 38.3% includes the sender's bank. Customer types and sender country alone give 35.2% (R006 cell 12).

## Review of 18 November

- Notebook names removed from every footer, and "Results ledger of the final notebook" from the Overview.
- Legends: "baseline" replaces "simpler guess"; comparisons are named "Baseline:" or "Rival:". On Time 03 each country's own pattern is a grey rival.
- Payment errors: the Irish Times example states only what the article says.
- Order: Time now follows Amounts II, as on the Overview and in the slides. The PDF carries a title and the team as author.
- Our rule is drawn in orange on every chart (orange: the rule or its prediction; blue: the file, light blue its second series; grey: baseline, rival or comparison). On Amounts II 01 the amounts rebuilt from the rules are added.
