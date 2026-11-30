"""Add the reference data the final-round package needs to a compact model: the Swift bank list and daily volumes.

    python scripts/fit_final_reference.py SOURCE_PROFILES.duckdb MODEL_IN.pkl MODEL_OUT.pkl

The output model stays on the team's computer and goes into the ZIP; it is not committed.
"""
import argparse
import pickle
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the model file names classes of the generator


def add_reference(connection, model):
    codes = dict(connection.execute("SELECT id, code FROM banks").fetchall())
    if sorted(codes) != list(range(model["nb"])):
        raise ValueError("The bank table does not match the model's bank catalogue")
    model["bank_codes"] = [codes[index] for index in range(model["nb"])]
    countries = np.asarray(model["countries"], dtype=object)[model["bank_country"]]
    if any(code[4:6] != country for code, country in zip(model["bank_codes"], countries)):
        raise ValueError("A bank code disagrees with the model's bank country")
    first_day, last_day = model["source_start"] // 86400, (1690848000 - 1) // 86400
    counts = dict(connection.execute("SELECT es // 86400, count(*) FROM pay GROUP BY 1").fetchall())
    if min(counts) < first_day or max(counts) > last_day:
        raise ValueError("Payments fall outside the generator calendar")
    model["day_counts"] = np.array([counts.get(day, 0) for day in range(first_day, last_day + 1)], dtype=np.uint32)
    model["swift_account_prefix"] = True
    model["bank_popularity"] = True
    # Found by a search against the graph measures of a 1,000,000-row sample of the Swift file (seed 2026):
    # payments and senders per receiver account, receiver accounts per bank, the busiest receiver's share.
    model["receiver_popularity"] = {"q": 0.6, "s": 0.9, "kappa": 0.5, "g": 0.5, "d": 0.8, "sigma": 2.0}
    if "endpoint_novelty" in model:
        model["endpoint_novelty"] = dict(model["endpoint_novelty"], by_popularity=True)
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("database", "model", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.model.open("rb") as stream:
        fitted = pickle.load(stream)
    with duckdb.connect(str(args.database), read_only=True) as source:
        fitted = add_reference(source, fitted)
    with args.output.open("xb") as stream:
        pickle.dump(fitted, stream, protocol=5)
    print(f"{args.output.stat().st_size:,} parameter bytes; {len(fitted['bank_codes']):,} banks; {int(fitted['day_counts'].sum()):,} payments over {len(fitted['day_counts'])} days")
