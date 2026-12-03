"""Where the bytes of the package go: python scripts/model_budget.py MODEL.pkl PACKAGE.zip OUTPUT.json [--full FULL.pkl]

Groups the tables of the fitted model by the generator step that reads them and records the size of each group
(pickled on its own, shared tables counted once) and the size of the code. With --full, also the size of each
table of the full first-round model that the package leaves out. Writes sizes only, no table contents.
"""
import argparse
import json
import pickle
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

GROUPS = {
    "Routes and bank pairs": (
        "transitions", "middle_v4", "endpoint_p", "endpoint_a", "endpoint_b", "endpoint_pc", "pair_type_keys",
        "pair_type_values", "first_p", "first_values", "endpoint_novelty", "pcovered", "nb",
        "bank_network", "bank_network_version", "bank_network_fit",
        "route_rule", "middle_weights", "covered_pair_share", "covered_pair_share_fit", "hidden_repeat_share",
        "bank_clustering_swap_s16", "bank_popularity"),
    "Customers, accounts and receivers": (
        "sender_popularity", "slots", "residence", "role_probability_by_bank", "account_formats", "format_catalog", "format_countries",
        "roles", "iban_templates_v4", "iban_presentation_keys", "iban_presentation_probabilities",
        "iban_presentation_fallback", "structured_keys", "structured_probabilities", "structured_probability",
        "style_transfer", "residence_names", "receiver_popularity", "omissions",
        "bank_format", "bank_second_format", "bank_second_format_share", "bank_format_fit", "iban_bank_body",
        "account_serial_digits", "account_mask_as_written", "account_reuse_fit", "missing_customer_bank_weights",
        "missing_customer_bank_fit", "receiver_structure", "sender_structure", "country_serial_lo", "country_serial_hi",
        "country_serial_fit", "second_format_tail_only", "rank_coupled_accounts", "residence_by_type",
        "receiver_rank_residence", "recv_iban_d0_cdf", "account_swap_s16", "account_format_by_bank_country", "swift_account_prefix"),
    "Processing time": (
        "short_duration_curves", "short_duration_fit", "pair_delay_values", "pair_delay_keys", "delay_values", "bank_time", "bank_mu", "v7_duration", "noise",
        "delay_probability", "correction", "duration_calibration_fit", "calibrate_labelled_durations"),
    "Currency and amounts": (
        "currency_v4", "currency", "v7_rates", "zones", "levels", "rates", "currency_home_v4", "currency_names",
        "amount", "v7_amount_offset", "v7_cent", "step5_fit", "fx_row_jitter"),
    "Calendar and clock": ("weekday_hours", "hour", "day_counts", "weekday", "v8_weeks", "v8_fit", "hour_fit", "country_weekday_calendar"),
    "Swift bank list": ("bank_codes", "bank_country", "countries"),
    "Party text": ("party_text", "v7_text", "party_text_rules_fit", "party_text_layouts_fit", "party_text_v2_fit", "party_text_v3_fit"),
    "Scams and payment errors": (
        "scam_activity", "scam_metadata", "v7_event_gaps", "v7_history", "v7_fit", "v10_fit", "romance_sizes",
        "romance_size_p", "duplicate_sizes", "duplicate_size_p", "typo_p", "typo_k", "label_rates", "gap_prob",
        "romance_victim_countries", "romance_victim_fit", "romance_sender_country", "ceo_amount_res_q",
        "romance_home_currency_prob", "romance_victim_banks"),
}


def budget(model_path, package_path, full_path=None):
    with open(model_path, "rb") as stream:
        model = pickle.load(stream)
    assigned = [key for keys in GROUPS.values() for key in keys]
    if len(assigned) != len(set(assigned)):
        raise ValueError("A table is named in two groups")
    seen, groups = set(), {}
    for name, keys in GROUPS.items():
        size = 0
        for key in keys:
            if key in model and id(model[key]) not in seen:
                seen.add(id(model[key]))
                size += len(pickle.dumps(model[key], protocol=pickle.HIGHEST_PROTOCOL))
        groups[name] = size
    other = sorted(set(model) - set(assigned))
    groups["Settings and other small tables"] = sum(
        len(pickle.dumps(model[key], protocol=pickle.HIGHEST_PROTOCOL)) for key in other if id(model[key]) not in seen)
    with zipfile.ZipFile(package_path) as archive:
        files = {item.filename: item.file_size for item in archive.infolist() if not item.is_dir()}
    left_out = {}
    if full_path is not None:
        with open(full_path, "rb") as stream:
            full = pickle.load(stream)
        left_out = dict(sorted(((key, len(pickle.dumps(full[key], protocol=pickle.HIGHEST_PROTOCOL)))
                                for key in set(full) - set(model)), key=lambda item: -item[1]))
    return {
        "package_bytes": sum(files.values()),
        "model_bytes": files["model.pkl"],
        "code_bytes": sum(size for name, size in files.items() if name.endswith(".py")),
        "files": len(files),
        "limit_bytes": 5_000_000,
        "groups_pickled_separately": groups,
        "note": "Each group is pickled on its own, so the groups add up to slightly less than the model file.",
        "other_tables": other,
        "full_model_tables_left_out": left_out,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--full", type=Path)
    parser.add_argument("--left-out-from", type=Path,
                        help="an earlier budget file: reuse its sizes of the first-round tables when the full model is not at hand")
    args = parser.parse_args()
    result = budget(args.model, args.package, args.full)
    if args.left_out_from and not args.full:
        with open(args.model, "rb") as stream:
            present = set(pickle.load(stream))
        earlier = json.loads(args.left_out_from.read_text())["full_model_tables_left_out"]
        result["full_model_tables_left_out"] = {key: size for key, size in earlier.items() if key not in present}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
