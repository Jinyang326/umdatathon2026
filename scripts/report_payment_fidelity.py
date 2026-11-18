"""Compare a fresh V7 simulation with its matched V6 parent and the official source."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_refinements import prepare_routes
from scripts.report_two_bank_currency import currency_cohorts
from scripts.report_route_candidate import validation_gaps
from synthetic_generator import CUT, generated_files, sql_literal


def profile(con,table,*,source):
    prepare_routes(con,table,fit_home=source)
    cohorts=currency_cohorts(con)
    metrics={}
    for prefix,rows in [('all',cohorts)]+[(str(row['visible_banks']),[row]) for row in cohorts]:
        total=sum(x['mapped_first'] for x in rows)
        foreign=sum(x['foreign_payments'] for x in rows)
        metrics[prefix+'_foreign_pct']=100*foreign/total if total else None
        metrics[prefix+'_match_pct']=100*sum(x['matching_currency'] for x in rows)/foreign if foreign else None
    metrics['july_share_pct']=con.execute(f"SELECT 100*avg((es>={CUT})::INT) FROM {table}").fetchone()[0]
    for role,account,bank,length in [('sender','sacct','ob','sdlen'),('receiver','racct','bb','rdlen')]:
        row=con.execute(f"""SELECT count(*),count(*) FILTER(WHERE banks>1),sum(n) FILTER(WHERE n>1)/sum(n),
            max(n),sum(n) FILTER(WHERE pos<=10)/sum(n) FROM (SELECT count(*) AS n,count(DISTINCT {bank}) AS banks,
            row_number() OVER(ORDER BY count(*) DESC) AS pos FROM {table} GROUP BY {account})""").fetchone()
        for name,value in zip(['accounts','multibank','repeated_pct','largest','top10_pct'],row):
            metrics[role+'_'+name]=float(value)*(100 if 'pct' in name else 1)
        q=con.execute(f"SELECT quantile_disc({length},[.5,.9]) FROM {table} WHERE es>={CUT}").fetchone()[0]
        metrics[role+'_text_p50'],metrics[role+'_text_p90']=q
    second=con.execute(f"""WITH edges AS (
        SELECT racct,bb,count(*) AS n,min(es) AS first_time FROM {table} GROUP BY 1,2),
        accounts AS (SELECT racct,sum(n) AS n,max(n) AS primary_count,
        list(first_time ORDER BY first_time) AS starts FROM edges GROUP BY 1)
        SELECT 100*sum(n-primary_count)/sum(n),median((starts[2]-starts[1])/86400.)
        FILTER(WHERE len(starts)>1) FROM accounts""").fetchone()
    metrics['secondary_bank_payment_pct'],metrics['days_to_second_bank_p50']=map(float,second)
    metrics['pair_repeated_pct']=con.execute(f"""SELECT 100*sum(n) FILTER(WHERE n>1)/sum(n)
        FROM (SELECT count(*) n FROM {table} GROUP BY sacct,racct)""").fetchone()[0]
    for length,med,hi in con.execute(f"""SELECT least(pc,6),median(dur),quantile_disc(dur,.9)
        FROM {table} WHERE es>={CUT} AND label='' GROUP BY 1""").fetchall():
        metrics[f'duration_{length}_p50']=med
        metrics[f'duration_{length}_p90']=hi
    for kind,med,hi,samples in con.execute(f"""WITH gaps AS (
        SELECT label,es,es-lag(es) OVER(PARTITION BY label,sacct,racct ORDER BY es) AS gap
        FROM {table} WHERE label IN ('ROMANCE_SCAM','DUPLICATE_PAYMENT'))
        SELECT label,median(gap),quantile_disc(gap,.9),count(*) FROM gaps WHERE es>={CUT}
        AND gap BETWEEN 1 AND 7200 GROUP BY 1""").fetchall():
        metrics[kind+'_gap_p50'],metrics[kind+'_gap_p90'],metrics[kind+'_gaps']=med,hi,samples
    for label,n,covered in con.execute(f"""SELECT label,count(*),count(*) FILTER(WHERE ttype='Covered') FROM {table}
        WHERE label IN ('CEO_SCAM','ROMANCE_SCAM','ACCOUNT_REPLACEMENT_SCAM') AND es>={CUT} AND pc>=3
        GROUP BY label""").fetchall():
        metrics[label+'_long_routes']=n
        metrics[label+'_covered_pct']=100*covered/n
    hits,total=con.execute(f"""WITH scam AS (SELECT es,racct FROM {table}
        WHERE label IN ('ROMANCE_SCAM','CEO_SCAM','ACCOUNT_REPLACEMENT_SCAM'))
        SELECT count(*) FILTER(WHERE racct IN(SELECT racct FROM scam WHERE es<{CUT})),count(*)
        FROM scam WHERE es>={CUT}""").fetchone()
    metrics['scam_prior_pct']=100*hits/total if total else None
    metrics['july_scam_n']=total
    label_counts=con.execute(f"SELECT label,count(*) FROM {table} GROUP BY 1").fetchall()
    daily=con.execute(f"SELECT es//86400 AS day,count(*) FROM {table} GROUP BY 1 ORDER BY 1").fetchall()
    return {'metrics':metrics,'cohorts':cohorts,'label_counts':dict(label_counts),'day_counts':dict(daily)}


def projection(con,files,table):
    con.register(table+'_files',con.read_parquet(files))
    con.execute(f"""CREATE TEMP VIEW {table} AS SELECT EPOCH_SECONDS AS es,BIC8_PATH AS route,
        ANOMALY_TYPE AS label,CURRENCY_CODE AS cur,TOTAL_DURATION AS dur,PARTICIPANT_COUNT AS pc,TRANSACTION_TYPE_CODE AS ttype,
        ORDERING_ACCOUNT AS sacct,BENEFICIARY_ACCOUNT AS racct,ORDERING_BIC8 AS ob,BENEFICIARY_BIC8 AS bb,
        length(ORDERING_DETAILS) AS sdlen,length(BENEFICIARY_DETAILS) AS rdlen FROM {table}_files""")


def protected_rows(con,before,after):
    fields='ORDERING_BIC8,BENEFICIARY_BIC8,BIC8_PATH,PARTICIPANT_COUNT,CONTINUITY_QFLAG,CURRENCY_CONVERSION_COUNT,TRANSACTION_TYPE_CODE,ORDERING_ACCOUNT,ORDERING_TYPE,BENEFICIARY_TYPE'
    counts=[0,0]
    for left,right in zip(before,after,strict=True):
        a,b=[f"SELECT {fields} FROM read_parquet({sql_literal(f)}) WHERE ANOMALY_TYPE=''" for f in (left,right)]
        row=con.execute(f"SELECT (SELECT count(*) FROM ({a} EXCEPT ALL {b})),(SELECT count(*) FROM ({b} EXCEPT ALL {a}))").fetchone()
        counts=[x+y for x,y in zip(counts,row)]
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('work','baseline','candidate','baseline-validation','candidate-validation','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    original=json.loads((args.work/'source_identity.json').read_text())
    files,before=generated_files(args.baseline)
    new,after=generated_files(args.candidate)
    for key in ('rows','seed','packages','chunk_size','schema','calibration_source_sha256'):
        if before[key]!=after[key]:
            raise ValueError(f'Mismatched runs: {key}')
    if ([x['rows'] for x in before['parts']]!=[x['rows'] for x in after['parts']] or
        (before['model_version'],after['model_version'])!=(6,7) or
        after['model_summary']['v7_fit']['parent_sha256']!=before['model_sha256'] or before['calibration_source_sha256']!=original['sha256']):
        raise ValueError('Mismatched chunking, source or model lineage')
    reports=[json.loads((p/'validation.json').read_text()) for p in (args.baseline_validation,args.candidate_validation)]
    for run,validation in zip((before,after),reports):
        if any(run[k]!=validation[k] for k in ('model_sha256','seed','rows')):
            raise ValueError('Validator and manifest differ')
    with TemporaryDirectory(prefix='v7-score-') as tmp, duckdb.connect(config={'threads':4,'memory_limit':'2GB','temp_directory':tmp}) as con:
        con.execute(f"ATTACH {sql_literal(args.work/'source_profiles.duckdb')} AS src (READ_ONLY)")
        projection(con,files,'v6')
        projection(con,new,'v7')
        profiles={key:profile(con,table,source=(key=='source')) for key,table in [('source','src.pay'),('v6','v6'),('v7','v7')]}
        # Compare conditional UTC hours on the same source-weighted country/weekday cells.
        clock={}
        for key,t in [('source','src.pay'),('v6','v6'),('v7','v7')]:
            frame=con.execute(f"""SELECT substr(ob,5,2) AS country,(es//86400+3)%7 AS weekday,
                (es//3600)%24 AS hour,count(*) AS n FROM {t} WHERE label='' AND es>={CUT} GROUP BY 1,2,3""").df()
            clock[key]=frame
        for key in ('source','v6','v7'):
            both=clock['source'].merge(clock[key],on=['country','weekday','hour'],how='outer',suffixes=('_source','_candidate')).fillna(0)
            cells=both.groupby(['country','weekday'])[['n_source','n_candidate']].transform('sum')
            ok=(cells.n_source>=300)&(cells.n_candidate>=300)
            mass=both.loc[ok,'n_source'].sum()
            err=abs(both.n_source[ok]-cells.n_source[ok]*both.n_candidate[ok]/cells.n_candidate[ok]).sum()
            profiles[key]['metrics']['clock_hour_conditional_tv_pp']=50*err/mass
            profiles[key]['metrics']['clock_eligible_source_payments']=int(mass)
        protected=protected_rows(con,files,new)
    metrics={name:{key:profile['metrics'][name] for key,profile in profiles.items()} for name in profiles['source']['metrics']
             if all(name in profile['metrics'] for profile in profiles.values())}
    source=profiles['source']
    for key,profile_data in profiles.items():
        for phase,earlier in [('historical',True),('july',False)]:
            days=[day for day in source['day_counts'] if (day<CUT//86400)==earlier]
            sizes=[sum(p['day_counts'].get(day,0) for day in days) for p in (source,profile_data)]
            metrics.setdefault(phase+'_daily_tv_pp',{})[key]=50*sum(abs(source['day_counts'][day]/sizes[0]-profile_data['day_counts'].get(day,0)/sizes[1]) for day in days)
    gaps=[{'period':x['period'],'feature':x['feature'],'v6_gap_pp':x['v3_gap_pp'],'v7_gap_pp':x['v4_gap_pp'],
           'change_pp':x['change_pp']} for x in validation_gaps(*reports)]
    for group,report in zip(('v6','v7'),reports):
        for row in report['amount_detail_checks']:
            who='source' if row['population']=='source' else group
            metrics.setdefault('one_cent_per_million',{})[who]=1e6*row['one_cent']/row['n']
        for row in report['fidelity_metrics']:
            if row['period']=='July' and row['feature'] in ('amount_cdf','duration_cdf'):
                if row['feature']=='duration_cdf':
                    metrics.setdefault('overall_duration_p50',{}).update(source=row['source_median'],**{group:row['generated_median']})
    def error(key):
        return abs(metrics[key]['v7']-metrics[key]['source'])
    gates={'integrity':reports[1]['all_hard_checks_passed'],'unchanged_ordinary_routing':protected==[0,0],
           'label_counts_preserved':profiles['v6']['label_counts']==profiles['v7']['label_counts'],
           'all_44_distribution_guardrails':len(gaps)==44 and max(x['change_pp'] for x in gaps)<=.5,
           'currency_match_targets':error('all_match_pct')<=1 and all(error(f'{n}_match_pct')<=2 for n in (2,3,4)),
           'currency_incidence_targets':all(error(f'{n}_foreign_pct')<=.5 for n in (2,3,4,'all'))}
    import pandas as pd
    medians=[pd.read_csv(p/'country_type_amount_medians.csv') for p in (args.baseline_validation,args.candidate_validation)]
    common=medians[0].merge(medians[1],on=['sc','sb','rb'],suffixes=('_v6','_v7'))
    common=common[common.eligible_v6 & common.eligible_v7]
    paired={'eligible_groups':len(common)}
    for name in ('v6','v7'):
        paired[name+'_within_25pct']=int(common['generated_to_source_median_'+name].between(.75,1.25).sum())
    result={'paired_amount_groups':paired,'variant':{k:after['model_summary'][k] for k in ('supported_fit','additive_fit','bounded_fit','identity_fit','affiliation_fit','city_layout_fit') if k in after['model_summary']},'rows':after['rows'],'seed':after['seed'],'source':original,'model_sha256':after['model_sha256'],
            'parent_sha256':before['model_sha256'],'fit':after['model_summary']['v7_fit'],
            'run':{k:after[k] for k in ('fidelity_code_sha256','generator_sha256','population_code_sha256','supported_code_sha256','additive_code_sha256','affiliation_code_sha256','city_code_sha256','affiliations_placed','affiliations_requested','packages','window_total_supplied','seconds','chunk_size') if k in after},
            'metrics':metrics,'distribution_gaps':gaps,'gates':gates,'protected_differences':protected,
            'structural_checks':reports[1]['hard_checks'],'cohorts':{k:p['cohorts'] for k,p in profiles.items()},
            'label_counts':{k:p['label_counts'] for k,p in profiles.items()},
            'amount_groups':{k:r['country_type_medians'] for k,r in zip(('v6','v7'),reports)}}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(gates,indent=2))


if __name__=='__main__':
    main()

