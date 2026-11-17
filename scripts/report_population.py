"""Aggregate actor and calendar diagnostics; no payment rows are published."""
import argparse
import json
from pathlib import Path
import sys

import duckdb
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from synthetic_generator import generated_files


def scenarios(work,generated,output):
    files,_=generated_files(generated);output.mkdir(parents=True,exist_ok=True)
    c=duckdb.connect(str(work/'source_profiles.duckdb'),read_only=True)
    c.execute("SET memory_limit='2GB'");c.execute('SET threads=4');c.register('fresh',c.read_parquet(files))
    parts=[]
    for population,table,label,route,sbank,rbank,sb,rb,pc,ttype,conv in [
        ('source','pay','label','route','ob','bb','sb','rb','pc','ttype','conv'),
        ('generated','fresh','ANOMALY_TYPE','BIC8_PATH','ORDERING_BIC8','BENEFICIARY_BIC8',"ORDERING_TYPE='B'","BENEFICIARY_TYPE='B'",'PARTICIPANT_COUNT','TRANSACTION_TYPE_CODE','CURRENCY_CONVERSION_COUNT')]:
        frame=c.execute(f"""SELECT {label} AS label,count(*) AS records,
            100*avg(({sb})::INTEGER) AS business_sender_percent,100*avg(({rb})::INTEGER) AS business_receiver_percent,
            100*avg(({sbank}<>split_part({route},';',1))::INTEGER) AS sender_bank_not_first_percent,
            100*avg(({rbank}<>right({route},8))::INTEGER) AS receiver_bank_not_last_percent,
            100*avg(({ttype}='Covered')::INTEGER) FILTER(WHERE {pc}>=3) AS Covered_among_3plus_percent,
            100*avg(({conv}=0)::INTEGER) AS zero_conversion_percent
            FROM {table} GROUP BY {label} ORDER BY {label}""").df()
        frame['population']=population;parts.append(frame)
    pd.concat(parts,ignore_index=True).to_csv(output/'scenario_profiles.csv',index=False)
    c.close()


def diagnose(work,generated,output):
    files,manifest=generated_files(generated)
    output.mkdir(parents=True,exist_ok=True)
    c=duckdb.connect(str(work/'source_profiles.duckdb'),read_only=True)
    c.execute("SET memory_limit='3GB'");c.execute('SET threads=4')
    c.register('fresh',c.read_parquet(files))
    c.execute(f"SET temp_directory='{str(output/'population_spill').replace(chr(39),chr(39)*2)}'")
    actors=[]
    for population,table,time,fields in [('source','pay','es',[('sender','sacct','racct','ob'),('receiver','racct','sacct','bb')]),
             ('generated','fresh','EPOCH_SECONDS',[('sender','ORDERING_ACCOUNT','BENEFICIARY_ACCOUNT','ORDERING_BIC8'),('receiver','BENEFICIARY_ACCOUNT','ORDERING_ACCOUNT','BENEFICIARY_BIC8')])]:
        for role,account,other,bank in fields:
            c.execute(f"""CREATE OR REPLACE TEMP TABLE actor AS SELECT {account} AS id,count(*) AS n,
                count(DISTINCT {other}) AS degree,count(DISTINCT {bank}) AS banks,
                (max({time})-min({time}))/86400. AS span,min({time}) AS first_observed FROM {table} GROUP BY 1""")
            values=c.execute("""SELECT count(*),sum(n),sum(n=1),sum(n) FILTER(WHERE n>1),max(n),
                quantile_cont(n,[.5,.9,.99]),quantile_cont(degree,[.5,.9,.99]),
                quantile_cont(span,[.5,.9,.99]),sum(banks>1),sum(first_observed>=1688169600) FROM actor""").fetchone()
            top=c.execute('SELECT sum(n) FROM (SELECT n FROM actor ORDER BY n DESC LIMIT 10)').fetchone()[0]
            actors.append(dict(population=population,role=role,entities=values[0],payments=values[1],singletons=values[2],
                repeated_payment_share=values[3]/values[1],largest_count=values[4],activity_quantiles=values[5],
                counterparty_quantiles=values[6],observed_span_days_quantiles=values[7],multi_bank_accounts=values[8],
                first_observed_in_july=values[9],top_10_payment_share=top/values[1]))
    days=[]
    for pop,table,time in [('source','pay','es'),('generated','fresh','EPOCH_SECONDS')]:
        d=c.execute(f'SELECT floor({time}/86400)::INTEGER AS day,count(*) AS records FROM {table} GROUP BY day ORDER BY day').df()
        d['population']=pop;days.append(d)
    daily=pd.concat(days,ignore_index=True)
    daily['month']=pd.to_datetime(daily.day*86400,unit='s',utc=True).dt.strftime('%Y-%m')
    monthly=daily.groupby(['population','month'],as_index=False).records.sum()
    monthly['share']=monthly.records/monthly.groupby('population').records.transform('sum')
    weekly=daily.assign(week=(daily.day+3)//7).groupby(['population','week'],as_index=False).agg(records=('records','sum'),days=('day','size'))
    result={'seed':manifest['seed'],'rows':manifest['rows'],'actors':actors,
        'monthly':monthly.to_dict('records'),'weekly':weekly.to_dict('records'),
        'interpretation':'Same-size populations required for account counts; spans and first observations are observation-window statistics, not lifetimes or births.'}
    output.mkdir(parents=True,exist_ok=True)
    (output/'population_diagnostics.json').write_text(json.dumps(result,indent=2)+'\n')
    daily.to_csv(output/'daily_counts.csv',index=False)
    c.close();print(output/'population_diagnostics.json')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ['work','generated','output']:p.add_argument('--'+flag,type=Path,required=True)
    p.add_argument('--scenario-only',action='store_true')
    a=p.parse_args()
    if a.scenario_only:scenarios(a.work,a.generated,a.output)
    else:diagnose(a.work,a.generated,a.output);scenarios(a.work,a.generated,a.output)
