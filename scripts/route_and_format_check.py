"""Bank count of routes and account formats per bank, in the Swift file and in generated files.

    python scripts/route_and_format_check.py SWIFT.parquet OUTPUT.json NAME=FILE.csv [NAME=FILE.csv ...]

For the whole Swift file and each generated file. Bank count: payments by PARTICIPANT_COUNT, and the share that
the rule "each further bank joins with one probability" gives for the probability fitted on the Swift file (mean
further banks over one plus that mean).
Account formats: a format is IBAN, or the masked layout of the account after _FAKE_ (digits as 9, letters as A).
For each bank, on the sender and the receiver side together: whether all its accounts share one format, and the
share of payments whose account is in the bank's most used format. Writes counts and shares only.
"""
import json
import sys

import duckdb

IBAN = "^_FAKE_[A-Z]{2}[0-9]{2}"
MASK = "regexp_replace(regexp_replace(substr({a}, 7), '[0-9]', '9', 'g'), '[A-Za-z]', 'A', 'g')"


def table(path):
    return f"read_parquet('{path}')" if str(path).endswith(".parquet") else f"read_csv('{path}', all_varchar=true)"


def bank_count(con, source):
    rows = con.execute(f"SELECT CAST(PARTICIPANT_COUNT AS INTEGER) n, count(*) FROM {source} GROUP BY 1 ORDER BY 1").fetchall()
    total = sum(c for _, c in rows)
    return {"payments": total, "share_by_bank_count": {str(n): c / total for n, c in rows},
            "mean_bank_count": sum(n * c for n, c in rows) / total}


def formats(con, source):
    form = lambda a: f"CASE WHEN regexp_matches({a}, '{IBAN}') THEN 'IBAN' ELSE {MASK.format(a=a)} END"
    banks, one, top_share, payments = con.execute(f"""
        WITH r AS (SELECT ORDERING_BIC8 bank, {form('ORDERING_ACCOUNT')} f FROM {source}
                   UNION ALL SELECT BENEFICIARY_BIC8, {form('BENEFICIARY_ACCOUNT')} FROM {source}),
             c AS (SELECT bank, f, count(*) n FROM r GROUP BY ALL),
             b AS (SELECT bank, count(*) kinds, max(n) top, sum(n) total FROM c GROUP BY 1)
        SELECT count(*), sum((kinds = 1)::int), sum(top) * 1.0 / sum(total), sum(total) FROM b""").fetchone()
    iban_banks, masked_banks = con.execute(f"""
        WITH r AS (SELECT ORDERING_BIC8 bank, {form('ORDERING_ACCOUNT')} f FROM {source}
                   UNION ALL SELECT BENEFICIARY_BIC8, {form('BENEFICIARY_ACCOUNT')} FROM {source}),
             c AS (SELECT bank, f, count(*) n FROM r GROUP BY ALL),
             k AS (SELECT f, row_number() OVER (PARTITION BY bank ORDER BY n DESC, f) k FROM c)
        SELECT sum((f = 'IBAN')::int), sum((f <> 'IBAN')::int) FROM k WHERE k = 1""").fetchone()
    return {"banks": banks, "banks_with_one_format": one, "share_of_banks_with_one_format": one / banks,
            "account_places": int(payments), "share_of_account_places_in_the_bank_main_format": top_share,
            "banks_whose_main_format_is_iban": iban_banks, "banks_whose_main_format_is_masked": masked_banks}


if __name__ == "__main__":
    swift, output, *generated = sys.argv[1:]
    con = duckdb.connect()
    result = {}
    for name, path in [("Swift file", swift)] + [tuple(g.split("=", 1)) for g in generated]:
        result[name] = {"bank_count": bank_count(con, table(path)), "account_formats": formats(con, table(path))}
    shares = result["Swift file"]["bank_count"]["share_by_bank_count"]
    further = sum((int(n) - 2) * s for n, s in shares.items())
    q = further / (1 + further)
    result["one_probability_rule"] = {"probability_of_a_further_bank": q,
                                      "share_by_bank_count": {str(n): (1 - q) * q ** (n - 2) for n in range(2, 23)}}
    with open(output, "x") as stream:
        json.dump(result, stream, indent=1)
    for name in [n for n in result if n != "one_probability_rule"]:
        f = result[name]["account_formats"]
        print(name, f"one format {f['share_of_banks_with_one_format']:.2%} of {f['banks']:,} banks;",
              f"main format {f['share_of_account_places_in_the_bank_main_format']:.2%}",
              {k: round(v, 4) for k, v in list(result[name]["bank_count"]["share_by_bank_count"].items())[:5]})
    print("rule q", round(q, 4))
