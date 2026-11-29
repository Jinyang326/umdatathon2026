# Interactive Tableau workbook (version 6)

Scripts that write the interactive workbook from aggregate data only (no payment rows, no bank codes, no account
numbers). The built workbook is in [`workbook_v6/`](workbook_v6/): the files are written by these scripts, not saved
from Tableau, and nothing is published to Tableau Public.

| Script | Writes |
|---|---|
| `capture_chart_values.py DASHBOARD_DIR OUT_DIR` | `chart_values.csv`: every value drawn on the 11 dashboard pages of `dashboard/v5`, with each page's rule and boxes |
| `build_audit.py REPO OUT_DIR` | `audit.csv`: results by feature group, the 26 structural checks, the 44 comparisons against chance, the final-round tests and the outside sources |
| `make_interactive_v6.py CHART_CSV AUDIT_CSV OUT_DIR DEVICE_DIR` | `PEARSEN_dashboard_interactive_v6.twb`, reading both CSV files from `DEVICE_DIR`, and `PEARSEN_dashboard_interactive_v6.twbx`, which carries both CSV files inside it and opens on another laptop |

Dashboards: **Search** (type a word; matching rules and every matching drawn value), **Explorer** (choose a page; the
rule, three native charts and the three reading boxes follow), **Rule lookup** (every rule, by confidence) and
**Audit** (choose a section; the search box filters it too).

```sh
python tableau/capture_chart_values.py dashboard/v5 /tmp/tableau_v6
python tableau/build_audit.py . /tmp/tableau_v6
python tableau/make_interactive_v6.py /tmp/tableau_v6/chart_values.csv /tmp/tableau_v6/audit.csv /tmp/tableau_v6/out ~/Downloads/Datathon-References/tableau_v6
```
