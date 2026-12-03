"""Route and account counts of one generated file, beside the Swift values of an earlier record of score_targeted.py.

    python scripts/route_measures.py GENERATED.csv EARLIER_TARGETED.json OUTPUT.json

score_targeted.py needs the Swift file. Its Swift side (rows 3, 13, 23, ... and rows 7, 17, 27, ...) does not change
between packages, so this script measures only the generated file, with the same profile function, and copies the
Swift values from the earlier record. It writes the Theil's U values and the counts; it does not write distances.
"""
import json
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_targeted import load, profile  # noqa: E402


def main(generated, earlier, output):
    before = json.loads(Path(earlier).read_text())
    old = before["files"]["output-2026.csv"]   # the Swift side is the same in every file of the record
    con = duckdb.connect()
    load(con, generated)
    now = profile(con)
    record = {
        "reference": before["reference"],
        "floor": before["floor"],
        "swift_values_from": str(earlier),
        "files": {Path(generated).name: {
            "theil_u": {name: {"swift": old["theil_u"][name]["swift"], "two_swift_samples": old["theil_u"][name]["two_swift_samples"],
                               "generated": now["theil_u"][name]} for name in old["theil_u"]},
            "counts": {name: {"swift": old["counts"][name]["swift"], "two_swift_samples": old["counts"][name]["two_swift_samples"],
                              "generated": now["counts"][name]} for name in old["counts"]},
        }},
    }
    Path(output).write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps(record["files"], indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
