"""Add the final-round rules to a compact model.

    python scripts/candidate_model.py BASE.pkl OUTPUT.pkl [--iban-bank-body] [--route-rule SOURCE.parquet]

--iban-bank-body   IBAN bodies become the account bank's four digits, eight zeros and six digits (model flag).
--route-rule       The bank count becomes two plus a geometric number of further banks, and each middle bank is
                   drawn on its own by how busy the bank is as a middle bank. Fits the probability of a further
                   bank and one weight per bank on the whole Swift file, then removes the next-bank and
                   middle-bank tables. Prints the fitted numbers; writes no bank or account value except the
                   weights, which follow the order of the model's own bank list.
--bank-formats     Each bank writes all its accounts in one format: IBAN, or one masked format from the model's
                   catalogue (receivers at some banks use a second format). Fitted on the whole Swift file; stored
                   as catalogue positions in the order of the model's bank list.
"""
import argparse
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def route_rule(model, source):
    import duckdb
    con = duckdb.connect()
    con.execute(f"CREATE TABLE p AS SELECT string_split(BIC8_PATH, ';') s, CAST(PARTICIPANT_COUNT AS INTEGER) n FROM read_parquet('{source}')")
    rows, mean_banks, two_bank_share, most = con.execute(
        "SELECT count(*), avg(n), avg((n = 2)::INTEGER), max(n) FROM p").fetchone()
    further = mean_banks - 2
    probability = further / (1 + further)
    middle = dict(con.execute("""SELECT m, count(*) FROM (SELECT unnest(s[2:len(s) - 1]) m FROM p WHERE len(s) > 2)
                                 WHERE m <> '...' GROUP BY 1""").fetchall())
    index = {code: i for i, code in enumerate(model["bank_codes"])}
    weights = np.zeros(model["nb"], dtype=np.float32)
    outside = 0
    for code, count in middle.items():
        if code in index:
            weights[index[code]] = count
        else:
            outside += count
    # The new-pair step keeps its eligibility from the catalogue entry drawn (card addendum B2: without this,
    # graph shape got worse).
    model["route_rule"] = {"further_bank_probability": float(probability), "most_banks": int(most), "novelty_by_catalogue_length": True,
                           "fit": {"payments": int(rows), "mean_banks": float(mean_banks), "two_bank_share": float(two_bank_share),
                                   "middle_positions": int(sum(middle.values())), "middle_positions_at_banks_outside_the_model": int(outside),
                                   "banks_with_a_middle_weight": int((weights > 0).sum())}}
    model["middle_weights"] = weights
    for name in ("middle_v4", "transitions"):
        model.pop(name, None)
    print(model["route_rule"])


MASK = "regexp_replace(regexp_replace(substr({a}, 7), '[0-9]', '9', 'g'), '[A-Za-z]', 'A', 'g')"
IBAN = "^_FAKE_[A-Z]{2}[0-9]{2}"


def bank_formats(model, source):
    """One account format per bank: every IBAN, or one masked format, as the Swift file writes the bank's accounts."""
    import duckdb
    con = duckdb.connect()
    rows = con.execute(f"""
        WITH r AS (SELECT ORDERING_BIC8 bank, ORDERING_ACCOUNT acct, 0 AS side FROM read_parquet('{source}')
                   UNION ALL SELECT BENEFICIARY_BIC8, BENEFICIARY_ACCOUNT, 1 FROM read_parquet('{source}'))
        SELECT bank, side, regexp_matches(acct, '{IBAN}') iban, {MASK.format(a='acct')} mask, count(*) payments, count(DISTINCT acct) accounts
        FROM r GROUP BY ALL""").fetchall()
    catalog = {template: index for index, (template, country) in enumerate(model["format_catalog"]) if not country}
    iban_template = {country: index for index, (template, country) in enumerate(model["format_catalog"])
                     if country and model["iban_templates_v4"][index]}
    countries = np.asarray(model["countries"], dtype=object)[model["bank_country"]]
    index = {code: i for i, code in enumerate(model["bank_codes"])}
    per_bank = {}
    for bank, side, iban, mask, payments, accounts in rows:
        if bank in index:
            per_bank.setdefault(index[bank], []).append((side, iban, mask, payments, accounts))
    main = np.full(model["nb"], -1, dtype=np.int16)
    second = np.full(model["nb"], -1, dtype=np.int16)
    second_share = np.zeros(model["nb"], dtype=np.float32)
    mixed = unknown = 0
    for bank, entries in per_bank.items():
        iban_payments = sum(p for _, iban, _, p, _ in entries if iban)
        other_payments = sum(p for _, iban, _, p, _ in entries if not iban)
        if iban_payments and other_payments:
            mixed += 1
        if iban_payments >= other_payments:
            template = iban_template.get(countries[bank])
            if template is None:
                unknown += 1
                continue
            main[bank] = template
            continue
        masks = {}
        for side, iban, mask, payments, accounts in entries:
            if not iban:
                masks[mask] = masks.get(mask, 0) + payments
        top = max(masks, key=masks.get)
        if top not in catalog:
            unknown += 1
            continue
        main[bank] = catalog[top]
        receivers = {mask: accounts for side, iban, mask, _, accounts in entries if side == 1 and not iban}
        others = {mask: n for mask, n in receivers.items() if mask != top and mask in catalog}
        if others:
            runner = max(others, key=others.get)
            second[bank] = catalog[runner]
            second_share[bank] = others[runner] / sum(receivers.values())
    model["bank_format"] = main
    model["bank_second_format"] = second
    model["bank_second_format_share"] = second_share
    model["bank_format_fit"] = {"banks_with_a_format": int((main >= 0).sum()), "banks_with_a_second_receiver_format": int((second >= 0).sum()),
                                "banks_with_both_kinds": mixed, "banks_whose_format_is_not_in_the_catalog": unknown}
    print(model["bank_format_fit"])


def currency_rule(model, source, rounds=200):
    """The currency is the home currency of one bank on the route, or a currency drawn from one list for all.

    Each country's home currency is the currency most used when the route starts in that country. For each number
    of middle banks (0, 1, 2, 3 or more) the shares of the four sources (first bank, last bank, a middle bank, the
    list) and the list itself are fitted by expectation-maximisation on unlabelled payments whose whole route is
    shown, because a currency can be the home currency of more than one bank on the route.
    """
    import duckdb
    con = duckdb.connect()
    con.execute(f"""CREATE TABLE t AS SELECT CURRENCY_CODE cu, list_transform(string_split(BIC8_PATH, ';'), x -> substr(x, 5, 2)) cs
                    FROM read_parquet('{source}') WHERE NOT contains(BIC8_PATH, '...') AND coalesce(ANOMALY_TYPE, '') = ''""")
    home = dict(con.execute("""SELECT c, arg_max(cu, k) FROM (SELECT cs[1] c, cu, count(*) k FROM t GROUP BY 1, 2) GROUP BY 1""").fetchall())
    con.execute("CREATE TABLE h AS SELECT * FROM (VALUES " + ", ".join(f"('{c}', '{v}')" for c, v in home.items()) + ") v(c, h)")
    groups = con.execute("""
        WITH r AS (SELECT row_number() OVER () id, cu, cs FROM t),
             p AS (SELECT id, unnest(cs) c, generate_subscripts(cs, 1) i, len(cs) n FROM r),
             q AS (SELECT p.id, p.i, p.n, h.h FROM p LEFT JOIN h USING (c)),
             x AS (SELECT r.id, r.cu, least(max(q.n) - 2, 3) k,
                          bool_or(q.i = 1 AND q.h = r.cu) a, bool_or(q.i = q.n AND q.h = r.cu) b,
                          sum((q.i > 1 AND q.i < q.n AND q.h = r.cu)::INTEGER) m
                   FROM r JOIN q USING (id) GROUP BY r.id, r.cu)
        SELECT k, a, b, m, cu, count(*) FROM x GROUP BY ALL""").fetchall()
    names = list(model["currency_names"])
    index = {c: i for i, c in enumerate(names)}
    k = np.array([g[0] for g in groups]); a = np.array([g[1] for g in groups], dtype=float)
    b = np.array([g[2] for g in groups], dtype=float); m = np.array([g[3] for g in groups], dtype=float)
    c = np.array([index.get(g[4], -1) for g in groups]); n = np.array([g[5] for g in groups], dtype=float)
    keep = c >= 0
    k, a, b, m, c, n = k[keep], a[keep], b[keep], m[keep], c[keep], n[keep]
    middles = np.maximum(np.minimum(k, 3), 1)
    share = np.tile([0.92, 0.04, 0.03, 0.01], (4, 1))
    share[0, 2] = 0
    share /= share.sum(axis=1, keepdims=True)
    world = np.full(len(names), 1 / len(names))
    for _ in range(rounds):
        s = share[k]
        parts = np.stack([s[:, 0] * a, s[:, 1] * b, s[:, 2] * m / middles, s[:, 3] * world[c]], axis=1)
        total = parts.sum(axis=1, keepdims=True)
        resp = np.divide(parts, total, out=np.zeros_like(parts), where=total > 0) * n[:, None]
        for kk in range(4):
            here = resp[k == kk].sum(axis=0)
            share[kk] = here / here.sum()
        world = np.bincount(c, resp[:, 3], minlength=len(names)) + 1e-12
        world /= world.sum()
    home_index = np.full(len(model["countries"]), -1, dtype=np.int16)
    for i, country in enumerate(model["countries"]):
        if home.get(country) in index:
            home_index[i] = index[home[country]]
    model["currency_rule"] = {"source_shares_by_middle_banks": share.astype(float).tolist(),
                              "sources": ["first bank", "last bank", "a middle bank", "the list"],
                              "fit": {"payments": int(n.sum()), "countries_with_a_home_currency": int((home_index >= 0).sum())}}
    model["currency_rule_home"] = home_index
    model["currency_rule_list"] = world.astype(np.float32)
    top = np.argsort(-world)[:6]
    print({"shares by middle banks (first, last, middle, list)": np.round(share, 4).tolist(),
           "list": {names[i]: round(float(world[i]), 3) for i in top}, **model["currency_rule"]["fit"]})


def type_fallback(model, source):
    """Each first bank's share of Covered pairs, for bank pairs whose payment type the model does not store."""
    import duckdb
    con = duckdb.connect()
    rows = con.execute(f"""
        WITH p AS (SELECT split_part(BIC8_PATH, ';', 1) a, string_split(BIC8_PATH, ';')[-1] b,
                          max((TRANSACTION_TYPE_CODE = 'Covered')::INTEGER) covered
                   FROM read_parquet('{source}') WHERE PARTICIPANT_COUNT >= 3 GROUP BY 1, 2)
        SELECT a, avg(covered), count(*) FROM p WHERE a <> '...' GROUP BY 1""").fetchall()
    overall = sum(s * n for _, s, n in rows) / sum(n for _, _, n in rows)
    index = {code: i for i, code in enumerate(model["bank_codes"])}
    share = np.full(model["nb"], overall, dtype=np.float32)
    for code, value, pairs in rows:
        if code in index:
            share[index[code]] = value
    model["covered_pair_share"] = share
    model["covered_pair_share_fit"] = {"overall_share_of_covered_pairs": float(overall), "banks": len(rows)}
    print(model["covered_pair_share_fit"])


def party_text_rules(model, source):
    """How the file cuts a long line, and how often a text that is one short code is the party's own bank code."""
    import duckdb
    con = duckdb.connect()
    table = dict(model["party_text"])
    shares, record, body_uses = [], {}, {}
    for role, side in enumerate(("ORDERING", "BENEFICIARY")):
        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE one AS
            SELECT starts_with(tok, '/') account, bank,
                   CASE WHEN starts_with(tok, '/') THEN split_part(det, chr(10), 2) ELSE det END body,
                   CASE WHEN starts_with(tok, '/') THEN substr(tok, strpos(tok, chr(10)) + 1) ELSE tok END body_tokens
            FROM (SELECT {side}_TOKENS tok, {side}_DETAILS det, {side}_BIC8 bank FROM read_parquet('{source}'))
            WHERE tok IS NOT NULL AND len(string_split(tok, chr(10))) = CASE WHEN starts_with(tok, '/') THEN 2 ELSE 1 END""")
        rows = dict((bool(account), (int(texts), int(codes))) for account, texts, codes in con.execute(
            "SELECT account, count(*), count_if(body = bank) FROM one WHERE regexp_full_match(body_tokens, '<chr:[^<>]*>') GROUP BY 1").fetchall())
        shares.append([rows.get(True, (1, 0))[1] / max(rows.get(True, (1, 0))[0], 1),
                       rows.get(False, (1, 0))[1] / max(rows.get(False, (1, 0))[0], 1)])
        record[side.lower()] = {"texts_of_one_code_with_an_account_line": rows.get(True, (0, 0))[0],
                                "of_which_the_party_bank_code": rows.get(True, (0, 0))[1],
                                "texts_of_one_code_without_an_account_line": rows.get(False, (0, 0))[0],
                                "of_which_the_party_bank_code_": rows.get(False, (0, 0))[1]}
        for mask, uses in con.execute("""SELECT regexp_replace(regexp_replace(bank, '[0-9]', '9', 'g'), '[A-Z]', 'A', 'g'), count(*)
                                         FROM one WHERE body = bank GROUP BY 1""").fetchall():
            body_uses[mask] = body_uses.get(mask, 0) + int(uses)
    weights = np.asarray(table["mask_weights"], dtype=np.float64).copy()
    for mask, uses in body_uses.items():
        if mask in table["masks"]:
            tag = f"<chr:{mask}>"
            total = con.execute(f"""SELECT sum((len(a) - len(replace(a, '{tag}', ''))) / {len(tag)}) + sum((len(b) - len(replace(b, '{tag}', ''))) / {len(tag)})
                                    FROM (SELECT coalesce(ORDERING_TOKENS, '') a, coalesce(BENEFICIARY_TOKENS, '') b FROM read_parquet('{source}'))""").fetchone()[0]
            kept = max(1 - uses / max(float(total), 1.0), 0.0)
            weights[table["masks"].index(mask)] *= kept
            record[f"mask {mask}"] = {"uses_in_the_file": int(total), "uses_as_a_bank_code_text": uses, "share_of_its_weight_kept": kept}
    table["mask_weights"] = weights.astype(np.float32)
    table["bank_code_share"] = shares
    table["cut_between_pieces"] = True
    model["party_text"] = table
    model["party_text_rules_fit"] = record
    print(shares, record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--iban-bank-body", action="store_true")
    parser.add_argument("--route-rule", type=Path)
    parser.add_argument("--bank-formats", type=Path)
    parser.add_argument("--currency-rule", type=Path)
    parser.add_argument("--type-fallback", type=Path)
    parser.add_argument("--account-serial-digits", action="store_true")
    parser.add_argument("--party-text-rules", type=Path)
    args = parser.parse_args()
    with args.base.open("rb") as stream:
        model = pickle.load(stream)
    if args.iban_bank_body:
        model["iban_bank_body"] = True
    if args.route_rule:
        route_rule(model, args.route_rule)
    if args.bank_formats:
        bank_formats(model, args.bank_formats)
    if args.currency_rule:
        currency_rule(model, args.currency_rule)
    if args.type_fallback:
        type_fallback(model, args.type_fallback)
    if args.account_serial_digits:
        model["account_serial_digits"] = True
    if args.party_text_rules:
        party_text_rules(model, args.party_text_rules)
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"{args.output.stat().st_size:,} bytes")
