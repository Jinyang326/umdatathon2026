"""Fit the curves that spread short durations as the Swift file spreads them.

    python scripts/fit_short_duration_curves.py SWIFT.parquet MODEL.pkl OUTPUT.pkl RUN.csv [RUN.csv ...]

For payments without an anomaly label and a duration of 1 to 60 seconds, by number of banks (2 to 5, and 6 or
more), two curves are stored: the share of payments at or below each second in runs of the package without this
table (RUN.csv, pooled), and the same share in the Swift file before July. The generator moves a payment from
its place on the first curve to the same place on the second (`payment_fidelity.redistribute_short_durations`).
The runs must come from the model given, so the curves are fitted last, after every change that moves durations.
The method and the first table are Jinyang's (branch `jinyang/short-duration-candidate`); this script rebuilds
the observed curves of that table exactly.
"""
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def curves(con, reader, where):
    rows = con.execute(f"""
        SELECT least(CAST(PARTICIPANT_COUNT AS INTEGER), 6) AS banks, CAST(TOTAL_DURATION AS INTEGER) AS seconds, count(*) AS n
        FROM {reader}
        WHERE (ANOMALY_TYPE IS NULL OR CAST(ANOMALY_TYPE AS VARCHAR) = '')
          AND CAST(TOTAL_DURATION AS DOUBLE) BETWEEN 1 AND 60 AND {where}
        GROUP BY 1, 2""").fetchall()
    out, payments = {}, {}
    for group in range(2, 7):
        counts = np.zeros(61)
        for banks, seconds, n in rows:
            if banks == group:
                counts[seconds] += n
        payments[group] = int(counts.sum())
        out[group] = np.cumsum(counts) / counts.sum()
    return out, payments


if __name__ == "__main__":
    import duckdb
    source, base, output, *runs = sys.argv[1:]
    with open(base, "rb") as stream:
        model = pickle.load(stream)
    if "short_duration_curves" in model:
        raise SystemExit("The model already has the curves: fit them from runs of the model without them")
    con = duckdb.connect()
    observed, observed_payments = curves(con, f"read_parquet('{source}')", f"EPOCH_SECONDS < {int(model['train_cut'])}")
    files = ", ".join(f"'{run}'" for run in runs)
    generated, generated_payments = curves(con, f"read_csv([{files}], all_varchar=true)", "TRUE")
    model["short_duration_curves"] = {group: (generated[group], observed[group]) for group in range(2, 7)}
    model["short_duration_fit"] = {"observed": "Swift file before July, no anomaly label, 1 to 60 seconds",
                                   "observed_payments_by_number_of_banks": observed_payments,
                                   "generated_runs": len(runs), "generated_payments_by_number_of_banks": generated_payments}
    with open(output, "xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(model["short_duration_fit"])
