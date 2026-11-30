"""Checks the second workshop named and the local scorer did not have, on one million payments.

    python scripts/score_targeted.py SWIFT.parquet OUTPUT.json GENERATED.csv [GENERATED.csv ...]

The reference is every tenth payment of the Swift file (row 3, 13, 23, ...) and the floor a second, disjoint
tenth (row 7, 17, ...), so both are about one million payments spread over the whole period. Every check is
a distribution compared by Jensen-Shannon distance (base 2), or a Theil's U value compared by its gap.

At the workshop (30 November 2026) the organisers said they rank accounts from most to least active and
compare the shape of that curve, derive metrics from the structure of account numbers, count which text
keywords appear and in which order, and use graph metrics. The checks below follow that; their exact
definitions are ours. Writes distributions and distances only, no account or bank value.
"""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy.spatial.distance import jensenshannon

IBAN = "^_FAKE_[A-Z]{2}[0-9]{2}"
ROLES = {"sender": ("ORDERING_ACCOUNT", "ORDERING_BIC8", "ORDERING_TOKENS"),
         "beneficiary": ("BENEFICIARY_ACCOUNT", "BENEFICIARY_BIC8", "BENEFICIARY_TOKENS")}
# Bins of a count on a scale of powers of two: 1, 2, 3-4, 5-8, 9-16, ...
LOG2 = "CAST(ceil(log2(greatest({x}, 1))) AS INTEGER)"
CHECKS = {
    "accounts": ["account kind", "length of other account formats", "zeros in the account",
                 "payments per account", "payment share by account rank"],
    "banks and routes": ["payments per bank", "payment share by bank rank", "bank count"],
    "party text": ["token types", "pairs of consecutive token types", "tokens per field"],
}


def load(con, path, sample=None):
    if str(path).endswith(".parquet"):
        where = f"WHERE rn % 10 = {sample}" if sample is not None else ""
        con.execute(f"""CREATE OR REPLACE TABLE t AS SELECT * EXCLUDE (rn) FROM
                        (SELECT *, row_number() OVER () - 1 AS rn FROM read_parquet('{path}')) {where}""")
    else:
        con.execute(f"CREATE OR REPLACE TABLE t AS SELECT * FROM read_csv('{path}', all_varchar=true)")
    con.execute("""CREATE OR REPLACE TABLE routes AS SELECT string_split(BIC8_PATH, ';') s, CAST(PARTICIPANT_COUNT AS INTEGER) n,
                   CURRENCY_CODE cur, ORDERING_BIC8 ob FROM t""")


def hist(con, sql):
    return {str(k): float(v) for k, v in con.execute(sql).fetchall()}


def ranked(con, table, column):
    """Share of all payments held by each band of ranks (rank 1, 2-3, 4-7, ...), most active first."""
    return hist(con, f"""WITH c AS (SELECT {column} k, count(*) c FROM {table} GROUP BY 1),
                         r AS (SELECT c, row_number() OVER (ORDER BY c DESC) rk FROM c)
                         SELECT CAST(floor(log2(rk)) AS INTEGER), sum(c) FROM r GROUP BY 1""")


def activity(con, table, column):
    """Number of accounts or banks by how many payments they have (1, 2, 3-4, 5-8, ...)."""
    return hist(con, f"""WITH c AS (SELECT {column} k, count(*) c FROM {table} GROUP BY 1)
                         SELECT {LOG2.format(x='c')}, count(*) FROM c GROUP BY 1""")


def theil(con, x, y, table):
    def h(cols):
        return con.execute(f"""WITH g AS (SELECT {cols}, count(*) c FROM {table} GROUP BY ALL)
                               SELECT -sum(c * ln(c / (SELECT count(*) FROM {table}))) / (SELECT count(*) FROM {table}) FROM g""").fetchone()[0]
    hx = h(x)
    return float((hx + h(y) - h(f"{x}, {y}")) / hx) if hx else None


def profile(con):
    p, u, counts = {}, {}, {}
    for role, (account, bank, tokens) in ROLES.items():
        p[f"account kind, {role}"] = hist(con, f"""SELECT CASE WHEN NOT regexp_matches({account}, '{IBAN}') THEN 'other format'
            WHEN substr({account}, 11, 4) = substr({bank}, 1, 4) AND substr({account}, 15, 8) = '00000000' AND length({account}) = 28
            THEN 'IBAN: bank digits, eight zeros, six digits' ELSE 'IBAN: other body' END, count(*) FROM t GROUP BY 1""")
        p[f"length of other account formats, {role}"] = hist(con, f"SELECT length({account}), count(*) FROM t WHERE NOT regexp_matches({account}, '{IBAN}') GROUP BY 1")
        p[f"zeros in the account, {role}"] = hist(con, f"SELECT least(length({account}) - length(replace({account}, '0', '')), 20), count(*) FROM t GROUP BY 1")
        p[f"payments per account, {role}"] = activity(con, "t", account)
        p[f"payment share by account rank, {role}"] = ranked(con, "t", account)
        p[f"payments per bank, {role}"] = activity(con, "t", bank)
        p[f"payment share by bank rank, {role}"] = ranked(con, "t", bank)
        con.execute(f"""CREATE OR REPLACE TABLE tok AS SELECT row_number() OVER () id,
                        regexp_extract_all(replace({tokens}, chr(10), ' <nl> '), '<([a-z_]+)', 1) w FROM t""")
        con.execute("CREATE OR REPLACE TABLE tw AS SELECT id, unnest(w) w, generate_subscripts(w, 1) i FROM tok")
        p[f"token types, {role}"] = hist(con, "SELECT w, count(*) FROM tw GROUP BY 1")
        p[f"pairs of consecutive token types, {role}"] = hist(con, """SELECT a.w || ' > ' || b.w, count(*) FROM tw a JOIN tw b
                                                                      ON a.id = b.id AND b.i = a.i + 1 GROUP BY 1""")
        p[f"tokens per field, {role}"] = hist(con, "SELECT least(len(w), 40), count(*) FROM tok GROUP BY 1")
        counts[f"distinct {role} accounts"] = con.execute(f"SELECT count(DISTINCT {account}) FROM t").fetchone()[0]
        counts[f"distinct {role} banks"] = con.execute(f"SELECT count(DISTINCT {bank}) FROM t").fetchone()[0]
    con.execute("""CREATE OR REPLACE TABLE middle AS SELECT s[1] a, s[len(s)] b, unnest(s[2:len(s) - 1]) m, n, cur FROM routes
                   WHERE len(s) > 2 AND NOT list_contains(s, '...')""")
    p["payments per bank, middle"] = activity(con, "middle", "m")
    p["payment share by bank rank, middle"] = ranked(con, "middle", "m")
    p["bank count"] = hist(con, "SELECT least(n, 12), count(*) FROM routes GROUP BY 1")
    counts["distinct middle banks"] = con.execute("SELECT count(DISTINCT m) FROM middle").fetchone()[0]
    counts["share of middle-bank traffic at the 50 busiest middle banks"] = con.execute(
        "WITH g AS (SELECT m, count(*) c FROM middle GROUP BY 1 ORDER BY 2 DESC LIMIT 50) SELECT sum(c) / (SELECT count(*) FROM middle) FROM g").fetchone()[0]
    con.execute("CREATE OR REPLACE TABLE three AS SELECT * FROM middle WHERE n = 3")
    con.execute("CREATE OR REPLACE TABLE first AS SELECT s[1] a, n FROM routes WHERE s[1] <> '...'")
    u["bank count given the sending bank of the route"] = theil(con, "n", "a", "first")
    u["middle bank given the first bank, three-bank routes"] = theil(con, "m", "a", "three")
    u["middle bank given the currency, three-bank routes"] = theil(con, "m", "cur", "three")
    u["CURRENCY_CODE given ORDERING_BIC8"] = theil(con, "CURRENCY_CODE", "ORDERING_BIC8", "t")
    u["BENEFICIARY_BIC8 given ORDERING_BIC8"] = theil(con, "BENEFICIARY_BIC8", "ORDERING_BIC8", "t")
    counts["rows"] = con.execute("SELECT count(*) FROM t").fetchone()[0]
    return {"distributions": p, "theil_u": u, "counts": counts}


def distance(a, b):
    keys = sorted(set(a) | set(b))
    x, y = np.array([a.get(k, 0.0) for k in keys]), np.array([b.get(k, 0.0) for k in keys])
    return float(jensenshannon(x / x.sum(), y / y.sum(), base=2)) if x.sum() and y.sum() else None


def compare(reference, other):
    return {name: distance(values, other["distributions"].get(name, {})) for name, values in reference["distributions"].items()}


def group_of(name):
    return next(group for group, checks in CHECKS.items() if any(name.startswith(check) for check in checks))


def summary(reference, floor, generated):
    js, js_floor = compare(reference, generated), compare(reference, floor)
    groups = {}
    for name, value in js.items():
        groups.setdefault(group_of(name), []).append((value, js_floor[name]))
    return {
        "jensen_shannon_distance": {name: {"generated": js[name], "two_swift_samples": js_floor[name]} for name in js},
        "mean_by_group": {g: {"checks": len(v), "generated": float(np.mean([a for a, _ in v])), "two_swift_samples": float(np.mean([b for _, b in v]))}
                          for g, v in groups.items()},
        "theil_u": {name: {"swift": reference["theil_u"][name], "two_swift_samples": floor["theil_u"][name], "generated": generated["theil_u"][name]}
                    for name in reference["theil_u"]},
        "counts": {name: {"swift": reference["counts"][name], "two_swift_samples": floor["counts"][name], "generated": generated["counts"][name]}
                   for name in reference["counts"]},
    }


if __name__ == "__main__":
    swift, output, *generated = sys.argv[1:]
    con = duckdb.connect()
    load(con, swift, 3)
    reference = profile(con)
    load(con, swift, 7)
    floor = profile(con)
    result = {"reference": "rows 3, 13, 23, ... of the Swift file", "floor": "rows 7, 17, 27, ... of the Swift file", "files": {}}
    for path in generated:
        load(con, path)
        result["files"][Path(path).name] = summary(reference, floor, profile(con))
    Path(output).write_text(json.dumps(result, indent=1) + "\n")
    for name, doc in result["files"].items():
        print(name, {g: round(v["generated"], 4) for g, v in doc["mean_by_group"].items()},
              "floor", {g: round(v["two_swift_samples"], 4) for g, v in doc["mean_by_group"].items()})
