"""How each file writes its columns: python scripts/format_checks.py SOURCE.parquet OUTPUT.json NAME=FILE.csv [NAME=FILE.csv ...]

For a sample of 300,000 records of the Swift file and the first 300,000 records of each generated CSV, counts how the
bank codes, accounts, party text and durations are written. Writes shares only, no record contents.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import duckdb

ROWS = 300_000
BIC = re.compile(r"^[0-9]{4}[A-Z]{2}[0-9A-Z]{2}$")
IBAN = re.compile(r"^_FAKE_[A-Z]{2}[0-9]{2}")
IBAN_LAYOUT = re.compile(r"^_FAKE_[A-Z]{2}[0-9]{2}[0-9]{4}0{8}[0-9]{6}$")
NUMBERED = re.compile(r"^[1-8]/")


def mod97(iban):
    rearranged = iban[4:] + iban[:4]
    return int("".join(str(int(c, 36)) for c in rearranged)) % 97 == 1


def share(part, whole):
    return round(100 * part / whole, 2) if whole else None


def describe(rows, swift_codes):
    out = {"records": len(rows)}
    codes = [code for row in rows for code in (row[0], row[1])]
    out["bank codes: four digits, country, two characters"] = share(sum(bool(BIC.match(c)) for c in codes), len(codes))
    if swift_codes is not None:
        out["bank codes found in the Swift file"] = share(sum(c in swift_codes for c in codes), len(codes))
    accounts = [a for row in rows for a in (row[2], row[3]) if a]
    out["accounts starting with _FAKE_"] = share(sum(a.startswith("_FAKE_") for a in accounts), len(accounts))
    ibans = [a for a in accounts if IBAN.match(a)]
    out["IBAN accounts with bank number, eight zeros and serial"] = share(sum(bool(IBAN_LAYOUT.match(a)) for a in ibans), len(ibans))
    out["IBAN accounts passing the MOD-97 check"] = share(sum(mod97(a[6:]) for a in ibans), len(ibans))
    lower = upper = longest35 = numbered = account_line = details = 0
    for row in rows:
        for text in (row[4], row[5]):
            if not text:
                continue
            details += 1
            lines = text.replace("\r\n", "\n").split("\n")
            if lines[0].startswith("/"):
                account_line += 1
                lines = lines[1:]
            numbered += any(NUMBERED.match(line) for line in lines)
            longest35 += max((len(line) for line in lines), default=0) == 35
            body = "".join(lines)
            lower += sum(c.islower() for c in body)
            upper += sum(c.isupper() for c in body)
    out["party text: letters in lowercase"] = share(lower, lower + upper)
    out["party text: first line is a slash and an account"] = share(account_line, details)
    out["party text: longest line exactly 35 characters"] = share(longest35, details)
    out["party text: numbered lines 1/, 2/, 3/"] = share(numbered, details)
    durations = [row[6] for row in rows if row[6] != ""]
    out["durations written with a decimal point"] = share(sum("." in d for d in durations), len(durations))
    return out


FIELDS = ("ORDERING_BIC8", "BENEFICIARY_BIC8", "ORDERING_ACCOUNT", "BENEFICIARY_ACCOUNT", "ORDERING_DETAILS",
          "BENEFICIARY_DETAILS", "TOTAL_DURATION")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("generated", nargs="+")
    args = parser.parse_args()
    with duckdb.connect() as connection:
        select = ", ".join(f"CAST({f} AS VARCHAR)" for f in FIELDS)
        swift = connection.execute(
            f"SELECT {select} FROM read_parquet('{args.source}') USING SAMPLE {ROWS} ROWS (reservoir, 11)").fetchall()
        swift_codes = {c for (c,) in connection.execute(
            f"SELECT DISTINCT ORDERING_BIC8 FROM read_parquet('{args.source}') UNION "
            f"SELECT DISTINCT BENEFICIARY_BIC8 FROM read_parquet('{args.source}')").fetchall()}
    swift = [tuple("" if v is None else v for v in row) for row in swift]
    result = {"sample_records_per_file": ROWS, "swift_banks": len(swift_codes), "Swift sample": describe(swift, None)}
    csv.field_size_limit(sys.maxsize)
    for item in args.generated:
        name, path = item.split("=", 1)
        rows = []
        with open(path, newline="", encoding="utf-8") as stream:
            for i, record in enumerate(csv.DictReader(stream)):
                if i == ROWS:
                    break
                rows.append(tuple(record[f] for f in FIELDS))
        result[name] = describe(rows, swift_codes)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
