"""Fit the duration calibration again for a model whose timing tables were reduced.

    python scripts/fit_duration_calibration.py quantiles BASE.json UNCALIBRATED.csv [UNCALIBRATED.csv ...]
    python scripts/fit_duration_calibration.py fit SOURCE_PROFILES.duckdb MODEL.pkl BASE.json MODEL_OUT.pkl

`quantiles` reads output generated with the calibration switched off (run_final_candidate.py --without v7_duration)
and stores 1,001 duration quantiles for each number of banks. `fit` takes the same quantiles of the Swift file from
the calibration database and writes the model with the new curves. Both sides use unlabelled payments before July,
as payment_fidelity.duration_quantiles does. Only quantiles are stored, no payment.
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from payment_fidelity import duration_quantiles, fit_curves  # noqa: E402

PROBABILITIES = np.linspace(.0005, .9995, 1001).tolist()


def base_quantiles(files, cutoff):
    import duckdb
    with duckdb.connect() as connection:
        listing = "[" + ", ".join("'" + str(f).replace("'", "''") + "'" for f in files) + "]"
        rows = connection.execute(
            f"""SELECT least(PARTICIPANT_COUNT, 6), quantile_disc(TOTAL_DURATION, ?), count(*)
                FROM read_csv({listing}, union_by_name=true)
                WHERE coalesce(ANOMALY_TYPE, '') = '' AND EPOCH_SECONDS < ? GROUP BY 1 ORDER BY 1""",
            [PROBABILITIES, cutoff]).fetchall()
    return {int(length): {"quantiles": [float(v) for v in values], "payments": int(count)} for length, values, count in rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("quantiles")
    one.add_argument("output", type=Path)
    one.add_argument("files", type=Path, nargs="+")
    one.add_argument("--cutoff", type=int, default=1688169600)
    two = commands.add_parser("fit")
    two.add_argument("database", type=Path)
    two.add_argument("model", type=Path)
    two.add_argument("base", type=Path)
    two.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "quantiles":
        result = {"cutoff": args.cutoff, "files": len(args.files), "by_banks": base_quantiles(args.files, args.cutoff)}
        args.output.write_text(json.dumps(result) + "\n")
        print({length: row["payments"] for length, row in result["by_banks"].items()})
    else:
        import duckdb
        base = json.loads(args.base.read_text())
        with open(args.model, "rb") as stream:
            model = pickle.load(stream)
        cutoff = model["v7_fit"]["cutoff"]
        if base["cutoff"] != cutoff:
            raise ValueError("The uncalibrated output was cut at another date than the model's fit")
        with duckdb.connect(str(args.database), read_only=True) as connection:
            source = duration_quantiles(connection, "pay", cutoff)
        simulated = {int(length): row["quantiles"] for length, row in base["by_banks"].items()}
        if set(source) != set(simulated):
            raise ValueError(f"Route lengths differ: Swift {sorted(source)}, model {sorted(simulated)}")
        model["v7_duration"] = fit_curves(source, simulated)
        model["calibrate_labelled_durations"] = True
        model["duration_calibration_fit"] = {
            "cutoff": cutoff, "quantiles": len(PROBABILITIES),
            "uncalibrated_payments": {int(k): row["payments"] for k, row in base["by_banks"].items()},
        }
        with open(args.output, "wb") as stream:
            pickle.dump(model, stream, protocol=pickle.HIGHEST_PROTOCOL)
        print("curves for route lengths", sorted(model["v7_duration"]), "bytes", args.output.stat().st_size)
