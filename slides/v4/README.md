# Slides, version 4 (18 November 2026)

The submission files are [`out/UMDAC_2026_PEARSEN_slides.pdf`](out/UMDAC_2026_PEARSEN_slides.pdf) and the editable [`out/UMDAC_2026_PEARSEN_slides.pptx`](out/UMDAC_2026_PEARSEN_slides.pptx). The deck has 20 slides and no speaker notes: every source is on its slide.

| Slides | Content |
|---|---|
| 1 | Headline and the July result, group by group |
| 2 | What we expected and what the file changed |
| 3 | The method loop, the three kinds of result and the confidence tags |
| 4 | Data problems and decisions |
| 5 to 14 | One slide per feature group: Parties, Party details, Time, Routing, Institutions, Currency, Amounts, Duration, Scams, Payment errors |
| 15 | The rules together, in the order a payment is built |
| 16 | The generated file: original against generator versions 3 to 6 (seed 2026), and the currency match by version |
| 17 | What we rejected, and what is still open |
| 18 | Conclusion and proposed uses |
| 19 | Tools, code and limits |
| 20 | References |

**Sizes and margins (18 November):** body text is at least 11 pt, and chart labels and footers are 10 pt. At least 0.45 in is left above the kicker and below the footer.

## Group slides

Each group slide has the same parts:

- the business question;
- "How we found and tested it", in four steps;
- a result box with the confidence chips;
- two native PowerPoint charts, each against a baseline or a rival;
- three boxes: our reading, where the file differs from reality, and limits;
- a footer with the data, the notebooks, the dashboard and the source.

## Build

```bash
cd slides/v4
python slides_more.py
```

The build needs python-pptx and Pillow. It imports the numbers from `dashboard/v4`, which it rebuilds on the way. For slide 16 it reads `outputs/generation_v4`, `generation_v5` and `generation_v6` (`seed-*.json`). The PDF is exported from the PPTX with LibreOffice.
