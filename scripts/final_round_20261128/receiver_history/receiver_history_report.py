"""Compare receiver history with the pooled V10 parent on three matched runs."""

import argparse
import json
from pathlib import Path

import duckdb

from receiver_history_fidelity import VISIBLE_COUNTRY
from synthetic_generator import CUT

SEEDS = (2026, 7, 42)
COHORTS = ("pre_july_unlabelled", "whole_file")


def load(path):
    return json.loads(path.read_text())


def read_payments(con, source, csv=False):
    relation = "read_csv(?, header=true, all_varchar=true)" if csv else "read_parquet(?)"
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE payments AS
        SELECT EPOCH_SECONDS::BIGINT AS epoch, ORDERING_ACCOUNT AS sender,
               BENEFICIARY_ACCOUNT AS receiver, BENEFICIARY_BIC8 AS bank,
               coalesce(ANOMALY_TYPE, '') AS label, {VISIBLE_COUNTRY} AS shown
        FROM {relation}
    """, [str(source)])


def cohort(con, condition):
    n, blanks, shown, domestic = con.execute(f"""
        SELECT count(*), count_if(shown IS NULL),
               count_if(shown IS NOT NULL AND label = ''),
               count_if(shown = substr(bank, 5, 2) AND label = '')
        FROM payments WHERE {condition}
    """).fetchone()
    return {"rows": n, "blank": blanks, "blank_pct": 100 * blanks / n,
            "unlabelled_with_visible_country": shown, "visibly_domestic": domestic,
            "visibly_domestic_pct": 100 * domestic / shown}


def observations(con):
    addresses = dict(zip(COHORTS, (
        cohort(con, f"epoch < {CUT} AND label = ''"),
        cohort(con, "TRUE"),
    )))
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE earlier_pairs AS
        SELECT sender, bank, receiver, count(*) AS payments
        FROM payments WHERE epoch < {CUT} AND label = '' GROUP BY ALL
    """)
    n, repeats, unseen, top_one, top_ten = con.execute(f"""
        WITH ranks AS (
            SELECT bank, receiver,
                   row_number() OVER (PARTITION BY bank ORDER BY sum(payments) DESC, receiver) AS rank
            FROM earlier_pairs GROUP BY bank, receiver
        )
        SELECT count(*), count_if(past.sender IS NOT NULL), count_if(ranks.rank IS NULL),
               count_if(ranks.rank = 1), count_if(ranks.rank <= 10)
        FROM payments p LEFT JOIN ranks USING (bank, receiver)
        LEFT JOIN earlier_pairs past USING (sender, bank, receiver)
        WHERE p.epoch >= {CUT} AND p.label = ''
          AND p.sender IN (SELECT DISTINCT sender FROM earlier_pairs)
    """).fetchone()
    earlier_accounts, earlier_singletons, earlier_multibank = con.execute("""
        SELECT count(*), count_if(n = 1), count_if(banks > 1) FROM (
            SELECT receiver, sum(payments) AS n, count(DISTINCT bank) AS banks
            FROM earlier_pairs GROUP BY receiver
        )
    """).fetchone()
    return {
        "addresses": addresses,
        "july": {"payments": n, "repeat_payee_at_bank_pct": 100 * repeats / n,
                 "first_seen_receiver_at_bank_pct": 100 * unseen / n, "top_1_pct": 100 * top_one / n,
                 "top_10_pct": 100 * top_ten / n},
        "pre_july_receivers": {
            "accounts": earlier_accounts, "singletons": earlier_singletons, "multibank": earlier_multibank
        },
    }


def metrics(validation):
    gaps = {(row["period"], row["feature"]): row["percentage_points"]
            for row in validation["fidelity_metrics"]}
    if len(gaps) != 44:
        raise ValueError("Expected the 44 existing distribution comparisons")
    return gaps


def failed_checks(validation):
    boolean_checks = {"expected_row_count", "same_21_column_schema"}
    checks = validation["hard_checks"]
    if len(checks) != 26 or not boolean_checks <= checks.keys():
        raise ValueError("Expected all 26 structural checks")
    return {name: value for name, value in checks.items()
            if not (value is True if name in boolean_checks else type(value) is int and value == 0)}


def compare_seed(con, reference_dir, run_dir, seed, source, model):
    baseline = load(reference_dir / f"val-{seed}" / "validation.json")
    candidate = load(run_dir / f"validation-{seed}" / "validation.json")
    old_run = load(reference_dir / f"run-{seed}" / "run_manifest.json")
    new_run = load(run_dir / f"run-{seed}" / "run_manifest.json")
    old_hash = model["receiver_history_fit"]["parent_sha256"]
    if (baseline["model_sha256"] != old_hash or old_run["model_sha256"] != old_hash
            or candidate["model_sha256"] != new_run["model_sha256"]
            or candidate["source_sha256"] != baseline["source_sha256"]
            or any(run["seed"] != seed or run["rows"] != 10_000_000
                   or run["window_total_supplied"] is not None for run in (new_run, old_run))
            or new_run["chunk_size"] != old_run["chunk_size"]):
        raise ValueError(f"Seed {seed} is not a matched run against the pooled V10 parent")
    a, b = metrics(baseline), metrics(candidate)
    if a.keys() != b.keys():
        raise ValueError("Distribution names differ across runs")
    gaps = sorted(({"period": k[0], "comparison": k[1], "v10_pp": a[k], "candidate_pp": b[k],
                    "change_pp": b[k] - a[k]} for k in a), key=lambda row: -row["change_pp"])
    read_payments(con, reference_dir / f"run-{seed}" / "payments-*.parquet")
    old = observations(con)
    read_payments(con, run_dir / f"run-{seed}" / "payments-*.parquet")
    new = observations(con)
    rise = new["july"]["top_1_pct"] - old["july"]["top_1_pct"]
    checks = failed_checks(candidate)
    gates = {"structural_checks": candidate["all_hard_checks_passed"] and not checks,
             "distribution_regressions": gaps[0]["change_pp"] <= 0.2, "top_1_increase": rise >= 1.0}
    for cohort_name in COHORTS:
        for metric, tolerance in (("blank_pct", 0.5), ("visibly_domestic_pct", 0.2)):
            actual = new["addresses"][cohort_name][metric]
            target = source["addresses"][cohort_name][metric]
            gates[f"{cohort_name}_{metric}"] = abs(actual - target) <= tolerance
    return {"seed": seed, "parent_model_sha256": old_hash, "model_sha256": new_run["model_sha256"],
            "v10": old, "candidate": new, "top_1_increase_pp": rise, "gates": gates,
            "failed_structural_checks": checks, "distribution_gaps": gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source_csv", "v10_dir", "candidate_dir", "report"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    root = args.candidate_dir
    model = load(root / "model/model_summary.json")
    old = load(args.v10_dir / "val-2026/validation.json")
    control = load(root / "v10-revalidation-2026/validation.json")
    if (metrics(old) != metrics(control) or old["hard_checks"] != control["hard_checks"]
            or control["model_sha256"] != old["model_sha256"]):
        raise ValueError("The updated receiver-country reader changed the V10 baseline")
    with duckdb.connect(config={"threads": 4, "memory_limit": "4GB"}) as con:
        read_payments(con, args.source_csv, csv=True)
        source = observations(con)
        runs = []
        for seed in SEEDS:
            runs.append(compare_seed(con, args.v10_dir, root, seed, source, model))
            print(f"Seed {seed} measured", flush=True)
    passed = all(all(run["gates"].values()) for run in runs)
    closed = passed and all(abs(run["candidate"]["july"]["top_1_pct"] - source["july"]["top_1_pct"]) <= 3.4
                            for run in runs)
    report = {"adopt": passed, "receiver_gap_closed": closed, "baseline_reader_parity": True,
              "source": source, "runs": runs, "fit": model["receiver_history_fit"]}
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
