"""Check that no generated record equals a record of the Swift file, without moving either file.

    python scripts/record_digests.py digest OUTPUT.csv DIGESTS.npy     # where the output was written
    python scripts/record_digests.py overlap SOURCE.csv DIGESTS.npy    # where the Swift file is

A digest is a 64-bit hash of the 20 submitted fields of one record, with numbers read as numbers so that
4 and 4.0 are the same value. The second command counts Swift records whose digest is among the generated ones.
Zero means no generated record repeats a Swift record; any hit must then be compared field by field.
"""
import argparse
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np

FIELDS = ("EPOCH_SECONDS", "CURRENCY_CODE", "USD_AMOUNT", "ORDERING_BIC8", "BENEFICIARY_BIC8", "BIC8_PATH", "TOTAL_DURATION",
          "CONTINUITY_QFLAG", "CURRENCY_CONVERSION_COUNT", "PARTICIPANT_COUNT", "TRANSACTION_TYPE_CODE", "ORDERING_ACCOUNT",
          "BENEFICIARY_ACCOUNT", "ORDERING_DETAILS", "ORDERING_TOKENS", "BENEFICIARY_DETAILS", "BENEFICIARY_TOKENS",
          "ORDERING_TYPE", "BENEFICIARY_TYPE", "ANOMALY_TYPE")
NUMBERS = {"EPOCH_SECONDS", "USD_AMOUNT", "TOTAL_DURATION", "CURRENCY_CONVERSION_COUNT", "PARTICIPANT_COUNT"}


def digests(path):
    csv.field_size_limit(sys.maxsize)
    with open(path, newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        columns = [header.index(name) for name in FIELDS]
        numeric = [name in NUMBERS for name in FIELDS]
        for row in reader:
            parts = [repr(float(row[column])) if is_number and row[column] != "" else row[column].replace("\r\n", "\n")
                     for column, is_number in zip(columns, numeric)]
            yield int.from_bytes(hashlib.blake2b("\x1f".join(parts).encode("utf-8"), digest_size=8).digest(), "little")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("digest", "overlap"))
    parser.add_argument("file", type=Path)
    parser.add_argument("digests", type=Path)
    args = parser.parse_args()
    if args.command == "digest":
        values = np.fromiter(digests(args.file), dtype=np.uint64)
        np.save(args.digests, np.sort(values))
        print(f"{len(values):,} records, {len(np.unique(values)):,} distinct digests")
    else:
        generated = np.load(args.digests)
        hits = total = 0
        batch = []
        for value in digests(args.file):
            batch.append(value)
            if len(batch) == 500_000:
                hits += int(np.isin(np.array(batch, dtype=np.uint64), generated, assume_unique=False).sum()); total += len(batch); batch = []
        hits += int(np.isin(np.array(batch, dtype=np.uint64), generated).sum()); total += len(batch)
        print(f"{total:,} Swift records read; {hits:,} share a digest with one of the {len(generated):,} generated records")
