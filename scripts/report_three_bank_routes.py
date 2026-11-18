"""Compare a three-bank experiment with V4 at the same seed and size."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from report_route_candidate import measures, route_summary, run_summary, validation_gaps
from synthetic_generator import CUT, sql_literal


def three_bank_measures(con, evidence):
    result = measures(evidence)
    totals = con.execute(f"""SELECT count(*),count(*) FILTER(WHERE cur<>first_home),
        count(*) FILTER(WHERE cur<>first_home AND list_contains(node_home,cur)),
        count(*) FILTER(WHERE cur<>first_home AND node_home[2]=cur)
        FROM route_currencies WHERE es>={CUT} AND len(nodes)=3""").fetchone()
    three = next(row for row in evidence['duration_july'] if row['participants']==3)
    two = next(row for row in evidence['duration_july'] if row['participants']==2)
    assert totals[0]==three['payments']
    result.update(three_bank_foreign_pct=100*totals[1]/totals[0],
                  three_bank_foreign_match_pct=100*totals[2]/totals[1],
                  three_bank_foreign_middle_match_pct=100*totals[3]/totals[1],
                  three_bank_repeat_pct=100*three['repeat_bank_payments']/totals[0],
                  three_bank_duration_median=three['median_seconds'],three_bank_duration_p90=three['p90_seconds'],
                  two_bank_duration_median=two['median_seconds'])
    return result,dict(zip(('payments','foreign_payments','matching_currency','matching_middle_currency'),totals))


def compare(source, baseline, candidate, gap_rows, hard_pass):
    rows={name: {'source':target,'v4':baseline[name],'candidate':candidate[name],
                 'gap_change':abs(candidate[name]-target)-abs(baseline[name]-target)}
          for name,target in source.items()}
    def change(metric):
        return rows[metric]['gap_change']
    gates={
        'all_structural_checks':hard_pass,
        'three_bank_median_gap_improves_20_seconds':change('three_bank_duration_median')<=-20,
        'three_bank_currency_gap_improves_8pp':change('three_bank_foreign_match_pct')<=-8,
        'three_bank_p90_gap_increases_by_at_most_30_seconds':change('three_bank_duration_p90')<=30,
        'median_gaps_outside_target_protected':change('two_bank_duration_median')<=1 and change('median_duration_seconds')<=2,
        'overall_currency_match_gap_does_not_widen':change('foreign_with_visible_currency_match_pct')<=0,
        'hub_and_repeat_gaps_increase_by_at_most_half_pp':all(change(name)<=.5 for name in
            ['hub_share_of_middle_steps_pct','repeat_bank_payments_pct','three_bank_repeat_pct']),
        'existing_distribution_gaps_increase_by_at_most_half_pp':all(row['within_guardrail'] for row in gap_rows),
    }
    return rows,gates


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for argument in ('work','baseline','candidate','baseline-validation','candidate-validation','output'):
        parser.add_argument('--'+argument,type=Path,required=True)
    args=parser.parse_args()
    source_identity=json.loads((args.work/'source_identity.json').read_text())
    manifests=[json.loads((directory/'run_manifest.json').read_text()) for directory in (args.baseline,args.candidate)]
    reports=[json.loads((directory/'validation.json').read_text()) for directory in
             (args.baseline_validation,args.candidate_validation)]
    before,after=manifests
    for name in ('rows','seed','chunk_size','packages','calibration_source_sha256'):
        if before[name]!=after[name]:
            raise ValueError(f'Runs differ in {name}')
    if not (before['model_version']==4 and after['model_version']==5 and
            before['calibration_source_sha256']==source_identity['sha256'] and
            before['model_sha256']==after['model_summary']['three_bank_parent_sha256']):
        raise ValueError('Runs do not share the stated source and frozen parent')
    for report,manifest in zip(reports,manifests):
        if any(report[name]!=manifest[name] for name in ('rows','seed','model_sha256')):
            raise ValueError('Validation report is not from the stated run')
    with TemporaryDirectory(prefix='datathon-three-bank-report-') as spill:
        with duckdb.connect(config={'memory_limit':'3GB','threads':4,'temp_directory':spill}) as con:
            con.execute(f"ATTACH {sql_literal(args.work/'source_profiles.duckdb')} AS source (READ_ONLY)")
            source,source_cohort=three_bank_measures(con,route_summary(con,'source.pay',fit_home=True))
            baseline,baseline_cohort=three_bank_measures(con,run_summary(con,args.baseline,accounts=False))
            candidate,candidate_cohort=three_bank_measures(con,run_summary(con,args.candidate,accounts=False))
    gaps=[{'period':row['period'],'feature':row['feature'],'v4_gap_pp':row['v3_gap_pp'],
           'candidate_gap_pp':row['v4_gap_pp'],'change_pp':row['change_pp'],'within_guardrail':row['within_guardrail']}
          for row in validation_gaps(*reports)]
    paired,gates=compare(source,baseline,candidate,gaps,reports[1]['all_hard_checks_passed'])
    summary={'source_identity':source_identity,'rows':after['rows'],'seed':after['seed'],
             'v4_model_sha256':before['model_sha256'],'candidate_model_sha256':after['model_sha256'],
             'fit':after['model_summary']['three_bank_fit'],'joint_currency':after['model_summary']['three_bank_joint_currency'],
             'known_delays_only':after['model_summary'].get('three_bank_known_delays_only',False),
             'candidate_run':{key:after[key] for key in ('generator_sha256','three_bank_code_sha256','packages','seconds','chunk_size')},
             'three_bank_july_cohorts':dict(source=source_cohort,v4=baseline_cohort,candidate=candidate_cohort),
             'candidate_structural_checks':reports[1]['hard_checks'],'metrics':paired,'distribution_gaps':gaps,
             'gates':gates,'all_gates_passed':all(gates.values())}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'rows':after['rows'],'seed':after['seed'],'gates':gates},indent=2))


if __name__=='__main__':
    main()
