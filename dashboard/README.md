# Dashboards

One folder for each dashboard page. A folder holds the page (PDF, PNG and SVG), its graphs as separate files, the aggregate data behind every number, the script that rebuilds the page from that data, and `info.txt` with the source of each number.

| Folder | Feature group | State |
|---|---|---|
| `overview/` | All nine groups on one page | Proposed page, draft 2 (16 November 2026) |
| `duration/` | Duration | Proposed page, version 5: corrected title, no bank codes (16 November 2026) |
| `amounts/` | Amounts | Proposed page, draft 5 (16 November 2026) |
| `scams/` | Anomalies: the three scam labels | Proposed page, draft 1 (16 November 2026) |
| `payment_errors/` | Anomalies: duplicate payments and typing mistakes | Proposed page, draft 2, two graphs (16 November 2026) |

`scams/` and `payment_errors/` propose two pages for the anomaly labels.

No page and no data file here prints a bank code or an account number. Versions 1 to 4 of the Duration page (graph 03 and `data/graph_03_bank_ranking.csv`) held 20 bank codes. They are still in the earlier commits, so the history has to be cleaned as well before this repository is made public.

To rebuild a page: `pip install reportlab pypdfium2`, then run `python build.py` inside its folder.
