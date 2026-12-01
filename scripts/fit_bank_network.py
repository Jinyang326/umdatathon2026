"""Fit the bank network of the final package from the Swift file.

    python scripts/fit_bank_network.py BASE.pkl OUTPUT.pkl --version 1
    python scripts/fit_bank_network.py BASE.pkl OUTPUT.pkl --version 2|3 --source SWIFT.parquet [--minimum-payments 2]

Version 1 keeps the model's list of bank pairs and tells the new-pair step that every listed pair is known,
whatever the number of banks of its list entry.

Versions 2 and 3 replace the list, the stored payment types and the new-pair step by the packed network of
`bank_network.py`: every pair of first and last bank with at least `--minimum-payments` payments in the whole
file, with its number of payments and, where the pair has a payment on three or more banks, whether it is
Covered. Version 3 adds the tables of the rule for the pairs below that number: payments sent on such pairs by
first bank, a weight by last bank and a weight by pair of countries. The weights are the payments on such pairs,
scaled so that each last bank and each pair of countries still gets its share when the stored partners of a first
bank are excluded (`--plain-weights` keeps the plain counts).

The model holds bank numbers, counts and shares. The fit record holds counts only.
"""
import argparse
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bank_network import pack  # noqa: E402

REPLACED = ("endpoint_a", "endpoint_b", "endpoint_pc", "endpoint_p", "pair_type_keys", "pair_type_values",
            "endpoint_novelty")


def smallest(values):
    values = np.asarray(values, dtype=np.int64)
    for kind in (np.uint8, np.uint16, np.uint32):
        if values.max(initial=0) <= np.iinfo(kind).max:
            return values.astype(kind)
    raise ValueError("Count too large")


def balance(a, b, stored, sent, received, country, from_country, to_country, pair_payments, banks, rounds=30):
    """Weights for the rule that give each last bank and each pair of countries its share of the file.

    The rule never draws a stored partner of the first bank. A large first bank, whose stored partners are the
    large last banks, is therefore pushed toward small banks and toward countries where it has few partners, and
    with the plain counts as weights those receive too much. The weight of each last bank and of each pair of
    countries is scaled in turn until the payments each is expected to receive equal its payments in the file.
    Returns the bank weights, the country-pair weights, and the largest relative error before and after.
    """
    countries = int(country.max()) + 1
    senders = np.flatnonzero(sent > 0)
    row = np.full(banks, -1, dtype=np.int64)
    row[senders] = np.arange(len(senders))
    order = np.argsort(country, kind="stable")                      # last banks grouped by country
    place = np.empty(banks, dtype=np.int64)
    place[order] = np.arange(banks)
    grouped = country[order]
    present = np.flatnonzero(np.bincount(country, minlength=countries) > 0)
    starts = np.searchsorted(grouped, present)
    allowed = np.ones((len(senders), banks), dtype=bool)            # columns in the grouped order
    listed = stored & (row[a] >= 0)
    allowed[row[a[listed]], place[b[listed]]] = False
    allowed[np.arange(len(senders)), place[senders]] = False
    origin = country[senders]
    wanted = np.zeros((countries, countries))
    wanted[from_country, to_country] = pair_payments
    target = received[order].astype(np.float64)
    volume = sent[senders].astype(np.float64)
    factor = wanted / np.maximum(wanted.sum(axis=1, keepdims=True), 1e-300)   # per pair of countries, rows add up to 1
    weight = target / np.maximum(np.bincount(grouped, target, minlength=countries)[grouped], 1e-300)  # adds up to 1 per country
    busy_banks, busy_pairs = target >= 50, wanted >= 50

    def expected():
        chance = (factor[origin][:, grouped] * weight).astype(np.float32)
        chance *= allowed
        chance *= (volume / np.maximum(chance.sum(axis=1, dtype=np.float64), 1e-300)).astype(np.float32)[:, None]
        by_bank = chance.sum(axis=0, dtype=np.float64)
        by_pair = np.zeros((countries, countries))
        to_country_sums = np.add.reduceat(chance, starts, axis=1).astype(np.float64)
        np.add.at(by_pair, (origin[:, None], present[None, :]), to_country_sums)
        return by_bank, by_pair

    def error(by_bank, by_pair):
        return float(max(np.abs(by_bank[busy_banks] / target[busy_banks] - 1).max(initial=0),
                         np.abs(by_pair[busy_pairs] / wanted[busy_pairs] - 1).max(initial=0)))

    by_bank, by_pair = expected()
    before = error(by_bank, by_pair)
    for _ in range(rounds):
        weight = np.where(target > 0, np.where(by_bank > 0, weight * target / np.maximum(by_bank, 1e-300), weight), 0.0)
        total = np.bincount(grouped, weight, minlength=countries)
        weight = weight / np.maximum(total[grouped], 1e-300)
        factor = factor * total[None, :]                             # the scale of a country moves into its factor
        by_bank, by_pair = expected()
        factor = np.where(wanted > 0, np.where(by_pair > 0, factor * wanted / np.maximum(by_pair, 1e-300), factor), 0.0)
        factor = factor / np.maximum(factor.sum(axis=1, keepdims=True), 1e-300)
        by_bank, by_pair = expected()
    bank_weight = np.zeros(banks)
    bank_weight[order] = weight
    pair_weight = factor[from_country, to_country]
    return (bank_weight.astype(np.float32), (pair_weight / pair_weight.max()).astype(np.float32), before,
            error(by_bank, by_pair))


def fit(model, source, version, minimum, balanced=True):
    import duckdb
    con = duckdb.connect()
    rows = con.execute(f"""
        SELECT left(BIC8_PATH, 8) a, right(BIC8_PATH, 8) b, count(*) n,
               count_if(PARTICIPANT_COUNT >= 3) longer,
               count_if(PARTICIPANT_COUNT >= 3 AND TRANSACTION_TYPE_CODE = 'Covered') covered
        FROM read_parquet('{source}') GROUP BY 1, 2""").fetchnumpy()
    index = {code: number for number, code in enumerate(model["bank_codes"])}
    a = np.array([index.get(code, -1) for code in rows["a"]], dtype=np.int64)
    b = np.array([index.get(code, -1) for code in rows["b"]], dtype=np.int64)
    n, longer, covered = (np.asarray(rows[name], dtype=np.int64) for name in ("n", "longer", "covered"))
    inside = (a >= 0) & (b >= 0)
    record = {
        "fitted_on": "whole Swift file", "payments": int(n.sum()), "pairs": int(len(n)),
        "payments_with_an_end_bank_outside_the_bank_list": int(n[~inside].sum()),
        "minimum_payments_of_a_stored_pair": minimum,
        "pairs_with_both_payment_types_on_three_or_more_banks": int(((covered > 0) & (covered < longer)).sum()),
        "pairs_with_a_payment_on_three_or_more_banks": int((longer > 0).sum()),
        "pairs_from_a_bank_to_itself": int((a == b)[inside].sum()),
        "payments_from_a_bank_to_itself": int(n[inside & (a == b)].sum()),
    }
    a, b, n, longer, covered = (v[inside] for v in (a, b, n, longer, covered))
    stored = n >= minimum
    network = pack(a[stored], b[stored], n[stored], longer[stored] > 0, covered[stored] > 0, model["nb"])
    record.update({
        "stored_pairs": int(stored.sum()), "payments_on_stored_pairs": int(n[stored].sum()),
        "stored_pairs_with_a_known_payment_type": int((longer[stored] > 0).sum()),
        "stored_pairs_that_are_covered": int((covered[stored] > 0).sum()),
        "first_banks_of_stored_pairs": int(len(np.unique(a[stored]))),
        "last_banks_of_stored_pairs": int(len(np.unique(b[stored]))),
        "pairs_not_stored": int((~stored).sum()), "payments_on_pairs_not_stored": int(n[~stored].sum()),
        "first_banks_of_pairs_not_stored": int(len(np.unique(a[~stored]))),
        "last_banks_of_pairs_not_stored": int(len(np.unique(b[~stored]))),
        "first_banks_with_no_stored_pair": int(len(np.setdiff1d(a[~stored], a[stored]))),
        "pairs_not_stored_from_a_bank_to_itself": int((a == b)[~stored].sum()),
    })
    if version >= 3:
        rest = ~stored
        country = np.asarray(model["bank_country"], dtype=np.int64)
        countries = len(model["countries"])
        if countries > 256:
            raise ValueError("Country numbers no longer fit in one byte")
        pair = country[a[rest]] * countries + country[b[rest]]
        pairs, at = np.unique(pair, return_inverse=True)
        network["rule"] = {
            "payments": int(n[rest].sum()),
            "sent": smallest(np.bincount(a[rest], n[rest], minlength=model["nb"])),
            "received": smallest(np.bincount(b[rest], n[rest], minlength=model["nb"])),
            "from_country": (pairs // countries).astype(np.uint8), "to_country": (pairs % countries).astype(np.uint8),
            "country_pair_payments": smallest(np.bincount(at, n[rest])),
        }
        record["country_pairs_of_pairs_not_stored"] = int(len(pairs))
        if balanced:
            rule = network["rule"]
            rule["received"], rule["country_pair_payments"], before, after = balance(
                a, b, stored, np.bincount(a[rest], n[rest], minlength=model["nb"]),
                np.bincount(b[rest], n[rest], minlength=model["nb"]), country, rule["from_country"].astype(np.int64),
                rule["to_country"].astype(np.int64), rule["country_pair_payments"].astype(np.float64), model["nb"])
            record["rule_weights_balanced"] = True
            record["largest_relative_error_of_expected_payments_before_and_after"] = [before, after]
    network["minimum_payments"] = minimum
    record["bytes_of_the_network_tables"] = len(pickle.dumps(network, protocol=5))
    record["bytes_of_the_tables_it_replaces"] = len(pickle.dumps({k: model[k] for k in REPLACED if k in model}, protocol=5))
    for name in REPLACED:
        model.pop(name, None)
    model["bank_network"] = network
    model["bank_network_fit"] = record
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--minimum-payments", type=int, default=2)
    parser.add_argument("--plain-weights", action="store_true", help="version 3: keep the plain counts as weights of the rule")
    args = parser.parse_args()
    with args.base.open("rb") as stream:
        model = pickle.load(stream)
    if args.version >= 2:
        if args.source is None:
            parser.error("--source is needed for versions 2 and 3")
        for name, value in fit(model, args.source, args.version, args.minimum_payments,
                               balanced=not args.plain_weights).items():
            print(f"{name}: {value}")
    model["bank_network_version"] = args.version
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(f"model: {args.output.stat().st_size:,} bytes")
