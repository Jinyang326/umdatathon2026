"""Fit the optional endpoint novelty experiment on an earlier payment window."""
import argparse
import pickle
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic_generator import CUT

# 16 June 2023 UTC. The fit uses payments through 30 June only.
WINDOW_START = 1686873600


def fit_shares(connection, *, sample_percent):
    if not 1 <= sample_percent <= 100:
        raise ValueError("Exposure percentage must be between 1 and 100")
    total, singletons, repeated_payments, repeated_pairs = connection.execute("""
        WITH pairs AS (
            SELECT count_if(es < $start) AS known, count_if(es >= $start) AS later
            FROM pay WHERE pc >= 3 AND es < $cut AND label = ''
              AND hash(es, sacct, racct, amt, route) % 100 < $sample
            GROUP BY left(route, 8), right(route, 8)
        )
        SELECT sum(later), count_if(known = 0 AND later = 1),
               coalesce(sum(later) FILTER (WHERE known = 0 AND later > 1), 0),
               count_if(known = 0 AND later > 1)
        FROM pairs
    """, {"start": WINDOW_START, "cut": CUT, "sample": sample_percent}).fetchone()
    if not total:
        raise ValueError("Calibration must cover the June 16–30 fit window")
    return {
        "singleton_payment_share": singletons / total,
        "recurring_payment_share": repeated_payments / total,
        "reuse_probability": 1 - repeated_pairs / repeated_payments if repeated_payments else 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("database", "baseline", "candidate"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--sample-percent", type=int, default=10)
    args = parser.parse_args()
    with args.baseline.open("rb") as stream:
        model = pickle.load(stream)
    if model["version"] != 10 or "endpoint_novelty" in model:
        raise ValueError("Start from a frozen V10 model")
    with duckdb.connect(str(args.database), read_only=True) as connection:
        model["endpoint_novelty"] = fit_shares(connection, sample_percent=args.sample_percent)
    with args.candidate.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(model["endpoint_novelty"])
