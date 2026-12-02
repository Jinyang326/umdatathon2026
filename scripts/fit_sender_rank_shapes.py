"""Fit the layouts of high-volume business senders by bank and account rank."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import pickle
import sys

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.fit_party_text import TOKEN, abstract
from synthetic_generator import CUT

MAX_BANKS = 64
MAX_RANKS = 8
MIN_PAYMENTS = 1_000
PIECES = {"business", "company_keyword", "city", "street"}

SQL = r"""
WITH payments AS (
    SELECT ORDERING_BIC8 AS bank, ORDERING_TOKENS AS tokens, ORDERING_ACCOUNT AS account
    FROM read_parquet(?)
    WHERE EPOCH_SECONDS < ? AND ORDERING_TYPE = 'B'
      AND NOT regexp_matches(ORDERING_ACCOUNT, '^_FAKE_[A-Z]{2}[0-9]{2}')
      AND tokens IS NOT NULL
), banks AS (
    SELECT bank FROM payments GROUP BY bank HAVING count(*) >= ?
    ORDER BY count(*) DESC, bank LIMIT ?
), accounts AS (
    SELECT bank, account, count(*) AS n,
        row_number() OVER (PARTITION BY bank ORDER BY count(*) DESC, account) - 1 AS rank,
        sum(count(*)) OVER (PARTITION BY bank) AS bank_total
    FROM payments JOIN banks USING (bank) GROUP BY bank, account
)
SELECT bank, rank, tokens, count(*) FROM payments JOIN accounts USING (bank, account)
WHERE rank < ? AND n >= 100 AND n >= 0.02 * bank_total
GROUP BY bank, rank, tokens
"""


def fit(connection, source, table):
    codes = {name: bytes([128 + i]) for i, name in enumerate(table["codes"])}
    group = table["groups"][(0, True, False)]
    layout_indices = {layout: i for i, layout in enumerate(group["layouts"].split(b"\0"))}
    third_lines = set(table["t3_groups"][(0, True)]["layouts"].split(b"\0"))
    masks = Counter()
    words = {kind: Counter() for kind in ("finance_word", "stop_word")}
    totals = Counter()
    known = defaultdict(Counter)
    lengths = defaultdict(Counter)
    rows = connection.execute(SQL, [str(source), CUT, MIN_PAYMENTS, MAX_BANKS, MAX_RANKS]).fetchall()
    for bank, rank, shape, count in rows:
        key = (bank, rank)
        totals[key] += count
        layout = abstract(shape, masks, words)
        if layout is None or any(isinstance(piece, tuple) and piece[0] not in codes for piece in layout):
            continue
        encoded = b"".join(codes[piece[0]] if isinstance(piece, tuple) else piece.encode("ascii", "replace")
                           for piece in layout)
        index = layout_indices.get(encoded)
        if index is None:
            base, newline, last = encoded.rpartition(b"\n")
            if newline and b"N" + last in third_lines:
                index = layout_indices.get(base)
        if index is not None:
            known[key][index] += count
            pieces = defaultdict(list)
            for kind, param in TOKEN.findall(shape):
                number = param.rsplit(":", 1)[-1]
                if kind in PIECES and number.isdigit() and 0 < int(number) < 256:
                    pieces[kind].append(int(number))
            for kind, sizes in pieces.items():
                if len(sizes) == 1:
                    lengths[key, index, kind][sizes[0]] += count

    fitted = {}
    for (bank, rank), counts in sorted(known.items()):
        layout, support = min(counts.items(), key=lambda pair: (-pair[1], pair[0]))
        if support >= 0.9 * totals[bank, rank]:
            indices = fitted.setdefault(bank, [])
            indices.extend([None] * (rank + 1 - len(indices)))
            stable_lengths = {}
            for kind in sorted(PIECES):
                counts_by_length = lengths[(bank, rank), layout, kind]
                for length, matches in sorted(counts_by_length.items()):
                    if matches >= 0.9 * support:
                        stable_lengths[kind] = length
            indices[rank] = (layout, stable_lengths)
    return {bank: tuple(indices) for bank, indices in fitted.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "model", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.model.open("rb") as stream:
        model = pickle.load(stream)
    with duckdb.connect() as connection:
        connection.execute("SET threads=4")
        fitted = fit(connection, args.source, model["party_text"])
    model["party_text"]["sender_rank_layouts"] = fitted
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(f"{len(fitted)} banks, {sum(index is not None for indices in fitted.values() for index in indices)} fitted ranks")
