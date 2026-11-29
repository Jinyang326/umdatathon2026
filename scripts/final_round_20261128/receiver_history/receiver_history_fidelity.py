"""Fit anonymous receiver profiles from visible country history before July."""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from generation_refinements import NEW_SLOT
from synthetic_generator import CUT, ConditionalAlias, mix64, sql_literal
from three_bank_routes import JointCounts
from two_bank_currency import bank_index

UNKNOWN = -1
UNSUPPORTED = -2
SHRINK_PAYMENTS = 200
VISIBLE_COUNTRY = (
    "coalesce(nullif(regexp_extract(BENEFICIARY_TOKENS, '<country_code:([A-Z]{2})>', 1), ''), "
    "nullif(regexp_extract(BENEFICIARY_TOKENS, '<city:([A-Z]{2}):', 1), ''))"
)


def receiver_keys(model, banks, business, residence, unknown):
    bank_type = banks.astype(np.int64) * 2 + business.astype(np.int64)
    residence_count = len(model["residence_names"])
    return np.where(unknown, 2 * model["nb"] * residence_count + bank_type,
                    bank_type * residence_count + residence.astype(np.int64))


def alias_by(rows, key):
    groups = rows.groupby([key, "category"], as_index=False)["n"].sum()
    tables = {int(k): (g.category.to_numpy(), g.n.to_numpy()) for k, g in groups.groupby(key)}
    return ConditionalAlias(tables, tables, ([UNSUPPORTED], [1]))


def fit_receiver_history(con, model, parent_hash, source_csv):
    if model["version"] != 10 or "v10_fit" not in model:
        raise ValueError("Receiver history requires the frozen V10 model")
    con.register("receiver_history_banks", bank_index(con, model))
    con.execute(f"""
        CREATE TEMP TABLE receiver_observations AS
        SELECT BENEFICIARY_ACCOUNT AS account, md5_number_lower(BENEFICIARY_ACCOUNT) AS account_hash,
               b.bank_id AS bank, BENEFICIARY_TYPE = 'B' AS business,
               substr(ORDERING_BIC8, 5, 2) AS sender_country,
               substr(BENEFICIARY_BIC8, 5, 2) AS bank_country, {VISIBLE_COUNTRY} AS shown
        FROM read_csv({sql_literal(source_csv)}, header=true, all_varchar=true)
        JOIN receiver_history_banks b ON b.code = BENEFICIARY_BIC8
        WHERE coalesce(ANOMALY_TYPE, '') = '' AND EPOCH_SECONDS::BIGINT < {CUT}
    """)
    con.execute("""
        CREATE TEMP TABLE receiver_countries AS
        SELECT account, any_value(account_hash) AS account_hash,
               CASE WHEN count(DISTINCT shown) = 1 THEN min(shown) END AS home
        FROM receiver_observations GROUP BY account
    """)
    exact, hashed = con.execute(
        "SELECT count(*), count(DISTINCT account_hash) FROM receiver_countries"
    ).fetchone()
    if exact != hashed:
        raise ValueError("Receiver account hashes collide in the calibration cohort")

    edges = con.execute("""
        SELECT account_hash, bank, business, coalesce(shown, bank_country) AS old_country,
               count(*) AS n
        FROM receiver_observations GROUP BY ALL
        ORDER BY account_hash, bank, business, old_country
    """).df()
    # Reuse V10's ordering. Existing affiliation and concentration tables refer
    # to these actor ranks, so changing their numbering would change identities.
    profiles = edges.groupby("account_hash", sort=True).agg(n=("n", "sum"), business=("business", "min"))
    modal = edges.sort_values(
        ["account_hash", "n", "bank", "old_country"], ascending=[True, False, True, True]
    ).drop_duplicates("account_hash").set_index("account_hash")
    profiles = profiles.join(modal[["bank", "old_country"]]).sort_values(
        ["business", "old_country", "bank", "n"], ascending=[True, True, True, False])
    old = model["global_receiver"]
    for column, array in (("n", "frequency"), ("bank", "bank"), ("business", "business"),
                          ("old_country", "country")):
        if not np.array_equal(profiles[column].to_numpy(), old[array]):
            raise ValueError(f"V10 receiver ranks no longer match on {column}")
    profiles = profiles.join(con.execute("SELECT account_hash, home FROM receiver_countries").df().set_index("account_hash"))
    rank = pd.Series(np.arange(len(profiles), dtype=np.int64), index=profiles.index)
    countries = {c: i for i, c in enumerate(model["countries"])}
    residences = {c: i for i, c in enumerate(model["residence_names"])}
    unknown = profiles.home.isna().to_numpy()
    country = profiles.home.fillna(profiles.old_country)
    residence = country.map(residences).to_numpy(dtype=np.int32)
    edges["actor"] = edges.account_hash.map(rank)
    actors = edges.actor.to_numpy()
    edges["key"] = receiver_keys(model, edges.bank.to_numpy(), edges.business.to_numpy(),
                                 residence[actors], unknown[actors])
    groups = edges.groupby(["key", "actor"], as_index=False)["n"].sum()
    tables, repeats, singleton_mass = {}, {}, {}
    for key, group in groups.groupby("key"):
        ids = group.actor.to_numpy()
        weights = np.maximum(group.n.to_numpy() - old["fit"]["discount"], 1e-8)
        repeat = old["frequency"][ids] > 1
        tables[int(key)] = (ids, weights)
        singleton_mass[int(key)] = float(weights[~repeat].sum() / weights.sum())
        if repeat.any():
            repeats[int(key)] = (ids[repeat], weights[repeat])
    roster = {
        **old, "country": country.to_numpy(), "residence": residence,
        "sampler": ConditionalAlias(tables, tables, ([-1], [1])),
        "repeat_sampler": ConditionalAlias(repeats, repeats, ([-1], [1])),
        "singleton_mass_keys": np.array(list(singleton_mass), dtype=np.int64),
        "singleton_mass": np.array(list(singleton_mass.values())),
    }

    def remap(table):
        keys = np.repeat(table.keys, np.diff(np.r_[table.first, len(table.values)]))
        ids = table.values
        bank_type = keys // len(residences)
        dest = receiver_keys(model, bank_type // 2, bank_type % 2, residence[ids], unknown[ids])
        return dest, ids, np.diff(table.cumulative, prepend=0)

    affiliations = JointCounts(*remap(model["additional_affiliations"]))
    transfer, top, transfer_rate = model["top_receiver_transfer"]
    dest, ids, support = remap(transfer)
    old_rates = np.repeat(transfer_rate[:-1], np.diff(np.r_[transfer.first, len(ids)]))
    transfer_rates = [
        np.average(old_rates[dest == k], weights=support[dest == k]) for k in np.unique(dest)
    ]
    transfers = JointCounts(dest, ids, support), top, np.asarray([*transfer_rates, 0.0])

    rows = con.execute("""
        SELECT bank, business, sender_country, bank_country, home, count(*) AS n,
               count_if(shown IS NULL) AS omitted
        FROM receiver_observations JOIN receiver_countries USING (account)
        GROUP BY ALL
    """).df()
    rows["category"] = rows.home.map(residences).fillna(UNKNOWN).astype(np.int64)
    rows["bank_type"] = rows.bank * 2 + rows.business.astype(int)
    rows["sender_index"] = rows.sender_country.map(countries).astype(np.int64)
    rows["context"] = rows.bank_type * len(countries) + rows.sender_index
    known = rows[rows.home.notna()].copy()
    known["domestic"] = known.home == known.bank_country
    known["bank_index"] = known.bank_country.map(countries).astype(np.int64)
    p_blank = np.zeros((len(countries), len(countries), 2))
    for domestic, group in known.groupby("domestic"):
        pooled = group.omitted.sum() / group.n.sum()
        p_blank[:, :, int(domestic)] = pooled
        local = group.groupby(["sender_index", "bank_index"])[["n", "omitted"]].sum()
        for (start, end), row in local.iterrows():
            p_blank[start, end, int(domestic)] = (row.omitted + SHRINK_PAYMENTS * pooled) / (row.n + SHRINK_PAYMENTS)

    fit = {
        "parent_sha256": parent_hash, "cutoff": CUT, "payments": int(rows.n.sum()),
        "receiver_profiles": exact, "unknown_receiver_profiles": int(unknown.sum()),
        "unknown_receiver_payments": int(rows.n[rows.category == UNKNOWN].sum()),
        "blank_addresses": int(rows.omitted.sum()), "blank_probability_shrink_payments": SHRINK_PAYMENTS,
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    return {
        **model, "version": 12, "receiver_history_fit": fit, "global_receiver": roster,
        "additional_affiliations": affiliations, "top_receiver_transfer": transfers,
        "receiver_history_context": alias_by(rows, "context"), "receiver_history_bank": alias_by(rows, "bank_type"),
        "receiver_history_blank": p_blank, "receiver_history_unknown": unknown,
        "receiver_history_bank_residence": np.array([residences.get(c, UNSUPPORTED) for c in countries]),
    }


def residence_draw(model, origin, dest, business, previous, receiver, seed):
    country = model["bank_country"]
    bank_type = dest.astype(np.int64) * 2 + business.astype(int)
    context = bank_type * len(model["countries"]) + country[origin]
    draw = mix64(receiver + context.astype(np.uint64) * np.uint64(1000003) + np.uint64(seed))
    u, v = (draw % 2**32) / 2**32, (mix64(draw) % 2**32) / 2**32
    category = model["receiver_history_context"].draw_uniform(context, u, v)
    missing = category == UNSUPPORTED
    category[missing] = model["receiver_history_bank"].draw_uniform(bank_type[missing], u[missing], v[missing])
    unknown = category == UNKNOWN
    bank_residence = model["receiver_history_bank_residence"][country[dest]]
    chosen = np.where(unknown, bank_residence, category)
    return np.where(chosen >= 0, chosen, previous), unknown


def blank_addresses(model, origin, dest, bank_country, residence, sender, receiver, unknown_ids, seed):
    countries = model["bank_country"]
    slot = (receiver % np.uint64(2**31)).astype(np.int64)
    unknown = model["receiver_history_unknown"]
    roster_blank = (slot < len(unknown)) & unknown[np.minimum(slot, len(unknown) - 1)]
    novel_blank = (slot >= NEW_SLOT) & np.isin(receiver, unknown_ids)
    probability = model["receiver_history_blank"][countries[origin], countries[dest], (residence == bank_country).astype(int)]
    pair_draw = mix64(mix64(sender + np.uint64(seed + 1200007)) + receiver)
    return roster_blank | novel_blank | ((pair_draw % 2**32) / 2**32 < probability)
