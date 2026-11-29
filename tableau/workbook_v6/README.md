# Built workbook, version 6 (29 November 2026)

| File | What it is |
|---|---|
| `PEARSEN_dashboard_interactive_v6.twbx` | The packaged workbook: open it in Tableau Desktop on any laptop. It carries both CSV files inside it. |
| `PEARSEN_dashboard_interactive_v6.twb` | The same workbook without the data; it reads the two CSV files from `~/Downloads/Datathon-References/tableau_v6` on Eugene's Mac. |
| `chart_values.csv` | 671 values across 33 charts and 11 pages. Currency 03 includes before-July and July shares for all 127 countries. |
| `audit.csv` | 126 rows with results by feature group, structural and distribution checks, final-round tests and outside sources. |

Four dashboards: **Search** (type a word or a displayed value), **Explorer** (choose a page), **Rule
lookup** (every rule, by confidence) and **Audit** (choose a section).

Build commands are in [`../README.md`](../README.md). Rebuilding from `dashboard/v5` and
`outputs/` reproduces the CSVs and workbook apart from random identifiers.
