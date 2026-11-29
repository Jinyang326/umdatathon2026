"""Live final-round pitch using the evidence deck's typography and chart helpers."""
import json
from pathlib import Path
from statistics import median

from slides import (
    ACCENT, BLUE, BOT, INK, LEFT, LIGHT, ORANGE, PALE, RIGHT, TOP,
    bars, box, footer, frame, text,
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
    columns(slide, [
        ("Bank route", "Draw the endpoint banks and route length, then fill the intermediate banks."),
        ("Currency and parties", "Choose currency and party types. Assign accounts and build party details."),
        ("Amount and duration", "Draw payment size from country and party profiles. Add fitted bank processing times."),
        ("Anomalies and export", "Inject scam series and duplicate groups. Export accounts, routes and derived fields in the CSV."),
    ], y=TOP + .35, h=3.32)
    text(slide, LEFT, 5.47, RIGHT-LEFT,
         "Route geography links payment type, conversions and duration. Party types affect the amount draw.", 16, ACCENT, True)
    footer(slide, "Stages are grouped for the walkthrough. Event generation can revise the route, parties and amount.")
    notes(slide, "0:55–2:05. Walk through one illustrative payment. The main dependency is the route. "
          "Several columns share the same route draw. The amount depends on the customer types, sender country and bank. "
          "The simulator applies the labelled-event rules before rendering the final record.")


def routing():
    slide = frame("Business rule · Routing and currency", "Endpoint banks determine payment type for known pairs")
    columns(slide, [
        ("Observed behaviour", "For known endpoint pairs with at least three banks, the fitted pair rule classified every eligible July payment."),
        ("How we found and tested it", "We grouped earlier routes by sender bank, receiver bank and both banks. We tested those rules on July."),
        ("What the generator does", "Store the type for known pairs. For new pairs, sample the type consistently per pair. Count conversions from changes in currency zone."),
    ], y=TOP, h=3.58)
    text(slide, LEFT, 5.36, RIGHT-LEFT,
         "A standing correspondent arrangement can make repeated settlement choices cheaper to administer.",
         17, ACCENT, True)
    footer(slide, "Source: Swift payment file. July is a retrospective comparison. See R003 and R004 in the evidence deck.")
    notes(slide, "2:05–4:45. Define Covered and Indirect as payment types in the provided file. Explain "
          "why either bank alone is a weaker hypothesis and how the pair rule is applied in code. "
          "The banking explanation is an interpretation of the pattern. Explain how counting home-currency-zone "
          "changes along the drawn route reproduces conversions. The type of a new pair remains probabilistic.")


def romance():
    slide = frame("Generator experiment · Romance scams", "A separate opening amount corrected the start of scam series")
    bars(slide, LEFT, TOP+.44, 6.65, 3.15, ["Source", "V9", "V10"],
         [("Median opening (USD)", [40.87, 304.96, 37.25], ACCENT, {1: ORANGE, 2: BLUE})],
         [["$40.87", "$304.96", "$37.25"]], vmax=345, legend=False, gap=86, key=False)
    text(slide, LEFT+7.05, TOP+.45, 4.93, "How we found and tested it", 17, INK, True)
    text(slide, LEFT+7.05, TOP+.93, 4.93,
         "Fit the opening amount on 341 earlier pairs. Reuse the same accounts, dates and later growth draws across V9 and V10.", 16)
    text(slide, LEFT+7.05, TOP+2.34, 4.93,
         "A small initial payment is consistent with building trust before asking for more. Later payments still grew by about 1.5×.", 15)
    footer(slide, "July medians, seed 2026. 159 source series, 145 generated. The opening distribution improved across three seeds.")
    notes(slide, "4:45–7:30. The ordinary payment size was a poor starting point for romance-scam series. "
          "A first attempt using an offset still started in the hundreds, so we fit the first payment separately. "
          "The test paired seeds and reused the rest of the event. Show the median and speak to the "
          "distribution result, which improved across all three seeds. The trust explanation is an economic interpretation.")


def graph():
    slide = frame("Largest routing gap · Single-use pairs", "Established routes alone leave too few new bank pairs")
    src = OCCUPANCY["source"]["all"]["new_pairs_with_one_payment"]
    v10 = [OCCUPANCY[str(seed)]["all"]["new_pairs_with_one_payment"] for seed in (2026, 7, 42)]
    bars(slide, LEFT, TOP+.5, 6.5, 3.03, ["Swift file", "V10"],
         [("New pairs seen once", [src, median(v10)], ACCENT, {1: ORANGE})],
         [[f"{src:,}", f"{min(v10):,}–{max(v10):,}"]], vmax=100_000, legend=False, gap=75, key=False)
    text(slide, LEFT+7, TOP+.39, 4.95, "The new-pair experiment", 17, INK, True)
    text(slide, LEFT+7, TOP+.87, 4.95,
         "Draw some destinations outside the fitted pair catalogue, within the same country corridor. Model one-off and recurring pairs separately.", 15)
    text(slide, LEFT+7, TOP+2.38, 4.95,
         "Earlier frequencies estimated 85,974 July one-offs at the observed route volume. The experiment tests how to generate them.",
         15, ACCENT, True)
    footer(slide, "July routes with three or more banks. Historical V10 results use 10 million payments per seed.")
    notes(slide, "7:30–9:10. Distinguish an estimate of the number of new pairs using the observed volume from "
          "a generated result. Show that roughly 99% of the historical new-pair shortfall came from one-offs. "
          "The newer experiment preserves a sampled route’s length and destination country before downstream draws.")


def results():
    slide = frame("Final-round validation", "One million fresh payments from the compact generator")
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
             f"Selected model’s median Jensen–Shannon distance is {stats['js']:.3f}. "
             f"Median absolute gap in directional Theil’s U is {stats['theil']:.3f}.", 17, INK, True)
        if pkg.get("image"):
            text(slide, LEFT, 5.38, RIGHT-LEFT,
                 "Tested with networking disabled in Jupyter SciPy plus the five libraries named in the brief.",
                 15)
        footer(slide, "Local evaluation on matched row counts. Swift uses its own graph and feature transformations.")
    else:
        columns(slide, [
            ("Historical V10", "26 structural checks passed across three 10-million-row runs."),
            ("Submission scale", "Compare one million rows with equal-sized samples from the Swift payment file."),
            ("Evaluation scope", "Compare distributions, feature dependencies, graph relationships and text."),
        ], y=TOP, h=2.82)
        footer(slide, "Local historical results. Swift scores the submitted ZIP independently.")
    notes(slide, "9:10–11:00. Identify the chosen model. Explain the size and runtime measurements and exact-row check. "
          "Explain that Jensen–Shannon compares distributions and Theil's U measures direction-specific feature dependencies. "
          "Show the routing comparison at one million rows. Mention differences in the historical and submission-scale exposures.")


def candidate_results():
    slide = frame("Routing experiment · One million payments", "New endpoint draws improve the count of one-off pairs")
    variants = REPORT["variants"]
    base, candidate = variants["compact"], variants["v12"]
    values = [candidate["reference_singletons"], base["singletons"], candidate["singletons"]]
    bars(slide, LEFT, TOP+.44, 6.65, 3.2, ["Swift sample", "Compact", "Routing candidate"],
         [("New pairs used once", values, ACCENT, {1: ORANGE, 2: BLUE})],
         [[f"{value:,}" for value in values]], vmax=max(values) * 1.14, legend=False, gap=82, key=False)
    text(slide, LEFT+7.05, TOP+.43, 4.85, "How we found and tested it", 17, INK, True)
    text(slide, LEFT+7.05, TOP+.92, 4.85,
         "Fit the novelty rates on an earlier sample at one-tenth scale. Compare builds at one million payments per seed.",
         15)
    decision = ("The candidate still overcounts one-offs. Both pair-count errors fell and the route checks passed on all three seeds."
                if REPORT["selected"] == "v12" else
                "The count improved. At least one route check exceeded the variation seen in repeated samples.")
    text(slide, LEFT+7.05, TOP+2.33, 4.85, decision, 15, ACCENT, True)
    footer(slide, "Median of three local comparisons. New July pairs on routes of three or more banks, seen once in July.")
    notes(slide, "11:00–12:55. Explain why the one-million-row comparison is separate from the earlier "
          "ten-million-row graph diagnostic. Compare the routing candidate against the compact starting model "
          "using the same seeds and same original reference samples. Report the basis for the release decision.")


def conclusion():
    slide = frame("Release decision", "Which patterns the generator reproduces")
    release = ("We selected the routing candidate after measuring it against the compact baseline."
               if REPORT and REPORT["selected"] == "v12" else
               "The compact baseline remains our submission model.")
    receiver_limit = "The busiest receivers and the choice of individual payees still leave measurable gaps."
    if REPORT:
        stats = REPORT["variants"][REPORT["selected"]]
        receiver_limit = (f"The top receiver at each bank accounts for {stats['receiver_top_one']:.1%} of "
                          f"generated July payments across banks, versus {stats['reference_receiver_top_one']:.1%} in the Swift sample.")
    columns(slide, [
        ("Supported relationships", "The same route draw connects payment type, conversions and duration. Event groups share their key details."),
        ("Remaining limit", receiver_limit),
        ("Selected package", release),
    ], y=TOP+.2, h=3.2)
    text(slide, LEFT, 5.26, RIGHT-LEFT,
         "Full V10 had lower distribution errors. Its fitted parameters weighed 761 MB before adding code.",
         16, ACCENT, True)
    footer(slide, "Team PEARSEN · Swift final-round dataset generator")
    notes(slide, "12:55–14:00. Summarise what is reproduced and what remains open. "
          "Describe the trade-off from compressing the model and whether the candidate earned its place. "
          "Keep the final minute available for transitions.")


def references():
    slide = frame("References", "Data, methods and supporting evidence")
    text(slide, LEFT, TOP, RIGHT-LEFT, [
        "Swift. (2026, November 28). UMDAC Datathon 2026 – Final Round. Competition case study.",
        "UMDAC. (2026). Finalists’ briefing statement. Grand Finale dataset generator development.",
        "Swift. (2026). UMDAC Datathon 2026 fictitious payment dataset. 10 million payments, 30 April–31 July 2023.",
        "Good, I. J., & Toulmin, G. H. (1956). The number of new species, and the increase in population coverage, when a sample is increased. Biometrika, 43, 45–63. https://doi.org/10.1093/biomet/43.1-2.45",
        "Team PEARSEN. Rule tests R003 and R004, V9/V10 romance comparison and final-round validation. See the full evidence deck and repository.",
    ], 15, gap=14, max_h=BOT-TOP)
    footer(slide, "Detailed feature charts and test definitions are available for questions.")


SLIDES = [opening, payment, routing, romance, graph, results]
if REPORT:
    SLIDES.append(candidate_results)
SLIDES.extend([conclusion, references])
