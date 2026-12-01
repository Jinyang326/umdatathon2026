"""Shape of the bank network in Swift samples and in generated files of the same size.

    python scripts/network_measures.py SWIFT.parquet OUTPUT.json NAME:SEED=FILE.csv [NAME:SEED=FILE.csv ...]

The network joins the first bank of each route to its last bank. For every seed named, a Swift sample is drawn as
the evaluator draws it (one million rows, reservoir, REPEATABLE seed) and measured beside the generated files of
that seed. Counts of banks and pairs depend on the size of a file, so a generated file of one million payments is
compared with a sample of one million, never with the whole file. The samples of different seeds show how much
each measure moves between two honest samples.

Measures: banks at either end, sending and receiving banks, directed pairs of different banks, pairs by payments
carried, pairs with a payment in the other direction, pairs inside one country, the largest group of banks in
which every bank reaches every other along payments, the share of linked triples of banks that are closed, and,
by size of bank, the number of banks, their median number of partners and the median share of their busiest
partner. Writes counts and shares only.
"""
import json
import sys

import duckdb
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

PAIR_BANDS = ((1, 1, "1"), (2, 2, "2"), (3, 4, "3 to 4"), (5, 9, "5 to 9"), (10, 99, "10 to 99"), (100, None, "100 or more"))
BANK_BANDS = ("1 to 9", "10 to 99", "100 to 999", "1,000 or more")


def by_size(con, bank, other):
    rows = con.execute(f"""
        SELECT least(floor(log10(t)), 3)::INTEGER g, count(*), median(d), median(top / t)
        FROM (SELECT {bank}, sum(n) t, count_if(a <> b) d, max(n) top FROM pair GROUP BY 1) GROUP BY 1 ORDER BY 1""").fetchall()
    return {BANK_BANDS[g]: {"banks": int(c), f"median_{other}": float(d), "median_share_of_the_busiest_partner": float(s)}
            for g, c, d, s in rows}


def measure(con, table):
    con.execute(f"CREATE OR REPLACE TEMP TABLE pair AS SELECT a, b, count(*) n FROM {table} GROUP BY 1, 2")
    payments, pairs, same_bank, same_bank_payments = con.execute(
        "SELECT sum(n), count_if(a <> b), count_if(a = b), coalesce(sum(n) FILTER (WHERE a = b), 0) FROM pair").fetchone()
    out = {
        "payments": int(payments),
        "banks_at_either_end": con.execute("SELECT count(*) FROM (SELECT a FROM pair UNION SELECT b FROM pair)").fetchone()[0],
        "sending_banks": con.execute("SELECT count(DISTINCT a) FROM pair").fetchone()[0],
        "receiving_banks": con.execute("SELECT count(DISTINCT b) FROM pair").fetchone()[0],
        "directed_pairs_of_different_banks": int(pairs),
        "pairs_from_a_bank_to_itself": int(same_bank), "payments_from_a_bank_to_itself": int(same_bank_payments),
    }
    out["pairs_by_payments_carried"] = {}
    for low, high, label in PAIR_BANDS:
        where = f"n >= {low}" + (f" AND n <= {high}" if high else "")
        share = con.execute(f"SELECT count_if({where}) / count(*), sum(n) FILTER (WHERE {where}) / sum(n) FROM pair").fetchone()
        out["pairs_by_payments_carried"][label] = {"share_of_pairs": float(share[0]), "share_of_payments": float(share[1] or 0)}
    out["share_of_pairs_with_a_payment_in_the_other_direction"] = con.execute(
        "SELECT avg((r.a IS NOT NULL)::INTEGER) FROM pair p LEFT JOIN pair r ON r.a = p.b AND r.b = p.a WHERE p.a <> p.b").fetchone()[0]
    same = con.execute("""SELECT avg((substr(a, 5, 2) = substr(b, 5, 2))::INTEGER),
                                 sum(n) FILTER (WHERE substr(a, 5, 2) = substr(b, 5, 2)) / sum(n) FROM pair""").fetchone()
    out["share_of_pairs_inside_one_country"], out["share_of_payments_inside_one_country"] = float(same[0]), float(same[1])
    number = {code: i for i, (code,) in enumerate(con.execute("SELECT a FROM pair UNION SELECT b FROM pair").fetchall())}
    edges = con.execute("SELECT a, b FROM pair WHERE a <> b").fetchall()
    rows = np.fromiter((number[a] for a, _ in edges), dtype=np.int64, count=len(edges))
    columns = np.fromiter((number[b] for _, b in edges), dtype=np.int64, count=len(edges))
    size = len(number)
    _, group = connected_components(coo_matrix((np.ones(len(edges)), (rows, columns)), shape=(size, size)),
                                    directed=True, connection="strong")
    out["share_of_banks_in_the_largest_group_where_every_bank_reaches_every_other"] = float(np.bincount(group).max() / size)
    linked = np.zeros((size, size), dtype=np.float32)
    linked[rows, columns] = 1
    linked[columns, rows] = 1
    partners = linked.sum(axis=1, dtype=np.float64)
    triples = float((partners * (partners - 1) / 2).sum())
    closed = float(((linked @ linked) * linked).sum(dtype=np.float64)) / 2
    out["share_of_linked_triples_of_banks_that_are_closed"] = closed / triples
    out["sending_banks_by_payments_sent"] = by_size(con, "a", "receiving_partners")
    out["receiving_banks_by_payments_received"] = by_size(con, "b", "sending_partners")
    return out


def brief(values):
    sent = values["sending_banks_by_payments_sent"]
    once = values["pairs_by_payments_carried"]["1"]
    return (f"end banks {values['banks_at_either_end']:,} | sending {values['sending_banks']:,} | "
            f"receiving {values['receiving_banks']:,} | pairs {values['directed_pairs_of_different_banks']:,} | "
            f"one payment {once['share_of_pairs']:.1%} of pairs, {once['share_of_payments']:.1%} of payments | "
            f"largest group {values['share_of_banks_in_the_largest_group_where_every_bank_reaches_every_other']:.1%} | "
            f"closed triples {values['share_of_linked_triples_of_banks_that_are_closed']:.1%} | "
            f"other direction {values['share_of_pairs_with_a_payment_in_the_other_direction']:.1%} | partners by size "
            + ", ".join(f"{sent[band]['banks']:,}/{sent[band]['median_receiving_partners']:g}" for band in BANK_BANDS if band in sent))


if __name__ == "__main__":
    swift, output, *generated = sys.argv[1:]
    con = duckdb.connect()
    result = {"Swift sample": {}}
    for item in generated:
        label, path = item.split("=", 1)
        name, seed = label.rsplit(":", 1)
        if seed not in result["Swift sample"]:
            con.execute(f"""CREATE OR REPLACE TEMP TABLE sample AS SELECT left(BIC8_PATH, 8) a, right(BIC8_PATH, 8) b
                            FROM read_parquet('{swift}') USING SAMPLE reservoir (1000000 ROWS) REPEATABLE ({int(seed)})""")
            result["Swift sample"][seed] = measure(con, "sample")
            print("Swift sample", seed, brief(result["Swift sample"][seed]), flush=True)
        con.execute(f"""CREATE OR REPLACE TEMP TABLE generated AS SELECT left(BIC8_PATH, 8) a, right(BIC8_PATH, 8) b
                        FROM read_csv('{path}', all_varchar=true)""")
        result.setdefault(name, {})[seed] = measure(con, "generated")
        print(name, seed, brief(result[name][seed]), flush=True)
    with open(output, "x") as stream:
        json.dump(result, stream, indent=1)
