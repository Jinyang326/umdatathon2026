# Business-rule map

This is a local, offline evidence map, generated from commit `e840f177f51427b77827422b2d42896f891f660a` on 17 November 2026. It connects all 20 current rule IDs to the latest Overview's ten overlapping business topics, eight tracked dashboard PDFs, eight PNG drafts (including alternatives), seven follow-up evidence items and the organiser's recall definition.

Open `index.html` directly in a browser. Select a topic to inspect its primary rules, related evidence, input/output relationships and boundaries. The dashboard gallery preserves the pinned PDFs and preview images under `dashboard_snapshots/`, so it remains consistent when the working checkout changes. It also links to commit-pinned GitHub sources. Routing, Time and Parties have PNG drafts; repeated-topic PNGs are separate alternatives.

Files:

- `../BUSINESS_RULE_MAP.md`: GitHub-readable Mermaid map and complete rule cards.
- `index.html`: interactive map with embedded aggregate evidence.
- `business_rule_map.svg` and `.png`: overview for editing, sharing or inserting in a slide.
- `output/pdf/business_rule_map.pdf`: one-page landscape overview.
- `rules.json`: full rule/topic/evidence register.
- `relationships.json`: all 17 typed cross-topic relationships. The overview draws a smaller readable subset.
- `map.mmd`: editable Mermaid source.
- `source_manifest.json`: commit, source paths, bytes and SHA-256 values.
- `build.py` and `template.html`: reproducible authoring sources.

Rebuild with Python 3 and the existing PDF dependencies (`reportlab`, `pypdfium2`):

```bash
python business_rule_map/build.py --commit e840f177f51427b77827422b2d42896f891f660a --pdf
```

Without `--pdf`, the builder updates Markdown, JSON, Mermaid, SVG and HTML. It reads tracked source blobs using `git show`, never the participant transaction file, fitted model or generated records. Numeric evidence is carried from existing aggregates and is not a fresh execution. A new revision should be reviewed before changing the commit argument, since authored rule wording may also need updating.

The map keeps structural identities, conditional dependencies, fitted mechanisms, retrospective signatures, exploratory associations and organiser definitions distinct. July was already explored. CUSTOMER_RECALL has a defined meaning but an unresolved selection mechanism, reason and reimbursement outcome.
