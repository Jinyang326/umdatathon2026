# Slides, version 4 (19 November 2026)

The submission files are [`out/UMDAC_2026_PEARSEN_slides.pdf`](out/UMDAC_2026_PEARSEN_slides.pdf) and the editable [`out/UMDAC_2026_PEARSEN_slides.pptx`](out/UMDAC_2026_PEARSEN_slides.pptx). The deck has 19 slides and no speaker notes: every source is on its slide.

| Slides | Content |
|---|---|
| 1 | Headline and the July result, group by group |
| 2 | What we expected and what the file changed |
| 3 | The method loop, the three kinds of result and the confidence tags |
| 4 | Data problems and decisions |
| 5 to 14 | One slide per feature group, in the order of slide 1 and of the dashboards: Parties, Party details, Routing, Institutions, Currency, Amounts, Time, Duration, Scams, Payment errors |
| 15 | The generated file: original against Steps 1 to 6 (generator versions 3 to 8, seed 2026), the currency match by step, and Step 7 (version 9) in the reading line |
| 16 | What we rejected, and what is still open |
| 17 | Conclusion and proposed uses |
| 18 | Tools, code and limits |
| 19 | References |

**Sizes and margins (18 November):** body text is at least 11 pt, and chart labels and footers are 10 pt. At least 0.45 in is left above the kicker and below the footer.

## Group slides

Each group slide has the same parts:

- the business question;
- "How we found and tested it", in five steps ending on the rule;
- a result box with the confidence chips;
- two native PowerPoint charts, each against a baseline or a rival, with one colour key beside "Evidence" (orange: our rule; grey: baseline, rival or comparison; blue: the file) and, for two series, a legend row in the order of the bars;
- three boxes: our reading (ending with an alternative that the data rules out), where the file differs from reality, and limits;
- a footer with the data, the dashboard and the outside sources. No notebook, file or rule number is named: a judge can only check what is in the submission (rubric 3.2).

## Build

```bash
cd slides/v4
python slides_more.py
```

The build needs python-pptx and Pillow. It imports the numbers from `dashboard/v4`, which it rebuilds on the way. For slide 15 it reads `outputs/generation_v4`, `generation_v5` and `generation_v6` (`seed-*.json`), `outputs/generation_v7` (`city-*.json`, the three matched release runs), `outputs/generation_v8` (`report-final-*.json`) and `outputs/generation_v9` (`final-*.json`). The PDF is exported from the PPTX with LibreOffice; then run `python ../../dashboard/v4/link_urls.py out/UMDAC_2026_PEARSEN_slides.pdf` once to make the web addresses clickable.

## Review of 18 November

- Internal references removed: notebook names, rule numbers, file paths and review notes. Kickers read "Feature group · <group>".
- Rubric words: "baseline" replaces "simpler guess"; comparison bars are labelled "Baseline:", "Simpler rule:" or "Rival:"; each reading ends with "Alternative ruled out:" and the number that rejects it.
- Slide 16 names the generator versions Step 1 to Step 4. Slide 17: the account level is "not found beyond its bank". Slide 14: the Irish Times example states only what the article says.
- Polish: the rules-together slide is removed, because it repeated the table of slide 1. Its two unique changes (currency and round amounts) moved to slide 2, which now shows four hypotheses the file changed. Time follows Amounts, as on slide 1 and the Overview. The PDF carries a title and the team as author.
- Our rule is drawn in orange on every chart: where a chart showed only the file against a baseline, the bar or line that is the rule (or its prediction) is now orange; a rule value of 0 shows as an orange label.
- Slide 15 adds Step 5 (generator version 7, opt-in): currency 80.4% against 80.8%, typical July duration 56 s, and a row for amount groups within 25% of the original (409 of 442, against 413 for Step 4). Empty cells mean unchanged from the step before; a dash means not measured.

## Final wording review (19 November)

- Every slide was read again for plain, smooth sentences, with the same vocabulary as the dashboards ("correct", "shift", straight apostrophes).
- Slide 1 headline: "From the route and the accounts, twenty-one recovered rules rebuild most of a July payment". Slide 3 names the scores: Correct (accuracy), Explained, Found (recall), Precision.
- Slide 8 title follows the Institutions dashboard: scams keep the receiver's bank.
- Slide 15 keeps the generator table and adds Step 7 (version 9): scam senders partly drawn from existing accounts, 91.6% of July CEO and 25.5% of romance scam senders in the seed-2026 file (original 97.7% and 28.9%).
- Slide 16 lists what stays open; slide 17 title: "The rules can explain a payment, check it, and show where to look first".
- References: one title for each source, the same as on the dashboards (Recommendation 16, ISO 13616-2, World Bank, Nilsson et al. with its full date).
- Sentences that described the deck or answered the brief were removed or rewritten: slide 2 ("as the organisers allow"), slide 3 footer, slide 4 row on small groups, slide 17 footer, slide 18 footer and coverage line, and slide 19 footer ("in APA style").
