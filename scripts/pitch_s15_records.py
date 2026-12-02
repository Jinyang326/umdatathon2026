"""Records of the s15 package for the pitch: python scripts/pitch_s15_records.py S15.csv S15.zip MODEL.pkl SWIFT_CODES.txt OUT_DIR

Generated-side values of s15 (seed 2026) in the layouts of the package 7 records, which keep their Swift-side values:
the Swift file and the Swift samples are the same, only the package changed. Writes counts and shares only.
"""
import csv
import json
import pickle
import sys
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import format_checks                       # noqa: E402
import route_and_format_check              # noqa: E402
import new_pairs_by_route_length           # noqa: E402
from synthetic_generator import CUT        # noqa: E402

P7 = ROOT / "outputs/final_round_20261201/package_7"


def load(path):
    return json.loads(Path(path).read_text())


def main(csv_path, zip_path, model_path, codes_path, out):
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads=2")
    table = route_and_format_check.table(csv_path)

    # Formats of bank codes, accounts and party text: first 300,000 records, as format_checks.py reads a generated file.
    swift_codes = set(Path(codes_path).read_text().split())
    rows = []
    csv.field_size_limit(sys.maxsize)
    with open(csv_path, newline="", encoding="utf-8") as stream:
        for i, record in enumerate(csv.DictReader(stream)):
            if i == format_checks.ROWS:
                break
            rows.append(tuple(record[f] for f in format_checks.FIELDS))
    formats = load(P7 / "format_checks.json")
    assert formats["swift_banks"] == len(swift_codes)
    formats["Submitted package"] = format_checks.describe(rows, swift_codes)
    (out / "format_checks.json").write_text(json.dumps(formats, indent=2) + "\n")

    # Bank count and account formats per bank.
    routes = load(P7 / "route_and_formats.json")
    routes["Submitted package"] = {"bank_count": route_and_format_check.bank_count(con, table),
                                   "account_formats": route_and_format_check.formats(con, table)}
    (out / "route_and_formats.json").write_text(json.dumps(routes, indent=1) + "\n")

    # New bank pairs in July (seed 2026 only).
    novel = load(P7 / "new_pairs_by_route_length.json")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE generated AS
                    SELECT left(BIC8_PATH, 8) s, right(BIC8_PATH, 8) r, CAST(EPOCH_SECONDS AS BIGINT) t,
                           CAST(PARTICIPANT_COUNT AS INTEGER) pc FROM {table}""")
    novel["Submitted package"] = {"2026": new_pairs_by_route_length.count(con, "generated")}
    (out / "new_pairs_by_route_length.json").write_text(json.dumps(novel, indent=1) + "\n")

    # Lines of the party text.
    lines = load(P7 / "text_lines.json")
    share = {}
    for field in ("ORDERING_DETAILS", "BENEFICIARY_DETAILS"):
        got = con.execute(f"""SELECT len(string_split({field}, chr(10))) n, count(*) FROM {table}
                              WHERE coalesce({field}, '') <> '' GROUP BY 1""").fetchall()
        total = sum(c for _, c in got)
        share[field] = {str(n): 100 * c / total for n, c in got}
    lines["share_of_texts_by_number_of_lines_percent"]["Submitted package"] = share
    (out / "text_lines.json").write_text(json.dumps(lines, indent=1) + "\n")

    # Busiest receiver and repeat payees, with the SQL of scripts/evaluate_final_generator.py.
    top_one = con.execute(f"""
        WITH receivers AS (SELECT BENEFICIARY_BIC8 AS bank, BENEFICIARY_ACCOUNT AS receiver, count(*) AS payments
                           FROM {table} WHERE coalesce(ANOMALY_TYPE, '') = '' AND CAST(EPOCH_SECONDS AS BIGINT) >= {CUT}
                           GROUP BY 1, 2),
             ranked AS (SELECT payments, row_number() OVER (PARTITION BY bank ORDER BY payments DESC) AS rank FROM receivers)
        SELECT sum(payments) FILTER (WHERE rank = 1) / sum(payments) FROM ranked""").fetchone()[0]
    repeats = con.execute(f"""
        WITH pairs AS (SELECT count_if(CAST(EPOCH_SECONDS AS BIGINT) < {CUT}) AS earlier,
                              count_if(CAST(EPOCH_SECONDS AS BIGINT) >= {CUT}) AS later
                       FROM {table} WHERE coalesce(ANOMALY_TYPE, '') = '' GROUP BY ORDERING_ACCOUNT, BENEFICIARY_ACCOUNT)
        SELECT sum(later) FILTER (WHERE earlier > 0) / nullif(sum(later), 0) FROM pairs""").fetchone()[0]
    reference = load(P7 / "evaluator-2026.json")["generated_fidelity"]["reference"]
    corridor = load(ROOT / "outputs/final_round_20261202/package_10/evaluator-2026.json")["generated_fidelity"]["jensen_shannon"]["corridor"]
    receivers = {"seed": 2026, "receiver_top_one": top_one, "sender_payee_repeat_share": repeats,
                 "swift_sample": {"receiver_top_one": reference["receiver_top_one"],
                                  "sender_payee_repeat_share": reference["sender_payee_repeat_share"]},
                 "corridor_jensen_shannon_from_package_10": corridor,
                 "note": "Routes and banks are those of package 10 (S11): s13, s14 and s15 change accounts, text and amounts only."}
    (out / "receivers.json").write_text(json.dumps(receivers, indent=1) + "\n")

    # Bytes of the package by what the generator uses them for.
    import model_budget
    budget = model_budget.budget(model_path, zip_path)
    budget["full_model_tables_left_out"] = load(ROOT / "outputs/final_round_20261201/submitted/model_budget.json")["full_model_tables_left_out"]
    (out / "model_budget.json").write_text(json.dumps(budget, indent=2) + "\n")
    print(json.dumps({"formats": formats["Submitted package"], "receivers": receivers,
                      "new_pairs": novel["Submitted package"]["2026"], "lines": share["ORDERING_DETAILS"],
                      "package_bytes": budget["package_bytes"]}, indent=1))


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:6]))
