"""July bank pairs never seen before, on routes of every length.

    python scripts/new_pairs_by_route_length.py SWIFT.parquet OUTPUT.json NAME:SEED=FILE.csv [NAME:SEED=FILE.csv ...]

A pair is the first and the last bank of the route. It is new when it carries a payment from 1 July on and none
before in the same file, at any route length. For each generated file and for the Swift sample drawn with the
same seed as the evaluator draws it (one million rows, reservoir, REPEATABLE seed): new pairs, those with a July
payment on a route of three or more banks, those used on two-bank routes only, and the share of July payments, on
all routes and on routes of three or more banks, that go to a new pair. The same for the whole Swift file: a
larger file has seen more pairs before July, so its share is lower than a sample's, and a generated file of one
million payments is compared with a sample of one million. Writes counts and shares only.
"""
import json
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic_generator import CUT

FIELDS = ("new_pairs", "new_pairs_with_a_july_payment_on_three_or_more_banks", "new_pairs_on_two_bank_routes_only",
          "july_payments", "july_payments_on_new_pairs", "july_payments_three_or_more_banks",
          "july_payments_three_or_more_banks_on_new_pairs")


def count(con, table):
    row = con.execute(f"""
        WITH p AS (SELECT s, r, count_if(t < {CUT}) e, count_if(t >= {CUT}) l,
                          count_if(t >= {CUT} AND pc >= 3) ll, count_if(t >= {CUT} AND pc = 2) ls FROM {table} GROUP BY 1, 2)
        SELECT count_if(e = 0 AND l > 0), count_if(e = 0 AND ll > 0), count_if(e = 0 AND ll = 0 AND ls > 0),
               sum(l), sum(l) FILTER (WHERE e = 0), sum(ll), sum(ll) FILTER (WHERE e = 0) FROM p""").fetchone()
    out = dict(zip(FIELDS, (int(v or 0) for v in row)))
    out["share_of_july_payments_on_new_pairs"] = out["july_payments_on_new_pairs"] / out["july_payments"]
    out["share_of_july_payments_three_or_more_banks_on_new_pairs"] = (
        out["july_payments_three_or_more_banks_on_new_pairs"] / out["july_payments_three_or_more_banks"])
    return out


if __name__ == "__main__":
    swift, output, *generated = sys.argv[1:]
    con = duckdb.connect()
    result = {"cut_epoch_seconds": CUT, "Swift sample": {}}
    con.execute(f"""CREATE OR REPLACE TEMP TABLE whole AS
                    SELECT left(BIC8_PATH, 8) s, right(BIC8_PATH, 8) r, EPOCH_SECONDS t, PARTICIPANT_COUNT pc
                    FROM read_parquet('{swift}')""")
    result["Swift file"] = {"all": count(con, "whole")}
    con.execute("DROP TABLE whole")
    for item in generated:
        label, path = item.split("=", 1)
        name, seed = label.rsplit(":", 1)
        if seed not in result["Swift sample"]:
            con.execute(f"""CREATE OR REPLACE TEMP TABLE sample AS
                            SELECT left(BIC8_PATH, 8) s, right(BIC8_PATH, 8) r, EPOCH_SECONDS t, PARTICIPANT_COUNT pc
                            FROM read_parquet('{swift}') USING SAMPLE reservoir (1000000 ROWS) REPEATABLE ({int(seed)})""")
            result["Swift sample"][seed] = count(con, "sample")
        con.execute(f"""CREATE OR REPLACE TEMP TABLE generated AS
                        SELECT left(BIC8_PATH, 8) s, right(BIC8_PATH, 8) r, CAST(EPOCH_SECONDS AS BIGINT) t,
                               CAST(PARTICIPANT_COUNT AS INTEGER) pc FROM read_csv('{path}', all_varchar=true)""")
        result.setdefault(name, {})[seed] = count(con, "generated")
    with open(output, "x") as stream:
        json.dump(result, stream, indent=1)
    for name, seeds in result.items():
        if isinstance(seeds, dict):
            for seed, values in seeds.items():
                print(name, seed, values["new_pairs"], values["new_pairs_on_two_bank_routes_only"],
                      f"{values['share_of_july_payments_on_new_pairs']:.2%}",
                      f"{values['share_of_july_payments_three_or_more_banks_on_new_pairs']:.2%}")
