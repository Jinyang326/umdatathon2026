# Business-rule map

How version 10 of the generator builds a payment from the 21 recovered rules, in the order of the code, and
where each rule is shown in the submitted dashboards and slides. The GitHub-readable version is
[`../BUSINESS_RULE_MAP.md`](../BUSINESS_RULE_MAP.md).

Open `index.html` in a browser. It has four parts: the picture of the 13 generator steps (select a step to see
its rules, what it takes from earlier steps, the code and the dashboard page and slide), the 21 rules with
their cards, the 11 submitted dashboard pages and 19 slides, and the rebuild results, open questions and
follow-up checks.

| File | Content |
|---|---|
| `business_rule_map.svg`, `.png` | The picture of the 13 steps, for editing or for a slide |
| `output/pdf/business_rule_map.pdf` | The same picture as a one-page PDF |
| `index.html` | Interactive page; all data is embedded |
| `rules.json` | Register: groups, rules, steps, links, rebuild results, open questions, checks, pages and slides |
| `relationships.json` | What each step takes from earlier steps, and the links between feature groups |
| `map.mmd` | Mermaid source of the diagram in `BUSINESS_RULE_MAP.md` |
| `dashboard_pages/` | Previews of the 11 submitted dashboard pages |
| `source_manifest.json` | Commit, path, size and SHA-256 of every file read |
| `build.py`, `template.html` | The builder and the page template |

Rebuild (needs pypdf, pdfplumber, pypdfium2, Pillow, reportlab, and `rsvg-convert` from librsvg for `--pdf`):

```bash
python business_rule_map/build.py --pdf
```

The builder reads tracked files at the commit pinned in `DEFAULT_COMMIT` with `git show` (use `--commit` to
choose another), never the payment file, a fitted model or generated payments. It stops if a step box
overflows, if a rule has no group or step, or if a number it quotes from the submission is missing from the
two submitted PDFs. The rule wording is written in `build.py`; review it before pinning a new commit.
