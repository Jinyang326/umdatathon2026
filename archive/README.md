# Archive

Earlier drafts kept for reference. Nothing here is part of the submission or read by the current builds.

| Folder | Content |
|---|---|
| `dashboard_drafts_20261117/` | The version 3 dashboard pages of 16 and 17 November: one folder per feature group with the page (PDF, PNG, SVG), its graphs, `build.py` and `info.txt`. Their data stayed in `dashboard/<group>/data/`, which the submitted dashboards in `dashboard/v4/` read. |
| `slides_v3_20261117/` | The version 3 deck of 17 November (`UMDAC_2026_Presentation_v3.pdf` and `.pptx`) with its `build.py` and `info.txt`. |

The `build.py` scripts expect to sit in their original folders (`dashboard/<group>/` and `slides/`), so they no
longer run from here. To rebuild a draft, check out commit `374400a`, the last commit with the old layout.
Dated review notes in `reviews/` that cite these files (for example `slides/build.py:235`) refer to the
commit named in each review.
