# Dashboards, version 4 (19 November 2026)

The submission file is [`out/UMDAC_2026_PEARSEN_dashboards.pdf`](out/UMDAC_2026_PEARSEN_dashboards.pdf). It has 11 pages, one feature group per page, in the order of the group slides (the Overview page was dropped in V9; its code is kept but it is not in `layout_v4.ORDER`):

1. Parties (R012)
2. Party details (R009, R010)
3. Routing (R003, R011)
4. Institutions (R017)
5. Currency (R004, R018)
6. Amounts I (R001, R005, R006)
7. Amounts II (R007, R008)
8. Time (R013, R022)
9. Duration (R002, R015)
10. Scams (R014, R016, R019)
11. Payment errors (R014, R016, R020)

## Page layout

Each page runs from top to bottom:

1. The population or feature covered by the page.
2. The finding as the title, with its number.
3. The rule band: When, Then, July test, Baseline, and the confidence tags.
4. Three evidence charts. Each one compares the file with a baseline, a rival explanation or a random draw.
5. Three boxes covering economic interpretation, banking practice and limits.
6. A footer with the definitions, the data and the outside sources (APA, with URL). No notebook or rule number is named on a page.

There are no icon graphics. The colours mean the same thing on every page and slide: blue is the provided file, orange is the recovered rule, and grey is the comparison.

**Sizes and margins (18 November):** body text is at least 13 pt and chart labels at least 11.5 pt on the 1600 × 900 pt page. The footer is 11.5 pt. At least 24 pt is left above the header and below the footer, and 48 pt at the sides. `layout_v4.FLOOR` raises any smaller size a chart asks for.

## Build

```bash
cd dashboard/v4
python build_dashboards.py
```

The build needs reportlab, pypdfium2 and pypdf. It writes one PDF, PNG and SVG for each page and each chart into `out/`, then merges the pages and makes every printed web address clickable (`link_urls.py`). Do not run `link_urls.py` again on the merged PDF: it would add every link a second time. Run with `FIT_REPORT=1` to list every text that does not fit its room instead of stopping at the first.

## Where the numbers come from

Every number is read from saved aggregate files. No raw payment data is read.

| Pages | Source |
|---|---|
| Routing, Currency, Amounts I, Duration | `pages.py` reads `dashboard/<group>/data` |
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

## Final wording review (19 November)

- Every page was read again for plain, smooth sentences: "correct" replaces "right", "shift" replaces "move" on Time, straight apostrophes only, and every "Our reading" box ends with "Another explanation:".
- Titles rewritten on Routing, Currency, Amounts I, Amounts II and Time. Institutions: "At each end, the customer's bank is missing from about 1 route in 20; scams keep the receiver's bank" (the old "except for scams" read as if no scam ever missed either bank).
- Routing: the number of new July pairs that copying the reverse direction flags (182, of which 2 are Covered) comes from `NEW_PAIRS` in `pages.py`, taken from the R003 July table.
- Payment errors: the rule band says "sizes within 3.2 points of the five moves", the largest gap between the bars of chart 02; chart 03 (3.3 points) is one simulated draw.
- Citations: one title for each source on every page and slide (Recommendation 16: Wire transfers).
- Tableau copy: `~/Downloads/Datathon-References/tableau/dashboard_set/PEARSEN_dashboard_tableau_v9.pdf`, printed from Tableau Desktop. It has the same characters in the same order on all 11 pages (largest shift 0.65 pt) and the same 15 links.
- Notes that described the charts instead of the data were rewritten: page 1, chart 01 (the text of the details changes, unlike type and country) and page 10, chart 02 (an account replacement scam has nearly the same mix as payments with no label).
- Filter boxes in the page header (PERIOD, one box per chart: 01, 02, 03) show the period each chart uses: Whole file, Before July, July, or Before July and July. They are set in `PERIOD` in `layout_v4.py`; in the PDF they cannot be changed.

The 19 November refutation updated pages 3, 4, 7, 8 and 11. The revised script-built PDF includes the period headers, the account-split FX test, the 1,296 of 1,297 weekend currency-day count and the timing limits of the duplicate check. The Tableau character comparison above applies to the earlier print of commit `b0b0516`. [Final review](../../reviews/refutation_b0b0516_20261119.md)

The V10 submission gives each feature a declarative headline, its tested business rule, three charts and an economic interpretation. The Parties page also uses the June and July payee audit in `outputs/generation_v10/payee_history.json`.
