"""Add the tables of package 5 to the model of package 4.

    python scripts/package_5_tables.py SWIFT.parquet PACKAGE_4_MODEL.pkl OUTPUT.pkl [--sender-reuse FIT.json]

Each change is switched on by its own entry in the model:

* `romance_victim_countries`: the country of the first bank of each romance-scam series in the whole file (500
  series). The generator draws a victim's country from these counts, then a bank of that country by how often it is
  a first bank, and the currency and the hour from that country (`synthetic_generator.py`, `romance_victim_bank`).
* `hour` and `weekday_hours`: the hour tables fitted again on unlabelled payments before July, by the country of
  the first bank on the route instead of the country of ORDERING_BIC8. In the file the hour follows the first bank:
  where the two banks differ, Theil's U of the hour given the first bank's country is 0.048, given ORDERING_BIC8's 0.002.
* `party_text` layouts: the 6,000 most common layouts per side and customer type, counted on 3,000,000 payments.
* `sender_popularity`: the numbers written by `scripts/fit_account_reuse.py --source ... --sides sender` (its printed
  JSON saved to a file), when --sender-reuse is given.

The model stays on the team's computer and goes into the ZIP; it is not committed.
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fit_party_text import fit as fit_layouts
from synthetic_generator import grouped_alias

CUT = 1688169600
LAYOUT_ROWS, LAYOUTS = 3_000_000, 6000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path); parser.add_argument("model", type=Path); parser.add_argument("output", type=Path)
    parser.add_argument("--sender-reuse", type=Path)
    args = parser.parse_args()
    model = pickle.loads(args.model.read_bytes())
    ci = {c: i for i, c in enumerate(model["countries"])}
    with duckdb.connect() as con:
        con.execute("SET enable_progress_bar=false")
        con.execute(f"""CREATE TEMP TABLE p AS SELECT EPOCH_SECONDS es, substr(left(BIC8_PATH, 8), 5, 2) fc,
                        coalesce(CAST(ANOMALY_TYPE AS VARCHAR), '') lab, ORDERING_ACCOUNT sa, BENEFICIARY_ACCOUNT ra FROM read_parquet('{args.source}')""")
        series = con.execute("""SELECT fc, count(*) FROM (SELECT sa, ra, arg_min(fc, es) fc FROM p WHERE lab = 'ROMANCE_SCAM' GROUP BY 1, 2)
                                GROUP BY 1 ORDER BY 2 DESC""").fetchall()
        victims = [(ci[c], n) for c, n in series if c in ci]
        model["romance_victim_countries"] = {"countries": np.array([c for c, _ in victims], dtype=np.int16),
                                             "series": np.array([n for _, n in victims], dtype=np.uint16)}
        model["romance_victim_fit"] = {"source": "whole Swift file", "series": int(sum(n for _, n in series)), "countries": len(victims)}
        clock = pd.DataFrame(con.execute(f"SELECT fc, floor(es / 3600)::INT % 24, count(*) FROM p WHERE es < {CUT} AND lab = '' GROUP BY 1, 2").fetchall(),
                             columns=["fc", "hr", "n"])
        clock = clock[clock.fc.isin(ci)].assign(key=lambda f: f.fc.map(ci))
        total = clock.groupby("hr").n.sum()
        hour = grouped_alias(clock, "key", "hr", "n", len(ci), (total.index.to_numpy(), total.to_numpy()))
        old = model["hour"]
        for name in ("values", "threshold", "alias", "offset", "size"):
            setattr(hour, name, getattr(hour, name).astype(getattr(old, name).dtype))
        model["hour"] = hour
        weekday = np.zeros(model["weekday_hours"].shape, dtype=np.float32)
        for fc, wd, hr, n in con.execute(f"""SELECT fc, (floor(es / 86400)::INT + 3) % 7, floor(es / 3600)::INT % 24, count(*) FROM p
                                            WHERE es < {CUT} AND lab = '' GROUP BY 1, 2, 3""").fetchall():
            if fc in ci:
                weekday[ci[fc], wd, hr] += n
        model["weekday_hours"] = weekday
        model["hour_fit"] = {"by": "country of the first bank on the route", "rows": "unlabelled payments before July", "payments": int(weekday.sum())}
        layouts, skipped = fit_layouts(con, args.source, LAYOUT_ROWS, LAYOUTS)
    text = dict(model["party_text"])
    text["codes"], text["groups"] = layouts["codes"], layouts["groups"]
    model["party_text"] = text
    model["party_text_layouts_fit"] = {"rows": LAYOUT_ROWS, "kept_per_group": LAYOUTS, "source": "scripts/fit_party_text.py on a sample of the Swift file"}
    if args.sender_reuse:
        model["sender_popularity"] = json.loads(args.sender_reuse.read_text())["numbers"]["sender"]
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(json.dumps({"romance_victim_fit": model["romance_victim_fit"], "hour_fit": model["hour_fit"],
                      "layouts": {str(k): len(g["weights"]) for k, g in text["groups"].items()}, "skipped": skipped}, indent=1))


if __name__ == "__main__":
    main()
