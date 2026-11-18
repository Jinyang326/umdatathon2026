"""Compare V6 against its frozen V5 currency baseline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from route_refinements import prepare_routes
from scripts.report_route_candidate import validation_gaps
from synthetic_generator import CUT, generated_files, sql_literal


def currency_cohorts(con):
    rows=con.execute(f"""SELECT least(len(nodes),4) AS banks, count(*) AS payments,
        count(first_home) AS mapped_first, count(*) FILTER(WHERE cur<>first_home) AS foreign_payments,
        count(*) FILTER(WHERE cur<>first_home AND list_contains(node_home,cur)) AS matching
        FROM route_currencies WHERE es>={CUT} GROUP BY 1 ORDER BY 1""").fetchall()
    fields=('visible_banks','payments','mapped_first','foreign_payments','matching_currency')
    return [dict(zip(fields,row)) for row in rows]


def measures(cohorts):
    direct=next(row for row in cohorts if row['visible_banks']==2)
    totals={key:sum(row[key] for row in cohorts) for key in ('mapped_first','foreign_payments','matching_currency')}
    result={}
    for prefix,row in [('two_bank',direct),('all',totals)]:
        result[prefix+'_foreign_pct']=100*row['foreign_payments']/row['mapped_first']
        result[prefix+'_currency_match_pct']=100*row['matching_currency']/row['foreign_payments']
    return result


def protected_row_differences(con, baseline_files, candidate_files):
    if len(baseline_files)!=len(candidate_files):
        raise ValueError('Protected row comparison requires identical chunk boundaries')
    differences=[0,0]
    protected="""SELECT * REPLACE (
        CASE WHEN PARTICIPANT_COUNT=2 AND ANOMALY_TYPE='' THEN NULL ELSE CURRENCY_CODE END AS CURRENCY_CODE,
        CASE WHEN PARTICIPANT_COUNT=2 AND ANOMALY_TYPE='' THEN NULL ELSE USD_AMOUNT END AS USD_AMOUNT
        ) FROM read_parquet({path})"""
    for before,after in zip(baseline_files,candidate_files):
        left=protected.format(path=sql_literal(before))
        right=protected.format(path=sql_literal(after))
        counts=con.execute(f"""SELECT (SELECT count(*) FROM ({left} EXCEPT ALL {right})),
                                   (SELECT count(*) FROM ({right} EXCEPT ALL {left}))""").fetchone()
        differences=[total+delta for total,delta in zip(differences,counts)]
    return differences


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('work','baseline','candidate','baseline-validation','candidate-validation','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args=parser.parse_args()
    source_identity=json.loads((args.work/'source_identity.json').read_text())
    baseline_files,before=generated_files(args.baseline)
    candidate_files,after=generated_files(args.candidate)
    for name in ('rows','seed','chunk_size','packages','calibration_source_sha256','schema'):
        if before[name]!=after[name]:
            raise ValueError(f'Runs differ in {name}')
    if [part['rows'] for part in before['parts']]!=[part['rows'] for part in after['parts']]:
        raise ValueError('Runs differ in chunk boundaries')
    if not (before['model_version']==5 and after['model_version']==6 and
            before['calibration_source_sha256']==source_identity['sha256'] and
            before['model_sha256']==after['model_summary']['two_bank_currency_parent_sha256']):
        raise ValueError('Runs do not share the stated source and frozen parent')
    reports=[json.loads((directory/'validation.json').read_text()) for directory in
             (args.baseline_validation,args.candidate_validation)]
    for report,manifest in zip(reports,[before,after]):
        if any(report[key]!=manifest[key] for key in ('rows','seed','model_sha256')):
            raise ValueError('Validation report is not from the stated run')
    with TemporaryDirectory(prefix='datathon-two-bank-report-') as spill:
        with duckdb.connect(config={'threads':4,'memory_limit':'2GB','temp_directory':spill}) as con:
            con.execute(f"ATTACH {sql_literal(args.work/'source_profiles.duckdb')} AS source (READ_ONLY)")
            prepare_routes(con,'source.pay')
            cohorts={'source':currency_cohorts(con)}
            for name,files in [('v5',baseline_files),('v6',candidate_files)]:
                con.register('currency_records',con.read_parquet(files))
                con.execute("""CREATE OR REPLACE TEMP VIEW currency_projection AS SELECT
                    EPOCH_SECONDS AS es, BIC8_PATH AS route, CURRENCY_CODE AS cur,
                    ANOMALY_TYPE AS label FROM currency_records""")
                prepare_routes(con,'currency_projection',fit_home=False)
                cohorts[name]=currency_cohorts(con)
            differences=protected_row_differences(con,baseline_files,candidate_files)
    rates={name:measures(rows) for name,rows in cohorts.items()}
    metrics={}
    for key,original in rates['source'].items():
        legacy,refined=rates['v5'][key],rates['v6'][key]
        metrics[key]={'source':original,'v5':legacy,'v6':refined,
                      'gap_change':abs(refined-original)-abs(legacy-original)}
    gaps=[{'period':row['period'],'feature':row['feature'],'v5_gap_pp':row['v3_gap_pp'],
           'v6_gap_pp':row['v4_gap_pp'],'change_pp':row['change_pp'],'within_guardrail':row['within_guardrail']}
          for row in validation_gaps(*reports)]
    gates={'all_structural_checks':reports[1]['all_hard_checks_passed'],
           'protected_rows_identical':differences==[0,0],
           'two_bank_match_gap_improves_15pp':metrics['two_bank_currency_match_pct']['gap_change']<=-15,
           'all_route_match_gap_improves_8pp':metrics['all_currency_match_pct']['gap_change']<=-8,
           'foreign_incidence_gaps_increase_by_at_most_0_2pp':all(metrics[key]['gap_change']<=.2 for key in
                ['two_bank_foreign_pct','all_foreign_pct']),
           'existing_distribution_gaps_increase_by_at_most_half_pp':all(row['within_guardrail'] for row in gaps)}
    output={'source_identity':source_identity,'rows':after['rows'],'seed':after['seed'],
            'v5_model_sha256':before['model_sha256'],'v6_model_sha256':after['model_sha256'],
            'fit':after['model_summary']['two_bank_currency_fit'],
            'candidate_run':{key:after[key] for key in ('generator_sha256','two_bank_currency_code_sha256','packages','seconds','chunk_size')},
            'protected_row_differences':differences,'july_cohorts':cohorts,'metrics':metrics,'distribution_gaps':gaps,
            'candidate_structural_checks':reports[1]['hard_checks'],'gates':gates,'all_gates_passed':all(gates.values())}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'seed':after['seed'],'rows':after['rows'],'gates':gates},indent=2))


if __name__=='__main__':
    main()
