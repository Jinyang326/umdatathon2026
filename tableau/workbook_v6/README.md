# Built workbook, version 6 (29 November 2026)

| File | What it is |
|---|---|
| `PEARSEN_dashboard_interactive_v6.twbx` | The packaged workbook: open it in Tableau Desktop on any laptop. It carries both CSV files inside it. |
| `PEARSEN_dashboard_interactive_v6.twb` | The same workbook without the data; it reads the two CSV files from `~/Downloads/Datathon-References/tableau_v6` on Eugene's Mac. |
| `chart_values.csv` | 457 values from the 33 charts on the 11 dashboard pages, with each page's rule and reading boxes |
| `audit.csv` | 120 rows: results by feature group, the 26 structural checks, the 44 distribution comparisons, the final-round tests and the outside sources |

Four dashboards: **Search** (type a word; matching rules and drawn values), **Explorer** (choose a page), **Rule
lookup** (every rule, by confidence) and **Audit** (choose a section).

Built at commit `c0a039c` with the commands in [`../README.md`](../README.md). Rebuilding from `dashboard/v5` and
`outputs/` gives the same two CSV files and the same workbook apart from its random identifiers.
