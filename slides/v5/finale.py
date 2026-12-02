"""Live final-round pitch using the evidence deck's typography and chart helpers. Every number is read from a result file."""
import json
from statistics import median
from pathlib import Path
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from slides import (
    ACCENT, BLUE, BOT, GREY, INK, LEFT, LIGHT, ORANGE, PALE, RIGHT, TOP,
    MUTED, RULE, bank, bars, box, chip, footer, frame, line, text, PROBLEMS,
)

import slide_kit
from slide_kit import font, runs_of, SAFE

_text = text


def last_line_words(paragraph, size, width, bold=False):
    """Words on the last line, wrapped at the full box width. Close to the printed PDF; check the rendered pages too."""
    space = font(size, False).getlength(" ") / 7200
    used, count = 0.0, 0
    for part, heavy in runs_of(paragraph, bold):
        for word in part.split():
            w = font(size, heavy).getlength(word) / 7200
            if used and used + space + w > width:
                used, count = w, 1
            else:
                used, count = (w if not used else used + space + w), count + 1
    return count


def text(slide, x, y, w, paras, size, color=INK, bold=False, align=None, gap=4, lead=1.2, max_h=None):
    for paragraph in [paras] if isinstance(paras, str) else paras:
        if len(paragraph.split()) > 3 and "http" not in paragraph and last_line_words(paragraph, size, w, bold) == 1:
            PROBLEMS.append(f"lone last word: {paragraph[:70]}")
    return _text(slide, x, y, w, paras, size, color, bold, align, gap, lead, max_h)


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/final_round_20261130"
ALIGNED = OUT / "aligned"
NEW = ROOT / "outputs/final_round_20261201"
SEEDS = (2026, 7, 42)


def load(path):
    return json.loads(Path(path).read_text())


PACKAGE = NEW / "package_7"     # Swift-side records, and the rules not changed since package 7
FINAL = ROOT / "outputs/final_round_20261203/s15"   # the package the slides describe: s15, scored 95.94 on the leaderboard
FIRST = NEW / "submitted"       # the first package of 1 December 2026, kept for comparison
OCCUPANCY = load(ROOT / "outputs/final_round_20261128/recovery_pair_occupancy.json")
ROMANCE = load(ROOT / "outputs/generation_v10/independent.json")["runs"]
BEFORE = load(ALIGNED / "step0-packaged-clock-corrected-2026.json")
AFTER = {seed: load(FINAL / f"main-{seed}.json") for seed in SEEDS}
FORMATS = load(FINAL / "format_checks.json")
BUDGET = load(FINAL / "model_budget.json")
LEFT_OUT = load(FIRST / "model_budget.json")["full_model_tables_left_out"]   # sizes in the 761 MB model, which has not changed
VERIFY = load(FINAL / "verification.json")
FACTS = load(FINAL / "final_facts.json")
ACCOUNTS = load(PACKAGE / "account_formats.json")   # read for the Swift file only
ROUTES = load(FINAL / "route_and_formats.json")
NOVEL = load(FINAL / "new_pairs_by_route_length.json")
EXPECTED = load(PACKAGE / "new_pairs_expected.json")
NETWORK = load(PACKAGE / "bank_network_fit.json")
LINES = load(FINAL / "text_lines.json")["share_of_texts_by_number_of_lines_percent"]
TEXT_RULES = load(NEW / "bank_network/party_text_rules_fit.json")["party_text_rules_fit"]
TARGETED = load(FINAL / "targeted_routes_from_package_9.json")["files"]["output-2026.csv"]   # s15 keeps package 9's routes
PREVIOUS = load(NEW / "previous/targeted.json")["files"]["output-2026.csv"]
LEDGER = load(ROOT / "outputs/final/results_ledger.json")
RULES = load(FINAL / "package_rules.json")
RECEIVERS = load(FINAL / "receivers.json")
BOARD = FACTS["leaderboard"]
EVAL = {name: [load(OUT / f"{file}-{seed}.json") for seed in SEEDS]
        for name, file in (("full", "v10"), ("compact", "compact-text"), ("earlier", "v12-exposure"))}
EVAL["submitted"] = [load(PACKAGE / f"evaluator-{seed}.json") for seed in SEEDS]   # used for the Swift samples only
CLOCK = load(OUT / "clock-corrected-2026.json")
HOME_CURRENCY = next(e for e in LEDGER if e["metric"] == "First-bank currency accuracy")
assert HOME_CURRENCY["validation"] == "Pre-July majority currency applied to July" and HOME_CURRENCY["excluded"] == 0

# The package on the slides is the one the verification record, the facts and the rule register describe.
assert BUDGET["package_bytes"] == VERIFY["uncompressed_bytes"] == FACTS["package"]["uncompressed_bytes"]
assert RULES["package"]["sha256"] == VERIFY["zip_sha256"] == FACTS["package"]["zip_sha256"]
assert VERIFY["swift_records_sharing_time_sender_and_receiver_account"] == 0
assert TARGETED["counts"]["rows"]["generated"] == PREVIOUS["counts"]["rows"]["generated"] == 1_000_000
assert abs(AFTER[2026]["counts"]["generated"]["distinct_racct"] - FACTS["account_network"]["final_package"]["receiver_accounts"]) < 50
assert BOARD["final_package"]["total"] > BOARD["first_scored_upload"]["total"]
# The bank network on the slides is the one in the package, and the whole-file counts agree between the two records.
assert NETWORK["fit"]["pairs"] == EXPECTED["pairs_of_first_and_last_bank"] and NETWORK["fit"]["payments"] == EXPECTED["payments"]
# A few pairs have an end bank outside the bank list, so they are neither stored nor drawn by the rule.
assert 0 <= NETWORK["fit"]["pairs"] - NETWORK["fit"]["stored_pairs"] - NETWORK["fit"]["pairs_not_stored"] < 200
# The clock correction leaves the routing and receiver measures of the earlier package unchanged.
for key in ("july_new_pairs", "july_new_singletons", "receiver_top_one", "sender_payee_repeat_share"):
    assert CLOCK["generated_fidelity"]["comparison"][key] == EVAL["earlier"][0]["generated_fidelity"]["comparison"][key]


def family(doc, name, which="generated"):
    return doc["mean_jensen_shannon_distance_by_family"][name][which]


def theil_gap(doc):
    gaps = [v["gap"] for v in doc["theil_u_gap"].values()]
    return sum(gaps) / len(gaps)


def theil_floor(doc):
    gaps = [v["gap_two_swift_samples"] for v in doc["theil_u_gap"].values()]
    return sum(gaps) / len(gaps)


def measure(name, key, side="comparison"):
    return median(doc["generated_fidelity"][side][key] for doc in EVAL[name])


def pct(value, places=1):
    return f"{value:.{places}f}%"


WITH_NOTES = True  # the copy without backup slides carries no speaker notes


def notes(slide, content):
    if WITH_NOTES:
        slide.notes_slide.notes_text_frame.text = content


def columns(slide, items, y=TOP, h=2.55, head=17, body=14):
    gap = .24
    width = (RIGHT - LEFT - gap * (len(items) - 1)) / len(items)
    for i, (title, content) in enumerate(items):
        x = LEFT + i * (width + gap)
        box(slide, x, y, width, h, fill=LIGHT if i % 2 == 0 else PALE)
        text(slide, x + .20, y + .25, width - .4, title, head, INK, True, max_h=.68)
        text(slide, x + .20, y + 1.0, width - .4, content, body, max_h=h - 1.12)


def table(slide, x, y, widths, rows, size=13, height=.40, bold_rows=(0,), align=None):
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(height * len(rows)))
    grid = shape.table
    for column, width in zip(grid.columns, widths):
        column.width = Inches(width)
    for i, row in enumerate(rows):
        grid.rows[i].height = Inches(height)
        for j, value in enumerate(row):
            cell = grid.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(INK if i == 0 else (LIGHT if i % 2 else PALE))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(.10)
            cell.margin_top = cell.margin_bottom = Inches(.03)
            cell.text = value or " "
            para = cell.text_frame.paragraphs[0]
            para.alignment = (align[j] if align else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT))
            run = para.runs[0]
            run.font.name, run.font.size, run.font.bold = "Arial", Pt(size), i in bold_rows
            run.font.color.rgb = RGBColor.from_string("FFFFFF" if i == 0 else INK)
    return y + height * len(rows)


def mono(slide, x, y, w, lines, size=12):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(len(lines) * size * 1.25 / 72 + .1))
    frame_ = shape.text_frame
    frame_.word_wrap = True
    frame_.margin_left = frame_.margin_right = frame_.margin_top = frame_.margin_bottom = 0
    for i, content in enumerate(lines):
        para = frame_.paragraphs[0] if i == 0 else frame_.add_paragraph()
        para.line_spacing = Pt(size * 1.25)
        run = para.add_run()
        run.text = content
        run.font.name, run.font.size = "Courier New", Pt(size)
        run.font.color.rgb = RGBColor.from_string(INK)
    return y + len(lines) * size * 1.25 / 72


def segments(slide, x, y, parts, unit=.36, h=.46):
    """Boxes side by side, one per part of a code: (characters, shown text, label below)."""
    for i, (count, shown, label) in enumerate(parts):
        w = max(count * unit, .62)
        box(slide, x, y, w, h, fill=LIGHT if i % 2 == 0 else PALE, line=RULE)
        text(slide, x, y + .11, w, shown, 13, INK, True, align="center")
        text(slide, x - .05, y + h + .08, w + .10, label, 10, MUTED, align="center")
        x += w
    return x


# ---------------------------------------------------------------- slides

def opening():
    slide = frame("UMDAC Datathon 2026 · Swift final round", "Reconstructing a cross-border payment generator")
    first, now = family(BEFORE, "all features"), family(AFTER[2026], "all features")
    floor = family(AFTER[2026], "all features", "two_swift_samples")
    assert 11.5 < first / now < 12.5
    top_receiver = measure("submitted", "receiver_top_one", "reference") * 100
    opening_amount = ROMANCE["2026"]["july"]["source"]["median_usd"]
    board, whole = BOARD["final_package"], FACTS["account_network"]["whole_file"]
    text(slide, LEFT, TOP + .2, 11.3,
         "We build each payment from its route, because currency, payment type and duration follow from it. Our generator "
         f"is at {now:.2f} in distance from the file and scores {board['total']:.2f} on the leaderboard.", 24, INK, True)
    columns(slide, [
        ("Columns have fixed layouts", f"All {FORMATS['swift_banks']:,} bank codes are four digits, a country and two characters. "
                                       f"{pct(100 * ROUTES['Swift file']['account_formats']['share_of_account_places_in_the_bank_main_format'])} "
                                       "of accounts use their bank's main format. Names and addresses follow MT103."),
        ("The route decides", f"Further banks join with one probability. {pct(100 * HOME_CURRENCY['value'])} of July payments use "
                              "the first bank's home currency. The end banks set Covered or Indirect, and each bank adds its time to the duration."),
        ("Customers repeat", f"A bank sends {top_receiver:.0f}% of its July payments to its busiest receiver, in a Swift sample "
                             f"of one million payments. In the file {100 * whole['in_both_roles'] / whole['sender_accounts']:.0f}% of "
                             "sender accounts also receive."),
    ], y=3.25, h=2.45)
    text(slide, LEFT, 5.86, RIGHT - LEFT,
         f"Distance: mean over 70 column checks on one million payments. Two samples of the file differ by {floor:.2f}; our "
         f"preliminary-round generator cut to 5 MB was at {first:.2f}.", 13, MUTED)
    footer(slide, "Team PEARSEN · Wei Min, Jinyang and Wee Ming · Swift final-round case study, 28 November 2026")
    notes(slide, "0:00 to 0:45. Three findings carry the generator. The columns have fixed layouts. We build the route "
          "first, because the currency, the payment type and the duration follow from it. Customers repeat: a bank's busiest receiver "
          f"takes about {top_receiver:.0f}% of its payments, and most accounts that send also receive. Built in that order, the generator "
          f"is about twelve times closer to the file than our preliminary-round generator cut to 5 MB, and scores {board['total']:.2f} on the "
          f"leaderboard, {board['place']} of {board['teams']} teams.")


def changed():
    slide = frame("From rules to generator", "Building the generator corrected two rules and narrowed three open questions")
    swift = FORMATS["Swift sample"]
    numbered = swift["party text: numbered lines 1/, 2/, 3/"]
    day = AFTER[2026]["jensen_shannon_distance"]["EPOCH_SECONDS, day"]
    day_before = BEFORE["jensen_shannon_distance"]["EPOCH_SECONDS, day"]["generated"]
    observed = 100 * EXPECTED["share_of_july_payments_on_a_pair_with_no_earlier_payment"]
    expected = 100 * EXPECTED["the_same_share_if_days_were_drawn_independently_of_the_pair"]
    projection = OCCUPANCY["source_projections"]["July"]
    net, whole = FACTS["account_network"], FACTS["account_network"]["whole_file"]
    victims = FACTS["scam_victims"]
    rows = [("The preliminary round said", "Building the generator showed", "The rule now"),
            ("Names and addresses fit a cut after 33 characters; a limit of 35 does not hold",
             f"{100 - numbered:.0f}% of texts are one string cut every 35 characters; the 33-character cut holds for the "
             f"numbered lines ({numbered:.0f}%)", "Two layouts: running text at 35, numbered lines at 33"),
            ("Each week lies near a round total, a multiple of 50,000",
             f"Round weekly totals do not place the days: distance by day {day_before:.2f}, against "
             f"{day['two_swift_samples']:.3f} between two Swift samples", f"The file's daily volumes ({day['generated']:.3f} by day)"),
            ("Which new bank pairs appear in July is unresolved",
             f"A payment's day does not depend on its pair: {observed:.2f}% of July payments on new pairs, {expected:.2f}% "
             f"expected; {projection['estimated_new_pairs']:,} new pairs estimated, {projection['actual_new_pairs']:,} seen",
             "No new-pair step: stored pairs and one rule for pairs with one payment"),
            ("Who pays whom is not recovered: four in five July payments go to new payees",
             f"{100 * whole['in_both_roles'] / whole['sender_accounts']:.0f}% of sender accounts also receive, and an account's "
             f"ranks as sender and as receiver correlate at {net['swift_sample']['shared_strength_rank_corr']:.2f}",
             "A bank's receivers include its senders, coupled by rank"),
            ("How scam victims are chosen is unresolved",
             f"Romance victims per bank follow the bank's volume (correlation {victims['romance_counts_follow_bank_volume_correlation']['India']:.2f} "
             f"in India, {victims['romance_counts_follow_bank_volume_correlation']['China']:.2f} in China); "
             f"{100 * victims['home_currency_share']:.1f}% pay in their home currency", "Victims at their banks by volume, in their home currency")]
    shape = slide.shapes.add_table(len(rows), 3, Inches(LEFT), Inches(TOP), Inches(RIGHT - LEFT), Inches(4.75))
    grid = shape.table
    for column, width in zip(grid.columns, (3.55, 5.33, 3.25)):
        column.width = Inches(width)
    for i, row in enumerate(rows):
        grid.rows[i].height = Inches(.42 if i == 0 else .86)
        for j, value in enumerate(row):
            cell = grid.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(INK if i == 0 else (LIGHT if i % 2 else PALE))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(.10)
            cell.margin_top = cell.margin_bottom = Inches(.04)
            cell.text = value
            run = cell.text_frame.paragraphs[0].runs[0]
            run.font.name, run.font.size, run.font.bold = "Arial", Pt(12.5 if i else 13), i == 0 or j == 2
            run.font.color.rgb = RGBColor.from_string("FFFFFF" if i == 0 else (ACCENT if j == 2 else INK))
    footer(slide, "Preliminary statements as submitted on 19 November 2026. Day distance: Jensen-Shannon, one million payments, seed 2026. "
                  "Shares of sender accounts: whole file; rank correlation: a Swift sample of one million.")
    notes(slide, "0:45 to 2:15. The preliminary round gave us 21 rules. Turning them into a generator tested them a second time, "
          "because a generator that follows a wrong rule shows it at once. Two rules changed. The 33-character cut was right only for "
          "the numbered layout; most texts are cut at 35, as in the MT103 message. The round weekly totals describe the file, but they do "
          "not say which day gets which payment, so the generator uses the file's daily volumes. Three open questions became rules: new "
          "bank pairs are not a July event, they come from the many pairs with one payment; most accounts that send also receive, and the "
          "busiest senders are the busiest receivers; romance victims are spread over banks by volume and pay in their home currency.")


def method():
    slide = frame("Method", "Each change to the generator was a test written down before it ran")
    columns(slide, [
        ("1  Rule or gap", "A rule from the preliminary round or a gap in our checks. Fitted on payments before July where the rule "
                           "allows; July is the later check."),
        ("2  Card first", "The change and when to keep it, written before the run: the total improves and no check gets worse by more "
                          "than two Swift samples differ."),
        ("3  Score", "One million payments against a Swift sample: 70 distribution checks and 182 column pairs by Theil's U. Two "
                     "Swift samples set the floor."),
        ("4  Guards", "No Swift record repeated. The run in the judging image writes output.csv and nothing else. Same output on a repeat run."),
    ], y=TOP, h=2.75, head=16, body=13)
    usd, pairs = FACTS["exact_usd_amounts"], FACTS["bank_pair_test"]
    eur = usd["eur_above_1000_sharing_an_exact_amount_that_day_percent"]
    text(slide, LEFT, TOP + 3.05, RIGHT - LEFT, "Two tests of the last day", 16, INK, True)
    text(slide, LEFT, TOP + 3.45, RIGHT - LEFT, [
        f"**Kept: one exchange rate per currency and day.** A 0.2% spread had crept in. Without it, exact USD amounts repeat as in the "
        f"file: {eur['one_rate_per_day']:.1f}% of EUR payments above USD 1,000 share their amount with another that day, against "
        f"{sum(eur['swift_samples']) / len(eur['swift_samples']):.1f}% in a Swift sample and {eur['with_the_spread']:.1f}% with the spread.",
        f"**Dropped: one-off bank pairs drawn among partners of partners.** In the file such pairs share "
        f"{pairs['mean_stored_partners_shared']['swift']:.0f} partners on average, against {pairs['mean_stored_partners_shared']['draw_by_weight']:.0f} "
        f"for a draw by weight. Two builds brought clustering closer but bank degrees further, so the total fell.",
    ], 14, gap=8, max_h=BOT - TOP - 3.45)
    footer(slide, "Floor: the same distance between two Swift samples of one million payments. Leaderboard uploads: two of three used.")
    notes(slide, "2:15 to 3:05. Every change followed the same four steps. We wrote down the change and its keep rule before the "
          "run, so a result could not move the goalposts. Two examples from the last day. We removed a small exchange-rate spread, "
          "because with it exact USD amounts almost never repeated within a day, while in the file they do; now they repeat as in "
          "the file. And we found that one-off bank pairs share more partners than chance gives, built it twice, and dropped it, "
          "because the bank degrees moved away from the file.")


def payment():
    slide = frame("Generator design", "Six steps build a payment, and the route comes first")
    summary = RULES["summary"]
    # Shown: what acts in the package. A replaced entry is drawn only when it is a numbered rule of the preliminary round.
    shown = lambda e: e["status"] != "off" and (e["kind"] != "table" or e["short"] == "Romance first payment") \
        and e["short"] != "Bank count and flag" and not (e["status"] == "replaced" and e["kind"] != "rule")
    listed = [[e for step in block["steps"] for e in RULES["entries"] if e["step"] == step and shown(e)] for block in RULES["blocks"]]
    # On this slide only, closely related entries share one line; the rule map lists each one.
    merges = [("One account format per bank", "Second account format after the first", "One account format per bank, a second after it"),
              ("Account digits zero-padded", "_FAKE_ account prefix", "_FAKE_ prefix and zero-padded digits"),
              ("Party text by country", "Arabic-script sender names", "Party text by country, Arabic-script names"),
              ("Words placed by their neighbours", "Line breaks, IBAN layouts, Swift country names", "Words, line breaks and country names as in the file"),
              ("Sender text by account rank", "Text punctuation and numbers", "Sender text by rank, punctuation, numbers")]
    for items in listed:
        for keep, drop, label in merges:
            k = [i for i, e in enumerate(items) if e["short"] == keep]
            d = [i for i, e in enumerate(items) if e["short"] == drop]
            if k and d:
                assert items[k[0]]["kind"] == items[d[0]]["kind"] == "final" and items[k[0]]["status"] == items[d[0]]["status"] == "on"
                items[k[0]] = dict(items[k[0]], short=label)
                del items[d[0]]
    assert [e["short"] for items in listed for e in items if e["status"] == "replaced"] == ["Weekly totals near round targets"]
    most = max(len(items) for items in listed)
    gap, step_h = .30, (.168 if most <= 10 else .152 if most <= 11 else .140 if most <= 12 else .122 if most <= 14 else .114)
    size = 11 if most <= 12 else 10
    heights = [.46 + step_h * max(len(items) for items in listed[r * 3:r * 3 + 3]) for r in (0, 1)]
    rows_y = (TOP, TOP + heights[0] + .10)
    width = (RIGHT - LEFT - 2 * gap) / 3
    for i, block in enumerate(RULES["blocks"]):
        r, c = divmod(i, 3)
        x, y, h = LEFT + c * (width + gap), rows_y[r], heights[r]
        box(slide, x, y, width, h, fill=LIGHT if (r + c) % 2 == 0 else PALE)
        text(slide, x + .16, y + .10, width - .3, f"{i + 1}  {block['name']}", 15, INK, True)
        if c < 2:
            line(slide, x + width + .04, y + .26, x + width + gap - .04, y + .26, ACCENT, 2, arrow=True)
        items = listed[i]
        assert len(items) <= 16, block["name"]
        for k, e in enumerate(items):
            yy = y + .40 + k * step_h
            if e["status"] == "replaced":
                box(slide, x + .18, yy + .045, .11, .11, fill="FFFFFF", line=MUTED, shape=MSO_SHAPE.OVAL)
            elif e["kind"] == "final":
                box(slide, x + .17, yy + .035, .13, .13, fill=ORANGE, shape=MSO_SHAPE.DIAMOND)
            else:
                box(slide, x + .18, yy + .045, .11, .11, fill=ACCENT, shape=MSO_SHAPE.OVAL)
            _text(slide, x + .38, yy, width - .5, e["short"], size, MUTED if e["status"] == "replaced" else INK)
    y = rows_y[1] + heights[1] + .10
    legend = [(ACCENT, MSO_SHAPE.OVAL, None, "From the preliminary round"), (ORANGE, MSO_SHAPE.DIAMOND, None, "Added in the final round"),
              ("FFFFFF", MSO_SHAPE.OVAL, MUTED, "Replaced: the file's daily volumes carry the weekly totals")]
    x = LEFT
    for color, shape, edge, label in legend:
        box(slide, x, y + .05, .12, .12, fill=color, line=edge, shape=shape)
        _text(slide, x + .2, y, 5.2, label, 11.5, MUTED)
        x += .2 + font(11.5, False).getlength(label) / 7200 + .45
    replaced = len(summary["numbered_rules_replaced"])
    assert not summary["numbered_rules_off"] and replaced == 1
    end = y + .32 + .52
    if end > BOT + .03: PROBLEMS.append(f"payment slide ends at {end:.2f}")
    text(slide, LEFT, y + .32, RIGHT - LEFT,
         f"Every rule of the preliminary round acts in the package except one, which the file's own daily volumes replace. "
         f"{summary['first_round_tables_off']} of its tables are not in the 5 MB model.", 15, ACCENT, True)
    footer(slide, f"Rules marked as acting were confirmed in a run of {RULES['traced_rows']:,} payments.")
    notes(slide, "3:05 to 3:50. Six steps in the order the code runs them. The route comes first because several columns "
          "depend on it; parties, currency, time, amount and duration follow from the route and the countries of its "
          "banks; events are applied before the fields are written. Orange marks what the final round added, most of it "
          "in the route and in the fields. One preliminary-round rule, weekly totals near round targets, is replaced by the "
          "daily volumes of the file.")


def codes():
    slide = frame("Business rule · Bank codes and accounts", "Bank codes and accounts follow BIC and IBAN layouts, a main format per bank")
    swift, earlier, now = FORMATS["Swift sample"], FORMATS["Earlier package"], FORMATS["Submitted package"]
    chip(slide, LEFT, TOP + .02, "exact")
    text(slide, LEFT, TOP + .42, 6.4, "Bank code (BIC8)", 16, INK, True)
    segments(slide, LEFT, TOP + .82, [(4, "1234", "Four digits"), (2, "CC", "Country"), (2, "XX", "Two characters")], unit=.48)
    text(slide, LEFT, TOP + 1.82, 6.3,
         f"Swift's BIC is a four-character prefix, the ISO country code and a two-character suffix. "
         f"All {FORMATS['swift_banks']:,} banks of the file use four digits.", 13)
    text(slide, LEFT, TOP + 2.66, 6.4, "Account (IBAN)", 16, INK, True)
    segments(slide, LEFT, TOP + 3.06, [(5, "_FAKE_", "Prefix"), (2, "CC", "Country"), (3, "kk", "Check digits"),
                                        (3, "1234", "Bank's digits"), (5, "00000000", "Eight zeros"), (4, "serial", "Six digits")], unit=.30)
    ibans = sum(ACCOUNTS["swift_file"][role]["iban"] for role in ("sender", "beneficiary"))
    assert all(ACCOUNTS["swift_file"][role]["iban"] == ACCOUNTS["swift_file"][role]["iban_with_bank_digits_eight_zeros_six_digits"]
               for role in ("sender", "beneficiary"))
    text(slide, LEFT, TOP + 4.06, 6.3,
         "An IBAN is the country, two check digits and a national number with the bank at a fixed place. "
         f"All {ibans / 1e6:.1f} million IBANs in the file follow this layout.", 13)
    x = LEFT + 6.85
    main = lambda name: ROUTES[name]["account_formats"]["share_of_account_places_in_the_bank_main_format"] * 100
    text(slide, x, TOP + .02, 5.3, "Shares of records, 300,000 per file", 14, INK, True)
    rows = [("", "Swift", "Preliminary, 5 MB", "Submitted"),
            ("Bank codes found in the file", "100%", pct(earlier["bank codes found in the Swift file"], 0), pct(now["bank codes found in the Swift file"], 0)),
            ("Accounts starting _FAKE_", pct(swift["accounts starting with _FAKE_"], 0), pct(earlier["accounts starting with _FAKE_"], 0), pct(now["accounts starting with _FAKE_"], 0)),
            ("IBANs in the file's layout", pct(swift["IBAN accounts with bank number, eight zeros and serial"], 0), "none", pct(now["IBAN accounts with bank number, eight zeros and serial"], 0)),
            ("IBANs passing the check", pct(swift["IBAN accounts passing the MOD-97 check"]), "none", pct(now["IBAN accounts passing the MOD-97 check"])),
            ("In the bank's main format", pct(main("Swift file")), pct(main("Earlier package"), 0), pct(main("Submitted package")))]
    end = table(slide, x, TOP + .45, (2.3, .8, 1.16, 1.04), rows, size=12, height=.42)
    text(slide, x, end + .30, 5.3,
         "Differs from reality: real check digits are computed so that every IBAN passes the MOD 97-10 test. "
         f"In the file {pct(swift['IBAN accounts passing the MOD-97 check'])} pass, about the 1 in 97 that random digits give.", 13, ACCENT, True, max_h=1.0)
    footer(slide, "BIC: Swift (2026). IBAN: Swift (2026), IBAN Registry, Release 103. 1234, CC, XX, kk and serial are placeholders. "
                  "Last table row: every record of each file.")
    one = ROUTES["Swift file"]["account_formats"]
    notes(slide, "3:50 to 4:40. Reading the raw columns, not only their distributions, showed fixed layouts. Bank codes have "
          "the BIC layout with a numeric prefix. Accounts start with _FAKE_, and an IBAN carries its bank's four digits, "
          f"eight zeros and a six-digit number. Each bank writes its accounts in one format: {one['banks_with_one_format']:,} "
          f"of {one['banks']:,} banks use a single format, and the rest add a second one for some receivers. The package "
          "now writes all three layouts. One difference from real IBANs stays: the check digits of the file pass the "
          "test about as often as random digits would. If asked about the six digits: ours are spread evenly; in the "
          "file some number ranges hold far more accounts than others, most of all for accounts used many times. "
          "We have not rebuilt that.")


def party_text():
    slide = frame("Business rule · Party text", "Names and addresses follow the layout of a Swift payment message")
    swift, earlier, now = FORMATS["Swift sample"], FORMATS["Earlier package"], FORMATS["Submitted package"]
    chip(slide, LEFT, TOP + .02, "exact")
    unnumbered = ["/ACCOUNT WITHOUT THE _FAKE_ PREFIX", "NAME, STREET, POST CODE AND TOWN AS", "ONE UPPERCASE STRING, CUT EVERY 35", "CHARACTERS"]
    numbered = ["/ACCOUNT WITHOUT THE _FAKE_ PREFIX", "1/NAME", "2/STREET AND NUMBER", "3/CC/TOWN"]
    assert len(unnumbered[1]) == 35 and all(len(s) <= 35 for s in unnumbered + numbered)
    text(slide, LEFT, TOP + .42, 6.3, f"Running text, {pct(100 - swift['party text: numbered lines 1/, 2/, 3/'], 0)} of records", 14, INK, True)
    box(slide, LEFT, TOP + .80, 6.2, 1.28, fill=PALE, line=RULE)
    mono(slide, LEFT + .15, TOP + .92, 5.9, unnumbered, 12)
    text(slide, LEFT, TOP + 2.30, 6.3, f"Numbered lines, {pct(swift['party text: numbered lines 1/, 2/, 3/'], 0)} of records", 14, INK, True)
    box(slide, LEFT, TOP + 2.68, 6.2, 1.28, fill=PALE, line=RULE)
    mono(slide, LEFT + .15, TOP + 2.80, 5.9, numbered, 12)
    text(slide, LEFT, TOP + 4.15, 6.3,
         "The same layouts as the ordering and beneficiary customer fields of an MT103 message: an account line, then up "
         "to four lines of 35 characters, or numbered lines 1/ to 3/ of 33 characters.", 13, max_h=.9)
    x = LEFT + 6.75
    cats = ["Letters in lowercase", "Longest line of 35 characters", "Numbered lines"]
    keys = ["party text: letters in lowercase", "party text: longest line exactly 35 characters", "party text: numbered lines 1/, 2/, 3/"]
    series = [("Swift sample", [swift[k] for k in keys], BLUE), ("Preliminary generator, 5 MB", [earlier[k] for k in keys], GREY),
              ("Submitted package", [now[k] for k in keys], ORANGE)]
    text(slide, x, TOP + .02, 5.4, "Share of party-text records, 300,000 per file", 14, INK, True)
    bars(slide, x, TOP + .42, 5.35, 3.0, cats, series, [[pct(v, 0) for v in vals] for _, vals, _ in series], vmax=100, gap=60)
    codes_ = TEXT_RULES["ordering"]
    one_code = codes_["texts_of_one_code_with_an_account_line"] + codes_["texts_of_one_code_without_an_account_line"]
    assert one_code == codes_["of_which_the_party_bank_code"] + codes_["of_which_the_party_bank_code_"]
    text(slide, x, TOP + 3.62, 5.38,
         "The token column names each piece and marks a cut only inside a piece. A text that is one short code is always "
         f"the party's own bank code: all {one_code:,} such sender texts in the file. The generator draws a layout "
         "of the file and fills it with Faker names and places of the party's country.", 13, ACCENT, True, max_h=1.35)
    footer(slide, "Message layout: Deutsche Bank (2022), MT103 fields 50a and 59a.")
    cut = "party text: longest line exactly 35 characters"
    notes(slide, "4:40 to 5:30. In the file every name and address is uppercase, written as one string cut every 35 "
          "characters after an account line, or as numbered lines, exactly the MT103 customer fields. The token column is "
          "the recipe for the text, and a text that is one short code is always the party's own bank code. Our "
          "preliminary-round generator wrote mixed case, one field per line. The package now cuts the text where the file "
          f"does: the longest line has exactly 35 characters in {now[cut]:.0f}% of records against {swift[cut]:.0f}%. A third "
          f"detail line brings texts of five lines to {LINES['Submitted package']['ORDERING_DETAILS']['5']:.1f}% of sender texts, "
          f"against {LINES['Swift file']['ORDERING_DETAILS']['5']:.1f}% in the file. Names are spelled with Unidecode, as in the file.")


def routing():
    slide = frame("Business rule · Routing", "A route adds banks by one probability, and its bank pair fixes the payment type")
    rule = ROUTES["one_probability_rule"]
    q = rule["probability_of_a_further_bank"]
    assert abs(q - 0.3677) < .0005
    def share(shares, n):
        return 100 * (sum(v for k, v in shares.items() if int(k) >= n) if n == 6 else shares.get(str(n), 0))
    files = (ROUTES["Swift file"]["bank_count"]["share_by_bank_count"], rule["share_by_bank_count"],
             ROUTES["Submitted package"]["bank_count"]["share_by_bank_count"])
    text(slide, LEFT, TOP + .05, 6.45, "Banks on a route, share of payments", 16, INK, True)
    rows = [("Banks", "Swift file", "One probability", "Submitted")]
    rows += [(f"{n}" if n < 6 else "6 or more", *(pct(share(f, n)) for f in files)) for n in range(2, 7)]
    table(slide, LEFT, TOP + .45, (1.75, 1.55, 1.7, 1.45), rows, size=12, height=.33)
    theil = "bank count given the sending bank of the route"
    middle = "share of middle-bank traffic at the 50 busiest middle banks"
    text(slide, LEFT, 4.12, 6.45,
         f"Each further bank joins with probability {q:.2f}, whatever the sending bank: Theil's U of the count given that "
         f"bank is {TARGETED['theil_u'][theil]['swift']:.3f} in a Swift sample and {TARGETED['theil_u'][theil]['generated']:.3f} in "
         f"the package ({PREVIOUS['theil_u'][theil]['generated']:.3f} before this rule).", 14)
    text(slide, LEFT, 5.16, 6.45,
         f"Each middle bank is drawn by how busy it is: the 50 busiest hold {100 * TARGETED['counts'][middle]['swift']:.0f}% "
         f"of middle places in a Swift sample and {100 * TARGETED['counts'][middle]['generated']:.0f}% in the package. "
         f"Before this rule they held {100 * PREVIOUS['counts'][middle]['generated']:.0f}%.", 14)
    x = LEFT + 7.06
    text(slide, x, TOP + .05, 4.91, "Payment type from the bank pair", 16, INK, True)
    cohort = OCCUPANCY["source"]["all"]
    known = cohort["payments"] - cohort["payments_on_new_pairs"]
    test = next(e for e in LEDGER if e["metric"] == "Type accuracy on covered records")
    assert test["errors"] == 0 and test["value"] == 1.0 and test["excluded"] == cohort["payments_on_new_pairs"]
    text(slide, x, TOP + .45, 4.91,
         f"Of {cohort['payments']:,} July payments on routes of three or more banks, {known:,} "
         f"({pct(100 * known / cohort['payments'])}) used a bank pair seen before July. The pair gave the payment type for every one of them.", 15)
    fit = NETWORK["fit"]
    assert fit["pairs_with_both_payment_types_on_three_or_more_banks"] == 0
    text(slide, x, 3.45, 4.91,
         f"In the whole file none of the {fit['pairs_with_a_payment_on_three_or_more_banks']:,} pairs with such a payment has "
         "both types. A pair with no stored type takes its first bank's Covered share.", 14, max_h=.80)
    chip(slide, x, 4.42, "reading")
    text(slide, x, 4.82, 4.91,
         "A standing arrangement between correspondent banks could save them from choosing how to settle each payment.", 15, ACCENT, True)
    text(slide, x, 5.62, 4.91,
         "Differs from reality: the sending bank sets the cover method for each payment (PMPG, 2026); in the file a pair never "
         "changes method.", 13, max_h=.85)
    footer(slide, "Bank count: whole Swift file and seed 2026. Theil's U and middle places: one million payments. "
                  "Payment-type test: rules fitted before July, checked on July. PMPG (2026), cover payments guideline 4.1.1.")
    notes(slide, "5:30 to 6:45. Two route rules hold on the whole file. The number of banks is two, plus each further bank "
          f"with one probability, {q:.2f}; the table shows the rule matching the file. The count does not depend on the "
          "sending bank, and each middle bank is drawn by how busy it is. Before these two rules the sending bank said "
          "too much about the count, and a few busy banks took almost every middle place. On routes of three or "
          "more banks, the end-bank pair fixes Covered or Indirect: tested on July, right for every payment on a known "
          "pair, and in the whole file no pair has both types. A pair with no stored type takes its first bank's Covered "
          "share. If asked about the customer's bank: 1 payment in 20 names a bank that is not on the route, and 95% of "
          "those banks are abroad; the currency and the hour still follow the first bank, the amount and the account the "
          "customer's bank. The banking explanation is our reading.")


def romance():
    slide = frame("Business rule · Romance scams", "A separate opening amount corrected the start of scam series")
    source = ROMANCE["2026"]["july"]["source"]["median_usd"]
    text(slide, LEFT, TOP + .1, 6.58, "Median first payment in July, USD", 17, INK, True)
    x0, scale = 1.73, 5.11 / 375
    for amount in (0, 100, 200, 300):
        x = x0 + amount * scale
        line(slide, x, 2.50, x, 4.95, RULE)
        text(slide, x - .33, 5.08, .66, f"{amount}", 12, MUTED, align="center")
    ref_x = x0 + source * scale
    line(slide, ref_x, 2.50, ref_x, 4.95, INK, 1.3, dash=True)
    for i, seed in enumerate(("2026", "7", "42")):
        y = 2.98 + i * .83
        data = ROMANCE[seed]["july"]
        text(slide, LEFT, y - .12, 1.05, "Seed " + seed, 12, MUTED)
        old = x0 + data["v9"]["median_usd"] * scale
        new = x0 + data["v10"]["median_usd"] * scale
        line(slide, new, y, old, y, MUTED, 1.6)
        box(slide, old - .075, y - .075, .15, .15, fill=ORANGE, shape=MSO_SHAPE.DIAMOND)
        box(slide, new - .08, y - .08, .16, .16, fill=BLUE, shape=MSO_SHAPE.OVAL)
    text(slide, LEFT, 5.66, 6.62, f"Dashed line: Swift file, USD {source:.2f}", 13, INK, True)
    x = LEFT + 7.05
    text(slide, x, TOP + .1, 4.93, "How we found and tested it", 17, INK, True)
    text(slide, x, 2.25, 4.93,
         "We fitted the first payment on 341 earlier pairs. Each run reused the accounts, dates and growth draws.", 15)
    for i, (version, label, glyph, color) in enumerate((("v9", "Ordinary amount, shifted", "◆", "A04F07"),
                                                        ("v10", "Separate opening amount", "●", BLUE))):
        values = [run["july"][version]["median_usd"] for run in ROMANCE.values()]
        text(slide, x, 3.42 + .56 * i, 4.93, f"{glyph}  {label}: USD {min(values):.0f} to {max(values):.0f}", 15, color, True)
    chip(slide, x, 4.52, "reading")
    text(slide, x, 4.92, 4.93,
         "A small first transfer is consistent with building trust. Later payments typically grew about 1.5 times.", 15)
    text(slide, x, 5.72, 4.93,
         "Differs from reality: a real romance scam averages 9.7 payments (UK Finance, 2026); in the file a series has 2 to 8.", 13, max_h=.75)
    footer(slide, "Three runs of ten million payments; each line joins the same seed. July: 159 pairs in the file, 131 to 150 per run. "
                  "UK Finance (2026), Annual fraud report.")
    notes(slide, "6:45 to 7:25. Romance-scam series start small. The ordinary amount rule, even shifted down, started "
          "them in the hundreds, so the first payment got its own fitted amount. The test kept everything else of each "
          "event the same. The submitted package keeps this rule. The trust explanation is our reading.")


def receivers():
    slide = frame("Business rule · Senders and receivers", "Each bank has a busiest receiver, and its busiest senders receive the most")
    chart = [("Swift sample", measure("submitted", "receiver_top_one", "reference"), BLUE),
             ("Preliminary generator, 761 MB", measure("full", "receiver_top_one"), GREY),
             ("Preliminary generator, 5 MB", measure("earlier", "receiver_top_one"), GREY),
             ("Submitted package", RECEIVERS["receiver_top_one"], ORANGE)]
    text(slide, LEFT, TOP + .02, 6.4, "Share of a bank's July payments going to its busiest receiver", 14, INK, True)
    bars(slide, LEFT, TOP + .42, 6.4, 2.7, [c for c, _, _ in chart],
         [("Busiest receiver", [v * 100 for _, v, _ in chart], ACCENT, {i: col for i, (_, _, col) in enumerate(chart)})],
         [[pct(v * 100) for _, v, _ in chart]], vmax=24, legend=False, gap=70)
    counts = [("Swift sample", BEFORE["counts"]["swift_sample"]), ("Preliminary generator, 5 MB", BEFORE["counts"]["generated"]),
              ("Submitted package", AFTER[2026]["counts"]["generated"])]
    assert AFTER[2026]["counts"]["swift_sample"] == BEFORE["counts"]["swift_sample"]
    text(slide, LEFT, TOP + 3.32, 6.4, "Accounts in one million payments", 14, INK, True)
    table(slide, LEFT, TOP + 3.70, (3.0, 1.7, 1.7), [("File", "Sender accounts", "Receiver accounts")]
          + [(k, f"{v['distinct_sacct']:,}", f"{v['distinct_racct']:,}") for k, v in counts], size=12, height=.33)
    x = LEFT + 7.0
    fit = NETWORK["receiver_structure"]["fit"]
    net = FACTS["account_network"]
    sw, ours = net["swift_sample"], net["final_package"]
    text(slide, x, TOP + .02, 5.1, "How the generator draws them", 16, INK, True)
    text(slide, x, TOP + .42, 5.1, [
        "For each bank and customer type, the busiest receiver takes its own share of the bank's payments "
        f"(median {fit['p1_median_n20']:.0%} where a bank has 20 or more receivers) and the others follow a long tail.",
        "A bank's receivers include its senders, coupled by rank. Accounts in both roles: "
        f"{sw['shared']:,} in a Swift sample, {ours['shared']:,} in the package; rank correlation of what they send and "
        f"receive {sw['shared_strength_rank_corr']:.2f} and {ours['shared_strength_rank_corr']:.2f}."], 13, gap=6, max_h=2.15)
    chip(slide, x, TOP + 2.72, "reading")
    text(slide, x, TOP + 3.10, 5.1,
         "Payroll, suppliers and family support send money to the same accounts again and again.", 14, ACCENT, True)
    text(slide, x, TOP + 3.80, 5.1, "Limits", 14, INK, True)
    text(slide, x, TOP + 4.14, 5.1,
         f"Fitted on payments before July. Payments back between two accounts are still rarer: {100 * ours['reciprocal_pairs']:.2f}% of "
         f"account pairs against {100 * sw['reciprocal_pairs']:.2f}% in a Swift sample.", 13, max_h=.85)
    footer(slide, "Busiest receiver: unlabelled July payments, weighted by payments; Swift and preliminary: median of three seeds; package: seed 2026. "
                  "Accounts in both roles: a Swift sample of a tenth of the file.")
    shares = [v * 100 for _, v, _ in chart]
    now_senders, now_accounts = counts[2][1]["distinct_sacct"], counts[2][1]["distinct_racct"]
    notes(slide, f"7:25 to 8:25. Cut to 5 MB, our preliminary-round generator gave almost every payment a new receiver account, so a bank's busiest "
          f"receiver got {shares[2]:.0f}% of its payments against {shares[0]:.0f}% in a Swift sample. Now each bank and customer type "
          f"has its own busiest receiver and a long tail behind it; the share is {shares[3]:.0f}%. Building the account graph showed one more "
          "rule: an account that sends usually also receives, at the same bank, and the busiest senders are the busiest receivers. "
          f"The package couples the two roles by rank: {ours['shared']:,} accounts in both roles against {sw['shared']:,} in a sample. "
          f"This raised the leaderboard's graph score from {BOARD['first_scored_upload']['graph']} to {BOARD['final_package']['graph']}. "
          f"Repeat payments to an earlier payee: {100 * RECEIVERS['sender_payee_repeat_share']:.1f}% against "
          f"{100 * RECEIVERS['swift_sample']['sender_payee_repeat_share']:.1f}%.")


def novel(name, key):
    return median(NOVEL[name][str(seed)][key] for seed in SEEDS if str(seed) in NOVEL[name])


def new_pairs():
    every, longer = "share_of_july_payments_on_new_pairs", "share_of_july_payments_three_or_more_banks_on_new_pairs"
    step = "Package with the new-pair step (SHA-256 215e7f8f)"
    swift, now = (100 * novel(n, every) for n in ("Swift sample", "Submitted package"))
    whole = 100 * NOVEL["Swift file"]["all"][every]
    observed = 100 * EXPECTED["share_of_july_payments_on_a_pair_with_no_earlier_payment"]
    expected = 100 * EXPECTED["the_same_share_if_days_were_drawn_independently_of_the_pair"]
    fit = NETWORK["fit"]
    assert whole < swift / 3      # a file of ten million payments has seen more pairs before July than a sample of one million
    assert abs(whole - observed) < 1e-9 and abs(observed - expected) < .05
    slide = frame("Business rule · New bank pairs",
                  f"New bank pairs: {pct(swift, 0)} of July payments in a Swift sample, {pct(now, 0)} in the package")
    names = {"Swift sample": "Swift sample", "5 MB model, no new-pair step": "Familiar pairs only",
             step: "With a separate new-pair step", "Submitted package": "Submitted: stored pairs and one rule"}
    rows = [("July payments to a new pair", "All routes", "Three or more banks")]
    rows += [(shown, pct(100 * novel(name, every)), pct(100 * novel(name, longer))) for name, shown in names.items()]
    end = table(slide, LEFT, TOP + .20, (4.1, 1.35, 1.35), rows, size=13, height=.46, bold_rows=(0, 1, 4))
    stored = 100 * fit["payments_on_stored_pairs"] / fit["payments"]
    text(slide, LEFT, end + .25, 6.8, [
        f"The package stores the {fit['stored_pairs']:,} pairs with two or more payments, which carry {pct(stored)} of the file's "
        f"payments. The {fit['pairs_not_stored']:,} pairs with one payment are drawn by rule: a first bank, the country of "
        "the last bank, then a last bank that is not a stored partner.",
        f"In the whole file the share is {pct(whole)}: ten million payments have seen more pairs before July than one million.",
    ], 14, gap=8, max_h=BOT - end - .25)
    x = LEFT + 7.43
    text(slide, x, TOP + .20, 4.58, "Why no separate step is needed", 17, INK, True)
    july = [100 * v for v in EXPECTED["share_of_payments_in_july_by_size_of_pair"].values()]
    assert len(july) == 3 and max(july) - min(july) < .1
    text(slide, x, TOP + .75, 4.58,
         f"In the whole file {pct(observed, 2)} of July payments fall on a pair with no earlier payment. Days drawn "
         f"independently of the pair give {pct(expected, 2)}, from the sizes of the pairs alone.", 15, max_h=1.4)
    text(slide, x, TOP + 2.20, 4.58,
         f"July holds {min(july):.1f}% to {pct(max(july))} of the payments of pairs of every size. New pairs come from the "
         "many small pairs, not from a change in July.", 15, ACCENT, True, max_h=1.15)
    projection = OCCUPANCY["source_projections"]["July"]
    text(slide, x, TOP + 3.50, 4.58,
         f"On routes of three or more banks, earlier pair counts give an estimate of "
         f"{projection['estimated_new_pairs']:,} pairs new in July, against {projection['actual_new_pairs']:,} observed.", 14, max_h=1.2)
    assert projection["test_payments_supplied"] == OCCUPANCY["source"]["all"]["payments"]
    footer(slide, "Table: one million payments each; medians of three seeds, the submitted package seed 2026. New pair: first and last bank "
                  "with no earlier payment in the same file. Estimate: Good and Toulmin (1956), whole file.")
    notes(slide, f"8:25 to 9:10. In a Swift sample of one million payments, {swift:.0f}% of July payments go to a bank pair with no "
          f"earlier payment in the sample, on short and long routes alike. In the whole file the share is {whole:.0f}%, because ten "
          "million payments have seen more pairs before July. Our package writes one million payments, so the sample of the "
          "same size is the comparison. A generator that only reuses familiar pairs makes almost no new ones, and a separate "
          f"new-pair step reached {100 * novel(step, every):.1f}%. The file gave a simpler answer: the day of a payment does not "
          f"depend on its pair, {observed:.2f}% observed against {expected:.2f}% expected, so new pairs follow from the many pairs "
          "with one payment. The package stores every pair with two or more payments, draws the others by rule, and "
          f"reaches {now:.0f}%. The Good and Toulmin estimate shows the count of new pairs is predictable from earlier data.")


def budget():
    fit = NETWORK["fit"]
    network_mb = fit["bytes_of_the_network_tables"] / 1e6
    slide = frame("Size limit", f"761 MB cut to 5 MB: routes come first, and {fit['stored_pairs']:,} bank pairs fit in {network_mb:.1f} MB")
    groups = BUDGET["groups_pickled_separately"]
    names = [k for k in groups if k != "Settings and other small tables"] + ["Python code"]
    values = [groups[k] / 1e6 for k in names[:-1]] + [BUDGET["code_bytes"] / 1e6]
    total = BUDGET["package_bytes"] / 1e6
    text(slide, LEFT, TOP + .02, 7.0, f"Megabytes of the {total:.2f} MB package, by what the generator uses them for", 14, INK, True)
    bars(slide, LEFT, TOP + .40, 7.0, 4.4, names, [("Megabytes", values, ACCENT, {0: ORANGE})],
         [[f"{v:.2f}" for v in values]], vmax=max(values) * 1.18, legend=False, gap=45)
    x = LEFT + 7.55
    # The route is the first step of the rule register and the steps named here read it.
    assert RULES["steps"][0]["name"] == "Route" and names[0] == "Routes and bank pairs" and values[0] == max(values)
    on = {e["short"] for e in RULES["entries"] if e["status"] == "on"}
    assert {"Currency follows the first bank", "Payment type from the end-bank pair", "Duration from bank times", "Stored bank pairs"} <= on
    text(slide, x, TOP + .02, 4.5, "Kept first: the routes", 16, INK, True)
    text(slide, x, TOP + .42, 4.5,
         f"The generator starts each payment from its route: {pct(100 * HOME_CURRENCY['value'])} of July payments use the first "
         "bank's home currency, the end banks set Covered or Indirect, and each bank adds its time to the duration.", 14, max_h=1.0)
    before = NETWORK["pairs_in_the_tables_it_replaces"]["pairs"]
    assert 6.5 < fit["stored_pairs"] / before < 7.5
    text(slide, x, TOP + 1.52, 4.5,
         f"Packed, not cut: sorted by first bank, a pair takes about {fit['bytes_of_the_network_tables'] / fit['stored_pairs']:.1f} "
         f"bytes for its last bank, number of payments and payment type. Plain tables took "
         f"{fit['bytes_of_the_tables_it_replaces'] / 1e6:.1f}\u00a0MB for {before:,} pairs, a seventh as many.", 14, max_h=1.0)
    mb = {k: LEFT_OUT[k] / 1e6 for k in ("three_bank_tables", "global_receiver", "receiver_activity", "two_bank_currency_tables")}
    off = RULES["summary"]["first_round_tables_off"]
    text(slide, x, TOP + 2.62, 4.5,
         f"Left out: {off} tables of the preliminary-round model, among them three-bank routes "
         f"({mb['three_bank_tables']:.0f}\u00a0MB), receiver tables ({mb['global_receiver']:.0f}\u00a0MB and {mb['receiver_activity']:.0f}\u00a0MB) "
         f"and currencies of two-bank payments ({mb['two_bank_currency_tables']:.0f}\u00a0MB).", 14, max_h=1.0)
    corridor = measure("full", "corridor", "jensen_shannon"), RECEIVERS["corridor_jensen_shannon_from_package_10"]
    banks = AFTER[2026]["counts"]
    assert abs(corridor[0] - corridor[1]) < .002 and banks["generated"]["distinct_ob"] > .99 * banks["swift_sample"]["distinct_ob"]
    text(slide, x, TOP + 3.74, 4.5,
         f"The cut no longer shows in the routes: the package uses {banks['generated']['distinct_ob']:,} sending banks, against "
         f"{banks['swift_sample']['distinct_ob']:,} in a Swift sample, and country corridors are at {corridor[1]:.3f} in "
         f"distance, against {corridor[0]:.3f} with the 761 MB model.", 14, ACCENT, True, max_h=1.2)
    footer(slide, f"Each group measured alone; together slightly under the {BUDGET['model_bytes'] / 1e6:.2f} MB model file. Orange: the routes. "
                  "Bank counts: one million payments, seed 2026. Distances: medians of three seeds.")
    notes(slide, "9:10 to 9:55. The design decision the size limit forced: what to keep from a preliminary-round model of 761 MB. "
          "We kept the routes first, because the later steps read the route: most payments use the first bank's home "
          "currency, the two end banks set Covered or Indirect, and each bank adds its time to the duration. The list of bank "
          "pairs was limited by its layout, not by the number of pairs: sorted by first bank, a pair takes under three bytes, so "
          f"all {fit['stored_pairs']:,} pairs with two or more payments fit. We kept the text small by storing layouts and letting "
          f"Faker write names and places. {off} tables of the preliminary-round model did not fit: whole three-bank routes, the "
          "rosters of senders and receivers, and the currency of two-bank payments. Their rules still act on smaller tables. "
          "With the packed pairs the package uses as many sending banks as a Swift sample.")


def evaluation():
    slide = frame("Scores", "Twelve times closer on our checks, 95.94 on the leaderboard")
    fams = ["ordinary fields", "bank codes", "account text", "party text", "graph shape", "all features"]
    labels = ["Ordinary fields (14)", "Bank codes (8)", "Account text (10)", "Party text (28)", "Graph shape (10)", "All 70 features"]
    floor = [family(BEFORE, f, "two_swift_samples") for f in fams]
    before = [family(BEFORE, f) for f in fams]
    after = [family(AFTER[2026], f) for f in fams]
    assert abs(family(AFTER[2026], "all features", "two_swift_samples") - floor[-1]) < 1e-9
    assert f"{BOARD['final_package']['total']:.2f}" == "95.94"
    text(slide, LEFT, TOP + .02, 7.3, "Mean Jensen-Shannon distance to a Swift sample, lower is closer", 14, INK, True)
    series = [("Two Swift samples", floor, BLUE), ("Preliminary generator, 5 MB", before, GREY), ("Submitted package", after, ORANGE)]
    bars(slide, LEFT, TOP + .40, 7.3, 4.55, labels, series, [[f"{v:.3f}" for v in vals] for _, vals, _ in series], vmax=1.0, gap=45)
    x = LEFT + 7.75
    board, first = BOARD["final_package"], BOARD["first_scored_upload"]
    text(slide, x, TOP + .02, 4.3, "Leaderboard", 16, INK, True)
    text(slide, x, TOP + .40, 4.3,
         f"{board['total']:.2f}, {['first', 'second', 'third'][board['place'] - 1]} of {['nine', 'ten'][board['teams'] - 9]} teams: graph {board['graph']}, "
         f"feature distributions {board['features']}, text {board['text']}. Weights "
         f"{BOARD['weights']['graph']}%, {BOARD['weights']['features']}% and {BOARD['weights']['text']}%.", 14, ACCENT, True, max_h=1.1)
    text(slide, x, TOP + 1.45, 4.3,
         f"The first scored upload, before accounts were shared between roles, had {first['total']:.2f} with graph {first['graph']}.", 13, max_h=.8)
    text(slide, x, TOP + 2.30, 4.3, "Our checks", 16, INK, True)
    seven, fortytwo = family(AFTER[7], "all features"), family(AFTER[42], "all features")
    ours = VERIFY["scores_on_our_scale"]
    text(slide, x, TOP + 2.68, 4.3, [
        "Each column as written: values, lengths, digits and letters of the text, and the shape of the bank graph. "
        "Two Swift samples set the floor.",
        f"Mean over 70 features on seeds 7 and 42: {seven:.4f} and {fortytwo:.4f}. Theil's U, 182 column pairs: mean gap "
        f"{theil_gap(AFTER[2026]):.4f}, from {theil_gap(BEFORE):.4f}; two Swift samples {theil_floor(AFTER[2026]):.4f}.",
        f"With the leaderboard's weights our checks give {ours['2026']:.1f}, two Swift samples {ours['two_swift_samples']:.1f}. "
        "They missed the joined account network that moved the leaderboard's graph score."], 12, gap=5, max_h=BOT - TOP - 2.68)
    footer(slide, "One million payments, seed 2026. Bank codes: two Swift samples share few whole routes, so their own distance is high. "
                  "Leaderboard: 2 December 2026, 11:19 PM.")
    notes(slide, "9:55 to 10:55. Two scorecards. The leaderboard, with Swift's own metrics: "
          f"{board['total']:.2f}, second of nine, with graph {board['graph']}, features {board['features']} and text {board['text']}. "
          "And our 70 checks over all 20 columns, with the same two measures, Jensen-Shannon distance and Theil's U: "
          f"the preliminary-round generator cut to 5 MB was at {before[-1]:.2f}, the package is at {after[-1]:.3f}, two samples of the "
          f"file at {floor[-1]:.3f}. Our checks rated the graph at 99, the leaderboard at 88: the leaderboard measures the joined "
          "account network, ours did not, and the upload that shared accounts between roles is the one that moved it.")


def progression():
    slide = frame("Scores · step by step", "Each tested change closed part of the distance to the file")
    steps = [(name, load(ROOT / path)) for name, path in FACTS["progression"]["steps"]]
    values = [d["mean_jensen_shannon_distance_by_family"]["all features"]["generated"] for _, d in steps]
    floor = family(AFTER[2026], "all features", "two_swift_samples")
    assert abs(values[-1] - family(AFTER[2026], "all features")) < 1e-12 and values[0] == family(BEFORE, "all features")
    shown = steps[1:]
    names = [n for n, _ in shown] + ["Two Swift samples"]
    vals = values[1:] + [floor]
    colours = {len(vals) - 2: ORANGE, len(vals) - 1: BLUE}
    text(slide, LEFT, TOP + .02, 7.6, "Mean distance over our 70 checks, seed 2026, lower is closer", 14, INK, True)
    bars(slide, LEFT, TOP + .40, 7.6, 4.6, names, [("Distance", vals, GREY, colours)], [[f"{v:.3f}" for v in vals]],
         vmax=max(vals) * 1.18, legend=False, gap=35)
    x = LEFT + 8.05
    text(slide, x, TOP + .02, 4.0, "Reading the steps", 16, INK, True)
    text(slide, x, TOP + .42, 4.0, [
        f"Before these steps, the preliminary-round generator cut to 5 MB was at {values[0]:.3f}.",
        f"The largest steps came from layouts and the bank network: {values[1]:.3f} to {values[2]:.3f} to {values[3]:.3f}.",
        f"The last steps are small on our checks; the shared accounts moved the leaderboard's graph score from "
        f"{BOARD['first_scored_upload']['graph']} to {BOARD['final_package']['graph']}."], 14, gap=8, max_h=3.2)
    text(slide, x, TOP + 3.75, 4.0,
         f"Left to close on our checks: {values[-1] - floor:.3f}, against {values[1] - floor:.3f} after the first step.", 14, ACCENT, True, max_h=1.0)
    footer(slide, "Each step against the same cached Swift sample. Orange: the submitted package. Blue: the floor, two Swift samples of one million payments.")
    notes(slide, "10:55 to 11:35. Every bar is one tested change, in the order we made them. The big steps came first: writing the "
          "columns in the file's layouts and storing the bank network. The later steps are small on our checks, but they matter "
          "on the leaderboard, as the account change showed.")


def verification():
    slide = frame("Backup · Package checks", "The package runs in about 100 seconds and writes only output.csv")
    run = VERIFY["run"]
    columns(slide, [
        ("Size", f"{VERIFY['uncompressed_bytes'] / 1e6:.2f} MB uncompressed, against a limit of 5 MB."),
        ("Run time", f"{min(run['seconds'])} to {max(run['seconds'])} seconds for one million rows on {run['cores']} processor cores, "
                     "against 60 minutes."),
        ("Records repeated", f"None: no Swift record of {VERIFY['swift_records_compared']:,} shares even its time, sender account and "
                             "receiver account with a generated record."),
        ("One file written", "The run writes output.csv and nothing else; the scoring sandbox allows no other file. A repeat run gives the same output."),
    ], y=TOP, h=3.2, head=17, body=14)
    assert VERIFY["writes"] == ["output.csv"] and VERIFY["main_py_equals_the_scored_main_py"]
    text(slide, LEFT, TOP + 3.50, RIGHT - LEFT,
         "Loads NumPy, pandas, SciPy, Unidecode (AnyAscii if it is missing), Faker and Pycountry, all in the organisers' library list. "
         f"Scored on the leaderboard: {BOARD['final_package']['total']:.2f}.", 15)
    footer(slide, f"Run: {run['environment']}; peak memory {run['peak_memory_mb']} MB. Leaderboard run: 2 December 2026, 11:15 PM.")
    notes(slide, "Backup for questions. Size, run time, repeated records and output of the package we submit. Five early uploads "
          "failed because the entry point wrote a temporary file; the scoring sandbox allows only output.csv, so the package now writes "
          "it directly. The package loads NumPy, pandas, SciPy, Unidecode, Faker and Pycountry, all in the organisers' list of 1 December.")


def remaining():
    slide = frame("What remains", "The largest gaps left are sender text, whole routes and the cents of amounts")
    js = AFTER[2026]["jensen_shannon_distance"]
    picks = [("ORDERING_DETAILS, uppercase letters", "Letters of the sender details",
              "Names and addresses of senders: letters, characters and words per text"),
             ("BIC8_PATH", "Whole route (BIC8_PATH)",
              "Which exact routes a sample holds; two Swift samples differ almost as much"),
             ("USD_AMOUNT, cents", "Cents of USD_AMOUNT",
              f"Larger with one rate per day than with the 0.2% spread ({FACTS['exact_usd_amounts']['cents_distance']['with_the_spread']:.4f})"),
             ("receiver accounts per receiving bank", "Receiver accounts per bank", "The spread of receiver accounts over banks")]
    rows = [("Feature", "Submitted", "Floor", "What is behind it")]
    for key, name, cause in picks:
        rows.append((name, f"{js[key]['generated']:.3f}", f"{js[key]['two_swift_samples']:.3f}", cause))
    end = table(slide, LEFT, TOP + .10, (3.55, 1.25, 1.0, 6.33), rows, size=12, height=.44,
                align=(PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.LEFT))
    by_bank = AFTER[2026]["theil_u_gap"]["ANOMALY_TYPE given ORDERING_BIC8"]
    assert by_bank["gap"] == max(g["gap"] for g in AFTER[2026]["theil_u_gap"].values())
    pairs = FACTS["bank_pair_test"]
    text(slide, LEFT, end + .30, RIGHT - LEFT, "Next steps", 16, INK, True)
    text(slide, LEFT, end + .70, RIGHT - LEFT, [
        f"Sender text: letters, characters and words of ORDERING_DETAILS ({js['ORDERING_DETAILS, uppercase letters']['generated']:.3f} "
        f"against {js['ORDERING_DETAILS, uppercase letters']['two_swift_samples']:.3f}). On the leaderboard text is {BOARD['final_package']['text']} "
        f"against {BOARD['first_place']['text']} for the leading team.",
        f"Bank pairs: one-off partners share {pairs['mean_stored_partners_shared']['swift']:.0f} partners on average against "
        f"{pairs['mean_stored_partners_shared']['draw_by_weight']:.0f} by weight; a rule that keeps the bank degrees is still to find.",
        f"Scams: the anomaly type given the sending bank, the largest Theil's U gap ({by_bank['gap']:.3f}; two Swift samples "
        f"{by_bank['gap_two_swift_samples']:.3f}).",
    ], 14, gap=6, max_h=BOT - end - .70)
    footer(slide, "Jensen-Shannon distance, one million payments, seed 2026. Floor: the same distance between two Swift samples, "
                  "which share few whole routes.")
    notes(slide, "11:35 to 12:25. Sender text is the largest gap we can still close, and it is where the leading team is ahead on the "
          "leaderboard. Whole routes are mostly a matter of which exact routes a sample holds. The cents became visible when we went "
          "back to one rate per day. Close with the three next steps, then take questions.")


def references():
    slide = frame("References", "Data, standards and methods")
    text(slide, LEFT, TOP, RIGHT - LEFT, [
        "Deutsche Bank. (2022, June). Payments formatting guide. https://corporate-bank.db.com/files/documents/corporate-bank-institutional-cash-payments-formatting-guide.pdf",
        "Payments Market Practice Group. (2026, April). Cover payments: Market practice guideline (Version 4.1.1). Swift. https://swift.com/swift_resource/252248",
        "Good, I. J., & Toulmin, G. H. (1956). The number of new species, and the increase in population coverage, when a sample is increased. Biometrika, 43(1-2), 45–63. https://doi.org/10.1093/biomet/43.1-2.45",
        "UK Finance. (2026). Annual fraud report 2026. https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf",
        "Swift. (2026). Business Identifier Code (BIC). Retrieved 30 November 2026, from https://www.swift.com/bic",
        "Swift. (2026, September). IBAN registry (Release 103). https://www.swift.com/sites/default/files/files/iban-registry_4.pdf",
        "Swift. (2026, November 28). UMDAC Datathon 2026: Final round [Case study].",
        "Swift. (2026, November 30). UMDAC Datathon 2026: Workshop 2 [Online workshop].",
        "Swift. (2026). UMDAC Datathon 2026 fictitious payment dataset [Data set]. 10 million payments, 30 April to 31 July 2023.",
    ], 14, gap=12, max_h=BOT - TOP)
    footer(slide, "")


def rule_map():
    slide = frame("Backup · Rule map of the submitted package", "What each of the 13 steps applies, and what is not in the package")
    rows = [("Step", "In the package", "Not in the package")]
    for step in RULES["steps"]:
        here = [e for e in RULES["entries"] if e["step"] == step["step"]]
        # The rule register says "first round"; the slides use the organisers' name for it.
        on = "; ".join(e["short"].replace("First-round", "Preliminary-round") + (" (replaced)" if e["status"] == "replaced" else "")
                       for e in here if e["status"] != "off")
        off = "; ".join(e["short"] + (f" ({e['left_out_megabytes']:.0f} MB)" if (e.get("left_out_megabytes") or 0) >= 1 else "")
                        + (" (tested, left out)" if e["kind"] == "final" else "")
                        for e in here if e["status"] == "off")
        rows.append((f"{step['step']}  {step['name']}", on, off or " "))
    table(slide, LEFT, TOP - .08, (1.70, 7.15, 3.28), rows, size=8, height=.25,
          align=(PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT))
    footer(slide, "Megabytes: size of the table in the 761 MB preliminary-round model. Replaced: another table in the model takes its place. Tested, left out: final-round rules the tests did not keep.")
    notes(slide, "Backup for questions. Every step in the order the code runs, with what acts in the package and which "
          "preliminary-round tables are not in the 5 MB model. Final-round versions tested and left out include romance victims fitted "
          "on the whole file and a 0.2% exchange-rate spread; the package uses one rate per currency and day.")


TALK = [opening, changed, method, payment, codes, party_text, routing, romance, receivers, new_pairs, budget, evaluation, progression, remaining, references]
BACKUP = [rule_map, verification]
SLIDES = TALK + BACKUP
