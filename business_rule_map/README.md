# Business-rule map

How version 10 of the generator builds a payment from the 21 recovered rules, in the order of the code, and
what the final-round tests changed and where each rule is shown in the final-round dashboards and the 20-slide and 15-slide decks.
The map as submitted on 19 November 2026 is at commit `cbaeda1`. The GitHub-readable version is
[`../BUSINESS_RULE_MAP.md`](../BUSINESS_RULE_MAP.md).

Open `index.html` in a browser. It has four parts: the picture of the 13 generator steps (select a step to see
its rules, what it takes from earlier steps, the code and the dashboard page and slide), the 21 rules with
their cards, the 11 dashboard pages and 20 slides, and the rebuild results, statistical recovery follow-up and
open questions.

| File | Content |
|---|---|
| `business_rule_map.svg`, `.png` | The picture of the 13 steps, for editing or for a slide |
| `output/pdf/business_rule_map.pdf` | The same picture as a one-page PDF |
| `index.html` | Interactive page; all data is embedded |
| `rules.json` | Register: groups, rules, steps, links, rebuild results, open questions, checks, pages and slides |
| `relationships.json` | What each step takes from earlier steps, and the links between feature groups |
| `map.mmd` | Mermaid source of the diagram in `BUSINESS_RULE_MAP.md` |
| `dashboard_pages/` | Previews of the 11 dashboard pages |
| `source_manifest.json` | Commit, path, size and SHA-256 of every file read |
| `build.py`, `template.html` | The builder and the page template |

Rebuild using pypdf, pdfplumber, pypdfium2, Pillow and reportlab. For `--pdf`, use `rsvg-convert` from librsvg or CairoSVG.

```bash
python business_rule_map/build.py --pdf
```

The builder uses `git show` to read the current commit. Use `--commit` to choose another commit or
`--worktree` to include local revisions and rebuilt PDFs. The source manifest records the mode and each
input's fingerprint. The inputs are aggregate outputs, code, notebooks and presentation files. It stops if a step box
overflows, if a rule has no group or step, or if a number it quotes from the submission is missing from the
dashboard PDF or the 20-slide deck. The rule wording is written in `build.py`; the final-round changes come from `final_round.py`.
