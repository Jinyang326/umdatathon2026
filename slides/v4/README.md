# Slides, version 4 (18 November 2026)

The submission files are [`out/UMDAC_2026_PEARSEN_slides.pdf`](out/UMDAC_2026_PEARSEN_slides.pdf) and the editable [`out/UMDAC_2026_PEARSEN_slides.pptx`](out/UMDAC_2026_PEARSEN_slides.pptx). The deck has 19 slides and no speaker notes: every source is on its slide.

| Slides | Content |
|---|---|
| 1 | Headline and the July result, group by group |
| 2 | What we expected and what the file changed |
| 3 | The method loop, the three kinds of result and the confidence tags |
| 4 | Data problems and decisions |
| 5 to 14 | One slide per feature group, in the order of slide 1 and the Overview: Parties, Party details, Routing, Institutions, Currency, Amounts, Time, Duration, Scams, Payment errors |
| 15 | The generated file: original against Steps 1 to 6 (generator versions 3 to 8, seed 2026), and the currency match by step |
| 16 | What we rejected, and what is still open |
| 17 | Conclusion and proposed uses |
| 18 | Tools, code and limits |
| 19 | References |

**Sizes and margins (18 November):** body text is at least 11 pt, and chart labels and footers are 10 pt. At least 0.45 in is left above the kicker and below the footer.

## Group slides

Each group slide has the same parts:

- the business question;
- "How we found and tested it", in five steps that follow the loop of slide 3: hypotheses, baseline, the test, the July check, and the rule itself (when, then, what it does not cover);
- a result box with the confidence chips;
- two native PowerPoint charts, each against a baseline or a rival, each with its own colour key naming only the colours that chart draws (orange: our rule; grey: baseline, rival or comparison; blue: the file) and, for two series, a legend row in the order of the bars;
- three boxes: our reading (ending with an alternative that the data rules out), where the file differs from reality, and limits;
- a footer naming the dashboard page its numbers come from ("Time dashboard, page 9") and the outside sources. The data is stated once, on slide 3. No notebook, file, repository or rule number is named: a judge can only check what is in the submission (rubric 3.2).

## Build

```bash
cd slides/v4
python slides_more.py
```

The build needs python-pptx and Pillow. It imports the numbers from `dashboard/v4`, which it rebuilds on the way. For slide 15 it reads `outputs/generation_v4`, `generation_v5` and `generation_v6` (`seed-*.json`) `outputs/generation_v7` (`city-*.json`, the three matched release runs) and `outputs/generation_v8` (`report-final-*.json`, the three matched V8 runs). The PDF is exported from the PPTX with LibreOffice; then `python ../../dashboard/v4/link_urls.py out/UMDAC_2026_PEARSEN_slides.pdf` makes every printed web address clickable.

## Review of 18 November

- Internal references removed: notebook names, rule numbers, file paths and review notes. Kickers read "Feature group · <group>".
- Rubric words: "baseline" replaces "simpler guess"; comparison bars are labelled "Baseline:", "Simpler rule:" or "Rival:"; each reading ends with "Alternative ruled out:" and the number that rejects it.
- Slide 16 names the generator versions Step 1 to Step 4. Slide 17: the account level is "not found beyond its bank". Slide 14: the Irish Times example states only what the article says.
- Polish: the rules-together slide is removed, because it repeated the table of slide 1. Its two unique changes (currency and round amounts) moved to slide 2, which now shows four hypotheses the file changed. Time follows Amounts, as on slide 1 and the Overview. The PDF carries a title and the team as author.
- Our rule is drawn in orange on every chart: where a chart showed only the file against a baseline, the bar or line that is the rule (or its prediction) is now orange; a rule value of 0 shows as an orange label.
- Slide 15 adds Step 5 (generator version 7, opt-in): currency 80.4% against 80.8%, typical July duration 56 s, and a row for amount groups within 25% of the original (409 of 442, against 413 for Step 4). Empty cells mean unchanged from the step before; a dash means not measured.

## V8 on slide 15 (18 November, evening)

- Step 6 is generator version 8: round weekly totals that add up to the file size (R022), and fewer Covered routes for scams. Two rows were added (July weekday total variation, July share of payments); the row on receiver IBANs with the wrong country, zero since Step 3, was removed to make room.
- The reading says that July's share follows from the file size, and that the gain is where July's payments fall.

## Review of 18 November, night

- Slide 15: "Payments on a recurring pair" (the share counts every payment on a pair used twice or more); "July weekdays: total variation" (half the sum of the weekday differences, not a largest gap); Step 6 amount groups on the 432 groups both steps share (397 against 401); the reading compares steps 5 and 6 given the same file size; the footer says the equal July split was chosen after a random split did worse on July.
- Weekly rule: each week's count lies close to a round total (within 0.39% before July, 0.19% in July); no count is an exact multiple of 50,000.
- Slide 1 and the Overview: most rules, not every rule, were learned before July (the rate of the day and the hourly check use July).
- Scams: 27.3% of flagged payments are scams (all July: 0.043%), not "likely a scam"; recalls are customer requests with no recorded reason, not payment errors.
