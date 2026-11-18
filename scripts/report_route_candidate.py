"""Compare scoped route evidence and the V4 gates on matched saved runs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from route_refinements import account_evidence, prepare_routes, route_evidence
from synthetic_generator import CUT, generated_files, sql_literal


GUARDRAIL_PP = 0.5
CURRENCY_GAIN_PP = 5.0
HUB_GAIN_PP = 0.5


def route_summary(con, table, *, fit_home):
    prepare_routes(con, table, fit_home=fit_home)
    evidence = route_evidence(con)
    duration = con.execute(f"""SELECT pc, count(*) AS n, median(dur),quantile_cont(dur,.9),
        count(*) FILTER (WHERE len(list_distinct(nodes))<>len(nodes))
        FROM (SELECT *,string_split(replace(route,';...',''),';') AS nodes FROM {table}
        WHERE es>={CUT} AND label='') GROUP BY GROUPING SETS ((pc), ()) ORDER BY pc NULLS FIRST""").fetchall()
    evidence['duration_july'] = [dict(zip(('participants','payments','median_seconds','p90_seconds','repeat_bank_payments'), row)) for row in duration]
    return evidence


def run_summary(con, folder, *, accounts=True):
    files, manifest = generated_files(folder)
    con.register('run_records', con.read_parquet(files))
    con.execute("""CREATE OR REPLACE TEMP VIEW candidate_projection AS SELECT
        EPOCH_SECONDS AS es, BIC8_PATH AS route, CURRENCY_CODE AS cur, ANOMALY_TYPE AS label,
        PARTICIPANT_COUNT AS pc,TOTAL_DURATION AS dur FROM run_records""")
    out = route_summary(con, 'candidate_projection', fit_home=False)
    if accounts:
        out['accounts'] = account_evidence(con, 'run_records', generated=True)
    out['run'] = {key: manifest.get(key) for key in ('model_version','model_sha256','seed','rows','chunk_size','calibration_source_sha256')}
    return out


def measures(evidence):
    curr = next(row for row in evidence['currency'] if row['period']=='july')
    hub = next(row for row in evidence['hub'] if row['period']=='july' and row['position']=='middle')
    dur = evidence['duration_july'][0]
    return {
        'foreign_share_pct': 100*curr['foreign_payments']/curr['mapped_first'],
        'foreign_with_visible_currency_match_pct': 100*curr['foreign_match']/curr['foreign_payments'],
        'foreign_second_bank_currency_match_pct': 100*curr['foreign_match_second']/curr['foreign_payments'],
        'foreign_first_hop_crosses_home_zone_pct': 100*curr['foreign_cross_first_step']/curr['foreign_mapped_second'],
        'hub_share_of_middle_steps_pct': 100*hub['hub_steps']/hub['steps'],
        'repeat_bank_payments_pct': 100*dur['repeat_bank_payments']/dur['payments'],
        'median_duration_seconds': dur['median_seconds'],
        'p90_duration_seconds': dur['p90_seconds'],
    }


def validation_gaps(baseline, candidate):
    def index(report):
        return {(row['period'],row['feature']):row['percentage_points'] for row in report['fidelity_metrics']}
    before, after = index(baseline), index(candidate)
    if before.keys()!=after.keys():
        raise ValueError('Validation comparisons require the same diagnostic inventory')
    return [{'period':period,'feature':feature,'v3_gap_pp':value,'v4_gap_pp':after[period,feature],
             'change_pp':after[period,feature]-value,'within_guardrail':after[period,feature]-value<=GUARDRAIL_PP}
            for (period,feature),value in before.items()]


def compare(source, baseline, candidate, gaps, hard):
    original, before, after = map(measures,(source,baseline,candidate))
    rows = {key: dict(source=value,v3=before[key],v4=after[key],
                      absolute_gap_change=abs(after[key]-value)-abs(before[key]-value)) for key,value in original.items()}
    return rows, {
        'all_structural_checks_passed': hard,
        'currency_match_gain_at_least_5pp': rows['foreign_with_visible_currency_match_pct']['absolute_gap_change']<=-CURRENCY_GAIN_PP,
        'middle_hub_gain_at_least_0_5pp': rows['hub_share_of_middle_steps_pct']['absolute_gap_change']<=-HUB_GAIN_PP,
        'first_hop_cross_gap_not_worse_by_0_5pp': rows['foreign_first_hop_crosses_home_zone_pct']['absolute_gap_change']<=GUARDRAIL_PP,
        'second_bank_match_gap_not_worse_by_0_5pp': rows['foreign_second_bank_currency_match_pct']['absolute_gap_change']<=GUARDRAIL_PP,
        'loop_gap_not_worse_by_0_5pp': rows['repeat_bank_payments_pct']['absolute_gap_change']<=GUARDRAIL_PP,
        'duration_median_gap_not_worse': rows['median_duration_seconds']['absolute_gap_change']<=0,
        'duration_p90_gap_not_worse': rows['p90_duration_seconds']['absolute_gap_change']<=0,
        'existing_distribution_gaps_within_0_5pp': all(row['within_guardrail'] for row in gaps),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('work','baseline','candidate','output'):
        parser.add_argument('--'+argument, type=Path, required=True)
    parser.add_argument('--seed', type=int, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source_identity=json.loads((args.work/'source_identity.json').read_text())
    with TemporaryDirectory(prefix='datathon-route-spill-') as spill:
        with duckdb.connect(config={'memory_limit':'3GB','threads':4,'temp_directory':spill}) as con:
            con.execute(f"ATTACH {sql_literal(args.work/'source_profiles.duckdb')} AS source (READ_ONLY)")
            original = route_summary(con, 'source.pay', fit_home=True)
            baseline, candidate = [run_summary(con, path/f'run-{args.seed}') for path in (args.baseline,args.candidate)]
    for key in ('seed','rows','chunk_size','calibration_source_sha256'):
        if baseline['run'][key]!=candidate['run'][key]:
            raise ValueError(f'Unmatched runs: {key}')
    if baseline['run']['calibration_source_sha256']!=source_identity['sha256']:
        raise ValueError('Run calibration hash differs from source cache')
    reports = [json.loads((path/f'validation-{args.seed}'/'validation.json').read_text()) for path in (args.baseline,args.candidate)]
    for report, evidence in zip(reports,(baseline,candidate)):
        if report['model_sha256']!=evidence['run']['model_sha256'] or report['rows']!=evidence['run']['rows'] or report['seed']!=args.seed:
            raise ValueError('Validation report does not match run')
    gaps = validation_gaps(*reports)
    rows, gates = compare(original, baseline, candidate, gaps, reports[1]['all_hard_checks_passed'])
    args.output.write_text(json.dumps({'source':source_identity,'metrics':rows,'gates':gates,'all_gates_passed':all(gates.values()),
        'existing_validation_gaps':gaps,'source_routes':original,'v3':baseline,'v4':candidate},indent=2,allow_nan=False)+'\n')
    print(json.dumps({'seed':args.seed,'metrics':rows,'gates':gates},indent=2))


if __name__=='__main__':
    main()
