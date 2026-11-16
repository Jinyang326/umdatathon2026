# Dashboards

One folder for each dashboard page. A folder holds the page (PDF, PNG and SVG), its graphs as separate files, the aggregate data behind every number, the script that rebuilds the page from that data, and `info.txt` with the source of each number.

| Folder | Feature group | State |
|---|---|---|
| `duration/` | Duration | Proposed page, version 4 (16 November 2026) |
| `scams/` | Anomalies: the three scam labels | Proposed page, draft 1 (16 November 2026) |
| `payment_errors/` | Anomalies: duplicate payments and typing mistakes | Proposed page, draft 2, two graphs (16 November 2026) |

`scams/` and `payment_errors/` propose two pages for the anomaly labels. They print no bank codes and no account numbers.

`duration/` prints 20 bank codes (graph 03 and `data/graph_03_bank_ranking.csv`). Remove or mask them before this repository is made public.

To rebuild a page: `pip install reportlab pypdfium2`, then run `python build.py` inside its folder.
