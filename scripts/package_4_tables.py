"""Add the tables of package 4 to the model of package 3.

    python scripts/package_4_tables.py SWIFT.parquet PACKAGE_3_MODEL.pkl OUTPUT.pkl [--account-reuse FIT.json]

Each table is counted from the Swift file and switched on by its own entry in the model:

* `account_mask_as_written`: a short account format is written as it stands (`generation_refinements.py`).
* `hidden_repeat_share`: the share of hidden steps on a route that hide a further bank, from the whole file
  (`synthetic_generator.py`, where the route is written).
* `missing_customer_bank_weights`: how often each bank is named as a customer's bank that is missing from the route,
  for senders and for receivers, from the whole file (`synthetic_generator.py`, where the customer banks are drawn).
* `party_text` layouts: the 4,000 most common layouts per side and customer type, counted on 3,000,000 payments
  (`scripts/fit_party_text.py`); the other entries of the party text table stay as they are.
* `party_text["piece_lengths"]`: 128 lengths for business names, company keywords and free words, per side and
  customer type, from the TOKENS of 1,000,000 payments (`party_text.py`).
* `sender_popularity` and `receiver_popularity`: the twelve numbers written by `scripts/fit_account_reuse.py`
  (its printed JSON saved to a file), when --account-reuse is given.

The model stays on the team's computer and goes into the ZIP; it is not committed.
"""
import argparse
import json
import pickle
import re
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fit_party_text import fit as fit_layouts

LAYOUT_ROWS, LAYOUTS = 3_000_000, 4000
LENGTH_ROWS = 1_000_000
LENGTH_KINDS = ("business", "company_keyword", "other_words", "other_word")


def hidden_repeat_share(con, source):
    shapes = con.execute(f"""SELECT regexp_replace(BIC8_PATH, '[0-9A-Z]{{8}}', 'B', 'g') AS shape, count(*) FROM read_parquet('{source}')
                            GROUP BY 1""").fetchall()
    steps = {}
    for shape, n in shapes:
        run = 0
        for part in shape.split(";")[1:]:
            if part == "...":
                run += 1
            else:
                steps[run] = steps.get(run, 0) + n
                run = 0
    hidden = sum(v for k, v in steps.items() if k >= 1)
    return sum(v for k, v in steps.items() if k >= 2) / hidden, {str(k): v for k, v in sorted(steps.items())}


def missing_banks(con, source, codes):
    index = {code: i for i, code in enumerate(codes)}
    weights = {}
    for side, named, end in (("sender", "ORDERING_BIC8", "left(BIC8_PATH, 8)"), ("receiver", "BENEFICIARY_BIC8", "right(BIC8_PATH, 8)")):
        w = np.zeros(len(codes), dtype=np.uint16)
        for code, n in con.execute(f"SELECT {named}, count(*) FROM read_parquet('{source}') WHERE {end} <> {named} GROUP BY 1").fetchall():
            if code in index:
                w[index[code]] = min(n, 65535)
        weights[side] = w
    return weights


def piece_lengths(con, source):
    tag = r"<(business|company_keyword|other_words|other_word):(?:[A-Z]{2}:)?([0-9]+)>"
    table = {}
    for column, kind_column, role in (("ORDERING_TOKENS", "ORDERING_TYPE", 0), ("BENEFICIARY_TOKENS", "BENEFICIARY_TYPE", 1)):
        rows = con.execute(f"""WITH t AS (SELECT {kind_column} AS typ, unnest(regexp_extract_all({column}, '{tag}', 0)) AS tag
                                FROM read_parquet('{source}') USING SAMPLE reservoir ({LENGTH_ROWS} ROWS) REPEATABLE (2026))
                               SELECT typ, regexp_extract(tag, '<([a-z_]+)', 1), CAST(regexp_extract(tag, '([0-9]+)>$', 1) AS INT), count(*)
                               FROM t GROUP BY ALL""").fetchall()
        counts = {}
        for typ, kind, length, n in rows:
            counts.setdefault((role, typ == "B", kind), {})[length] = n
        for key, histogram in counts.items():
            total = sum(histogram.values())
            if total < 2000:
                continue
            lengths = sorted(histogram)
            cumulative = np.cumsum([histogram[k] for k in lengths]) / total
            quantiles = [lengths[min(int(np.searchsorted(cumulative, (i + .5) / 128)), len(lengths) - 1)] for i in range(128)]
            table[key] = bytes(np.clip(quantiles, 0, 255).astype(np.uint8))
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path); parser.add_argument("model", type=Path); parser.add_argument("output", type=Path)
    parser.add_argument("--account-reuse", type=Path)
    args = parser.parse_args()
    model = pickle.loads(args.model.read_bytes())
    with duckdb.connect() as con:
        con.execute("SET enable_progress_bar=false")
        model["account_mask_as_written"] = True
        model["hidden_repeat_share"], steps = hidden_repeat_share(con, args.source)
        model["missing_customer_bank_weights"] = missing_banks(con, args.source, model["bank_codes"])
        model["missing_customer_bank_fit"] = {"source": "whole Swift file",
                                              "banks": {s: int((w > 0).sum()) for s, w in model["missing_customer_bank_weights"].items()}}
        layouts, skipped = fit_layouts(con, args.source, LAYOUT_ROWS, LAYOUTS)
        text = dict(model["party_text"])
        text["codes"], text["groups"] = layouts["codes"], layouts["groups"]
        text["piece_lengths"] = piece_lengths(con, args.source)
        model["party_text"] = text
        model["party_text_layouts_fit"] = {"rows": LAYOUT_ROWS, "kept_per_group": LAYOUTS, "source": "scripts/fit_party_text.py on a sample of the Swift file"}
    if args.account_reuse:
        numbers = json.loads(args.account_reuse.read_text())["numbers"]
        model["sender_popularity"], model["receiver_popularity"] = numbers["sender"], numbers["receiver"]
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(json.dumps({"hidden_steps": steps, "hidden_repeat_share": model["hidden_repeat_share"],
                      "missing_banks": model["missing_customer_bank_fit"]["banks"], "piece_lengths": len(text["piece_lengths"]),
                      "layouts": {str(k): len(g["weights"]) for k, g in text["groups"].items()}, "skipped": skipped}, indent=1))


if __name__ == "__main__":
    main()
