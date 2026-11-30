"""Live final-round pitch using the evidence deck's typography and chart helpers."""
import json
from pathlib import Path
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from slides import (
    ACCENT, BLUE, BOT, INK, LEFT, LIGHT, ORANGE, PALE, RIGHT, TOP,
    MUTED, RULE, bank, bars, box, footer, frame, line, text,
)

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "outputs/final_round_20261130/summary.json"
OCCUPANCY = json.loads((ROOT / "outputs/final_round_20261128/recovery_pair_occupancy.json").read_text())
REPORT = json.loads(RESULTS.read_text()) if RESULTS.is_file() else None


def notes(slide, content):
    slide.notes_slide.notes_text_frame.text = content


def columns(slide, items, y=TOP, h=2.55):
    gap = .24
    width = (RIGHT - LEFT - gap * (len(items) - 1)) / len(items)
    for i, (head, body) in enumerate(items):
        x = LEFT + i * (width + gap)
        box(slide, x, y, width, h, fill=LIGHT if i % 2 == 0 else PALE)
        text(slide, x + .20, y + .25, width - .4, head, 17, INK, True, max_h=.68)
        text(slide, x + .20, y + 1.0, width - .4, body, 14, max_h=h-1.12)


def opening():
    slide = frame("UMDAC Datathon 2026 · Swift final round", "Reconstructing a cross-border payment generator")
    text(slide, LEFT, TOP + .2, 11.3,
         "Swift gave us 10 million fictitious payments. We used the relationships in those records "
         "to build a generator for one million fresh payments.", 24, INK, True)
    columns(slide, [
        ("Business rules", "A bank pair’s payment type, the currency zones along its route and the parties’ attributes."),
        ("Generator design", "Fit reference distributions from early payments and sample routes, parties and events."),
        ("Output tests", "Compare payment distributions, feature relationships, graph structure and party text."),
    ], y=3.25, h=2.45)
    footer(slide, "Team PEARSEN · Wei Min, Jinyang and Wee Ming · Swift final-round case study, 28 November 2026")
    notes(slide, "0:00–0:55. Introduce the task and the supplied synthetic data. The final round asks for a "
          "Python generator and a 15-minute explanation of our design choices. Explain that the challenge is "
          "to reproduce distributions and relationships while creating fresh records.")


def payment():
    slide = frame("Generator design", "How the generator builds one payment")
    stages = [
        ("Choose a route", "Sample the two endpoint banks, route length and intermediaries."),
        ("Assign the parties", "Draw the currency, party types and accounts for this payment."),
        ("Set value and timing", "Sample the amount from party and country profiles. Add the banks’ processing times."),
        ("Write the record", "Apply scam and duplicate rules, then export the 20 payment fields."),
    ]
    step = 3.12
    for i, (name, detail) in enumerate(stages):
        x = LEFT + i * step
        text(slide, x, 2.16, 2.68, name, 17, INK, True)
        line(slide, x, 2.79, x + 2.5, 2.79, ACCENT, 2)
        if i < len(stages) - 1:
            line(slide, x + 2.53, 2.79, x + step - .12, 2.79, ACCENT, 2, arrow=True)
        text(slide, x, 3.08, 2.76, detail, 15)
    text(slide, LEFT, 5.33, RIGHT-LEFT,
         "A single route determines several fields. Changing a bank can change both currency conversions and elapsed time.",
         17, ACCENT, True)
    footer(slide, "Stages are grouped for the walkthrough. Event generation can revise the route, parties and amount.")
    notes(slide, "0:55–2:05. Walk through one illustrative payment. The main dependency is the route. "
          "Several columns share the same route draw. The amount depends on the customer types, sender country and bank. "
          "The simulator applies the labelled-event rules before rendering the final record.")


def routing():
    slide = frame("Business rule · Routing and currency", "On longer routes, a known bank pair predicts the payment type")
    text(slide, LEFT, TOP+.15, 6.62, "One illustrative route", 17, INK, True)
    positions = [1.52, 3.77, 6.02]
    for a, b in zip(positions, positions[1:]):
        line(slide, a+.42, 2.84, b-.46, 2.84, MUTED, 1.75, arrow=True)
    for cx, role, zone in zip(positions, ("Sender", "Intermediary", "Receiver"), ("USD", "USD", "EUR")):
        bank(slide, cx, 2.84, .70)
        text(slide, cx-.9, 3.40, 1.8, role, 15, INK, True, align="center")
        text(slide, cx-.9, 3.80, 1.8, zone+" zone", 13, MUTED, align="center")
    text(slide, LEFT, 4.62, 6.45,
         "The first leg stays in USD. The second crosses into EUR, giving one conversion.", 16)
    x = LEFT+7.06
    text(slide, x, TOP+.15, 4.91, "How we found and tested it", 17, INK, True)
    text(slide, x, 2.30, 4.91,
         "We compared rules based on the sender, the receiver and the pair. The pair classified every eligible July payment whose endpoints we had seen together.", 16)
    text(slide, x, 4.19, 4.91,
         "For a new pair, the generator samples a payment type and reuses it when the pair recurs.", 15)
    text(slide, LEFT, 5.78, RIGHT-LEFT,
         "A standing correspondent arrangement could reduce the cost of choosing how to settle each payment.", 16, ACCENT, True)
    footer(slide, "Payment-type test covers routes with at least three banks. July was examined retrospectively. Rule tests R003 and R004.")
    notes(slide, "2:05–4:45. Define Covered and Indirect as payment types in the provided file. Explain "
          "why either bank alone is a weaker hypothesis and how the pair rule is applied in code. "
          "The banking explanation is an interpretation of the pattern. Explain how counting home-currency-zone "
          "changes along the drawn route reproduces conversions. The type of a new pair remains probabilistic.")


def romance():
    slide = frame("Generator experiment · Romance scams", "A separate opening amount corrected the start of scam series")
    runs = json.loads((ROOT / "outputs/generation_v10/independent.json").read_text())["runs"]
    source = runs["2026"]["july"]["source"]["median_usd"]
    text(slide, LEFT, TOP+.1, 6.58, "Median first payment in July (USD)", 17, INK, True)
    x0, scale = 1.73, 5.11 / 375
    for amt in (0, 100, 200, 300):
        x = x0 + amt * scale
        line(slide, x, 2.50, x, 4.95, RULE)
        text(slide, x-.33, 5.08, .66, f"${amt}", 12, MUTED, align="center")
    ref_x = x0 + source * scale
    line(slide, ref_x, 2.50, ref_x, 4.95, INK, 1.3, dash=True)
    for i, seed in enumerate(("2026", "7", "42")):
        y = 2.98 + i*.83
        data = runs[seed]["july"]
        text(slide, LEFT, y-.12, 1.05, "Seed "+seed, 12, MUTED)
        old = x0 + data["v9"]["median_usd"] * scale
        new = x0 + data["v10"]["median_usd"] * scale
        line(slide, new, y, old, y, MUTED, 1.6)
        box(slide, old-.075, y-.075, .15, .15, fill=ORANGE, shape=MSO_SHAPE.DIAMOND)
        box(slide, new-.08, y-.08, .16, .16, fill=BLUE, shape=MSO_SHAPE.OVAL)
    text(slide, LEFT, 5.66, 6.62, f"Dashed line = Swift sample (${source:.2f})", 13, INK, True)
    x = LEFT+7.05
    text(slide, x, TOP+.1, 4.93, "How we found and tested it", 17, INK, True)
    text(slide, x, 2.25, 4.93,
         "We fitted the first payment on 341 earlier pairs. Each run reused the accounts, dates and growth draws.", 15)
    for i, (version, glyph, color) in enumerate((("v9", "◆", "A04F07"), ("v10", "●", BLUE))):
        values = [run["july"][version]["median_usd"] for run in runs.values()]
        label = f"{version.upper()}  {glyph}    ${min(values):.0f}–${max(values):.0f}"
        text(slide, x, 3.49 + .54*i, 4.93, label, 17, color, True)
    text(slide, x, 4.92, 4.93,
         "A small first transfer is consistent with building trust. Later payments typically grew about 1.5×.", 15)
    footer(slide, "Each line connects the same seed across versions. July contained 159 source pairs and 131–150 generated pairs per seed.")
    notes(slide, "4:45–7:30. The ordinary payment size was a poor starting point for romance-scam series. "
          "A first attempt using an offset still started in the hundreds, so we fit the first payment separately. "
          "The test paired seeds and reused the rest of the event. Show the median and speak to the "
          "distribution result, which improved across all three seeds. The trust explanation is an economic interpretation.")


def graph():
    slide = frame("Largest routing gap · Single-use pairs", "Established routes alone leave too few new bank pairs")
    reference = OCCUPANCY["source"]["all"]
    projection = OCCUPANCY["source_projections"]["July"]
    seeds = [OCCUPANCY[str(seed)]["all"] for seed in (2026, 7, 42)]
    def run_range(key):
        vals = [run[key] for run in seeds]
        return f"{min(vals):,}–{max(vals):,}"
    rows = [
        ("July endpoint pairs", "All new pairs", "Used once"),
        ("Swift file", f"{reference['new_pairs']:,}", f"{reference['new_pairs_with_one_payment']:,}"),
        ("V10 generated", run_range("new_pairs"), run_range("new_pairs_with_one_payment")),
        ("Statistical estimate", f"{projection['estimated_new_pairs']:,}", f"{projection['estimated_new_singletons']:,}"),
    ]
    table = slide.shapes.add_table(len(rows), 3, Inches(LEFT), Inches(2.10), Inches(6.98), Inches(2.74)).table
    for col, width in zip(table.columns, (2.68, 2.15, 2.15)):
        col.width = Inches(width)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(INK if i == 0 else (LIGHT if i == 1 else PALE))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(.12)
            cell.text = value
            para = cell.text_frame.paragraphs[0]
            para.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            run = para.runs[0]
            run.font.name, run.font.size, run.font.bold = "Arial", Pt(14), i == 0 or i == 1
            run.font.color.rgb = RGBColor.from_string("FFFFFF" if i == 0 else INK)
    text(slide, LEFT, 5.16, 6.93,
         "The estimate uses earlier pair frequencies and the observed July volume. It estimates a count, without identifying the banks.", 14, MUTED)
    x = LEFT + 7.43
    text(slide, x, 2.10, 4.58, "What we changed", 17, INK, True)
    text(slide, x, 2.79, 4.58,
         "V10 kept drawing familiar bank pairs. The compact generator can also draw an unused bank pair in the same country corridor.", 16)
    text(slide, x, 4.52, 4.58,
         "It draws single-use pairs separately from pairs that recur.", 16, ACCENT, True)
    footer(slide, "Routes with at least three banks. Historical V10 range across three runs of ten million payments each. Estimate from Good and Toulmin (1956).")
    notes(slide, "7:30–9:10. Distinguish an estimate of the number of new pairs using the observed volume from "
          "a generated result. Show that roughly 99% of the historical new-pair shortfall came from one-offs. "
          "The newer experiment preserves a sampled route’s length and destination country before downstream draws.")


def results():
    slide = frame("Release decision", "The compact generator produces one million fresh payments")
    if REPORT:
        pkg = REPORT["package"]
        selected = REPORT["selected"]
        stats = REPORT["variants"][selected]
        exact = pkg["overlap"]
        items = [
            ("Package size", f"{pkg['bytes'] / 1_000_000:.2f} MB uncompressed across code and fitted reference data."),
            ("Docker run", f"{pkg['seconds']:.0f} seconds for one million rows and 20 fields. Fixed-seed output reproduced byte for byte."),
            ("Original records", f"{exact:,} exact matches across the 20 submitted fields."),
        ]
        columns(slide, items, y=TOP, h=2.45)
        text(slide, LEFT, 4.34, RIGHT-LEFT,
             f"Across three seeds, the median Jensen–Shannon distance was {stats['js']:.4f}. "
             f"The median gap in feature relationships was {stats['theil']:.5f} (directional Theil’s U).", 16, INK, True)
        if pkg.get("image"):
            text(slide, LEFT, 5.47, RIGHT-LEFT,
                 "The full model’s parameters alone weighed 761 MB. A smaller bank-pair catalogue helped V12 fit within the 5 MB limit.",
                 15, ACCENT, True)
        footer(slide, "Fixed-seed test in Jupyter SciPy with networking disabled. Similarity figures are local estimates. Swift scores the ZIP independently.")
    else:
        columns(slide, [
            ("Historical V10", "26 structural checks passed across three 10-million-row runs."),
            ("Submission scale", "Compare one million rows with equal-sized samples from the Swift payment file."),
            ("Evaluation scope", "Compare distributions, feature dependencies, graph relationships and text."),
        ], y=TOP, h=2.82)
        footer(slide, "Local historical results. Swift scores the submitted ZIP independently.")
    notes(slide, "12:55–14:00. Return to the challenge. V12 trades a detailed 761 MB fit for a compact "
          "route catalogue and fitted distributions. The ZIP produces fresh records reproducibly in the judge software "
          "environment. Jensen–Shannon compares feature distributions. Theil's U measures directional dependence. "
          "Routing improved, receiver concentration remains low and the separate clock fix targets the evening gap. "
          "The similarity values are local, with organiser scoring still to be confirmed. Allow one minute for transitions.")


def candidate_results():
    slide = frame("Routing experiment · One million payments", "New endpoint draws improve the count of one-off pairs")
    variants = REPORT["variants"]
    base, candidate = variants["compact"], variants["v12"]
    values = [candidate["reference_singletons"], base["singletons"], candidate["singletons"]]
    bars(slide, LEFT, TOP+.44, 6.65, 3.2, ["Swift sample", "Compact baseline", "Packaged V12"],
         [("New pairs used once", values, ACCENT, {1: ORANGE, 2: BLUE})],
         [[f"{value:,}" for value in values]], vmax=max(values) * 1.14, legend=False, gap=82, key=False)
    text(slide, LEFT+7.05, TOP+.43, 4.85, "How we found and tested it", 17, INK, True)
    text(slide, LEFT+7.05, TOP+.92, 4.85,
         "Fit the novelty rates on an earlier sample at one-tenth scale. Compare builds at one million payments per seed.",
         15)
    decision = ("We selected V12. It still overcounts one-offs, but both pair-count errors fell and the route checks passed on all three seeds."
                if REPORT["selected"] == "v12" else
                "The count improved. At least one route check exceeded the variation seen in repeated samples.")
    text(slide, LEFT+7.05, TOP+2.33, 4.85, decision, 15, ACCENT, True)
    footer(slide, "Median of three local comparisons. New July pairs on routes of three or more banks, seen once in July.")
    notes(slide, "9:10–11:00. Explain why the one-million-row comparison is separate from the earlier "
          "ten-million-row graph diagnostic. Compare the routing candidate against the compact starting model "
          "using the same seeds and same original reference samples. Report the basis for the release decision.")


def hourly_check():
    slide = frame("Generator validation", "An hourly check exposed a clock error in the packaged generator")
    audit = json.loads((RESULTS.parent / "clock_comparison.json").read_text())
    assert audit["release_zip_sha256"] == REPORT["package"]["zip_sha256"]
    counts = audit["hourly_counts"]
    volume = audit["rows_per_file"]
    def evening_share(key):
        return sum(counts[key][19:]) / volume
    text(slide, LEFT, TOP+.04, 6.98, "Share of payments starting in each UTC hour", 17, INK, True)
    data = CategoryChartData()
    data.categories = [f"{h:02d}" if h % 4 == 0 or h == 23 else "" for h in range(24)]
    series_spec = (("v12", "Packaged V12", ORANGE), ("source", "Swift sample", INK),
                   ("clock_fix", "Clock fix (candidate)", BLUE))
    for key, label, _ in series_spec:
        data.add_series(label, [amount / volume for amount in counts[key]])
    chart = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(LEFT), Inches(2.37),
                                   Inches(6.95), Inches(3.35), data).chart
    chart.has_legend = chart.has_title = False
    chart.font.name, chart.font.size = "Arial", Pt(11)
    for series, (key, _, color) in zip(chart.series, series_spec):
        series.smooth = False
        if key == "clock_fix":
            series.format.line.fill.background()
            series.marker.style, series.marker.size = XL_MARKER_STYLE.CIRCLE, 5
            series.marker.format.fill.solid()
            series.marker.format.fill.fore_color.rgb = RGBColor.from_string(color)
            series.marker.format.line.fill.background()
        else:
            series.marker.style = XL_MARKER_STYLE.NONE
            series.format.line.color.rgb = RGBColor.from_string(color)
            series.format.line.width = Pt(2)
    chart.category_axis.tick_label_spacing = 1
    val = chart.value_axis
    val.minimum_scale, val.maximum_scale, val.major_unit = 0, .08, .02
    val.tick_labels.number_format = "0%"
    val.tick_labels.number_format_is_linked = False
    val.has_major_gridlines = True
    val.major_gridlines.format.line.color.rgb = RGBColor.from_string(RULE)
    for x, (key, label, color) in zip((LEFT, LEFT+2.07, LEFT+3.91), series_spec):
        if key == "clock_fix":
            box(slide, x, 5.98, .11, .11, fill=color, shape=MSO_SHAPE.OVAL)
        else:
            line(slide, x, 6.04, x+.23, 6.04, color, 2)
        text(slide, x+.30, 5.92, 2.30, label, 11, INK)
    x = LEFT + 7.36
    stats = REPORT["variants"][REPORT["selected"]]
    text(slide, x, TOP+.04, 4.7, "Payments from 19:00 to midnight UTC", 16, INK, True)
    text(slide, x, 2.34, 4.68,
         f"In the Swift sample, {evening_share('source'):.2%} of payments start in the evening. "
         f"V12 puts only {evening_share('v12'):.4%} there because its hour calculation overflows.", 16)
    text(slide, x, 3.67, 4.68,
         f"Widening the integer restores the evening share to {evening_share('clock_fix'):.2%} in a separately tested build.", 16, ACCENT, True)
    text(slide, x, 5.04, 4.68,
         f"Receiver choice is still open. Banks’ top receivers get {stats['receiver_top_one']:.2%} of unlabelled July payments in V12, against {stats['reference_receiver_top_one']:.2%} in the sample.",
         14)
    footer(slide, "Chart uses one million payments per file, seed 2026. The timing correction improved the hourly distribution on all three seeds.")
    notes(slide, "11:00–12:55. The candidate and the Swift line nearly coincide. Explain how the late hours "
          "wrapped to earlier hours in the compact implementation and why the distribution exposed it. In three "
          "matched runs, the other 19 fields had the same multiset before and after. The package on the next slide "
          "is V12. The clock fix is a separate candidate. Receiver concentration is payment-weighted across banks "
          "and is the median of the three comparisons. Turn to the package measurements and release trade-offs.")


def references():
    slide = frame("References", "Data, methods and supporting evidence")
    text(slide, LEFT, TOP, RIGHT-LEFT, [
        "Swift. (2026, November 28). UMDAC Datathon 2026 – Final Round. Competition case study.",
        "UMDAC. (2026). Finalists’ briefing statement. Grand Finale dataset generator development.",
        "Swift. (2026). UMDAC Datathon 2026 fictitious payment dataset. 10 million payments, 30 April–31 July 2023.",
        "Good, I. J., & Toulmin, G. H. (1956). The number of new species, and the increase in population coverage, when a sample is increased. Biometrika, 43, 45–63. https://doi.org/10.1093/biomet/43.1-2.45",
        "Team PEARSEN. Rule tests R003 and R004, V9/V10 romance comparison, final-round validation and hourly clock audit. See the full evidence deck and repository.",
    ], 15, gap=14, max_h=BOT-TOP)
    footer(slide, "Detailed feature charts and test definitions are available for questions.")


SLIDES = [opening, payment, routing, romance, graph]
if REPORT:
    SLIDES.extend([candidate_results, hourly_check])
SLIDES.extend([results, references])
