# Dashboards

One folder for each dashboard page. A folder holds the page (PDF, PNG and SVG), its graphs as separate files, the aggregate data behind every number, the script that rebuilds the page from that data, and `info.txt` with the source of each number.

| Folder | Feature group | State |
|---|---|---|
| `overview/` | Our ten business-topic groups on one page | Proposed page, draft 3: ten groups (17 November 2026) |
| `duration/` | Duration | Proposed page, version 5: corrected title, no bank codes (16 November 2026) |
| `amounts/` | Amounts | Proposed page, draft 5 (16 November 2026) |
| `institutions/` | Institutions | Proposed page, draft 1 (17 November 2026) |
| `currency/` | Currency | Proposed page, draft 1 (17 November 2026) |
| `party_details/` | Party details | Proposed page, draft 1 (16 November 2026); a second proposal next to the first draft of this page |
| `scams/` | Scams: the three scam labels | Proposed page, draft 1 (16 November 2026) |
| `payment_errors/` | Payment errors: duplicate payments and typing mistakes | Proposed page, draft 2, two graphs (16 November 2026) |

`scams/` and `payment_errors/` are two of our ten groups: the anomaly labels are split into scams and payment errors. Customer recall is a note on the Payment errors page.

These are team-defined business topics, not mutually exclusive official feature groups. The organiser permits the same dataset column on multiple pages when each use has a coherent purpose. CUSTOMER_RECALL is a customer-requested recall/reimbursement label with an unobserved reason, separate from a proven scam or payment mistake; see [the clarification](../ORGANISER_CLARIFICATIONS.md).

No page and no data file here prints a bank code or an account number. Versions 1 to 4 of the Duration page (graph 03 and `data/graph_03_bank_ranking.csv`) held 20 bank codes. They are still in the earlier commits, so the history has to be cleaned as well before this repository is made public.

To rebuild a page: `pip install reportlab pypdfium2`, then run `python build.py` inside its folder.
