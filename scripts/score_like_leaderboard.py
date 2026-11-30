"""Score a generated CSV on every column, the way the final-round case study describes the leaderboard.

The case study names Jensen-Shannon distance and Theil's U, says free-text columns are first turned into basic
numeric metrics, and says graph relationships count. Swift has not published its features or weights, so this
is a wide panel over all 20 columns, not a copy of the leaderboard. Two equal-size samples of the Swift file
give the floor: the distance between two honest samples.

    python scripts/score_like_leaderboard.py reference SOURCE.parquet CACHE_DIR
    python scripts/score_like_leaderboard.py score CACHE_DIR OUTPUT.csv REPORT.json

Reports hold aggregate distances only. The cache holds two samples of the Swift file: keep it outside the repository.
"""
import argparse
import json
import pickle
from pathlib import Path

import duckdb
import numpy as np
from scipy.spatial.distance import jensenshannon

ROWS = 1_000_000
SEEDS = (2026, 2027)
TEXT = {"ORDERING_DETAILS": "sdet", "ORDERING_TOKENS": "stok", "BENEFICIARY_DETAILS": "rdet", "BENEFICIARY_TOKENS": "rtok"}
ACCOUNTS = {"ORDERING_ACCOUNT": "sacct", "BENEFICIARY_ACCOUNT": "racct"}
BASE = """
    CAST(EPOCH_SECONDS AS BIGINT) AS es, CAST(CURRENCY_CODE AS VARCHAR) AS cur, CAST(USD_AMOUNT AS DOUBLE) AS amt,
    CAST(ORDERING_BIC8 AS VARCHAR) AS ob, CAST(BENEFICIARY_BIC8 AS VARCHAR) AS bb, CAST(BIC8_PATH AS VARCHAR) AS path,
    CAST(TOTAL_DURATION AS DOUBLE) AS dur, CAST(CONTINUITY_QFLAG AS VARCHAR) AS flag,
    CAST(CURRENCY_CONVERSION_COUNT AS INTEGER) AS conv, CAST(PARTICIPANT_COUNT AS INTEGER) AS pc,
    CAST(TRANSACTION_TYPE_CODE AS VARCHAR) AS ttype,
    coalesce(CAST(ORDERING_ACCOUNT AS VARCHAR), '') AS sacct, coalesce(CAST(BENEFICIARY_ACCOUNT AS VARCHAR), '') AS racct,
    coalesce(CAST(ORDERING_DETAILS AS VARCHAR), '') AS sdet, coalesce(CAST(ORDERING_TOKENS AS VARCHAR), '') AS stok,
    coalesce(CAST(BENEFICIARY_DETAILS AS VARCHAR), '') AS rdet, coalesce(CAST(BENEFICIARY_TOKENS AS VARCHAR), '') AS rtok,
    CAST(ORDERING_TYPE AS VARCHAR) AS stype, CAST(BENEFICIARY_TYPE AS VARCHAR) AS rtype,
    coalesce(CAST(ANOMALY_TYPE AS VARCHAR), '') AS label
"""
# Views used for Theil's U: each is a column as it stands, or a numeric column cut into bands.
VIEWS = {
    "CURRENCY_CODE": "cur", "USD_AMOUNT band": "floor(log10(greatest(amt, 0.01)) * 2)", "ORDERING_BIC8": "ob",
    "BENEFICIARY_BIC8": "bb", "TOTAL_DURATION band": "floor(log10(greatest(dur, 1)) * 2)", "CONTINUITY_QFLAG": "flag",
    "CURRENCY_CONVERSION_COUNT": "conv", "PARTICIPANT_COUNT": "pc", "TRANSACTION_TYPE_CODE": "ttype",
    "ORDERING_TYPE": "stype", "BENEFICIARY_TYPE": "rtype", "ANOMALY_TYPE": "label",
    "hour": "(es // 3600) % 24", "weekday": "(es // 86400) % 7",
}


def metrics(column):
    """Basic numeric metrics of a text value."""
    return {
        "characters": f"length({column})",
        "words": f"CASE WHEN trim({column}) = '' THEN 0 ELSE len(regexp_split_to_array(trim({column}), '\\s+')) END",
        "lines": f"CASE WHEN {column} = '' THEN 0 ELSE length({column}) - length(replace({column}, chr(10), '')) + 1 END",
        "digits": f"length(regexp_replace({column}, '[^0-9]', '', 'g'))",
        "uppercase letters": f"length(regexp_replace({column}, '[^A-Z]', '', 'g'))",
        "lowercase letters": f"length(regexp_replace({column}, '[^a-z]', '', 'g'))",
        "other characters": f"length(regexp_replace({column}, '[A-Za-z0-9\\s]', '', 'g'))",
    }


def features(low, high):
    """Name -> (family, SQL expression on the base table)."""
    out = {
        "EPOCH_SECONDS, 100 equal bins": ("ordinary fields", f"least(99, greatest(0, floor((es - {low}) * 100.0 / ({high} - {low} + 1))))"),
        "EPOCH_SECONDS, day": ("ordinary fields", "es // 86400"),
        "EPOCH_SECONDS, hour of the week": ("ordinary fields", "(es // 3600) % 168"),
        "CURRENCY_CODE": ("ordinary fields", "cur"),
        "USD_AMOUNT, bins of a tenth of a power of ten": ("ordinary fields", "floor(log10(greatest(amt, 0.01)) * 10)"),
        "USD_AMOUNT, cents": ("ordinary fields", "CAST(round(amt * 100) AS BIGINT) % 100"),
        "TOTAL_DURATION, bins of a tenth of a power of ten": ("ordinary fields", "floor(log10(greatest(dur, 1)) * 10)"),
        "CONTINUITY_QFLAG": ("ordinary fields", "flag"),
        "CURRENCY_CONVERSION_COUNT": ("ordinary fields", "conv"),
        "PARTICIPANT_COUNT": ("ordinary fields", "pc"),
        "TRANSACTION_TYPE_CODE": ("ordinary fields", "ttype"),
        "ORDERING_TYPE": ("ordinary fields", "stype"),
        "BENEFICIARY_TYPE": ("ordinary fields", "rtype"),
        "ANOMALY_TYPE": ("ordinary fields", "label"),
        "ORDERING_BIC8": ("bank codes", "ob"),
        "BENEFICIARY_BIC8": ("bank codes", "bb"),
        "BIC8_PATH": ("bank codes", "path"),
        "BIC8_PATH, characters": ("bank codes", "length(path)"),
        "BIC8_PATH, digits": ("bank codes", "length(regexp_replace(path, '[^0-9]', '', 'g'))"),
    }
    for name, column in ACCOUNTS.items():
        for metric, expression in metrics(column).items():
            if metric not in ("words", "lines"):
                out[f"{name}, {metric}"] = ("account text", expression)
    for name, column in TEXT.items():
        for metric, expression in metrics(column).items():
            out[f"{name}, {metric}"] = ("party text", expression)
    return out


GRAPH = {
    # label-free shapes of the bank and account networks
    "payments per bank pair": "SELECT floor(log2(n)), count(*) FROM (SELECT count(*) AS n FROM t GROUP BY ob, bb) GROUP BY 1",
    "receiving banks per sending bank": "SELECT floor(log2(n)), count(*) FROM (SELECT count(DISTINCT bb) AS n FROM t GROUP BY ob) GROUP BY 1",
    "sending banks per receiving bank": "SELECT floor(log2(n)), count(*) FROM (SELECT count(DISTINCT ob) AS n FROM t GROUP BY bb) GROUP BY 1",
    "payments per sender account": "SELECT floor(log2(n)), count(*) FROM (SELECT count(*) AS n FROM t GROUP BY sacct) GROUP BY 1",
    "payments per receiver account": "SELECT floor(log2(n)), count(*) FROM (SELECT count(*) AS n FROM t GROUP BY racct) GROUP BY 1",
    "receivers per sender account": "SELECT floor(log2(n)), count(*) FROM (SELECT count(DISTINCT racct) AS n FROM t GROUP BY sacct) GROUP BY 1",
    "senders per receiver account": "SELECT floor(log2(n)), count(*) FROM (SELECT count(DISTINCT sacct) AS n FROM t GROUP BY racct) GROUP BY 1",
    "payments per sender and receiver pair": "SELECT floor(log2(n)), count(*) FROM (SELECT count(*) AS n FROM t GROUP BY sacct, racct) GROUP BY 1",
    "receiver accounts per receiving bank": "SELECT floor(log2(n)), count(*) FROM (SELECT count(DISTINCT racct) AS n FROM t GROUP BY bb) GROUP BY 1",
    "share of a bank's payments to its busiest receiver": "SELECT floor(share * 20), sum(total) FROM (SELECT max(n) / sum(n) AS share, sum(n) AS total FROM (SELECT bb, count(*) AS n FROM t GROUP BY bb, racct) GROUP BY bb) GROUP BY 1",
}
GRAPH_BY_CODE = {
    # these need the same bank codes as the Swift file
    "bank pair, by code": "SELECT ob || '>' || bb, count(*) FROM t GROUP BY 1",
    "route step, by code": """SELECT list_extract(parts, CAST(i AS BIGINT)) || '>' || list_extract(parts, CAST(i + 1 AS BIGINT)), count(*)
        FROM (SELECT string_split(path, ';') AS parts FROM t), range(1, 20) AS r(i) WHERE i < len(parts) GROUP BY 1""",
    "bank anywhere on the route, by code": "SELECT bank, count(*) FROM (SELECT unnest(string_split(path, ';')) AS bank FROM t) GROUP BY 1",
}


def distance(left, right):
    keys = {key: index for index, key in enumerate(set(left) | set(right))}
    a = np.zeros(len(keys)); b = np.zeros(len(keys))
    for key, count in left.items():
        a[keys[key]] = count
    for key, count in right.items():
        b[keys[key]] = count
    return float(jensenshannon(a, b, base=2))


def load(connection, name, path, rows=None, seed=None):
    path = Path(path)
    reader = f"read_parquet('{path}')" if path.suffix == ".parquet" else f"read_csv('{path}', header=True, all_varchar=True)"
    sample = f" USING SAMPLE reservoir ({rows} ROWS) REPEATABLE ({seed})" if rows else ""
    connection.execute(f"CREATE OR REPLACE TEMP TABLE {name} AS SELECT {BASE} FROM (SELECT * FROM {reader}{sample})")


def profile(connection, table, low=None, high=None):
    connection.execute(f"CREATE OR REPLACE TEMP VIEW t AS SELECT * FROM {table}")
    rows, start, end = connection.execute("SELECT count(*), min(es), max(es) FROM t").fetchone()
    low, high = (start, end) if low is None else (low, high)
    feature_list = features(low, high)
    select = ", ".join(f"{expression} AS f{index}" for index, (_, expression) in enumerate(feature_list.values()))
    connection.execute(f"CREATE OR REPLACE TEMP TABLE derived AS SELECT {select} FROM t")
    histograms = {}
    for index, name in enumerate(feature_list):
        histograms[name] = dict(connection.execute(f"SELECT f{index}, count(*) FROM derived GROUP BY 1").fetchall())
    for name, query in {**GRAPH, **GRAPH_BY_CODE}.items():
        histograms[name] = dict(connection.execute(query).fetchall())
    views = ", ".join(f"{expression} AS v{index}" for index, expression in enumerate(VIEWS.values()))
    connection.execute(f"CREATE OR REPLACE TEMP TABLE views AS SELECT {views} FROM t")

    def entropy(columns):
        return connection.execute(
            f"SELECT -sum(p * ln(p)) FROM (SELECT count(*) / {rows}.0 AS p FROM views GROUP BY {columns})").fetchone()[0]

    names = list(VIEWS)
    single = [entropy(f"v{index}") for index in range(len(names))]
    theil = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            mutual = single[i] + single[j] - entropy(f"v{i}, v{j}")
            # U(X|Y): the share of the uncertainty in X that knowing Y removes
            theil[f"{names[i]} given {names[j]}"] = float(np.clip(mutual / single[i], 0, 1)) if single[i] > 0 else None
            theil[f"{names[j]} given {names[i]}"] = float(np.clip(mutual / single[j], 0, 1)) if single[j] > 0 else None
    stats = {"rows": rows, "first_second": start, "last_second": end}
    for column in ("ob", "bb", "path", "sacct", "racct"):
        stats[f"distinct_{column}"] = connection.execute(f"SELECT count(DISTINCT {column}) FROM t").fetchone()[0]
    return {"histograms": histograms, "theil": theil, "stats": stats, "low": low, "high": high}


def family_of(name):
    if name in GRAPH:
        return "graph shape"
    if name in GRAPH_BY_CODE:
        return "bank codes"
    return features(0, 1)[name][0]


def compare(reference, other):
    distances = {name: distance(reference["histograms"][name], other["histograms"][name]) for name in reference["histograms"]}
    gaps = {name: abs(value - other["theil"][name]) for name, value in reference["theil"].items()
            if value is not None and other["theil"].get(name) is not None}
    return distances, gaps


def build_reference(source, cache, rows=ROWS):
    cache.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as connection:
        connection.execute("SET threads=6"); connection.execute("SET memory_limit='8GB'")
        first = None
        for seed in SEEDS:
            load(connection, "sample", source, rows, seed)
            result = profile(connection, "sample", *((first["low"], first["high"]) if first else (None, None)))
            first = first or result
            with (cache / f"reference-{seed}.pkl").open("wb") as stream:
                pickle.dump(result, stream, protocol=5)
            print(f"reference sample {seed}: {result['stats']}")


def score(cache, generated, report):
    references = []
    for seed in SEEDS:
        with (cache / f"reference-{seed}.pkl").open("rb") as stream:
            references.append(pickle.load(stream))
    with duckdb.connect() as connection:
        connection.execute("SET threads=6"); connection.execute("SET memory_limit='8GB'")
        load(connection, "generated", generated)
        candidate = profile(connection, "generated", references[0]["low"], references[0]["high"])
    floor, floor_gaps = compare(references[0], references[1])
    distances, gaps = compare(references[0], candidate)
    families = {}
    for name in distances:
        families.setdefault(family_of(name), []).append(name)
    summary = {
        family: {"features": len(names), "two_swift_samples": float(np.mean([floor[n] for n in names])),
                 "generated": float(np.mean([distances[n] for n in names]))}
        for family, names in families.items()
    }
    summary["all features"] = {"features": len(distances), "two_swift_samples": float(np.mean(list(floor.values()))),
                               "generated": float(np.mean(list(distances.values())))}
    result = {
        "rows": candidate["stats"]["rows"], "reference_rows": references[0]["stats"]["rows"],
        "mean_jensen_shannon_distance_by_family": summary,
        "theil_u": {"pairs": len(gaps), "mean_gap_two_swift_samples": float(np.mean(list(floor_gaps.values()))),
                    "mean_gap_generated": float(np.mean(list(gaps.values()))), "largest_gap_generated": float(max(gaps.values()))},
        "jensen_shannon_distance": {name: {"family": family_of(name), "two_swift_samples": floor[name], "generated": distances[name]}
                                    for name in distances},
        "theil_u_gap": {name: {"swift": references[0]["theil"][name], "generated": candidate["theil"][name],
                               "gap": gaps[name], "gap_two_swift_samples": floor_gaps[name]} for name in gaps},
        "counts": {"swift_sample": references[0]["stats"], "generated": candidate["stats"]},
    }
    Path(report).write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    print(f"{'family':18s} {'features':>8s} {'two Swift samples':>18s} {'generated':>10s}")
    for family, row in summary.items():
        print(f"{family:18s} {row['features']:8d} {row['two_swift_samples']:18.4f} {row['generated']:10.4f}")
    print(f"Theil's U, {len(gaps)} ordered pairs: mean gap {result['theil_u']['mean_gap_generated']:.4f} "
          f"(two Swift samples {result['theil_u']['mean_gap_two_swift_samples']:.4f}), largest {result['theil_u']['largest_gap_generated']:.4f}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    reference = commands.add_parser("reference")
    reference.add_argument("source", type=Path); reference.add_argument("cache", type=Path)
    reference.add_argument("--rows", type=int, default=ROWS)
    scoring = commands.add_parser("score")
    scoring.add_argument("cache", type=Path); scoring.add_argument("generated", type=Path); scoring.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.command == "reference":
        build_reference(args.source, args.cache, args.rows)
    else:
        score(args.cache, args.generated, args.report)
