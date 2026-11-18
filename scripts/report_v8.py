"""Compare a fresh V8 simulation with its matched V7 parent and the official source."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.report_payment_fidelity import profile, projection, protected_rows
from scripts.report_route_candidate import validation_gaps
from scripts.report_party_city import layout_rates
from synthetic_generator import CUT, generated_files, sql_literal

V7_LAYOUT_AUDIT = Path(__file__).resolve().parents[1] / 'outputs' / 'generation_v7' / 'city_layout_audit.json'


def weekday_gap(con, table, source):
    # July share of payments by UTC weekday, against the source.
    q = "SELECT (es//86400+3)%7 AS wd,count(*) AS n FROM {} WHERE es>={} GROUP BY 1"
    a = con.execute(q.format(source, CUT)).df().set_index('wd').n
    b = con.execute(q.format(table, CUT)).df().set_index('wd').n.reindex(a.index, fill_value=0)
    return float(50 * np.abs(a / a.sum() - b / b.sum()).sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('work', 'baseline', 'candidate', 'baseline-validation', 'candidate-validation', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    original = json.loads((args.work / 'source_identity.json').read_text())
    files, before = generated_files(args.baseline)
    new, after = generated_files(args.candidate)
    for key in ('rows', 'seed', 'packages', 'chunk_size', 'schema', 'calibration_source_sha256', 'window_total_supplied'):
        if before.get(key) != after.get(key):
            raise ValueError(f'Mismatched runs: {key}')
    if ([x['rows'] for x in before['parts']] != [x['rows'] for x in after['parts']] or
            (before['model_version'], after['model_version']) != (7, 8) or
            after['model_summary']['v8_fit']['parent_sha256'] != before['model_sha256'] or before['calibration_source_sha256'] != original['sha256']):
        raise ValueError('Mismatched chunking, source or model lineage')
    reports = [json.loads((p / 'validation.json').read_text()) for p in (args.baseline_validation, args.candidate_validation)]
    for run, validation in zip((before, after), reports):
        if any(run[k] != validation[k] for k in ('model_sha256', 'seed', 'rows')):
            raise ValueError('Validator and manifest differ')
    with TemporaryDirectory(prefix='v8-score-') as tmp, duckdb.connect(config={'threads': 4, 'memory_limit': '2GB', 'temp_directory': tmp}) as con:
        con.execute(f"ATTACH {sql_literal(args.work / 'source_profiles.duckdb')} AS src (READ_ONLY)")
        projection(con, files, 'v7')
        projection(con, new, 'v8')
        profiles = {key: profile(con, table, source=(key == 'source')) for key, table in [('source', 'src.pay'), ('v7', 'v7'), ('v8', 'v8')]}
        clock = {}
        for key, t in [('source', 'src.pay'), ('v7', 'v7'), ('v8', 'v8')]:
            clock[key] = con.execute(f"""SELECT substr(ob,5,2) AS country,(es//86400+3)%7 AS weekday,
                (es//3600)%24 AS hour,count(*) AS n FROM {t} WHERE label='' AND es>={CUT} GROUP BY 1,2,3""").df()
        for key in ('source', 'v7', 'v8'):
            both = clock['source'].merge(clock[key], on=['country', 'weekday', 'hour'], how='outer', suffixes=('_source', '_candidate')).fillna(0)
            cells = both.groupby(['country', 'weekday'])[['n_source', 'n_candidate']].transform('sum')
            ok = (cells.n_source >= 300) & (cells.n_candidate >= 300)
            mass = both.loc[ok, 'n_source'].sum()
            err = abs(both.n_source[ok] - cells.n_source[ok] * both.n_candidate[ok] / cells.n_candidate[ok]).sum()
            profiles[key]['metrics']['clock_hour_conditional_tv_pp'] = 50 * err / mass
        for key, t in [('v7', 'v7'), ('v8', 'v8')]:
            profiles[key]['metrics']['july_weekday_gap_pp'] = weekday_gap(con, t, 'src.pay')
        profiles['source']['metrics']['july_weekday_gap_pp'] = 0.0
        con.register('v7_runs', con.read_parquet(files)); con.register('v8_runs', con.read_parquet(new))
        layouts = {'v7': layout_rates(con, 'v7_runs'), 'v8': layout_rates(con, 'v8_runs')}
        protected = protected_rows(con, files, new)
    layouts['source'] = json.loads(V7_LAYOUT_AUDIT.read_text())['july_source_layouts']
    metrics = {name: {key: p['metrics'][name] for key, p in profiles.items()} for name in profiles['source']['metrics']
               if all(name in p['metrics'] for p in profiles.values())}
    source = profiles['source']
    for key, data in profiles.items():
        for phase, earlier in [('historical', True), ('july', False)]:
            days = [d for d in source['day_counts'] if (d < CUT // 86400) == earlier]
            sizes = [sum(p['day_counts'].get(d, 0) for d in days) for p in (source, data)]
            metrics.setdefault(phase + '_daily_tv_pp', {})[key] = 50 * sum(abs(source['day_counts'][d] / sizes[0] - data['day_counts'].get(d, 0) / sizes[1]) for d in days)
    gaps = [{'period': x['period'], 'feature': x['feature'], 'v7_gap_pp': x['v3_gap_pp'], 'v8_gap_pp': x['v4_gap_pp'], 'change_pp': x['change_pp']}
            for x in validation_gaps(*reports)]
    for group, report in zip(('v7', 'v8'), reports):
        for row in report['amount_detail_checks']:
            who = 'source' if row['population'] == 'source' else group
            metrics.setdefault('one_cent_per_million', {})[who] = 1e6 * row['one_cent'] / row['n']
        for row in report['fidelity_metrics']:
            if row['period'] == 'July' and row['feature'] == 'duration_cdf':
                metrics.setdefault('overall_duration_p50', {}).update(source=row['source_median'], **{group: row['generated_median']})
    for role in ('sender', 'receiver'):
        for k in ('structured_pct', 'iban_pct'):
            metrics[f'{role}_{k}'] = {key: layouts[key][role][k] for key in ('source', 'v7', 'v8')}
    error = lambda key, v='v8': abs(metrics[key][v] - metrics[key]['source'])
    gates = {'integrity': reports[1]['all_hard_checks_passed'], 'unchanged_ordinary_routing': protected == [0, 0],
             'label_counts_preserved': profiles['v7']['label_counts'] == profiles['v8']['label_counts'],
             'all_44_distribution_guardrails': len(gaps) == 44 and max(x['change_pp'] for x in gaps) <= .5,
             'currency_match_targets': error('all_match_pct') <= 1 and all(error(f'{n}_match_pct') <= 2 for n in (2, 3, 4)),
             'currency_incidence_targets': all(error(f'{n}_foreign_pct') <= .5 for n in (2, 3, 4, 'all'))}
    medians = [pd.read_csv(p / 'country_type_amount_medians.csv') for p in (args.baseline_validation, args.candidate_validation)]
    common = medians[0].merge(medians[1], on=['sc', 'sb', 'rb'], suffixes=('_v7', '_v8'))
    common = common[common.eligible_v7 & common.eligible_v8]
    paired = {'eligible_groups': len(common)}
    for name in ('v7', 'v8'):
        paired[name + '_within_25pct'] = int(common['generated_to_source_median_' + name].between(.75, 1.25).sum())
    result = {'paired_amount_groups': paired, 'rows': after['rows'], 'seed': after['seed'], 'source': original,
              'model_sha256': after['model_sha256'], 'parent_sha256': before['model_sha256'], 'fit': after['model_summary']['v8_fit'],
              'calendar': after.get('v8_calendar'), 'window_total_supplied': after.get('window_total_supplied'),
              'metrics': metrics, 'distribution_gaps': gaps, 'gates': gates, 'protected_differences': protected,
              'structural_checks': reports[1]['hard_checks'], 'layouts': layouts,
              'label_counts': {k: p['label_counts'] for k, p in profiles.items()}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False, default=float) + '\n')
    print(json.dumps(gates, indent=2))


if __name__ == '__main__':
    main()
