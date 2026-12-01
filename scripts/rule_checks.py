"""One check per reconstructed rule, inside its own condition.

    python scripts/rule_checks.py SWIFT.parquet OUTPUT.json NAME:SEED=FILE.csv [NAME:SEED=FILE.csv ...]

At the second workshop the organisers said they also compare a distribution inside a specific case, between
their generator and ours. Each check here takes one rule: the distribution of a column inside each value of the
rule's condition, compared by Jensen-Shannon distance (base 2) and averaged over the values of the condition by
their share of payments in the Swift sample. Conditions with fewer than 200 payments in the Swift sample are left
out. For every seed named, the Swift sample is drawn as the evaluator draws it (one million rows, reservoir,
REPEATABLE seed); a second sample (seed plus 1) gives the distance between two honest samples.
Writes distances only.
"""
import json
import sys

import duckdb
import numpy as np
from scipy.spatial.distance import jensenshannon

CHECKS = {
    "hour of the day, by country of the sending bank": ("(es // 3600) % 24", "substr(ob, 5, 2)"),
    "weekday, by country of the sending bank": ("(es // 86400) % 7", "substr(ob, 5, 2)"),
    "currency, by country of the first bank": ("cur", "substr(path, 5, 2)"),
    "payment type, by number of banks": ("ttype", "least(pc, 6)"),
    "currency conversions, by number of banks": ("conv", "least(pc, 6)"),
    "duration, by number of banks": ("floor(log10(greatest(dur, 1)) * 10)", "least(pc, 6)"),
    "duration, by payment type": ("floor(log10(greatest(dur, 1)) * 10)", "ttype"),
    "amount, by customer types": ("floor(log10(greatest(amt, 0.01)) * 5)", "stype || rtype"),
    "amount, by currency": ("floor(log10(greatest(amt, 0.01)) * 5)", "cur"),
    "anomaly type, by sender type and currency": ("label", "stype || ' ' || cur"),
    "anomaly type, by customer types": ("label", "stype || rtype"),
    "receiver type, by sender type": ("rtype", "stype"),
    "number of banks, by country of the first bank": ("least(pc, 8)", "substr(path, 5, 2)"),
}
BASE = """CAST(EPOCH_SECONDS AS BIGINT) AS es, CAST(CURRENCY_CODE AS VARCHAR) AS cur, CAST(USD_AMOUNT AS DOUBLE) AS amt,
          CAST(ORDERING_BIC8 AS VARCHAR) AS ob, CAST(BIC8_PATH AS VARCHAR) AS path, CAST(TOTAL_DURATION AS DOUBLE) AS dur,
          CAST(CURRENCY_CONVERSION_COUNT AS INTEGER) AS conv, CAST(PARTICIPANT_COUNT AS INTEGER) AS pc,
          CAST(TRANSACTION_TYPE_CODE AS VARCHAR) AS ttype, CAST(ORDERING_TYPE AS VARCHAR) AS stype,
          CAST(BENEFICIARY_TYPE AS VARCHAR) AS rtype, coalesce(CAST(ANOMALY_TYPE AS VARCHAR), '') AS label"""


def tables(con, reader):
    con.execute(f"CREATE OR REPLACE TEMP TABLE t AS SELECT {BASE} FROM {reader}")
    out = {}
    for name, (value, condition) in CHECKS.items():
        counts = {}
        for c, v, n in con.execute(f"SELECT CAST({condition} AS VARCHAR), CAST({value} AS VARCHAR), count(*) FROM t GROUP BY 1, 2").fetchall():
            counts.setdefault(c, {})[v] = n
        out[name] = counts
    return out


def distance(reference, other):
    """Mean distance inside the conditions of the reference, weighted by their payments."""
    total = weighted = 0.0
    for condition, left in reference.items():
        payments = sum(left.values())
        if payments < 200:
            continue
        right = other.get(condition, {})
        keys = sorted(set(left) | set(right), key=str)
        d = 1.0 if not right else float(jensenshannon([left.get(k, 0) for k in keys], [right.get(k, 0) for k in keys], base=2))
        total += payments
        weighted += payments * d
    return weighted / total


if __name__ == "__main__":
    swift, output, *generated = sys.argv[1:]
    con = duckdb.connect()
    samples, result = {}, {"two Swift samples": {}}
    for item in generated:
        label, path = item.split("=", 1)
        name, seed = label.rsplit(":", 1)
        if seed not in samples:
            sample = "(SELECT * FROM read_parquet('{}') USING SAMPLE reservoir (1000000 ROWS) REPEATABLE ({}))"
            samples[seed] = tables(con, sample.format(swift, int(seed)))
            second = tables(con, sample.format(swift, int(seed) + 1))
            result["two Swift samples"][seed] = {check: distance(samples[seed][check], second[check]) for check in CHECKS}
        other = tables(con, f"read_csv('{path}', all_varchar=true)")
        result.setdefault(name, {})[seed] = {check: distance(samples[seed][check], other[check]) for check in CHECKS}
    with open(output, "x") as stream:
        json.dump(result, stream, indent=1)
    names = list(result)
    print(f"{'check':46s} " + " | ".join(names))
    for check in CHECKS:
        print(f"{check[:46]:46s} " + " | ".join(" ".join(f"{result[n][s][check]:.4f}" for s in result[n]) for n in names))
    print(f"{'mean':46s} " + " | ".join(" ".join(f"{np.mean(list(result[n][s].values())):.4f}" for s in result[n]) for n in names))
