"""Compare July country/type errors with a simple earlier-source median on identical groups."""
import argparse
import json
from pathlib import Path
import sys

import duckdb
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np

from synthetic_generator import CUT, generated_files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('work','baseline-validation','candidate-validation','candidate-run','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    parent,candidate=[pd.read_csv(p/'country_type_amount_medians.csv') for p in (args.baseline_validation,args.candidate_validation)]
    files,run=generated_files(args.candidate_run)
    check=json.loads((args.candidate_validation/'validation.json').read_text())
    if any(run[k]!=check[k] for k in ('model_sha256','seed','rows')):
        raise ValueError('Mismatched simulation and validation')
    with duckdb.connect(str(args.work/'source_profiles.duckdb'),read_only=True) as con:
        past=con.execute("SELECT sc,sb,rb,count(*) AS n_earlier,median(amt) AS median_earlier FROM train WHERE label='' GROUP BY 1,2,3").df()
        con.register('g',con.read_parquet(files))
        folds=[]
        for table,sc,sb,rb,amt,ts,lb in [('pay','sc','sb','rb','amt','es','label'),
                ('g','substr(ORDERING_BIC8,5,2)',"ORDERING_TYPE='B'","BENEFICIARY_TYPE='B'",'USD_AMOUNT','EPOCH_SECONDS','ANOMALY_TYPE')]:
            folds.append(con.execute(f"""SELECT {sc} AS sc,{sb} AS sb,{rb} AS rb,{ts}>=1685577600 AS june,
                median({amt}) AS med,count(*) AS n FROM {table} WHERE {lb}='' AND {ts}<? GROUP BY 1,2,3,4""",[CUT]).df())
    keys=['sc','sb','rb']
    earlier_periods=folds[0].merge(folds[1],on=keys+['june'],suffixes=('_source','_generated'))
    earlier_periods=earlier_periods[(earlier_periods.n_source>=300)&(earlier_periods.n_generated>=300)]
    paired=earlier_periods[earlier_periods.june].merge(earlier_periods[~earlier_periods.june],on=keys,suffixes=('_june','_may'))
    before=paired.med_generated_june/paired.med_source_june
    after=before*paired.med_source_may/paired.med_generated_may
    control={'groups':len(paired),'parent_within_25pct':int(before.between(.75,1.25).sum()),
             'extra_may_ratio_within_25pct':int(after.between(.75,1.25).sum()),
             'parent_median_abs_log_error':float(np.median(abs(np.log(before)))),
             'extra_ratio_median_abs_log_error':float(np.median(abs(np.log(after)))),
             'scope':'June evaluated with or without a further multiplier estimated before June. Parent parameters include June.'}
    d=candidate[candidate.eligible].merge(parent[parent.eligible],on=keys,suffixes=('_v7','_v6')).merge(past,on=keys)
    d=d[d.n_earlier>=300]
    v7=d.generated_to_source_median_v7.between(.75,1.25)
    v6=d.generated_to_source_median_v6.between(.75,1.25)
    earlier=(d.median_earlier/d.median_source_v7).between(.75,1.25)
    out={'extra_scale_control':control,'model_sha256':run['model_sha256'],'source':json.loads((args.work/'source_identity.json').read_text()),'cohorts':len(d),'v6_within_25pct':int(v6.sum()),
        'v7_within_25pct':int(v7.sum()),'earlier_source_median_within_25pct':int(earlier.sum()),
        'v7_failures_also_missed_by_earlier_source':int((~v7 & ~earlier).sum()),
        'v7_failures_where_earlier_source_passed':int((~v7 & earlier).sum()),'v7_only_passes':int((v7 & ~v6).sum()),
        'v6_only_passes':int((~v7 & v6).sum()),'scope':'Unlabelled July country and both party types with at least 300 records in the earlier source and both July comparisons.'}
    args.output.write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    main()

