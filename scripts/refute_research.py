"""Adversarial checks of research claims; publish aggregates, never payment rows.

This does not edit notebooks, dashboard inputs, frozen models or the source CSV.
Source projection databases and generated transaction files stay outside Git.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import ast
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from notebook_support import explained, fingerprint, infer_rates
from synthetic_generator import generated_files, sql_literal


def save(output, name, result):
    (output / name).write_text(json.dumps(result, indent=2) + '\n')
    print(name, flush=True)


def shrinkage_counterexample():
    rng = np.random.default_rng(2026)
    truth = rng.normal(0, .005, 10000)
    estimated = truth + rng.normal(0, .9 / np.sqrt(30), 10000)
    later = truth[:, None] + rng.normal(0, .9, (10000, 30))
    baseline = np.mean(later ** 2)
    grid = []
    for k in [0, 50, 200, 500]:
        mse = np.mean((later - (estimated * 30 / (30 + k))[:, None]) ** 2)
        grid.append(dict(k=k, test_mse_gain_percent=float(100 * (1 - mse / baseline))))
    assert np.var(truth) > 0 and all(x['test_mse_gain_percent'] < 0 for x in grid)
    return dict(seed=2026, accounts=10000, pre_observations_per_account=30,
                test_observations_per_account=30, true_population_account_sd=.005,
                realized_nonzero_account_variance=float(np.var(truth)), noise_sd=.9, grid=grid,
                interpretation='Negative gains tending to zero under shrinkage can occur with a nonzero stable account effect. The limit is forced by shrinking predictions to baseline.')


def cache_counterexample():
    nb = json.loads((ROOT / 'R006_random_remainder.ipynb').read_text())
    src = ''.join(nb['cells'][2]['source'])
    module = ast.parse('\n'.join(line for line in src.splitlines() if not line.startswith('%')))
    function = next(x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == 'find_data')
    name = 'swift_umdac_datathon_2026_fictitious_payment_data'
    original_cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        project = root / 'project'; project.mkdir()
        cache = root / 'cache'; spare = cache / 'swift_payment_data'; spare.mkdir(parents=True)
        old = spare / f'{name}.csv'; old.write_text('old source sentinel\n')
        with zipfile.ZipFile(project / f'{name}.zip', 'w') as archive:
            archive.writestr(f'{name}.csv', 'new requested source sentinel\n')
        env = dict(Path=Path, tempfile=SimpleNamespace(gettempdir=lambda: str(cache)),
                   zipfile=zipfile, shutil=shutil, NAME=name)
        exec(compile(ast.Module(body=[function], type_ignores=[]), 'loader_reproduction', 'exec'), env)
        try:
            os.chdir(project)
            selected = env['find_data']()
            picked_old = selected == old
        finally:
            os.chdir(original_cwd)
    assert picked_old
    affected = [p.relative_to(ROOT).as_posix() for p in sorted(ROOT.glob('**/*.ipynb'))
                if '.venv' not in p.parts and 'def find_data' in p.read_text()
                and 'places, spare' in p.read_text()]
    return dict(current_project_has_fresh_zip=True, selected_unverified_historical_cache=picked_old,
                notebooks_with_loader_pattern=affected,
                interpretation='Reproduced loader vulnerability, not proof that saved official-data results used another dataset.')


def time_audit(con):
    hc = con.execute('SELECT sc,es>=1688169600 AS july,hr,count(*) n FROM pay GROUP BY ALL').df()
    pre = hc[~hc.july].pivot_table(index='sc', columns='hr', values='n', aggfunc='sum', fill_value=0).reindex(columns=range(24), fill_value=0)
    pre = pre[pre.sum(1) >= 5000]; curves = pre.div(pre.sum(1), axis=0)
    def shift(curve, ref):
        return int(np.argmax([np.corrcoef(np.roll(ref, s), curve)[0, 1] for s in range(24)]))
    shared = curves.loc[pre.sum(1).idxmax()].values
    for _ in range(3):
        shifts = {country: shift(curves.loc[country].values, shared) for country in curves.index}
        shared = np.average([np.roll(curves.loc[country].values, -shifts[country]) for country in curves.index], axis=0, weights=pre.sum(1).values)
    july = hc[hc.july].pivot_table(index='sc', columns='hr', values='n', aggfunc='sum', fill_value=0).reindex(columns=range(24), fill_value=0)
    july = july.loc[[country for country in curves.index if country in july.index and july.loc[country].sum() >= 2000]]
    totals = july.sum(1).values[:, None]; actual = july.values; shares = actual / totals
    predicted = np.array([np.roll(shared, shifts[country]) for country in july.index])
    return dict(countries=len(july), July_payments=int(totals.sum()),
                oracle_country_total_raw_count_R2=explained(actual.ravel(), (totals * predicted).ravel()),
                equal_country_hour_share_R2=explained(shares.ravel(), predicted.ravel()),
                oracle_country_total_uniform_hour_R2=explained(actual.ravel(), np.repeat(totals / 24, 24, axis=1).ravel()),
                equal_country_median_profile_TV_percent=float(np.median(np.abs(shares - predicted).sum(1) / 2) * 100),
                interpretation='The displayed 99.9% uses raw country-hour counts and actual July country totals. A score over hourly shares has another denominator and weighting.')


def institution_audit(con):
    row = con.execute("""WITH b AS (SELECT ob,count(*) n FROM pay WHERE label='' GROUP BY ob)
        SELECT count(*),count(*) FILTER(WHERE n>=400),sum(n),sum(n) FILTER(WHERE n>=400) FROM b""").fetchone()
    joint = con.execute("""SELECT count(*),sum(NOT contains(route,ob)),sum(NOT contains(route,bb)),
        sum(NOT contains(route,ob) AND NOT contains(route,bb)) FROM pay WHERE label=''""").fetchone()
    return dict(all_sender_banks=row[0], tested_sender_banks_at_least_400=row[1],
                unlabelled_payments=row[2], payments_in_tested_sender_banks=row[3],
                sender_missing=joint[1], receiver_missing=joint[2], both_missing=joint[3],
                both_missing_percent=100 * joint[3] / joint[0],
                independent_product_percent=100 * joint[1] * joint[2] / joint[0] ** 2,
                interpretation='Close marginal joint/product shares support approximate marginal independence. They do not establish identical rates for every bank or conditional/serial independence.')


def generated_audit(generated_root):
    rows = []
    for version, folder, seeds in [('v2', 'v2-matched-final', [2026]), ('v3', 'v3-final', [2026, 7, 42])]:
        for seed in seeds:
            files, manifest = generated_files(generated_root / folder / f'run-{seed}')
            con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute('SET threads=4')
            con.register('fresh', con.read_parquet(files))
            assert con.execute('SELECT count(*) FROM fresh').fetchone()[0] == manifest['rows'] == 10_000_000
            for role in ['ORDERING', 'BENEFICIARY']:
                r = con.execute(f"""WITH profiles AS (SELECT {role}_ACCOUNT AS account,count(*) n,
                    count(DISTINCT {role}_BIC8) banks,
                    bool_or(substr({role}_ACCOUNT,7,2)<>substr({role}_BIC8,5,2)) AS prefix_mismatch
                    FROM fresh GROUP BY 1)
                    SELECT count(*),count(*) FILTER(WHERE n>=2),count(*) FILTER(WHERE banks>1),
                    count(*) FILTER(WHERE regexp_full_match(substr(account,7),'[A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}}')),
                    count(*) FILTER(WHERE banks>1 AND regexp_full_match(substr(account,7),'[A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}}')),
                    count(*) FILTER(WHERE prefix_mismatch AND regexp_full_match(substr(account,7),'[A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}}')) FROM profiles""").fetchone()
                row = dict(version=version, seed=seed, role=role, accounts=r[0], repeated_accounts=r[1],
                           multi_bank_accounts=r[2], iban_shaped_body_accounts=r[3],
                           multi_bank_iban_shaped_body_accounts=r[4], iban_prefix_bank_country_mismatch_accounts=r[5])
                row['iban_prefix_bank_country_mismatch_percent'] = 100 * r[5] / r[3] if r[3] else None
                rows.append(row)
            mixed = con.execute("""SELECT count(*) FROM (SELECT split_part(BIC8_PATH,';',1),right(BIC8_PATH,8)
                FROM fresh WHERE PARTICIPANT_COUNT>=3 GROUP BY 1,2 HAVING count(DISTINCT TRANSACTION_TYPE_CODE)>1)""").fetchone()[0]
            rows.append(dict(version=version, seed=seed, check='mixed_endpoint_pair_types', exceptions=mixed))
            con.close()
    return rows


def source_projection(source, scratch):
    """Read original strings for format checks and the exact R007 DuckDB-hash split."""
    db = scratch / 'source_crosschecks.duckdb'
    identity = fingerprint(source)
    identity_path = scratch / 'source_crosschecks_identity.json'
    if db.exists():
        if not identity_path.exists() or json.loads(identity_path.read_text()) != identity:
            raise ValueError('Use a fresh scratch directory for a changed source')
        return duckdb.connect(str(db), read_only=True), identity
    con = duckdb.connect(str(db)); con.execute("SET memory_limit='3GB'"); con.execute('SET threads=4')
    con.execute(f"SET temp_directory={sql_literal(scratch / 'spill')}")
    link = scratch / 'source.csv'; link.symlink_to(source.resolve())
    con.execute(f"""CREATE TABLE raw AS SELECT EPOCH_SECONDS AS es,CURRENCY_CODE cur,USD_AMOUNT amt,
        coalesce(ANOMALY_TYPE,'') AS label,ORDERING_ACCOUNT sa,BENEFICIARY_ACCOUNT ra,ORDERING_BIC8 ob,BENEFICIARY_BIC8 bb
        FROM read_csv({sql_literal(link)},types={{'EPOCH_SECONDS':'BIGINT','USD_AMOUNT':'DOUBLE'}})""")
    con.execute("""CREATE TABLE pay AS SELECT cur,floor(es/86400)::INTEGER dy,amt,log10(amt) la,label,hash(sa) sacct FROM raw""")
    identity_path.write_text(json.dumps(identity, indent=2) + '\n')
    return con, identity


def source_format_audit(con):
    rows = []
    for role, account, bank in [('ORDERING', 'sa', 'ob'), ('BENEFICIARY', 'ra', 'bb')]:
        r = con.execute(f"""WITH profiles AS (SELECT {account} account,count(*) n,count(DISTINCT {bank}) banks,
            bool_or(substr({account},7,2)<>substr({bank},5,2)) mismatch FROM raw GROUP BY 1)
            SELECT count(*) FILTER(WHERE regexp_full_match(account,'_FAKE_[A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}}')),
            count(*) FILTER(WHERE mismatch AND regexp_full_match(account,'_FAKE_[A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}}')),
            count(*) FILTER(WHERE banks>1 AND regexp_full_match(account,'_FAKE_[A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}}')) FROM profiles""").fetchone()
        rows.append(dict(role=role, iban_shaped_accounts=r[0], prefix_bank_country_mismatch_accounts=r[1], multi_bank_iban_accounts=r[2]))
    return rows


def rate_cohort_audit(con):
    rates = infer_rates(con, calibration_half=True)
    con.register('half_rates', rates)
    con.execute("""CREATE OR REPLACE TEMP VIEW scores AS SELECT p.amt,s.rate same_rate,b.rate before_rate FROM pay p
        LEFT JOIN half_rates s ON p.cur=s.cur AND p.dy=s.dy
        LEFT JOIN half_rates b ON p.cur=b.cur AND p.dy=b.dy+1
        WHERE p.label='' AND p.sacct%2=1 AND p.amt>=100""")
    rows = []
    rounded = lambda r: f"abs((amt/{r})/(round((amt/{r})/pow(10,floor(log10(amt/{r}))))*pow(10,floor(log10(amt/{r}))))-1)<2e-4"
    for cohort, where in [('original_same_day', 'same_rate IS NOT NULL'), ('original_previous_day', 'before_rate IS NOT NULL'),
                          ('paired_same_day', 'same_rate IS NOT NULL AND before_rate IS NOT NULL'),
                          ('paired_previous_day', 'same_rate IS NOT NULL AND before_rate IS NOT NULL')]:
        rate = 'same_rate' if cohort.endswith('same_day') else 'before_rate'
        r = con.execute(f"SELECT count(*),sum(({rounded(rate)})::INTEGER) FROM scores WHERE {where}").fetchone()
        rows.append(dict(cohort=cohort, records=r[0], round_amounts=r[1], round_percent=100 * r[1] / r[0]))
    return dict(rates_from_account_half_zero=len(rates), comparison=rows,
                interpretation='Original same-day and previous-day tests use different rows. The paired test checks whether the daily-grid finding survives on a common cohort.')


def ledger_audit():
    canonical = {(r['group'], r['metric']): r for r in csv.DictReader((ROOT / 'outputs/final/results_ledger.csv').open())}
    rows = []
    for path in sorted((ROOT / 'dashboard').glob('*/data/results_ledger*.csv')):
        table = list(csv.DictReader(path.open())); differences = []; unmatched = []
        for row in table:
            key = row.get('group'), row.get('metric')
            if key not in canonical:
                unmatched.append(key); continue
            for field, value in row.items():
                original = canonical[key].get(field)
                if value == original: continue
                try:
                    same = math.isclose(float(value), float(original), rel_tol=1e-10, abs_tol=1e-12) or (math.isnan(float(value)) and math.isnan(float(original)))
                except (ValueError, TypeError): same = False
                if not same: differences.append(dict(key=key, field=field, dashboard=value, canonical=original))
        rows.append(dict(file=path.relative_to(ROOT).as_posix(), rows=len(table), differences=differences, unmatched_keys=unmatched))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'work', 'scratch', 'generated-root', 'output']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args(); args.output.mkdir(parents=True, exist_ok=True); args.scratch.mkdir(parents=True, exist_ok=True)
    save(args.output, 'shrinkage_counterexample.json', shrinkage_counterexample())
    save(args.output, 'cache_counterexample.json', cache_counterexample())
    save(args.output, 'dashboard_ledger_comparison.json', ledger_audit())
    con = duckdb.connect(str(args.work / 'source_profiles.duckdb'), read_only=True)
    save(args.output, 'time_metric_audit.json', time_audit(con))
    save(args.output, 'institution_scope_audit.json', institution_audit(con)); con.close()
    save(args.output, 'generated_account_invariants.json', generated_audit(args.generated_root))
    print('Reading original source for independent format and paired-FX checks', flush=True)
    con, identity = source_projection(args.source, args.scratch)
    assert con.execute('SELECT count(*) FROM raw').fetchone()[0] == 10_000_000
    save(args.output, 'source_account_invariants.json', source_format_audit(con))
    save(args.output, 'rate_cohort_audit.json', rate_cohort_audit(con)); con.close()
    after = fingerprint(args.source)
    assert after == identity, 'Source changed during the audit'
    save(args.output, 'provenance.json', dict(revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
         source=identity, source_unchanged=True, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         packages={name: __import__(name).__version__ for name in ['duckdb', 'numpy', 'pandas']},
         source_rows=10_000_000, saved_generated_rows_scanned=40_000_000,
         full_notebook_execution=False, existing_notebooks_and_dashboard_inputs_modified=False))


if __name__ == '__main__':
    main()
