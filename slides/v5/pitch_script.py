"""The pitch script as one page for the three speakers: python3 pitch_script.py

Reads the speaker notes of out/UMDAC_2026_PEARSEN_final_pitch.pptx (built by `python3 slides_more.py finale`), so the script
always says what the notes say, and writes out/UMDAC_2026_PEARSEN_pitch_script.md. The pitch has 10 minutes of talk and
5 minutes of questions; the notes are timed at finale.PACE words a minute.
"""
import json
from pathlib import Path

from pptx import Presentation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DECK = HERE / "out/UMDAC_2026_PEARSEN_final_pitch.pptx"
OUT = HERE / "out/UMDAC_2026_PEARSEN_pitch_script.md"
RULES = json.loads((ROOT / "business_rule_map/package_rules.json").read_text())
VERIFY = json.loads((ROOT / "outputs/final_round_20261203/s21/verification.json").read_text())
FACTS = json.loads((ROOT / "outputs/final_round_20261203/s21/final_facts.json").read_text())
BOARD = FACTS["leaderboard"]

# Who says which slides. The third part holds the slides whose numbers change when the generator changes.
SPEAKERS = [("Wee Ming", 1, 3, "The story: three findings, what building the generator changed in our rules, the file against real banking"),
            ("Jinyang", 4, 11, "How it is built: the test method, the six steps, the six business rules"),
            ("Wei Min", 12, 16, "Engineering and results: the size limit, scores, what each change did, what remains")]


def fits():
    """How many acting parts of the package were fitted before July, and how many are read from the whole file."""
    on = [e for e in RULES["entries"] if e["status"] == "on"]
    text = [(e.get("fit") or "").lower() for e in on]
    whole = sum("whole file" in t or "every day of the file" in t for t in text)
    before = sum("before july" in t and "whole file" not in t and "every day of the file" not in t for t in text)
    return len(on), before, whole


def questions():
    acting, before, whole = fits()
    totals = FACTS["our_scale_totals"]
    run = VERIFY["run"]
    return [
        ("Did the generator copy any record of the file?",
         f"No. We compared the output with all {VERIFY['swift_records_compared']:,} Swift records: none shares its time, sender "
         "account and receiver account with a generated record. Names and addresses come from Faker; the model holds layouts, "
         "rules and reference tables, not payments.", "Wei Min"),
        ("Is storing more than half a million bank pairs not memorising the file?",
         "The bank network is reference data, like the list of banks: it says which banks deal with each other. Every payment "
         "on a pair is drawn: its time, amount, parties and text. Pairs with a single payment are not stored; a rule draws "
         "them, and it reproduces the share of July payments on new pairs.", "Wei Min"),
        ("Was July used for fitting? Is this overfitting?",
         f"Of the {acting} parts that act in the package, {before} were fitted on payments before July and checked on July. "
         f"{whole} are layouts, route rules and reference data read from the whole file, such as account formats, the bank "
         "network and the daily exchange rates. The rest are exact rules. The rule map lists the fit of every part.", "Jinyang"),
        ("What changed between your second upload and the final one?",
         "Seven tested changes: the text shapes of the busiest senders by rank, with rounded amounts and receivers' countries; "
         "receivers swapped so that payments back match the file; one-payment bank pairs that close triangles; July exchange "
         "rates read from July; text lengths written exactly; long company keywords; and last, IBAN check digits taken from the "
         "last six digits, durations of Covered and scam payments, and an account network with the file's triangles and small "
         f"groups. On our own scale the total rose from {totals['s15']['2026']:.2f} to {totals['s21']['2026']:.2f}; on the "
         f"leaderboard from {BOARD['second_scored_upload']['total']:.2f} to {BOARD['final_package']['total']:.2f}.", "Wei Min"),
        ("Which change mattered most?",
         "Writing the columns in the file's layouts, with the two route rules: the distance to the file fell from 0.452 to "
         "0.094 in that one step.", "Wei Min"),
        ("How long does it run, and what does it need?",
         f"About {round(min(run['seconds']), -1)} seconds for one million rows on two processor cores, about "
         f"{run['peak_memory_mb'] / 1000:.1f} GB of memory, {VERIFY['uncompressed_bytes'] / 1e6:.2f} MB uncompressed. It "
         "imports NumPy, pandas, SciPy, Unidecode, Faker and Pycountry.", "Wei Min"),
        ("Is the output the same on every run?",
         "On one machine, yes: the seed is fixed, and two runs give the same file, checked by its SHA-256. Between two "
         "machines the account numbers can differ, because a sort decides which account of a bank gets which number; the other "
         "16 columns are identical. Each change was scored on three seeds before we kept it.", "Jinyang"),
        ("Why rules, and not a model trained on the file?",
         "The file itself reads as the output of rules: real layouts, and simplified routes, rates and timing. Rules fit in "
         "5 MB, they can be explained, and each one can be tested alone.", "Wee Ming"),
        ("What would you do with one more week?",
         "City and post-code lengths by country in the party text, our largest gap in how often each keyword appears; the "
         "sender's reference line, on every payment of a sender or on none; and scam series, which a generated million keeps "
         "whole while a sample of the file splits them.", "Wei Min"),
    ]


def main():
    deck = Presentation(DECK)
    slides = []
    number = 0
    for slide in deck.slides:
        texts = [shape.text_frame.text.strip() for shape in slide.shapes if shape.has_text_frame and shape.text_frame.text.strip()]
        if len(texts) < 3 or texts[1] != "TEAM PEARSEN":
            continue   # cover and closing slide: no number, nothing spoken from a script
        number += 1
        note = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        spoken, _, asked = note.partition("\n\nIf asked:\n")
        slides.append((number, texts[2].replace("\n", " "), spoken, [a[2:] for a in asked.split("\n") if a.startswith("- ")]))
    talk = [s for s in slides if s[2] and not s[2].startswith("Backup")]
    end = talk[-1][2].split(". ", 1)[0].split(" to ")[1]
    words = sum(len(s[2].split(". ", 1)[1].split()) for s in talk)
    out = ["# Team PEARSEN, Grand Finale pitch: the script", "",
           f"Ten minutes of talk, five minutes of questions. The script has {words:,} words and ends at {end} at a speaking pace of "
           "135 words a minute, which leaves half a minute for the two handovers. Numbers that are not in the script are on the "
           "slide; point at them, do not read them out.", "",
           "| Speaker | Slides | Time | Part |", "|---|---|---|---|"]
    for name, first, last, part in SPEAKERS:
        start = talk[first - 1][2].split(" to ")[0]
        stop = talk[last - 1][2].split(". ", 1)[0].split(" to ")[1]
        out.append(f"| **{name}** | {first} to {last} | {start} to {stop} | {part} |")
    out += ["", "Handover line: the speaker who finishes names the next speaker and the next part in one sentence.", ""]
    for name, first, last, part in SPEAKERS:
        out += [f"## {name}: slides {first} to {last}", ""]
        for number, title, spoken, asked in talk[first - 1:last]:
            stamp, text = spoken.split(". ", 1)
            out += [f"### Slide {number}. {title} ({stamp})", "", text, ""]
            if asked:
                out += ["If asked:", ""] + [f"- {a}" for a in asked] + [""]
    backups = [s for s in slides if s[2].startswith("Backup")]
    if backups:
        out += ["## Backup slides (questions only)", ""]
        out += [f"- **Slide {number}. {title}.** {spoken.split('. ', 1)[1]}" for number, title, spoken, asked in backups]
    out += ["", "## Questions about the whole project", "", "| Question | Answer | Who |", "|---|---|---|"]
    out += [f"| {q} | {a} | {who} |" for q, a, who in questions()]
    out += ["", "## Lines that change if the package or its score changes", "",
            "- Slide 13: the sentence with the leaderboard score, and the scores on the slide.",
            "- Slides 14, 15 and 16: a new bar, a new row or a new next step.",
            "- Slides 1 to 11: nothing in the script. Their numbers are facts of the Swift file or rounded results.", ""]
    OUT.write_text("\n".join(out))
    print(OUT, words, "words, ends at", end)


if __name__ == "__main__":
    main()
