"""Local fidelity and record-overlap checks for final-round CSVs."""
import argparse
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy.spatial.distance import jensenshannon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import OUTPUT_COLUMNS
from synthetic_generator import CUT

NUMERIC_TYPES = {
    "EPOCH_SECONDS": "BIGINT", "USD_AMOUNT": "DOUBLE", "TOTAL_DURATION": "DOUBLE",
    "CURRENCY_CONVERSION_COUNT": "INTEGER", "PARTICIPANT_COUNT": "INTEGER",
}
FEATURES = {
    "currency": "CURRENCY_CODE",
    "amount_band": "floor(log10(greatest(USD_AMOUNT, 0.01)) * 2) / 2",
    "duration_band": "floor(log10(greatest(TOTAL_DURATION, 1)) * 2) / 2",
    "sender_country": "substr(ORDERING_BIC8, 5, 2)",
    "receiver_country": "substr(BENEFICIARY_BIC8, 5, 2)",
    "route_sender_country": "substr(BIC8_PATH, 5, 2)",
    "route_receiver_country": "substr(right(BIC8_PATH, 8), 5, 2)",
    "payment_type": "TRANSACTION_TYPE_CODE",
    "route_length": "PARTICIPANT_COUNT",
    "conversions": "CURRENCY_CONVERSION_COUNT",
    "continuity": "CONTINUITY_QFLAG",
    "sender_type": "ORDERING_TYPE",
    "receiver_type": "BENEFICIARY_TYPE",
    "anomaly": "ANOMALY_TYPE",
    "utc_hour": "(EPOCH_SECONDS // 3600) % 24",
    "calendar_day": "EPOCH_SECONDS // 86400",
}
for role in ("ORDERING", "BENEFICIARY"):
    for field in ("DETAILS", "TOKENS"):
        name = f"{role}_{field}"
        FEATURES[f"{name}_characters"] = f"length({name})"
        FEATURES[f"{name}_lines"] = f"length({name}) - length(replace({name}, chr(10), '')) + 1"
        FEATURES[f"{name}_digits"] = f"length(regexp_replace({name}, '[^0-9]', '', 'g'))"
        FEATURES[f"{name}_empty"] = f"coalesce({name}, '') = ''"

DEPENDENCIES = (
    ("sender_type", "amount_band"), ("receiver_type", "amount_band"),
    ("sender_country", "amount_band"), ("sender_country", "utc_hour"),
    ("route_sender_country", "currency"), ("route_receiver_country", "currency"),
    ("route_length", "duration_band"), ("route_length", "payment_type"),
    ("route_length", "conversions"), ("payment_type", "duration_band"),
    ("sender_type", "anomaly"), ("receiver_type", "anomaly"),
)


def distance(left, right):
    keys = sorted(set(left) | set(right), key=repr)
    if not keys:
        return None
    return float(jensenshannon([left.get(k, 0) for k in keys],
                              [right.get(k, 0) for k in keys], base=2))


def theil(rows):
    """Return U(X|Y), U(Y|X) from aggregated (X, Y, count) rows."""
    counts_x, counts_y = {}, {}
    for x, y, count in rows:
        counts_x[x] = counts_x.get(x, 0) + count
        counts_y[y] = counts_y.get(y, 0) + count
    n = sum(counts_x.values())
    hx = -sum((p / n) * np.log(p / n) for p in counts_x.values())
    hy = -sum((p / n) * np.log(p / n) for p in counts_y.values())
    mi = sum((p / n) * np.log((p / counts_x[x]) * (n / counts_y[y])) for x, y, p in rows)
    return [float(np.clip(mi / h, 0, 1)) if h > 0 else None for h in (hx, hy)]


def register(connection, name, path):
    relation = (connection.read_parquet(str(path)) if path.suffix == ".parquet"
                else connection.read_csv(str(path), header=True, all_varchar=True))
    relation.create_view(name + "_csv", replace=True)
    fields = ", ".join(
        f"CAST({field} AS {NUMERIC_TYPES[field]}) AS {field}" if field in NUMERIC_TYPES else field
        for field in OUTPUT_COLUMNS
    )
    connection.execute(f"CREATE OR REPLACE VIEW {name} AS SELECT {fields} FROM {name}_csv")


def sample(connection, subset, original, rows, seed):
    connection.execute(f"""
        CREATE TEMP TABLE {subset} AS SELECT * FROM {original}
        USING SAMPLE reservoir ({rows} ROWS) REPEATABLE ({seed})
    """)


def profile(connection, subset):
    expressions = ", ".join(f"{expr} AS {name}" for name, expr in FEATURES.items())
    connection.execute(f"CREATE OR REPLACE TEMP TABLE features AS SELECT {expressions} FROM {subset}")
    histograms = {
        name: dict(connection.execute(f"SELECT {name}, count(*) FROM features GROUP BY 1").fetchall())
        for name in FEATURES
    }
    dependencies = {}
    for x, y in DEPENDENCIES:
        result = theil(connection.execute(f"SELECT {x}, {y}, count(*) FROM features GROUP BY 1, 2").fetchall())
        dependencies[f"{x}|{y}"], dependencies[f"{y}|{x}"] = result
    pairs = f"""
        WITH pairs AS (
            SELECT left(BIC8_PATH, 8) AS sender, right(BIC8_PATH, 8) AS receiver,
                   count_if(EPOCH_SECONDS < {CUT}) AS earlier,
                   count_if(EPOCH_SECONDS >= {CUT}) AS later, count(*) AS payments
            FROM {subset} WHERE PARTICIPANT_COUNT >= 3 GROUP BY 1, 2
        )
    """
    graph = connection.execute(pairs + """
        SELECT coalesce(sum(earlier), 0), coalesce(sum(later), 0), count(*),
               count_if(earlier = 0 AND later > 0), count_if(earlier = 0 AND later = 1)
        FROM pairs
    """).fetchone()
    histograms["endpoint_pair_frequency"] = dict(connection.execute(pairs + """
        SELECT floor(log2(payments)), count(*) FROM pairs GROUP BY 1
    """).fetchall())
    histograms["endpoint_sender_degree"] = dict(connection.execute(pairs + """
        SELECT floor(log2(degree)), count(*) FROM
        (SELECT count(*) AS degree FROM pairs GROUP BY sender) GROUP BY 1
    """).fetchall())
    histograms["corridor"] = dict(connection.execute("""
        SELECT (route_sender_country, route_receiver_country), count(*) FROM features GROUP BY 1
    """).fetchall())
    histograms["route_profile"] = dict(connection.execute("""
        SELECT (route_length, payment_type, conversions, duration_band), count(*) FROM features GROUP BY 1
    """).fetchall())
    top_one, top_ten = connection.execute(f"""
        WITH receivers AS (
            SELECT BENEFICIARY_BIC8 AS bank, BENEFICIARY_ACCOUNT AS receiver, count(*) AS payments
            FROM {subset} WHERE coalesce(ANOMALY_TYPE, '') = '' AND EPOCH_SECONDS >= {CUT}
            GROUP BY 1, 2
        ), ranked AS (
            SELECT payments, row_number() OVER (PARTITION BY bank ORDER BY payments DESC) AS rank
            FROM receivers
        )
        SELECT sum(payments) FILTER (WHERE rank = 1) / sum(payments),
               sum(payments) FILTER (WHERE rank <= 10) / sum(payments)
        FROM ranked
    """).fetchone()
    repeats = connection.execute(f"""
        WITH pairs AS (
            SELECT count_if(EPOCH_SECONDS < {CUT}) AS earlier,
                   count_if(EPOCH_SECONDS >= {CUT}) AS later
            FROM {subset} WHERE coalesce(ANOMALY_TYPE, '') = ''
            GROUP BY ORDERING_ACCOUNT, BENEFICIARY_ACCOUNT
        )
        SELECT sum(later) FILTER (WHERE earlier > 0) / nullif(sum(later), 0) FROM pairs
    """).fetchone()[0]
    rows, start, end, invalid = connection.execute(f"""
        SELECT count(*), min(EPOCH_SECONDS), max(EPOCH_SECONDS),
               count_if(NOT isfinite(USD_AMOUNT) OR USD_AMOUNT <= 0 OR TOTAL_DURATION < 0
                   OR (TRANSACTION_TYPE_CODE = 'Direct') <> (PARTICIPANT_COUNT = 2)
                   OR PARTICIPANT_COUNT <> len(string_split(replace(BIC8_PATH, ';...', ''), ';'))
                   OR (CONTINUITY_QFLAG = 'N') <> contains(BIC8_PATH, '...'))
        FROM {subset}
    """).fetchone()
    stats = dict(zip(("prior_long_route_rows", "july_long_route_rows", "endpoint_pairs",
                      "july_new_pairs", "july_new_singletons"), graph))
    stats.update(rows=rows, min_epoch=start, max_epoch=end, invalid_rows=invalid,
                 receiver_top_one=top_one, receiver_top_ten=top_ten, sender_payee_repeat_share=repeats)
    return histograms, dependencies, stats


def compare(left, right):
    h1, u1, stats1 = left
    h2, u2, stats2 = right
    return {
        "jensen_shannon": {name: distance(h1[name], h2[name]) for name in h1},
        "theil_u": {
            name: {"reference": u1[name], "comparison": u2[name],
                   "absolute_gap": abs(u1[name] - u2[name]) if None not in (u1[name], u2[name]) else None}
            for name in u1
        },
        "reference": stats1,
        "comparison": stats2,
    }


def overlaps(connection):
    equality = " AND ".join(f"g.{field} IS NOT DISTINCT FROM s.{field}" for field in OUTPUT_COLUMNS)
    return connection.execute(f"""
        SELECT count(*) FROM generated_rows g SEMI JOIN source s ON {equality}
    """).fetchone()[0]


def evaluate(source, generated, seed, *, exact_overlap=False):
    with duckdb.connect() as connection:
        connection.execute("SET threads=1")
        connection.execute("SET memory_limit='3GB'")
        register(connection, "source", source)
        register(connection, "generated", generated)
        columns = [column[0] for column in connection.execute("DESCRIBE generated_csv").fetchall()]
        if columns != list(OUTPUT_COLUMNS):
            raise ValueError("Generated CSV headers differ from the competition schema")
        connection.execute("CREATE TEMP TABLE generated_rows AS SELECT * FROM generated")
        total = connection.execute("SELECT count(*) FROM generated_rows").fetchone()[0]
        if total == 0:
            raise ValueError("Generated CSV must contain payment records")
        sample(connection, "reference", "source", total, seed)
        sample(connection, "second_reference", "source", total, seed + 1)
        reference = profile(connection, "reference")
        if reference[2]["rows"] != total:
            raise ValueError("Original dataset is smaller than the generated dataset")
        result = {
            "reference_seed": seed,
            "source_variation": compare(reference, profile(connection, "second_reference")),
            "generated_fidelity": compare(reference, profile(connection, "generated_rows")),
        }
        if exact_overlap:
            result["source_record_overlaps"] = overlaps(connection)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "generated", "report"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--exact-overlap", action="store_true")
    args = parser.parse_args()
    report = evaluate(args.source, args.generated, args.seed, exact_overlap=args.exact_overlap)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
