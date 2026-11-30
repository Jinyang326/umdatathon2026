"""The six digits that end an IBAN account, in the Swift file and in generated files.

    python scripts/account_number_check.py SWIFT.parquet OUTPUT.json NAME=FILE.csv [NAME=FILE.csv ...]

An IBAN account of the file is _FAKE_, the country, two check digits, the bank's four digits, eight zeros and six
digits. For the IBAN accounts of each file, sender and beneficiary side together: how many of the 1,000,000
possible six-digit values are in use, how many banks share one value, how many accounts share the bank's four
digits and the six digits with another account, and how accounts, account places (one per payment side) and
sending accounts are spread over the first digit and over bins of 10,000. Writes counts and shares only, no
account, bank code or six-digit value.
"""
import json
import sys

import duckdb

FULL = "^_FAKE_[A-Z]{2}[0-9]{2}[0-9]{4}0{8}[0-9]{6}$"


def table(path):
    return f"read_parquet('{path}')" if str(path).endswith(".parquet") else f"read_csv('{path}', all_varchar=true)"


def describe(con, source):
    con.execute(f"""CREATE OR REPLACE TEMP TABLE a AS
        SELECT account, bank, right(account, 6)::int serial, count(*) n, sum((side = 0)::int) sent FROM (
          SELECT ORDERING_ACCOUNT account, ORDERING_BIC8 bank, 0 side FROM {source} WHERE regexp_matches(ORDERING_ACCOUNT, '{FULL}')
          UNION ALL
          SELECT BENEFICIARY_ACCOUNT, BENEFICIARY_BIC8, 1 FROM {source} WHERE regexp_matches(BENEFICIARY_ACCOUNT, '{FULL}'))
        GROUP BY 1, 2""")
    accounts, places, values, banks = con.execute(
        "SELECT count(*), sum(n), count(DISTINCT serial), count(DISTINCT bank) FROM a").fetchone()
    quantiles, most = con.execute(
        "SELECT quantile_cont(b, [0.5, 0.9, 0.99]), max(b) FROM (SELECT count(DISTINCT bank) b FROM a GROUP BY serial)").fetchone()
    shared = con.execute(
        "SELECT coalesce(sum(k), 0) FROM (SELECT count(*) k FROM a GROUP BY substr(account, 11, 4), serial HAVING count(*) > 1)").fetchone()[0]
    busiest = con.execute("""SELECT count(DISTINCT serial) FROM
        (SELECT serial, row_number() OVER (PARTITION BY bank ORDER BY n DESC, account) k FROM a) WHERE k = 1""").fetchone()[0]
    first = con.execute("""SELECT serial // 100000, count(*), sum(n), avg(n), avg((sent > 0)::int)
                           FROM a GROUP BY 1 ORDER BY 1""").fetchall()
    bins = dict(con.execute("SELECT serial // 10000, count(*) FROM a GROUP BY 1").fetchall())
    mean = dict(con.execute("SELECT serial // 10000, avg(n) FROM a GROUP BY 1").fetchall())
    last = dict(con.execute("SELECT serial % 10, count(*) FROM a GROUP BY 1").fetchall())
    return {
        "iban_accounts": accounts, "account_places": int(places), "banks_with_iban_accounts": banks,
        "six_digit_values_in_use": values, "possible_values": 1_000_000,
        "banks_per_value": {"median": quantiles[0], "90th_percentile": quantiles[1], "99th_percentile": quantiles[2], "most": most},
        "accounts_sharing_bank_digits_and_six_digits_with_another": int(shared),
        "share_of_accounts_sharing": int(shared) / accounts,
        "distinct_values_of_the_busiest_account_of_each_bank": busiest,
        "by_first_digit": {str(int(d)): {"share_of_accounts": c / accounts, "share_of_account_places": float(p) / float(places),
                                         "payments_per_account": m, "share_that_send_at_least_once": s}
                           for d, c, p, m, s in first},
        "share_of_accounts_by_bins_of_10000": [bins.get(i, 0) / accounts for i in range(100)],
        "payments_per_account_by_bins_of_10000": [mean.get(i) for i in range(100)],
        "share_of_accounts_by_last_digit": [last.get(i, 0) / accounts for i in range(10)],
    }


if __name__ == "__main__":
    swift, output, *generated = sys.argv[1:]
    con = duckdb.connect()
    result = {}
    for name, path in [("Swift file", swift)] + [tuple(g.split("=", 1)) for g in generated]:
        result[name] = describe(con, table(path))
    with open(output, "x") as stream:
        json.dump(result, stream, indent=1)
    for name, r in result.items():
        print(name, f"{r['iban_accounts']:,} accounts;", f"{r['six_digit_values_in_use']:,} values in use;",
              f"sharing {r['share_of_accounts_sharing']:.1%};",
              "accounts by first digit", [round(v["share_of_accounts"], 3) for v in r["by_first_digit"].values()])
