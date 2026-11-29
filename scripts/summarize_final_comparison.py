"""Summarize equal-sized local comparisons and determine whether routing improved."""
import argparse
import json
from pathlib import Path
from statistics import median

SEEDS = (2026, 7, 42)
GUARDS = (
    "corridor", "route_length", "payment_type", "conversions",
    "duration_band", "route_profile", "currency",
)
TARGETS = ("july_new_pairs", "july_new_singletons")


def summarize(folder, baseline="compact-text", candidate="v12-exposure"):
    reports = {
        role: [json.loads((folder / f"{name}-{seed}.json").read_text()) for seed in SEEDS]
        for role, name in (("v10", "v10"), ("compact", baseline), ("v12", candidate))
    }
    failed = []
    for seed, base, trial in zip(SEEDS, reports["compact"], reports["v12"]):
        a, b = base["generated_fidelity"], trial["generated_fidelity"]
        expected = a["reference"]
        if b["reference"] != expected:
            raise ValueError("Compare candidates against the same reference sample")
        for metric in TARGETS:
            base_gap = abs(a["comparison"][metric] - expected[metric])
            candidate_gap = abs(b["comparison"][metric] - expected[metric])
            if candidate_gap >= base_gap:
                failed.append({"seed": seed, "metric": metric, "base": base_gap, "trial": candidate_gap})
        for metric in GUARDS:
            baseline_values = [
                doc["generated_fidelity"]["jensen_shannon"][metric]
                for doc in reports["compact"]
            ]
            source_spread = base["source_variation"]["jensen_shannon"][metric]
            tolerance = max(source_spread, max(baseline_values) - min(baseline_values))
            limit = a["jensen_shannon"][metric] + tolerance
            if b["jensen_shannon"][metric] > limit:
                failed.append({"seed": seed, "metric": metric,
                               "limit": limit, "trial": b["jensen_shannon"][metric]})
        if b["comparison"]["invalid_rows"] or trial.get("source_record_overlaps") != 0:
            failed.append({"seed": seed, "metric": "structural_or_overlap"})

    variants = {}
    for name, docs in reports.items():
        fidelity = [doc["generated_fidelity"] for doc in docs]
        variants[name] = {
            "singletons": median(item["comparison"]["july_new_singletons"] for item in fidelity),
            "new_pairs": median(item["comparison"]["july_new_pairs"] for item in fidelity),
            "reference_singletons": median(item["reference"]["july_new_singletons"] for item in fidelity),
            "reference_new_pairs": median(item["reference"]["july_new_pairs"] for item in fidelity),
            "receiver_top_one": median(item["comparison"]["receiver_top_one"] for item in fidelity),
            "reference_receiver_top_one": median(item["reference"]["receiver_top_one"] for item in fidelity),
            "guard_js": {metric: median(item["jensen_shannon"][metric] for item in fidelity)
                         for metric in GUARDS},
            "js": median(median(value for value in item["jensen_shannon"].values()
                               if value is not None) for item in fidelity),
            "theil": median(median(row["absolute_gap"] for row in item["theil_u"].values()
                                  if row["absolute_gap"] is not None) for item in fidelity),
        }
    return {"selected": "compact" if failed else "v12", "seeds": SEEDS,
            "failed_checks": failed, "variants": variants}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.reports), indent=2))
