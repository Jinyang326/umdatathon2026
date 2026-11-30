"""Write one candidate output with the packaged entry code.

    python scripts/run_final_candidate.py MODEL.pkl OUTPUT.csv --seed 2026 [--rows N] [--without TABLE ...]

--without leaves tables out of the model for this run, for example `--without v7_duration` to get the durations
before calibration that scripts/fit_duration_calibration.py needs.
"""
import argparse
import pickle
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import FINAL_ROWS, FINAL_SEED, write_csv

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path); parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=FINAL_SEED); parser.add_argument("--rows", type=int, default=FINAL_ROWS)
    parser.add_argument("--without", nargs="*", default=[])
    args = parser.parse_args()
    with args.model.open("rb") as stream:
        fitted = pickle.load(stream)
    for table in args.without:
        del fitted[table]
    started = time.monotonic()
    write_csv(fitted, args.output.resolve(), rows=args.rows, seed=args.seed)
    print(f"{args.rows:,} rows in {time.monotonic() - started:.1f} seconds")
