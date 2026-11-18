# Dashboards

One folder for each dashboard page. A folder holds the page (PDF, PNG and SVG), its graphs as separate files, the aggregate data behind every number, the script that rebuilds the page from that data, and `info.txt` with the source of each number.

**Version 4 (18 November 2026):** all twelve pages in one layout are in [`v4/`](v4/README.md); the submission PDF is `v4/out/UMDAC_2026_PEARSEN_dashboards.pdf`. The folders below hold version 3.

| Folder | Feature group | State |
|---|---|---|
| `overview/` | Our ten business-topic groups on one page | Proposed page, draft 5: lighter layout, a comparison and a confidence tag in every row; the Time row names what its result measures (17 November 2026) |
| `duration/` | Duration | Proposed page, version 6: lighter layout; graph 03 is now the comparison for the pair delay (17 November 2026) |
| `amounts/` | Amounts | Proposed page, draft 6: lighter layout; graph 01 is now the ratios inside one sender country (17 November 2026) |
| `institutions/` | Institutions | Proposed page, draft 3: lighter layout; the definition of "missing" is corrected; the page names the 2,450 sender banks that were compared (17 November 2026) |
| `currency/` | Currency | Proposed page, draft 3: lighter layout; third column on the exchange rate of the day, with both rates compared on the same payments (17 November 2026) |
| `party_details/` | Party details | Proposed page, draft 2: lighter layout; the exact finding on the sender's country leads (17 November 2026) |
| `scams/` | Scams: the three scam labels | Proposed page, draft 5: lighter layout; graph 02 splits each label by sender and receiver (17 November 2026) |
| `payment_errors/` | Payment errors: duplicate payments and typing mistakes | Proposed page, draft 3: lighter layout, two graphs (17 November 2026) |
| `routing/` | Routing | Proposed page, draft 1 in the shared layout (17 November 2026): rebuilt from Jinyang's draft and the saved outputs of his notebooks; draft 2 writes "three or more banks" in full; for Jinyang to check |
| `time/` | Time | Proposed page, draft 1 in the shared layout (17 November 2026): rebuilt from Jinyang's draft and the saved outputs of his notebook; draft 2 names the separate check behind the caption of graph 03; the title is for Jinyang to agree |
| `parties/` | Parties | Proposed page, draft 1 in the shared layout (17 November 2026): rebuilt from Jinyang's draft and the saved summary of his notebook; for Jinyang to check |

These eleven pages share one layout, in `layout.py`: the title is the main finding; each finding has its own column with the headline number, the rule in full sentences with its comparison, a confidence tag (EXACT IN THE FILE, HOLDS IN JULY or OUR READING) and the graph that shows the rule; one closing paragraph holds the limits of the rules. Blue is actual, orange is the recovered rule, grey is the comparison. The `info.txt` of a page says what changed and names what is not yet checked: on the Scams page, the split of each label by sender and receiver (`scams/data/customer_types_by_label.json`) is not yet in a notebook and not yet checked by a second member.

Jinyang's drafts of the Routing, Time and Parties pages are the pictures in `by jinyang/`; they are unchanged. The three pages in `routing/`, `time/` and `parties/` keep his findings and numbers and read every number from a data file that a script copied from the saved outputs of his notebooks.

`scams/` and `payment_errors/` are two of our ten groups: the anomaly labels are split into scams and payment errors. Customer recall is a note on the Payment errors page.

These are team-defined business topics, not mutually exclusive official feature groups. The organiser permits the same dataset column on multiple pages when each use has a coherent purpose. CUSTOMER_RECALL is a customer-requested recall/reimbursement label with an unobserved reason, separate from a proven scam or payment mistake; see [the clarification](../ORGANISER_CLARIFICATIONS.md).

No page and no data file here prints a bank code or an account number. Versions 1 to 4 of the Duration page (graph 03 and `data/graph_03_bank_ranking.csv`) held 20 bank codes; from version 6 the page has no list of banks and that file is removed. They are still in the earlier commits, so the history has to be cleaned as well before this repository is made public.

To rebuild a page: `pip install reportlab pypdfium2`, then run `python build.py` inside its folder (the script imports `layout.py` from this folder).

The slide deck is in `../slides/`. Its group slides show the graphs of these pages, so a page is built before the deck.
