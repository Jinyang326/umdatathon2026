"""Layout of the account columns in the Swift file and in a generated file.

    python scripts/account_layout_check.py SWIFT.parquet GENERATED.csv OUTPUT.json

For the sender and the beneficiary account of each file: the share written as an IBAN, the length of every
account format, and how many IBANs carry the party's bank digits (the first four characters of its bank code),
eight zeros and six further digits. For the Swift file also how the six digits are spread within a bank.
Writes counts and shares only, no account or bank value.
"""
import json
import sys

import duckdb

IBAN = "^_FAKE_[A-Z]{2}[0-9]{2}"
FULL = "^_FAKE_[A-Z]{2}[0-9]{2}[0-9]{4}0{8}[0-9]{6}$"
ROLES = (("sender", "ORDERING_ACCOUNT", "ORDERING_BIC8"), ("beneficiary", "BENEFICIARY_ACCOUNT", "BENEFICIARY_BIC8"))


def table(path):
    return f"read_parquet('{path}')" if str(path).endswith(".parquet") else f"read_csv('{path}', all_varchar=true)"


def layout(con, source):
    result = {}
    for role, account, bank in ROLES:
        rows, iban, iban28, full, digits, country = con.execute(f"""
            SELECT count(*), sum(regexp_matches({account}, '{IBAN}')::int),
                   sum((regexp_matches({account}, '{IBAN}') AND length({account}) = 28)::int),
                   sum(regexp_matches({account}, '{FULL}')::int),
                   sum((regexp_matches({account}, '{IBAN}') AND substr({account}, 11, 4) = substr({bank}, 1, 4))::int),
                   sum((regexp_matches({account}, '{IBAN}') AND substr({account}, 7, 2) = substr({bank}, 5, 2))::int)
            FROM {source}""").fetchone()
        other = con.execute(f"""SELECT length({account}), count(*) FROM {source}
                                WHERE NOT regexp_matches({account}, '{IBAN}') GROUP BY 1 ORDER BY 1""").fetchall()
        others = sum(count for _, count in other)
        result[role] = {
            "accounts_written": rows, "iban": iban, "iban_share": iban / rows,
            "iban_of_28_characters": iban28, "iban_with_bank_digits_eight_zeros_six_digits": full,
            "iban_with_the_bank_digits": digits, "iban_with_the_bank_country": country,
            "other_formats": others,
            "other_formats_share_by_length": {str(length): count / others for length, count in other},
        }
    return result


def serials(con, source):
    banks, accounts, lowest, highest, ratio = con.execute(f"""
        WITH a AS (SELECT ORDERING_BIC8 bank, ORDERING_ACCOUNT account FROM {source} WHERE regexp_matches(ORDERING_ACCOUNT, '{FULL}')
                   UNION ALL
                   SELECT BENEFICIARY_BIC8, BENEFICIARY_ACCOUNT FROM {source} WHERE regexp_matches(BENEFICIARY_ACCOUNT, '{FULL}')),
             b AS (SELECT bank, count(DISTINCT account) accounts, max(right(account, 6)::int) top, min(right(account, 6)::int) low
                   FROM a GROUP BY 1)
        SELECT count(*), sum(accounts), min(low), max(top), median(top * 1.0 / accounts) FROM b""").fetchone()
    senders, receivers, both = con.execute(f"""
        WITH s AS (SELECT DISTINCT ORDERING_ACCOUNT account FROM {source} WHERE regexp_matches(ORDERING_ACCOUNT, '{FULL}')),
             r AS (SELECT DISTINCT BENEFICIARY_ACCOUNT account FROM {source} WHERE regexp_matches(BENEFICIARY_ACCOUNT, '{FULL}'))
        SELECT (SELECT count(*) FROM s), (SELECT count(*) FROM r), (SELECT count(*) FROM s JOIN r USING (account))""").fetchone()
    return {"banks_with_iban_accounts": banks, "distinct_iban_accounts_by_bank": int(accounts),
            "lowest_six_digits": lowest, "highest_six_digits": highest,
            "median_of_highest_six_digits_over_accounts_of_the_bank": ratio,
            "distinct_sender_ibans": senders, "distinct_beneficiary_ibans": receivers, "ibans_in_both_roles": both}


if __name__ == "__main__":
    swift, generated, output = sys.argv[1:4]
    con = duckdb.connect()
    result = {"swift_file": layout(con, table(swift)), "generated": layout(con, table(generated)),
              "six_digits_in_the_swift_file": serials(con, table(swift))}
    with open(output, "w") as stream:
        json.dump(result, stream, indent=1)
    for name in ("swift_file", "generated"):
        for role, values in result[name].items():
            print(name, role, f"IBAN {values['iban_share']:.2%}", "full layout",
                  values["iban_with_bank_digits_eight_zeros_six_digits"], "of", values["iban"])
