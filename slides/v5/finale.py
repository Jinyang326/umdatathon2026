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
from slide_kit import font, runs_of, n_lines, SAFE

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
FINAL = ROOT / "outputs/final_round_20261203/s21"   # the package the slides describe: s21, the third upload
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
TARGETED = load(FINAL / "targeted_routes.json")["files"]["output-2026.csv"]   # the package's routes; Swift values from the s15 record
PREVIOUS = load(NEW / "previous/targeted.json")["files"]["output-2026.csv"]
LEDGER = load(ROOT / "outputs/final/results_ledger.json")
RULES = load(FINAL / "package_rules.json")
RECEIVERS = load(FINAL / "receivers.json")
KW = load(FINAL / "company_keyword_lengths.json")
XLINE = load(FINAL / "sender_extra_line.json")
BOARD = FACTS["leaderboard"]
# SCORED is our latest scored upload. Until the package on the slides is scored, the slides name the upload the score belongs to.
SCORED = BOARD["final_package"]
SECOND = BOARD.get("second_scored_upload", SCORED)   # the upload that first shared accounts between roles
SCORED_IS_FINAL = SCORED["package"] == FACTS["package"]["name"]
BOARD_DATE = BOARD["as_of"]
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


PACE = 135      # words a minute: the talk has 10 minutes, questions the 5 after it
TALK_LIMIT = 570  # seconds of script; half a minute stays free for two handovers
CLOCK = [0]


def notes(slide, content, asked=()):
    """Speaker notes: what is said, with its time range at PACE, then short answers for questions on that slide."""
    if not content.startswith("Backup"):
        seconds = 5 * round(len(content.split()) * 60 / PACE / 5)
        start, end = CLOCK[0], CLOCK[0] + seconds
        CLOCK[0] = end
        content = f"{start // 60}:{start % 60:02d} to {end // 60}:{end % 60:02d}. {content}"
    if asked:
        content += "\n\nIf asked:\n" + "\n".join(f"- {answer}" for answer in asked)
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




def fill(cell, value, size, bold=False, color=INK, align=PP_ALIGN.LEFT):
    """Cell text with **bold** markup."""
    cell.text = ""
    para = cell.text_frame.paragraphs[0]
    para.alignment = align
    cell.text_frame.word_wrap = True
    for part, heavy in runs_of(value or " ", bold):
        run = para.add_run()
        run.text = part
        run.font.name, run.font.size, run.font.bold = "Arial", Pt(size), heavy
        run.font.color.rgb = RGBColor.from_string(color)


def fits(value, size, width, height, bold=False):
    need = n_lines(value or " ", size, width - .20, bold) * size * 1.2 / 72 + .08
    if need > height + .01:
        PROBLEMS.append(f"cell {need:.2f} in tall, row {height:.2f}: {value[:60]}")


def table(slide, x, y, widths, rows, size=13, height=.40, bold_rows=(0,), align=None, check=True):
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(height * len(rows)))
    grid_ = shape.table
    for column, width in zip(grid_.columns, widths):
        column.width = Inches(width)
    for i, row in enumerate(rows):
        grid_.rows[i].height = Inches(height)
        for j, value in enumerate(row):
            cell = grid_.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(INK if i == 0 else (LIGHT if i % 2 else PALE))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(.10)
            cell.margin_top = cell.margin_bottom = Inches(.03)
            fill(cell, value, size, i in bold_rows, "FFFFFF" if i == 0 else INK,
                 align[j] if align else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT))
            if check:
                fits(value, size, widths[j], height, i in bold_rows)
    return y + height * len(rows)


def grid(slide, y, widths, rows, body=13, head=13, row_h=.60, head_h=.42, styles=None):
    """A table across the slide: a dark header row, then rows with **bold** markup; styles[j] = (bold, colour) of column j."""
    styles = styles or [(False, INK)] * len(widths)
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(LEFT), Inches(y), Inches(sum(widths)),
                                   Inches(head_h + row_h * (len(rows) - 1)))
    g = shape.table
    for column, width in zip(g.columns, widths):
        column.width = Inches(width)
    for i, row in enumerate(rows):
        g.rows[i].height = Inches(head_h if i == 0 else row_h)
        for j, value in enumerate(row):
            cell = g.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(INK if i == 0 else (LIGHT if i % 2 else PALE))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(.10)
            cell.margin_top = cell.margin_bottom = Inches(.04)
            bold, color = (True, "FFFFFF") if i == 0 else styles[j]
            fill(cell, value, head if i == 0 else body, bold, color)
            fits(value, head if i == 0 else body, widths[j], head_h if i == 0 else row_h, bold)
    end = y + head_h + row_h * (len(rows) - 1)
    if end > BOT + .01:
        PROBLEMS.append(f"table ends at {end:.2f}: {rows[0][1]}")
    return end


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


ORDINAL = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}
TEAMS = {9: "nine", 10: "ten"}
Q = ROUTES["one_probability_rule"]["probability_of_a_further_bank"]
WHOLE = FACTS["account_network"]["whole_file"]
ALSO_RECEIVE = 100 * WHOLE["in_both_roles"] / WHOLE["sender_accounts"]
# How many times closer to the file than the preliminary-round generator cut to 5 MB, on our 70 checks, seed 2026.
CLOSER = family(BEFORE, "all features") / family(AFTER[2026], "all features")
assert 12 < CLOSER < 13


# ---------------------------------------------------------------- slides

def opening():
    slide = frame("Summary", "Three findings rebuild the payment generator")
    first, now = family(BEFORE, "all features"), family(AFTER[2026], "all features")
    floor = family(AFTER[2026], "all features", "two_swift_samples")
    assert abs(first / now - CLOSER) < 1e-12
    top_receiver = measure("submitted", "receiver_top_one", "reference") * 100
    board = BOARD["final_package"]
    main = 100 * ROUTES["Swift file"]["account_formats"]["share_of_account_places_in_the_bank_main_format"]
    y = text(slide, LEFT, TOP + .10, 11.6,
             "We build each payment **from its route**: currency, payment type and duration follow from it.", 24, INK)
    y = text(slide, LEFT, y + .12, 11.6,
         f"{'Leaderboard' if SCORED_IS_FINAL else 'Second upload'} **{board['total']:.2f}**", 18, ACCENT)
    columns(slide, [
        ("Columns have fixed layouts", [f"**All {FORMATS['swift_banks']:,}** bank codes: four digits, country, two characters",
                                        f"**{main:.1f}%** of accounts use their bank's **main format**",
                                        "Names and addresses as in **MT103**"]),
        ("The route decides", [f"Each further bank joins with **one probability**, {Q:.2f}",
                               f"**{100 * HOME_CURRENCY['value']:.1f}%** of payments in the first bank's **home currency**",
                               "The end banks fix **Covered or Indirect**"]),
        ("Customers repeat", [f"A bank's busiest receiver takes **{top_receiver:.0f}%** of its payments",
                              f"**{ALSO_RECEIVE:.0f}%** of sender accounts **also receive**"]),
    ], y=y + .25, h=5.80 - y - .25, head=17, body=14)
    footer(slide, "Team PEARSEN · Wei Min, Jinyang and Wee Ming · Swift final-round case study, 28 November 2026")
    notes(slide, "We are Team PEARSEN. We rebuilt Swift's payment generator from three findings. One: the columns have fixed layouts: "
          "BIC, IBAN, and the MT103 layout for names and addresses. Two: the route decides, so we build it first; currency, payment "
          "type and duration follow from it. Three: customers repeat; a bank's busiest receiver takes about "
          f"{top_receiver:.0f}% of its payments. Built in that order, the generator scores {board['total']:.2f} on the leaderboard.",
          asked=[f"Exact figures: {CLOSER:.1f} times closer; about {ALSO_RECEIVE:.0f}% of the accounts that send also receive."])


def changed():
    slide = frame("From rules to generator", "Building the generator changed two rules and answered three open questions")
    swift = FORMATS["Swift sample"]
    numbered = swift["party text: numbered lines 1/, 2/, 3/"]
    day = AFTER[2026]["jensen_shannon_distance"]["EPOCH_SECONDS, day"]
    day_before = BEFORE["jensen_shannon_distance"]["EPOCH_SECONDS, day"]["generated"]
    observed = 100 * EXPECTED["share_of_july_payments_on_a_pair_with_no_earlier_payment"]
    expected = 100 * EXPECTED["the_same_share_if_days_were_drawn_independently_of_the_pair"]
    net = FACTS["account_network"]
    victims = FACTS["scam_victims"]
    corr = victims["romance_counts_follow_bank_volume_correlation"]
    rows = [("", "Preliminary round", "Building the generator showed", "The rule now"),
            ("**Corrected**", "Text cut after **33** characters; 35 rejected",
             f"**{100 - numbered:.0f}%** of texts cut every **35**; 33 only in numbered lines", "**Two layouts**: 35 and 33"),
            ("**Replaced**", "Each week near a **round total**",
             f"Totals do not place the days: distance by day **{day_before:.2f}**, samples **{day['two_swift_samples']:.3f}**",
             "The file's **daily volumes**"),
            ("**Answered**", "New July bank pairs: **unresolved**",
             f"A payment's day does not depend on its pair: **{observed:.2f}%** seen, **{expected:.2f}%** expected",
             "**No new-pair step**: one-payment pairs by rule"),
            ("**In part**", "Who pays whom: **not recovered**",
             f"**{ALSO_RECEIVE:.0f}%** of sender accounts also receive; rank correlation **{net['swift_sample']['shared_strength_rank_corr']:.2f}**",
             "Receivers include senders, **coupled by rank**"),
            ("**In part**", "Scam victims: **unresolved**",
             f"Victims follow bank volume (**{corr['India']:.2f}** India, **{corr['China']:.2f}** China); "
             f"**{100 * victims['home_currency_share']:.1f}%** home currency", "Victims **by bank volume**, home currency")]
    end = grid(slide, TOP, (1.40, 3.05, 4.65, 3.03), rows, body=13, head=13, row_h=.64,
               styles=[(False, ACCENT), (False, MUTED), (False, INK), (False, INK)])
    footer(slide, "Preliminary statements as submitted on 19 November 2026. Day distance: Jensen-Shannon, one million payments, seed 2026. "
                  "Sender accounts: whole file; rank correlation: a Swift sample of one million.")
    notes(slide, "The preliminary round gave us 21 rules. Building the generator tested them again: a generator that follows a wrong "
          "rule shows it at once. Two rules changed. We had rejected a 35-character limit; in fact "
          f"{100 - numbered:.0f}% of texts are cut every 35 characters, and only numbered lines use 33. "
          "And round weekly totals do not say which day a payment falls on, so the generator uses the file's daily volumes. Three "
          "open questions got answers: new bank pairs are not a July event; most accounts that send also receive; and romance "
          "victims follow bank volume and pay in their home currency.",
          asked=["Hypotheses: 35 written before we opened the file; 11 supported, 10 revised, 5 rejected, 9 not tested.",
                 f"Day and pair: {observed:.2f}% observed against {expected:.2f}% expected."])


def method():
    slide = frame("Method", "Each change to the generator was a test written down before it ran")
    columns(slide, [
        ("1  Rule or gap", ["A preliminary **rule**, or a **gap** in our checks", "Fitted **before July**, checked **on July**",
                            "Daily **exchange rates** are reference data: read for **every day**"]),
        ("2  Card first", ["The change and its **keep rule**, written **before the run**"]),
        ("3  Score", ["**70** distribution checks", "**182** column pairs, Theil's U", "Floor: **two Swift samples**"]),
        ("4  Guards", ["**No Swift record** repeated", "Writes **only output.csv**", "**Same output** on every run"]),
    ], y=TOP, h=3.0, head=16, body=14)
    summary = RULES["summary"]
    on, total = summary["final_round_additions_on"], summary["final_round_additions"]
    text(slide, LEFT, TOP + 3.25, RIGHT - LEFT,
         "**Finding a rule:** **35** hypotheses written before opening the file, each against a simpler explanation; **11** supported, "
         "**10** revised, **5** rejected, **9** not tested.", 15, INK, max_h=.62)
    text(slide, LEFT, TOP + 3.95, RIGHT - LEFT,
         "**Keep rule:** the total improves and **no check gets worse** by more than two Swift samples differ.", 15, INK)
    text(slide, LEFT, TOP + 4.38, RIGHT - LEFT,
         f"**{on}** final-round additions act in the package; **{total - on}** were tested and left out.", 15, ACCENT)
    footer(slide, "Floor: the same distance between two Swift samples of one million payments.")
    notes(slide, "We found the rules from 35 hypotheses, written before opening the file. Each had to beat a simpler explanation, "
          "and was fitted on payments before July and checked on July; 21 rules came out. We built the generator the same "
          "way: every change starts from a rule or from a gap our checks showed. We write the change and its keep rule before the "
          "run, so the result cannot change the rule afterwards. Each run is scored on 70 checks, against a floor: the distance "
          "between two samples of Swift's own file. "
          f"About {round(on, -1)} additions passed; about {round(total - on, -1)} more were tested and left out.",
          asked=[f"Exact counts: {on} additions act in the package; {total - on} were tested and left out.",
                 "A guard that came from failure: five early uploads crashed until we found that the scoring sandbox allows no file "
                 "except output.csv.",
                 "Keep rule: the total improves on three seeds, and no check gets worse by more than two Swift samples differ.",
                 "Fitting: rules were fitted on payments before July and checked on July; layouts and reference data, such as the "
                 "bank network and the daily exchange rates, are read from the whole file."])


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
              ("Sender text by account rank", "Text punctuation and numbers", "Sender text by rank, punctuation, numbers"),
              ("Names by language and whole words", "Fitted lengths written exactly", "Names by language, whole words, exact lengths"),
              ("Names by language, whole words, exact lengths", "Long company keywords", "Names by language, whole words, exact lengths"),
              ("Names by language, whole words, exact lengths", "Piece lengths from the file", "Names by language, whole words, file lengths"),
              ("IBAN body with the bank's digits", "_FAKE_ prefix and zero-padded digits", "IBAN body, _FAKE_ prefix, zero-padded digits"),
              ("First digit of receiver numbers", "Account numbers in the country's range", "Account numbers: country range, first digit"),
              ("Account numbers: country range, first digit", "Short account formats as written", "Account numbers: range, first digit, short formats"),
              ("Party text in the Swift layout", "Party written as its bank code", "Party text in the Swift layout, or the bank code"),
              ("Senders by bank: fitted count", "One-time senders", "Senders by bank: fitted count, one-time senders"),
              ("IBAN body, _FAKE_ prefix, zero-padded digits", "IBAN check digits from the serial", "IBAN body, check digits, _FAKE_ prefix, zeros"),
              ("Party text by country, Arabic-script names", "Numbered lines by country", "Text by country, numbered lines, Arabic names"),
              ("USD tens and hundreds by size", "Non-USD amounts rounded", "Rounding: USD tens and hundreds, non-USD units"),
              ("Short durations by number of banks", "Covered durations by number of banks", "Short and Covered durations by number of banks")]
    for items in listed:
        for keep, drop, label in merges:
            k = [i for i, e in enumerate(items) if e["short"] == keep]
            d = [i for i, e in enumerate(items) if e["short"] == drop]
            if k and d:
                assert items[k[0]]["kind"] == items[d[0]]["kind"] == "final" and items[k[0]]["status"] == items[d[0]]["status"] == "on"
                items[k[0]] = dict(items[k[0]], short=label)
                del items[d[0]]
    assert [e["short"] for items in listed for e in items if e["status"] == "replaced"] == ["Weekly totals near round targets"]
    rows = [max(len(items) for items in listed[r * 3:r * 3 + 3]) for r in (0, 1)]
    # The line pitch comes from the room the two rows have; the text must clear it (a line of 10 points needs 10.4).
    gap, step_h = .30, min(.168, (BOT + .03 - TOP - 2 * .46 - .20 - .62) / sum(rows))
    size = 11 if step_h * 72 >= 11.9 else 10
    if step_h * 72 < size * 1.04: PROBLEMS.append(f"payment slide: lines of {size} points on a pitch of {step_h * 72:.1f}")
    heights = [.46 + step_h * n for n in rows]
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
    end = y + .32 + .30
    if end > BOT + .03: PROBLEMS.append(f"payment slide ends at {end:.2f}")
    text(slide, LEFT, y + .32, RIGHT - LEFT,
         f"**{summary['numbered_rules_on']} of {summary['numbered_rules']}** preliminary rules act · **{replaced}** replaced by daily "
         f"volumes · **{summary['first_round_tables_off']}** tables left out of the 5 MB model", 15, ACCENT)
    footer(slide, f"Rules marked as acting were confirmed in a run of {RULES['traced_rows']:,} payments.")
    notes(slide, "The generator builds a payment in six steps. The route comes first, because parties, "
          "currency, time, amount and duration all read the route and the countries of its banks. Events such as scams come next, "
          "and the text fields are written last. Most of what the final round added is in the route and in the fields. "
          f"{summary['numbered_rules_on']} of our {summary['numbered_rules']} preliminary rules act in the package.",
          asked=["The one rule replaced: weekly totals near round targets; the package uses the file's daily volumes."])


def codes():
    slide = frame("Business rule · Bank codes and accounts", "Bank codes and accounts follow BIC and IBAN layouts, a main format per bank")
    swift, earlier, now = FORMATS["Swift sample"], FORMATS["Earlier package"], FORMATS["Submitted package"]
    chip(slide, LEFT, TOP + .02, "exact")
    text(slide, LEFT, TOP + .42, 6.4, "Bank code (BIC8)", 16, INK, True)
    segments(slide, LEFT, TOP + .82, [(4, "1234", "Four digits"), (2, "CC", "Country"), (2, "XX", "Two characters")], unit=.48)
    text(slide, LEFT, TOP + 1.82, 6.3, f"The BIC layout: **all {FORMATS['swift_banks']:,}** banks use **four digits** as the prefix", 14)
    text(slide, LEFT, TOP + 2.66, 6.4, "Account (IBAN)", 16, INK, True)
    segments(slide, LEFT, TOP + 3.06, [(5, "_FAKE_", "Prefix"), (2, "CC", "Country"), (3, "kk", "Check digits"),
                                        (3, "1234", "Bank's digits"), (5, "00000000", "Eight zeros"), (4, "serial", "Six digits")], unit=.30)
    ibans = sum(ACCOUNTS["swift_file"][role]["iban"] for role in ("sender", "beneficiary"))
    CHECK = FACTS["iban_check_digits"]
    assert CHECK["swift_file_iban_places"] == CHECK["swift_file_places_following_the_rule"] == ibans
    assert CHECK["package_iban_places"] == CHECK["package_places_following_the_rule"]
    assert all(ACCOUNTS["swift_file"][role]["iban"] == ACCOUNTS["swift_file"][role]["iban_with_bank_digits_eight_zeros_six_digits"]
               for role in ("sender", "beneficiary"))
    text(slide, LEFT, TOP + 4.06, 6.3, f"**All {ibans / 1e6:.1f} million** IBANs: the bank's digits, **eight zeros**, six digits", 14)
    x = LEFT + 6.85
    main = lambda name: ROUTES[name]["account_formats"]["share_of_account_places_in_the_bank_main_format"] * 100
    text(slide, x, TOP + .02, 5.3, "Shares of records, 300,000 per file", 14, INK, True)
    rows = [("", "Swift", "Preliminary, 5 MB", "Submitted"),
            ("Bank codes found in the file", "100%", pct(earlier["bank codes found in the Swift file"], 0), pct(now["bank codes found in the Swift file"], 0)),
            ("Accounts starting _FAKE_", pct(swift["accounts starting with _FAKE_"], 0), pct(earlier["accounts starting with _FAKE_"], 0), pct(now["accounts starting with _FAKE_"], 0)),
            ("IBANs in the file's layout", pct(swift["IBAN accounts with bank number, eight zeros and serial"], 0), "none", pct(now["IBAN accounts with bank number, eight zeros and serial"], 0)),
            ("IBANs passing MOD 97-10", pct(swift["IBAN accounts passing the MOD-97 check"]), "none", pct(now["IBAN accounts passing the MOD-97 check"])),
            ("In the bank's main format", pct(main("Swift file")), pct(main("Earlier package"), 0), pct(main("Submitted package")))]
    end = table(slide, x, TOP + .45, (2.3, .8, 1.16, 1.04), rows, size=12, height=.42, check=False)
    text(slide, x, end + .30, 5.3,
         f"**Differs from reality:** the check digits are the **last six digits modulo 97**, in all "
         f"{CHECK['swift_file_iban_places'] / 1e6:.1f} million IBAN places; real ones come from MOD 97-10, which "
         f"**{pct(swift['IBAN accounts passing the MOD-97 check'])}** pass.", 13, ACCENT, max_h=1.0)
    footer(slide, "BIC: Swift (2026). IBAN: Swift (2026), IBAN Registry, Release 103. 1234, CC, XX, kk and serial are placeholders. "
                  "Last table row: every record of each file.")
    one = ROUTES["Swift file"]["account_formats"]
    notes(slide, "The first rule is fixed layouts. The raw values show it: every bank code "
          "has the BIC layout, and every IBAN carries its bank's four digits, eight zeros and a six-digit number. Each bank writes "
          "almost all its accounts in one main format. Our preliminary generator wrote bank codes that are not in the file; the "
          "package writes only codes that are.",
          asked=[f"Check digits: in the file they are the last six digits modulo 97, in all {CHECK['swift_file_iban_places']:,} IBAN "
                 "places, before July and in July. The package writes them the same way. A real IBAN computes them over the whole "
                 "account, and only about one in a hundred of the file's IBANs passes that check.",
                 f"Formats: {one['banks_with_one_format']:,} of {one['banks']:,} banks use a single account format; the rest add a "
                 "second one for some receivers.",
                 "The six digits: each account of a bank has its own number inside its country's range. In the file some ranges "
                 "hold more accounts than others, most of all for accounts used many times. We have not rebuilt that."])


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
    text(slide, LEFT, TOP + 4.18, 6.3,
         "As in **MT103** fields 50 and 59: up to **4 × 35** characters, or numbered lines of **33**", 14, max_h=.7)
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
    text(slide, x, TOP + 3.70, 5.38, [
        f"A text of one short code is the **party's own bank code**: **all {one_code:,}** such sender texts",
        "Layouts from the file, **Faker** names and places; the **20 busiest senders** of a bank keep the shapes of their rank"],
         14, ACCENT, gap=8, max_h=1.25)
    footer(slide, "Message layout: Deutsche Bank (2022), MT103 fields 50a and 59a.")
    cut = "party text: longest line exactly 35 characters"
    notes(slide, "The second rule: names and addresses follow the Swift payment message. Every text is uppercase: one string cut every "
          "35 characters, or numbered lines of 33, exactly the MT103 customer fields. So we store layouts, not text: the layout comes "
          "from the file, and Faker writes the names and places. The longest line has exactly 35 characters in "
          f"{now[cut]:.0f}% of records, against {swift[cut]:.0f}% in the file. The busiest senders of each bank also keep the "
          "shape of their text.",
          asked=["Tokens: the token column is the recipe for the text, and a text that is one short code is always the party's own "
                 "bank code.",
                 f"Sender texts of five lines: {LINES['Submitted package']['ORDERING_DETAILS']['5']:.1f}% in the package, "
                 f"{LINES['Swift file']['ORDERING_DETAILS']['5']:.1f}% in the file. Names are spelled with Unidecode, as in the file."])


def routing():
    slide = frame("Business rule · Routing", "A route adds banks by one probability, and its bank pair fixes the payment type")
    rule = ROUTES["one_probability_rule"]
    assert abs(Q - 0.3677) < .0005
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
    text(slide, LEFT, 4.15, 6.45, [
        f"Further bank: **{Q:.2f}**, **whatever the sending bank** (Theil's U {TARGETED['theil_u'][theil]['swift']:.3f} in a sample, "
        f"{TARGETED['theil_u'][theil]['generated']:.3f} in the package)",
        f"Middle banks **by how busy**: the top 50 hold **{100 * TARGETED['counts'][middle]['generated']:.0f}%** of places "
        f"(sample **{100 * TARGETED['counts'][middle]['swift']:.0f}%**, before **{100 * PREVIOUS['counts'][middle]['generated']:.0f}%**)"],
         14, gap=10, max_h=BOT - 4.15)
    x = LEFT + 7.06
    text(slide, x, TOP + .05, 4.91, "Payment type from the bank pair", 16, INK, True)
    cohort = OCCUPANCY["source"]["all"]
    known = cohort["payments"] - cohort["payments_on_new_pairs"]
    test = next(e for e in LEDGER if e["metric"] == "Type accuracy on covered records")
    assert test["errors"] == 0 and test["value"] == 1.0 and test["excluded"] == cohort["payments_on_new_pairs"]
    fit = NETWORK["fit"]
    assert fit["pairs_with_both_payment_types_on_three_or_more_banks"] == 0
    PAIRS = FACTS["payment_type_pairs"]
    assert PAIRS["pairs_with_both_types"] == 0 and PAIRS["pairs_with_a_payment_on_three_or_more_banks"] == fit["pairs_with_a_payment_on_three_or_more_banks"]
    text(slide, x, TOP + .50, 4.91, [
        f"On a known pair, **all {known:,}** July payments get the right type",
        f"**None** of the {PAIRS['pairs_with_two_or_more_such_payments']:,} pairs with two or more payments on three or more banks has **both types**",
        "A pair with no stored type takes the first bank's **Covered share**"], 15, gap=10, max_h=2.6)
    chip(slide, x, 4.42, "reading")
    text(slide, x, 4.82, 4.91, "A **standing arrangement** between correspondent banks saves choosing a method for each payment.", 15, ACCENT)
    footer(slide, "Bank count: whole Swift file and seed 2026. Theil's U and middle places: one million payments. "
                  "Payment-type test: rules fitted before July, checked on July routes of three or more banks.")
    notes(slide, "The third rule is the route. A route has two banks, and each further bank joins with one probability, "
          f"{Q:.2f}, whatever the sending bank. That single number gives the file's share of each route length to within a tenth of a percentage point. "
          "On routes of three or more banks, the pair of end banks fixes Covered or Indirect: "
          f"checked on July, the rule was right for all {known:,} payments on a known pair. We read this as a "
          "standing arrangement between correspondent banks.",
          asked=["Middle banks are drawn by how busy they are. Before these rules the sending bank said too much about the bank "
                 "count, and a few busy banks took almost every middle place.",
                 "A pair with no stored type takes its first bank's Covered share.",
                 "The customer's bank: 1 payment in 20 names a bank that is not on the route, and 95% of those banks are abroad; the "
                 "currency and the hour follow the first bank, the amount and the account follow the customer's bank."])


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
    text(slide, x, 2.25, 4.93, "Fitted on **341** earlier pairs; accounts, dates and growth **held fixed**", 15)
    for i, (version, label, glyph, color) in enumerate((("v9", "Ordinary amount, shifted", "◆", "A04F07"),
                                                        ("v10", "Separate opening amount", "●", BLUE))):
        values = [run["july"][version]["median_usd"] for run in ROMANCE.values()]
        text(slide, x, 3.20 + .56 * i, 4.93, f"{glyph}  {label}: USD {min(values):.0f} to {max(values):.0f}", 15, color, True)
    chip(slide, x, 4.42, "reading")
    text(slide, x, 4.82, 4.93, "A **small first transfer** builds trust; later payments grow about **1.5 times**.", 15, ACCENT)
    footer(slide, "Three runs of ten million payments; each line joins the same seed. July: 159 pairs in the file, 131 to 150 per run.")
    notes(slide, "The fourth rule: romance scams start small. Our ordinary amount rule opened a series at about USD 300; the file "
          "opens at about USD 40. So the first payment has its own fitted amount, and later payments grow about one and a half times. "
          "Our reading: a small first transfer builds trust.",
          asked=["The test kept the accounts, dates and growth of each series the same and changed only the opening amount."])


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
          + [(k, f"{v['distinct_sacct']:,}", f"{v['distinct_racct']:,}") for k, v in counts], size=12, height=.33, check=False)
    x = LEFT + 7.0
    fit = NETWORK["receiver_structure"]["fit"]
    net = FACTS["account_network"]
    sw, ours = net["swift_sample"], net["final_package"]
    text(slide, x, TOP + .02, 5.1, "How the generator draws them", 16, INK, True)
    text(slide, x, TOP + .45, 5.1, [
        f"Busiest receiver per bank and customer type: median **{fit['p1_median_n20']:.0%}**, then a long tail",
        f"Senders **also receive**: **{sw['shared']:,}** accounts in a sample, **{ours['shared']:,}** in the package",
        f"Rank correlation of sent and received: **{sw['shared_strength_rank_corr']:.2f}** and **{ours['shared_strength_rank_corr']:.2f}**"],
         14, gap=8, max_h=2.3)
    chip(slide, x, TOP + 2.85, "reading")
    text(slide, x, TOP + 3.23, 5.1, "**Payroll, suppliers and family support** pay the same accounts again and again.", 14, ACCENT)
    back = (f"**Payments back:** **{100 * ours['reciprocal_pairs']:.2f}%** of account pairs against **{100 * sw['reciprocal_pairs']:.2f}%**, "
            "after **swapping receivers** between matching accounts"
            if ours["reciprocal_pairs"] > .95 * sw["reciprocal_pairs"] else
            f"**Limit:** payments back are still rarer, **{100 * ours['reciprocal_pairs']:.2f}%** of account pairs against "
            f"**{100 * sw['reciprocal_pairs']:.2f}%**")
    text(slide, x, TOP + 4.05, 5.1, back, 13, max_h=.8)
    footer(slide, "Busiest receiver: unlabelled July payments, weighted by payments; Swift and preliminary: median of three seeds; package: seed 2026. "
                  "Accounts in both roles: a Swift sample of a tenth of the file. Fitted on payments before July.")
    shares = [v * 100 for _, v, _ in chart]
    notes(slide, "The fifth rule: customers repeat. Cut to 5 megabytes, our preliminary generator gave almost every payment a new receiver: "
          f"a bank's busiest receiver got {shares[2]:.0f}% of its payments, against {shares[0]:.0f}% in a Swift sample. A busiest "
          f"receiver per bank, with a long tail behind it, brings the share to {shares[3]:.0f}%. The leaderboard then pointed "
          "to a second rule: accounts that send also receive. Coupling the two roles by rank raised our graph score from "
          f"{BOARD['first_scored_upload']['graph']} to {SECOND['graph']}. Our reading: payroll, suppliers and family support pay "
          "the same accounts again and again.",
          asked=[f"Accounts in both roles: {ours['shared']:,} in the package, {sw['shared']:,} in a Swift sample; the busiest senders "
                 "are also the busiest receivers.",
                 f"Payments back: {100 * net['scored_s15']['reciprocal_pairs']:.2f}% of account pairs before; swapping receivers of "
                 f"the same bank, customer type, country and account format brings them to {100 * ours['reciprocal_pairs']:.2f}%.",
                 f"Repeat payments to an earlier payee: {100 * RECEIVERS['sender_payee_repeat_share']:.1f}% against "
                 f"{100 * RECEIVERS['swift_sample']['sender_payee_repeat_share']:.1f}%."])


def novel(name, key):
    return median(NOVEL[name][str(seed)][key] for seed in SEEDS if str(seed) in NOVEL[name])


STEP = "Package with the new-pair step (SHA-256 215e7f8f)"


def new_pairs():
    every, longer = "share_of_july_payments_on_new_pairs", "share_of_july_payments_three_or_more_banks_on_new_pairs"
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
             STEP: "With a separate new-pair step", "Submitted package": "Submitted: stored pairs and one rule"}
    rows = [("July payments to a new pair", "All routes", "Three or more banks")]
    rows += [(shown, pct(100 * novel(name, every)), pct(100 * novel(name, longer))) for name, shown in names.items()]
    end = table(slide, LEFT, TOP + .20, (4.1, 1.35, 1.35), rows, size=13, height=.46, bold_rows=(0, 1, 4), check=False)
    stored = 100 * fit["payments_on_stored_pairs"] / fit["payments"]
    text(slide, LEFT, end + .30, 6.8, [
        f"**{fit['stored_pairs']:,}** pairs with two or more payments **stored**: **{pct(stored)}** of payments",
        f"**{fit['pairs_not_stored']:,}** one-payment pairs **drawn by rule**: first bank, last bank's country, a new partner"],
         14, gap=10, max_h=BOT - end - .30)
    x = LEFT + 7.43
    text(slide, x, TOP + .20, 4.58, "Why no separate step is needed", 17, INK, True)
    july = [100 * v for v in EXPECTED["share_of_payments_in_july_by_size_of_pair"].values()]
    assert len(july) == 3 and max(july) - min(july) < .1
    projection = OCCUPANCY["source_projections"]["July"]
    assert projection["test_payments_supplied"] == OCCUPANCY["source"]["all"]["payments"]
    text(slide, x, TOP + .75, 4.58, [
        f"A payment's day ignores its pair: **{pct(observed, 2)}** seen, **{pct(expected, 2)}** expected",
        f"Good and Toulmin estimate: **{projection['estimated_new_pairs']:,}** new pairs, **{projection['actual_new_pairs']:,}** seen"],
         15, gap=12, max_h=2.0)
    text(slide, x, TOP + 2.85, 4.58,
         f"July holds **{min(july):.1f}% to {pct(max(july))}** of pairs of every size: **no July effect**; new pairs come from the "
         "many small pairs.", 15, ACCENT, max_h=1.3)
    footer(slide, "Table: one million payments each; medians of three seeds, the submitted package seed 2026. New pair: first and last bank "
                  "with no earlier payment in the same file. Estimate: Good and Toulmin (1956), routes of three or more banks, whole file.")
    notes(slide, f"The sixth rule: new bank pairs. In a Swift sample of one million payments, {swift:.0f}% of July payments go to a "
          "pair of banks never seen before in that sample. Our first answer, a separate new-pair step, reached only "
          f"{100 * novel(STEP, every):.1f}%. The file gave a simpler answer: a payment's day does not depend on its pair, so new "
          "pairs simply come from the many pairs with a single payment. The package stores every pair with two or more payments, "
          f"draws the others by rule, and reaches {now:.0f}%.",
          asked=[f"Why {swift:.0f}% and not {whole:.0f}%: in the whole file the share is {whole:.0f}%, because ten million payments "
                 "have seen more pairs before July; the package writes one million, so a sample of that size is the comparison.",
                 f"Day and pair: {observed:.2f}% observed against {expected:.2f}% expected.",
                 "The Good and Toulmin estimate predicts the count of new pairs from earlier data."])


def practice():
    slide = frame("Real banking practice", "The file copies real message layouts and simplifies routes, rates and timing")
    real = FACTS["real_practice"]
    share = ROUTES["Swift file"]["bank_count"]
    two = 100 * share["share_by_bank_count"]["2"]
    middle = share["mean_bank_count"] - 2
    first = 100 * real["file_first_bank_share_of_two_bank_durations"]["value"]
    indirect = 100 * real["file_indirect_share"]["value"]
    passing = FORMATS["Swift sample"]["IBAN accounts passing the MOD-97 check"]
    rows = [("", "In the file", "In real banking", "Match"),
            ("**Party text**", "Running text cut at **35**, numbered lines at **33**",
             "MT103 fields 50K and 59: **4 × 35** characters; 50F and 59F: numbered lines of **33**", "**Matches**"),
            ("**Exchange rate**", "**One rate** per currency and day, for every payment",
             "Reference rates **once a working day**, for information, **not for transactions**", "**In part**"),
            ("**Payment type**", f"The end-bank pair **fixes** the type; **{indirect:.1f}%** Indirect",
             "The sending bank decides **per payment**; most settle **serially**", "**In part**"),
            ("**Intermediaries**", f"**{two:.0f}%** of payments have none; **{middle:.2f}** on average", "**Just over one** on average", "**Differs**"),
            ("**Duration**", f"The first bank explains **{first:.0f}%** of two-bank durations", "Delays mostly at the **beneficiary bank**", "**Differs**"),
            ("**Romance scams**", "Series of **2 to 8** payments, the first small", "**9.7** payments per scam on average", "**Differs**"),
            ("**IBAN check**", f"Check digits: the **last six digits modulo 97**; **{passing:.1f}%** pass MOD 97-10", "Check digits **computed by MOD 97-10**", "**Differs**")]
    end = grid(slide, TOP, (1.95, 4.05, 4.88, 1.25), rows, body=13, head=13, row_h=.52,
               styles=[(False, INK), (False, INK), (False, INK), (False, ACCENT)])
    chip(slide, LEFT, end + .20, "reading")
    text(slide, LEFT + 1.38, end + .17, RIGHT - LEFT - 1.38,
         "A generator built **from rules**: it copies **layouts** and draws **routes and times** more simply.", 15, ACCENT)
    footer(slide, "Deutsche Bank (2022), MT103; ECB, euro reference rates; Nilsson et al. (2022), BIS; PMPG (2026), cover payments 4.1.1; "
                  "UK Finance (2026); Swift (2026), IBAN Registry. Indirect share: routes of three or more banks.")
    notes(slide, "Compared with real banking, the layouts match the MT103 standard. Two things match in part: "
          "the ECB also publishes one reference rate per currency each working day, but for information, not for transactions; and a real "
          "bank chooses the payment type for each payment, where the file fixes it by bank pair. Others differ: "
          f"{two:.0f}% of the file's payments have no intermediary bank; real payments pass through just over one. Our reading: "
          "the file comes from a generator built from rules. It copies real layouts and simplifies routes, rates and timing. "
          "So we rebuilt it the same way, rule by rule.",
          asked=["Duration: real delays sit mostly at the beneficiary bank; in the file the first bank explains most of the duration.",
                 "Romance scams: real ones average 9.7 payments; the file's series have 2 to 8.",
                 f"Payment type: {indirect:.0f}% of the file's long routes are Indirect, and most real payments also settle serially."])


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
    before = NETWORK["pairs_in_the_tables_it_replaces"]["pairs"]
    assert 6.5 < fit["stored_pairs"] / before < 7.5
    mb = {k: LEFT_OUT[k] / 1e6 for k in ("three_bank_tables", "global_receiver", "receiver_activity", "two_bank_currency_tables")}
    off = RULES["summary"]["first_round_tables_off"]
    corridor = measure("full", "corridor", "jensen_shannon"), RECEIVERS["corridor_jensen_shannon_from_package_10"]
    banks = AFTER[2026]["counts"]
    assert abs(corridor[0] - corridor[1]) < .002 and banks["generated"]["distinct_ob"] > .99 * banks["swift_sample"]["distinct_ob"]
    y = TOP + .02
    for head, body in (("Routes first", "Currency, type and duration **read the route**"),
                       ("Packed, not cut", f"**{fit['bytes_of_the_network_tables'] / fit['stored_pairs']:.1f} bytes** a pair: "
                                           f"**{fit['stored_pairs']:,}** pairs, **seven times** as many as plain tables"),
                       ("Left out", f"**{off}** tables, among them three-bank routes (**{mb['three_bank_tables']:.0f} MB**) "
                                    f"and receiver rosters (**{mb['global_receiver'] + mb['receiver_activity']:.0f} MB**)")):
        text(slide, x, y, 4.5, head, 16, INK, True)
        y = text(slide, x, y + .36, 4.5, body, 14, max_h=.8) + .22
    text(slide, x, y + .05, 4.5,
         f"**{banks['generated']['distinct_ob']:,}** sending banks, sample **{banks['swift_sample']['distinct_ob']:,}**; corridors "
         f"**{corridor[1]:.3f}**, the 761 MB model **{corridor[0]:.3f}**", 14, ACCENT, max_h=BOT - y - .05)
    footer(slide, f"Each group measured alone; together slightly under the {BUDGET['model_bytes'] / 1e6:.2f} MB model file. Orange: the routes. "
                  "Bank counts: one million payments, seed 2026. Corridor distances: medians of three seeds.")
    notes(slide, "The size limit forced our main design decision: what to keep from a model of 761 megabytes. We kept the routes first, "
          "because currency, payment type and duration read the route. The workaround was to pack, not to cut: sorted by first bank, "
          f"a pair takes under three bytes, so all {fit['stored_pairs']:,} pairs with two or more payments fit. "
          f"{off} tables did not fit; their rules still act through smaller tables.",
          asked=["Packed pairs: seven times as many as plain tables held.",
                 "Left out: whole three-bank routes, the rosters of senders and receivers, and the currency of two-bank payments "
                 f"({mb['two_bank_currency_tables']:.0f} MB).",
                 "The text stays small because the model stores layouts and Faker writes names and places."])


def evaluation():
    slide = frame("Scores", f"{CLOSER:.1f} times closer on our checks, {SCORED['total']:.2f} "
                            + ("on the leaderboard" if SCORED_IS_FINAL else "for the second upload"))
    fams = ["ordinary fields", "bank codes", "account text", "party text", "graph shape", "all features"]
    labels = ["Ordinary fields (14)", "Bank codes (8)", "Account text (10)", "Party text (28)", "Graph shape (10)", "All 70 features"]
    floor = [family(BEFORE, f, "two_swift_samples") for f in fams]
    before = [family(BEFORE, f) for f in fams]
    after = [family(AFTER[2026], f) for f in fams]
    assert abs(family(AFTER[2026], "all features", "two_swift_samples") - floor[-1]) < 1e-9
    assert SCORED_IS_FINAL or (SCORED["package"], f"{SCORED['total']:.2f}") == ("s15", "95.94")
    text(slide, LEFT, TOP + .02, 7.3, "Mean Jensen-Shannon distance to a Swift sample, lower is closer", 14, INK, True)
    series = [("Two Swift samples", floor, BLUE), ("Preliminary generator, 5 MB", before, GREY), ("Submitted package", after, ORANGE)]
    bars(slide, LEFT, TOP + .40, 7.3, 4.55, labels, series, [[f"{v:.3f}" for v in vals] for _, vals, _ in series], vmax=1.0, gap=45)
    x = LEFT + 7.75
    board, first = BOARD["final_package"], BOARD["first_scored_upload"]
    text(slide, x, TOP + .02, 4.3, "Leaderboard" if SCORED_IS_FINAL else "Leaderboard, second upload", 16, INK, True)
    text(slide, x, TOP + .38, 4.3, f"**{board['total']:.2f}**", 36, ACCENT)
    groups = board.get("graph") is not None
    text(slide, x + 1.95, TOP + .58, 2.35, "Third upload" if SCORED_IS_FINAL else "Second upload", 15, INK)
    text(slide, x, TOP + 1.18, 4.3,
         ([f"Graph **{board['graph']}** · Features **{board['features']}** · Text **{board['text']}**"] if groups else [])
         + [f"Second upload **{SECOND['total']:.2f}** · First scored upload **{first['total']:.2f}**"], 13, gap=5, max_h=.9)
    text(slide, x, TOP + 2.25, 4.3, "Our checks", 16, INK, True)
    seven, fortytwo = family(AFTER[7], "all features"), family(AFTER[42], "all features")
    graph_ours = FACTS["our_checks_first_scored_upload"]["graph_points"]
    text(slide, x, TOP + 2.63, 4.3, [
        f"Distance **{after[-1]:.4f}**; seeds 7 and 42 **{seven:.4f}** and **{fortytwo:.4f}**; floor **{floor[-1]:.4f}**",
        f"Theil's U gap **{theil_gap(AFTER[2026]):.4f}**, from **{theil_gap(BEFORE):.4f}**",
        f"First scored upload, graph: ours **{graph_ours:.1f}**, leaderboard **{first['graph']}**; our checks missed the **account network**"],
         13, gap=7, max_h=BOT - TOP - 2.63)
    footer(slide, "One million payments, seed 2026. Bank codes: two Swift samples share few whole routes, so their own distance is high. "
                  f"Leaderboard weights: graph {BOARD['weights']['graph']}%, features {BOARD['weights']['features']}%, text {BOARD['weights']['text']}%.")
    notes(slide, "Results, on two scorecards. On the leaderboard, "
          + (f"the package scores {board['total']:.2f}" if SCORED_IS_FINAL else f"our second upload scored {board['total']:.2f}")
          + (f": graph {board['graph']}, features {board['features']}, text {board['text']}" if groups else
             f", up from {SECOND['total']:.2f} for the second upload and {first['total']:.2f} for the first")
          + ". On our own 70 checks, the preliminary "
          f"generator cut to 5 megabytes stood at {before[-1]:.2f}; the package is at {after[-1]:.3f}; and two samples of Swift's "
          f"own file differ by {floor[-1]:.3f}, which is the floor. The two scorecards disagreed once: our checks rated the graph at "
          f"{graph_ours:.0f}, the leaderboard at {first['graph']:.0f}. The leaderboard measures the joined network of accounts, and "
          "ours did not.",
          asked=([] if SCORED_IS_FINAL else
                 [f"The board on {BOARD_DATE}: our second upload is {ORDINAL[board['place']]}, {BOARD['behind_first']:.2f} behind the "
                  f"first team, which has graph {BOARD['first_place']['graph']}, features {BOARD['first_place']['features']} and text "
                  f"{BOARD['first_place']['text']}."])
          + ["Measures: Jensen-Shannon distance for distributions and Theil's U for pairs of columns, the two the leaderboard names."])


def progression():
    slide = frame("Scores · step by step", "Each tested change closed part of the distance to the file")
    steps = [(name, load(ROOT / path)) for name, path in FACTS["progression"]["steps"]]
    values = [d["mean_jensen_shannon_distance_by_family"]["all features"]["generated"] for _, d in steps]
    floor = family(AFTER[2026], "all features", "two_swift_samples")
    assert abs(values[-1] - family(AFTER[2026], "all features")) < 1e-12 and values[0] == family(BEFORE, "all features")
    shown = steps[1:]
    names_ = [n for n, _ in steps]
    i15 = names_.index("One rate per currency and day")
    party = [family(d, "party text") for _, d in (steps[i15], steps[i15 + 1])]
    assert party[1] < party[0]
    names = [n for n, _ in shown] + ["Two Swift samples"]
    vals = values[1:] + [floor]
    colours = {len(vals) - 2: ORANGE, len(vals) - 1: BLUE}
    text(slide, LEFT, TOP + .02, 7.6, "Mean distance over our 70 checks, seed 2026, lower is closer", 14, INK, True)
    bars(slide, LEFT, TOP + .40, 7.6, 4.6, names, [("Distance", vals, GREY, colours)], [[f"{v:.3f}" for v in vals]],
         vmax=max(vals) * 1.18, legend=False, gap=35)
    x = LEFT + 8.05
    text(slide, x, TOP + .02, 4.0, "Reading the steps", 16, INK, True)
    text(slide, x, TOP + .42, 4.0, [
        f"Largest step: **layouts**, bank count and middle banks, **{values[0]:.3f}\u00a0to\u00a0{values[1]:.3f}**",
        f"Then **bank pairs** and account formats: **{values[1]:.3f}\u00a0to\u00a0{values[3]:.3f}**",
        f"**Busiest senders' text** by rank: party text **{party[0]:.4f}\u00a0to\u00a0{party[1]:.4f}**",
        f"Small here, large on the leaderboard: **shared accounts** lifted its graph **{BOARD['first_scored_upload']['graph']}\u00a0to\u00a0"
        f"{SECOND['graph']}**"], 14, gap=10, max_h=3.0)
    text(slide, x, TOP + 3.55, 4.0,
         f"Left to close: **{values[-1] - floor:.4f}** above the floor ({values[-1]:.4f} against {floor:.4f}), from **{values[1] - floor:.3f}** "
         "after the first step", 15, ACCENT, max_h=1.0)
    footer(slide, "Each step against the same cached Swift sample. Orange: the submitted package. Blue: the floor, two Swift samples of one million payments.")
    notes(slide, f"We made {len(shown)} tested changes. The big steps came first: the file's layouts, then the "
          "stored bank network. The later steps are small, but one of them, shared accounts, raised the leaderboard's "
          "graph score.",
          asked=["The largest late step stored the shape of the busiest senders' text by rank."])


def attempts():
    slide = frame("Scores · what directed each change", "Each change started from a gap that one of the checks showed")
    every = "share_of_july_payments_on_new_pairs"
    familiar, step, sample, now = (100 * novel(n, every) for n in ("5 MB model, no new-pair step", STEP, "Swift sample", "Submitted package"))
    steps = [load(ROOT / path) for _, path in FACTS["progression"]["steps"]]
    graph = [d["mean_jensen_shannon_distance_by_family"]["graph shape"]["generated"] for d in steps[1:3]]
    before = NETWORK["pairs_in_the_tables_it_replaces"]["pairs"]
    fit = NETWORK["fit"]
    top = [100 * measure("earlier", "receiver_top_one"), 100 * measure("submitted", "receiver_top_one", "reference"), 100 * RECEIVERS["receiver_top_one"]]
    board, first = SECOND, BOARD["first_scored_upload"]
    graph_ours = FACTS["our_checks_first_scored_upload"]["graph_points"]
    pairs = FACTS["bank_pair_test"]
    usd = FACTS["exact_usd_amounts"]["eur_above_1000_sharing_an_exact_amount_that_day_percent"]
    cents = FACTS["exact_usd_amounts"]["cents_distance"]
    totals = FACTS["our_scale_totals"]
    gain = lambda a, b: [totals[b][k] - totals[a][k] for k in totals[a] if k != "note"]
    text_gain, swap_gain, bank_gain = gain("s15", "pkg11"), gain("pkg11", "pkg11_with_receiver_swap"), gain("pkg11_with_receiver_swap", "s18")
    assert max(abs(g) for g in swap_gain) < 1e-9 and min(text_gain) > 0 and min(bank_gain) > 0
    upper = "ORDERING_DETAILS, uppercase letters"
    names_ = [n for n, _ in FACTS["progression"]["steps"]]
    i15 = names_.index("One rate per currency and day")
    letters = [steps[i]["jensen_shannon_distance"][upper]["generated"] for i in (i15, i15 + 1)]
    net = FACTS["account_network"]
    back = [100 * net["scored_s15"]["reciprocal_pairs"], 100 * net["final_package"]["reciprocal_pairs"], 100 * net["swift_sample"]["reciprocal_pairs"]]
    d_floor = AFTER[2026]["jensen_shannon_distance"][upper]["two_swift_samples"]
    kw = KW["files"]
    check = FACTS["iban_check_digits"]
    rows = [("What a check showed", "What we tried", "Result", "Decision"),
            (f"Familiar pairs only: **{familiar:.1f}%** of July payments on new pairs, sample **{sample:.0f}%**",
             "A separate **new-pair step**", f"**{step:.1f}%**; the day ignores the pair, so one-payment pairs by rule: **{now:.1f}%**",
             "**Replaced**"),
            (f"Only **{before:,}** bank pairs fit in plain tables", f"Pack **all {fit['stored_pairs']:,}** pairs with two or more payments",
             f"Graph checks **{graph[0]:.3f}\u00a0to\u00a0{graph[1]:.3f}**", "**Kept**"),
            (f"Busiest receiver: **{top[0]:.1f}%** of a bank's payments, sample **{top[1]:.1f}%**",
             "A **busiest receiver** per bank and customer type", f"**{top[2]:.1f}%**", "**Kept**"),
            (f"Graph: ours **{graph_ours:.1f}**, the leaderboard's **{first['graph']}**",
             "Accounts **shared** between roles, coupled by rank", f"Leaderboard graph **{board['graph']}**, total **{board['total']:.2f}**",
             "**Kept**"),
            (f"Exact USD amounts shared that day: **{usd['with_the_spread']:.1f}%**, sample **{sum(usd['swift_samples']) / 2:.1f}%**",
             "**One rate** per currency and day; July's rates from **July payments**",
             f"**{usd['one_rate_per_day']:.1f}%**; cents **{cents['one_rate_per_day']:.4f}\u00a0to\u00a0{cents['final_package']:.4f}**", "**Kept**"),
            (f"Uppercase letters of sender text: distance **{letters[0]:.3f}**, floor **{d_floor:.3f}**",
             "Store the **shape of each piece** for the 20 busiest senders of a bank",
             f"**{letters[1]:.3f}**; total **+{min(text_gain):.3f}** to **+{max(text_gain):.3f}**", "**Kept**"),
            (f"One-off pairs share **{pairs['mean_stored_partners_shared']['swift']:.0f}** partners, "
             f"**{pairs['mean_stored_partners_shared']['draw_by_weight']:.0f}** by weight",
             "**Partners of partners**; then a **swap** that keeps each bank's partners",
             f"First: bank degrees further, dropped. Swap: total **+{min(bank_gain):.3f}** to **+{max(bank_gain):.3f}**",
             "**Swap kept**"),
            (f"Payments back: **{back[0]:.2f}%** of account pairs, sample **{back[2]:.2f}%**",
             "**Swap receivers** of the same bank, type, country and format",
             f"**{back[1]:.2f}%**; our 70 checks unchanged", "**Kept**"),
            (f"IBAN check digits: the file's rule held for **{100 * check['earlier_package_following'] / check['earlier_package_places']:.1f}%** of ours",
             "Check digits from the **last six digits**, modulo 97",
             f"Alone it made **{100 * check['accounts_made_identical'] / check['accounts_compared']:.1f}%** of accounts identical; "
             "with **one number per account**: 100%", "**Kept**")]
    assert check["package_iban_places"] == check["package_places_following_the_rule"]
    end = grid(slide, TOP, (3.85, 3.25, 3.78, 1.25), rows, body=12, head=13, row_h=.48,
               styles=[(False, INK), (False, INK), (False, INK), (False, ACCENT)])
    footer(slide, "Graph checks: mean Jensen-Shannon distance of our 10 graph features, seed 2026. Totals on our scale, leaderboard weights. "
                  "Exact amounts: EUR payments above USD 1,000, one million payments.")
    notes(slide, "Each change started from a gap, and not every attempt survived. New pairs: our separate step "
          f"reached {step:.0f}%; the file showed the day ignores the pair, so we replaced the step with a rule. Bank pairs: "
          "drawing new pairs among partners of partners closed triangles but changed how many partners each bank has, so we dropped it; a swap that keeps every "
          "bank's partners stayed. Exchange rates: one rate per "
          "day made exact amounts repeat as in the file; then we found July's rates had drifted, and read them from July's payments. "
          "Kept, replaced or dropped: the keep rule decided.",
          asked=["Shared accounts: our graph check said 99 and the leaderboard 88, so we looked at the joined account network and "
                 "found that senders also receive.",
                 "Sender text: storing the shape of each piece for the busiest senders of each bank closed the largest text gap.",
                 "Payments back: swapping receivers between accounts that look alike leaves our 70 checks unchanged and brings "
                 "payments back to the rate of the file.",
                 "Company keywords: the file writes them up to 29 characters and ours stopped at 18; two surnames joined by a hyphen "
                 "now fill the long ones.",
                 "Check digits: taking them from the last six digits alone made about one account in a hundred identical to "
                 "another account of its bank, and our checks fell. Giving every account of a bank its own number fixed that."])


def remaining():
    slide = frame("What remains", "The largest gaps left are sender text, whole routes and the cents of amounts")
    js = AFTER[2026]["jensen_shannon_distance"]
    picks = [("ORDERING_DETAILS, uppercase letters", "Letters of the sender details", "Sender names and addresses: letters, characters, words"),
             ("BIC8_PATH", "Whole route (BIC8_PATH)", "Longer routes are unique in the file; two samples share a tenth of rows"),
             ("USD_AMOUNT, cents", "Cents of USD_AMOUNT",
              f"A little further with one rate per day ({FACTS['exact_usd_amounts']['cents_distance']['with_the_spread']:.4f} with the spread)"),
             ("receiver accounts per receiving bank", "Receiver accounts per bank", "The spread of receiver accounts over banks")]
    rows = [("Feature", "Submitted", "Floor", "What is behind it")]
    for key, name, cause in picks:
        rows.append((name, f"{js[key]['generated']:.3f}", f"{js[key]['two_swift_samples']:.3f}", cause))
    end = table(slide, LEFT, TOP + .10, (3.55, 1.25, 1.0, 6.33), rows, size=12, height=.44,
                align=(PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.LEFT))
    by_bank = AFTER[2026]["theil_u_gap"]["ANOMALY_TYPE given ORDERING_BIC8"]
    assert by_bank["gap"] == max(g["gap"] for g in AFTER[2026]["theil_u_gap"].values())
    text(slide, LEFT, end + .35, RIGHT - LEFT, "Next steps", 16, INK, True)
    text(slide, LEFT, end + .75, RIGHT - LEFT, [
        f"**Sender text:** letters and words, the largest gap of the 70 checks that a rule can still close",
        "**Receiver text:** spread over many layouts, and one receiver is written differently from one payment to the next",
        f"**Sender reference line:** in the file on every payment of a sender or on none ({100 * XLINE['swift']['kinds']['reference'] / sum(XLINE['swift']['kinds'].values()):.1f}% of payments carry one); tested, our digits moved away",
        f"**Scams:** anomaly type by sending bank, the largest Theil's U gap (**{by_bank['gap']:.3f}**, samples {by_bank['gap_two_swift_samples']:.3f})",
    ], 15, gap=8, max_h=BOT - end - .75)
    footer(slide, "Jensen-Shannon distance, one million payments, seed 2026. Floor: the same distance between two Swift samples, "
                  "which share few whole routes.")
    notes(slide, "Sender text is the largest gap we can still close. Whole "
          "routes stay apart: almost every route of four or more banks appears only once in the file. And one pattern is found but "
          "not yet built: a sender's reference line is on every payment of that sender, or on none. We tested it; the digits of the sender text "
          "moved away from the file, so by our keep rule it stayed out. Thank you.",
          asked=["Sender text: the uppercase letters of the sender details are the largest text gap left.",
                 "Receiver text: spread over many layouts, because each sender writes the receiver in its own way.",
                 "Cents of the amounts: closer since July's exchange rates are read from July's payments.",
                 "Scams: in a sample of the file a romance victim makes about one payment, in the package about five, because a "
                 "generated million keeps whole series."])


def references():
    slide = frame("References", "Data, standards and methods")
    text(slide, LEFT, TOP, RIGHT - LEFT, [
        "Deutsche Bank. (2022, June). Payments formatting guide. https://corporate-bank.db.com/files/documents/corporate-bank-institutional-cash-payments-formatting-guide.pdf",
        "European Central Bank. (2026). Euro foreign exchange reference rates. Retrieved 3 December 2026, from https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html",
        "Good, I. J., & Toulmin, G. H. (1956). The number of new species, and the increase in population coverage, when a sample is increased. Biometrika, 43(1-2), 45–63. https://doi.org/10.1093/biomet/43.1-2.45",
        "Nilsson, T., Bouther, R., Van Acoleyen, M., & Cohen, L. (2022, February 8). SWIFT gpi data indicate drivers of fast cross-border payments. Bank for International Settlements. https://www.bis.org/cpmi/publ/swift_gpi.pdf",
        "Payments Market Practice Group. (2026, April). Cover payments: Market practice guideline (Version 4.1.1). Swift. https://swift.com/swift_resource/252248",
        "Swift. (2026). Business Identifier Code (BIC). Retrieved 30 November 2026, from https://www.swift.com/bic",
        "Swift. (2026, September). IBAN registry (Release 103). https://www.swift.com/sites/default/files/files/iban-registry_4.pdf",
        "Swift. (2026, November 28). UMDAC Datathon 2026: Final round [Case study].",
        "Swift. (2026, November 30). UMDAC Datathon 2026: Workshop 2 [Online workshop].",
        "Swift. (2026). UMDAC Datathon 2026 fictitious payment dataset [Data set]. 10 million payments, 30 April to 31 July 2023.",
        "UK Finance. (2026). Annual fraud report 2026. https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf",
    ], 12.5, gap=7, max_h=BOT - TOP)
    footer(slide, "")


def verification():
    slide = frame("Backup · Package checks", f"The package runs in about {10 * round(sum(VERIFY['run']['seconds']) / len(VERIFY['run']['seconds']) / 10)} seconds and writes only output.csv")
    run = VERIFY["run"]
    columns(slide, [
        ("Size", f"{VERIFY['uncompressed_bytes'] / 1e6:.2f} MB uncompressed, against a limit of 5 MB."),
        ("Run time", f"{min(run['seconds'])} to {max(run['seconds'])} seconds for one million rows on {run['cores']} processor cores, "
                     "against 60 minutes."),
        ("Records repeated", f"None: no Swift record of {VERIFY['swift_records_compared']:,} shares even its time, sender account and "
                             "receiver account with a generated record."),
        ("One file written", "The run writes output.csv and nothing else; the scoring sandbox allows no other file. A repeat run gives the same output."),
    ], y=TOP, h=3.2, head=17, body=14)
    assert VERIFY["writes"] == ["output.csv"]
    text(slide, LEFT, TOP + 3.50, RIGHT - LEFT,
         "Loads NumPy, pandas, SciPy, Unidecode (AnyAscii if it is missing), Faker and Pycountry, all in the organisers' library list. "
         + (f"Scored on the leaderboard: {SCORED['total']:.2f}." if SCORED_IS_FINAL else
            f"Our second upload scored {SCORED['total']:.2f}."), 15)
    footer(slide, f"Run: {run['environment']}; peak memory {run['peak_memory_mb']:,} MB." + (f" Leaderboard run: {SCORED['upload']}." if SCORED_IS_FINAL else ""))
    notes(slide, "Backup for questions. Size, run time, repeated records and output of the package we submit. Five early uploads "
          "failed because the entry point wrote a temporary file; the scoring sandbox allows only output.csv, so the package now writes "
          "it directly. A first pass without text plans the receiver swap; the second pass writes the file. The package loads NumPy, "
          "pandas, SciPy, Unidecode, Faker and Pycountry, all in the organisers' list of 1 December.")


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
          align=(PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT), check=False)
    footer(slide, "Megabytes: size of the table in the 761 MB preliminary-round model. Replaced: another table in the model takes its place. Tested, left out: final-round rules the tests did not keep.")
    notes(slide, "Backup for questions. Every step in the order the code runs, with what acts in the package and which "
          "preliminary-round tables are not in the 5 MB model. Final-round versions tested and left out include romance victims fitted "
          "on the whole file and a 0.2% exchange-rate spread; the package uses one rate per currency and day.")


def plain_slide():
    """A slide without header, title or number: the cover and the closing slide."""
    import slides as base
    slide = base.prs.slides.add_slide(base.BLANK); base.UNNUMBERED[0] += 1
    box(slide, 0, 0, 0.14, base.H, fill=ACCENT)
    return slide


def cover():
    slide = plain_slide()
    text(slide, LEFT, 2.05, 11.6, "UMDAC DATATHON 2026 · SWIFT FINAL ROUND", 12, ACCENT, True)
    y = text(slide, LEFT, 2.50, 11.6, ["Reconstructing a cross-border", "payment generator"], 38, INK, True, gap=0, lead=1.08)
    y = text(slide, LEFT, y + .45, 11.6, "Team PEARSEN", 22, ACCENT, True)
    text(slide, LEFT, y + .10, 11.6, "Wei Min · Jinyang · Wee Ming", 18, INK)
    text(slide, LEFT, 6.69, 11.6, "Grand Finale, 4 December 2026", 10, MUTED)


def thanks():
    slide = plain_slide()
    text(slide, LEFT, 2.05, 11.6, "QUESTIONS", 12, ACCENT, True)
    y = text(slide, LEFT, 2.50, 11.6, "Thank you", 44, INK, True, lead=1.08)
    y = text(slide, LEFT, y + .45, 11.6,
             "We build each payment **from its route**: currency, payment type and duration follow from it.", 20, ACCENT)
    text(slide, LEFT, 6.69, 11.6, "Team PEARSEN · Wei Min, Jinyang and Wee Ming", 10, MUTED)


TALK = [cover, opening, changed, practice, method, payment, codes, party_text, routing, romance, receivers, new_pairs, budget,
        evaluation, progression, attempts, remaining, thanks, references]
BACKUP = [rule_map, verification]   # kept for questions; not in the deck
SLIDES = TALK
