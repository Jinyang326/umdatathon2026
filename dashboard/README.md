# Dashboards

**Submitted on 19 November 2026:** the 11 dashboard pages are built by [`v4/`](v4/README.md) into
`v4/out/UMDAC_2026_PEARSEN_dashboards.pdf` (one feature group per page; Amounts on two pages).

| Path | Content |
|---|---|
| `v4/` | The submitted dashboards: `build_dashboards.py` builds every page and adds the links; `pages.py` and `pages_more.py` hold the pages; `layout_v4.py` the shared layout and period boxes; `numbers_more.py` reads the numbers. |
| `layout.py` | Page drawing and the text-fit check used by `v4/`. |
| `<group>/data/` | The aggregate numbers behind each page (amounts, currency, duration, institutions, overview, parties, party_details, payment_errors, routing, scams, time), read by `v4/`. |
| `by jinyang/` | Jinyang's draft screenshots of the Routing, Time and Parties pages. |

The earlier page drafts of 16 and 17 November (version 3) are in
[`../archive/dashboard_drafts_20261117/`](../archive/README.md).

No page and no data file here prints a bank code or an account number.

To rebuild: install `../requirements-deliverables.txt`, then run `python build_dashboards.py` inside `v4/`.
Run with `FIT_REPORT=1` to list any text that does not fit its box. Build the dashboards before the slides
(`../slides/v4/`), which import their numbers and page numbers.
