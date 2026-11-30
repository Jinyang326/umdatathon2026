"""Count the layouts of the party text in the Swift file and add them to a model as reference data.

    python scripts/fit_party_text.py SOURCE.parquet MODEL_IN.pkl MODEL_OUT.pkl [--rows 600000] [--shapes 1200]

A layout is a TOKENS value with its lengths, countries and words removed, for example
"1/<first_name> <last_name>" / "3/<country_code>/<city>". The table keeps the most common layouts for each role
(sender, receiver) and customer type, the masks of short codes inside the text, and three small word lists.
The model stays on the team's computer and goes into the ZIP; it is not committed.
"""
import argparse
import collections
import pickle
import re
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
TOKEN = re.compile(r"<([a-z_]+)(?::([^>]*))?>")
PLAIN = {"business", "company_keyword", "first_name", "last_name", "street", "other_words", "other_word",
         "city", "post_code", "country_code", "country_name", "finance_word", "stop_word", "chr", "iban"}
WORD_LISTS = ("finance_word", "stop_word")
MASK = re.compile(r"[A9 ./,+()'&#:*-]*")   # A for a letter, 9 for a digit, the rest written as it stands


def abstract(tokens, masks, words):
    """Return the layout of one TOKENS value as a list of token names and literal characters."""
    lines = tokens.split("\n")
    prefix = "N"
    if lines and lines[0].startswith("/"):
        prefix = "S" if "<separator" in lines[0] else "A"
        lines = lines[1:]
    layout = [prefix]
    for index, line in enumerate(lines):
        if index:
            layout.append("\n")
        position = 0
        for match in TOKEN.finditer(line):
            if match.start() > position:
                layout.append(line[position:match.start()])
            kind, param = match.group(1), match.group(2) or ""
            position = match.end()
            if kind == "line_break":
                continue  # written again from the length of the text
            if kind == "chr":
                if not MASK.fullmatch(param):
                    return None  # a tag caught inside another tag; not a layout this package writes
                masks[param] += 1
            if kind in WORD_LISTS and not param.isdigit():
                words[kind][param] += 1
            if kind == "numerical":
                layout.append((f"numerical:{min(int(param), 12)}" if param.isdigit() else "numerical:1",))
            elif kind == "separator":
                if len(param) != 1 or not param.isascii() or param.islower() or param in "<>":
                    return None
                layout.append((f"separator:{param}",))
            elif kind in PLAIN:
                layout.append((kind,))
            else:
                return None  # a rare token this package does not write
        if position < len(line):
            layout.append(line[position:])
    return tuple(layout)


def fit(connection, source, rows, keep):
    reader = f"read_parquet('{source}')" if str(source).endswith(".parquet") else f"read_csv('{source}', header=True, all_varchar=True)"
    data = connection.execute(f"""
        SELECT ORDERING_TOKENS, ORDERING_TYPE, ORDERING_DETAILS, BENEFICIARY_TOKENS, BENEFICIARY_TYPE, BENEFICIARY_DETAILS
        FROM {reader} USING SAMPLE reservoir ({rows} ROWS) REPEATABLE (2026)""").fetchall()
    return build_table(data, keep)


def build_table(data, keep):
    """data: rows of (sender tokens, sender type, sender details, receiver tokens, receiver type, receiver details)."""
    masks, words = collections.Counter(), {kind: collections.Counter() for kind in WORD_LISTS}
    other_word = collections.Counter()
    counts = {(role, business): collections.Counter() for role in (0, 1) for business in (False, True)}
    skipped = 0
    for record in data:
        for role, (tokens, kind, details) in enumerate((record[:3], record[3:])):
            layout = abstract(tokens or "", masks, words)
            if layout is None:
                skipped += 1
                continue
            counts[(role, kind == "B")][layout] += 1
            # single English words on their own line are tagged other_word; keep the file's own list
            if "<other_word:" in tokens and "\n" in details:
                last_tokens, last_text = tokens.split("\n")[-1], details.split("\n")[-1]
                if set(TOKEN.sub("", last_tokens)) <= {" "} and all(m.group(1) == "other_word" for m in TOKEN.finditer(last_tokens)):
                    for word in last_text.split():
                        other_word[word] += 1
    names = sorted({part[0] for group in counts.values() for layout in group for part in layout if isinstance(part, tuple)})
    if len(names) > 120:
        raise ValueError("Too many distinct token forms for one-byte codes")
    code = {name: bytes([0x80 + index]) for index, name in enumerate(names)}
    groups = {}
    for key, group in counts.items():
        top = group.most_common(keep)
        blobs = []
        for layout, _ in top:
            blobs.append(b"".join(code[part[0]] if isinstance(part, tuple) else part.encode("ascii", "replace") for part in layout))
        groups[key] = {"layouts": b"\x00".join(blobs), "weights": np.array([count for _, count in top], dtype=np.uint32),
                       "covered": sum(count for _, count in top) / sum(group.values())}
    top_masks = [(mask, count) for mask, count in masks.most_common(250) if mask.isascii()]
    table = {
        "codes": names, "groups": groups,
        "masks": [mask for mask, _ in top_masks], "mask_weights": np.array([count for _, count in top_masks], dtype=np.uint32),
        "other_word": [word for word, count in other_word.most_common(200) if word.isascii() and word.isalpha()],
    }
    for kind in WORD_LISTS:
        table[kind] = [word for word, _ in words[kind].most_common(200) if word.isascii()]
    return table, skipped


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "model", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--rows", type=int, default=600_000)
    parser.add_argument("--shapes", type=int, default=1200)
    args = parser.parse_args()
    with args.model.open("rb") as stream:
        model = pickle.load(stream)
    with duckdb.connect() as source:
        model["party_text"], skipped = fit(source, args.source, args.rows, args.shapes)
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    size = len(pickle.dumps(model["party_text"], protocol=5))
    print(f"party text table {size:,} bytes; model {args.output.stat().st_size:,} bytes; {skipped:,} texts skipped")
    for key, group in model["party_text"]["groups"].items():
        print(f"  role {key[0]} business {key[1]}: {len(group['weights']):,} layouts cover {group['covered']:.1%}")
