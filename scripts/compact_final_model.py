"""Derive a competition-size V10-based model from the frozen research fit."""
import argparse
from copy import copy
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic_generator import RaggedAlias, probabilities

# Keep population sizes, country-level and field-level fits, and the small event models.
RETAIN = """
    version nb countries bank_country source_start weekday first_values first_p
    currency_names currency roles residence residence_names hour slots omissions
    gap_prob bank_time delay_probability delay_values noise correction pcovered
    zones levels bank_mu rates amount label_rates duplicate_sizes duplicate_size_p
    romance_sizes romance_size_p typo_k typo_p structured_probability
    currency_home_v4 currency_v4 role_probability_by_bank weekday_hours
    v7_history v7_fit v7_rates v7_duration v7_event_gaps v7_amount_offset v7_cent
    v8_weeks v8_fit v10_fit scam_activity scam_metadata v7_text
    source_sha256 train_rows train_cut
    format_catalog format_countries iban_templates_v4 iban_presentation_fallback style_transfer
""".split()


def compact_alias(table, limit=None):
    if limit is None:
        return narrow_alias(copy(table))
    offsets = table.offset
    counts = table.size
    size = len(table.values)
    # Recover the mass of each output slot in the alias sampler.
    mass = table.threshold + np.bincount(table.alias, 1 - table.threshold, minlength=size)
    groups = {}
    for key, (offset, count) in enumerate(zip(offsets, counts)):
        span = slice(offset, offset + count)
        weights = mass[span]
        keep = np.argsort(-weights, kind="stable")[:limit]
        groups[key] = (table.values[span][keep], weights[keep])
    return narrow_alias(RaggedAlias(groups, groups[0]))


def narrow_alias(result):
    result.offset = result.offset.astype(np.uint32)
    result.alias = result.alias.astype(np.uint32)
    result.size = result.size.astype(np.uint32)
    result.values = result.values.astype(np.uint16)
    result.threshold = result.threshold.astype(np.float32)
    return result


def compact_formats(model, limit=24, cover=0.985):
    """Account formats by role, customer type and the country of the account's bank.

    The file's account numbers follow the bank (a receiver living abroad still has an account in its bank's
    format), so the bank's country is the context. Each context keeps its most common formats until they cover
    98.5% of its accounts, at most 24: keeping only eight left receivers with almost nothing but IBANs.
    """
    original = model["account_formats"]
    alias = original.sampler
    countries = len(model["format_countries"])
    bank_count = model["nb"]
    keys = original.keys
    width = 2 * countries
    roles = keys // (bank_count * width)
    banks = (keys // width) % bank_count
    business = (keys % width) // countries
    bank_countries = len(model["countries"])
    contexts = 4 * bank_countries
    context = (roles * 2 + business) * bank_countries + model["bank_country"][banks]

    size = alias.offset[len(keys)]
    probability = alias.threshold + np.bincount(
        alias.alias, 1 - alias.threshold, minlength=len(alias.threshold))
    counts = alias.size[:len(keys)]
    bank_weights = []
    for name in ("endpoint_a", "endpoint_b"):
        bank_weights.append(np.bincount(model[name], model["endpoint_p"], minlength=bank_count))
    exposure = np.asarray(bank_weights)[roles, banks]
    weights = probability[:size] * np.repeat((exposure + 1e-9) / counts, counts)
    catalogue = len(model["format_catalog"])
    positions = np.repeat(context, counts) * catalogue + alias.values[:size]
    distribution = np.bincount(positions, weights, minlength=contexts * catalogue)
    distribution = distribution.reshape(contexts, catalogue)
    fallback = distribution.sum(axis=0)

    def best(weights):
        supported = np.flatnonzero(weights > 0)
        ordered = supported[np.argsort(-weights[supported], kind="stable")]
        share = np.cumsum(weights[ordered]) / weights[ordered].sum()
        chosen = ordered[:min(limit, int(np.searchsorted(share, cover)) + 1)]
        return chosen, weights[chosen]

    default = best(fallback)
    groups = {key: best(weights) for key, weights in enumerate(distribution) if weights.any()}
    groups[contexts - 1] = groups.get(contexts - 1, default)
    return narrow_alias(RaggedAlias(groups, default))


def compact(model, endpoint_budget=128_000):
    if model["version"] != 10 or "log10_amounts" not in model["v10_fit"]:
        raise ValueError("Use the pooled V10 model with the validated opening-amount fit")
    if model["nb"] >= 65_536:
        raise ValueError("Bank catalogue exceeds the compact identifier range")
    result = {name: model[name] for name in RETAIN}
    cdf = np.cumsum(probabilities(model["endpoint_p"]))
    draws = (np.arange(endpoint_budget) + 0.5) / endpoint_budget
    indices, counts = np.unique(np.searchsorted(cdf, draws), return_counts=True)
    result["endpoint_a"] = model["endpoint_a"][indices].astype(np.uint16)
    result["endpoint_b"] = model["endpoint_b"][indices].astype(np.uint16)
    result["endpoint_pc"] = model["endpoint_pc"][indices].astype(np.uint8)
    result["endpoint_p"] = counts.astype(np.uint32)
    for name in ("currency", "roles", "residence", "hour"):
        result[name] = compact_alias(model[name])
    result["weekday_hours"] = model["weekday_hours"].astype(np.float32)
    result["middle_v4"] = compact_alias(model["middle_v4"], 9)
    # Use a compact alias for the generic route path as well.
    result["transitions"] = result["middle_v4"]
    pair_keys = np.unique(result["endpoint_a"].astype(np.uint32) * model["nb"] + result["endpoint_b"])
    keep_type = np.isin(model["pair_type_keys"], pair_keys)
    result["pair_type_keys"] = model["pair_type_keys"][keep_type].astype(np.uint32)
    result["pair_type_values"] = model["pair_type_values"][keep_type]
    keep_delays = np.isin(model["pair_delay_keys"], pair_keys)
    result["pair_delay_keys"] = model["pair_delay_keys"][keep_delays].astype(np.uint32)
    result["pair_delay_values"] = model["pair_delay_values"][keep_delays].astype(np.float32)
    # Keep the fitted calendar and event timing. Compact ordinary durations use
    # the additive bank terms directly, with sparse retained delays.
    result["account_formats"] = compact_formats(model)
    for name in ("structured_keys", "structured_probabilities", "iban_presentation_keys",
                 "iban_presentation_probabilities"):
        result[name] = model[name][:0]
    result["compact_fit"] = True
    result["account_format_by_bank_country"] = True
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--endpoints", type=int, default=128_000)
    args = parser.parse_args()
    if args.endpoints < 1:
        parser.error("--endpoints must be positive")
    with args.model.open("rb") as stream:
        model = pickle.load(stream)
    result = compact(model, args.endpoints)
    with args.output.open("xb") as stream:
        pickle.dump(result, stream, protocol=5)
    print(f"{args.output.stat().st_size:,} parameter bytes")
