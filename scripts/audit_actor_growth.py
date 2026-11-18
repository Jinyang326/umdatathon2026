"""Equal-exposure occupancy comparison of the source and a frozen simulation before July."""
import argparse
import json
from pathlib import Path
import sys

import duckdb
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from synthetic_generator import CUT, generated_files


def thin_histogram(hist,probability):
    """Expected occupancy and singletons after independent Bernoulli thinning."""
    sizes=np.asarray([n for n,_ in hist],dtype=float)
    entities=np.asarray([k for _,k in hist],dtype=float)
    never=(1-probability)**sizes
    singleton=sizes*probability*(1-probability)**(sizes-1)
    total=(sizes*entities).sum()*probability
    return {'rows':float(total),'distinct':float((entities*(1-never)).sum()),
            'singletons':float((entities*singleton).sum()),
            'repeat_pct':float(100*(1-(entities*singleton).sum()/total))}


def compare(con):
    result={}
    for day in (1685577600,1686873600,CUT):
        result[str(day)]={}
        for name,source_key,synthetic_key in [('receiver','racct','BENEFICIARY_ACCOUNT'),('pair','sacct,racct','ORDERING_ACCOUNT,BENEFICIARY_ACCOUNT')]:
            histories=[]
            for table,group,es,lb in [('pay',source_key,'es','label'),('fresh',synthetic_key,'EPOCH_SECONDS','ANOMALY_TYPE')]:
                histories.append(con.execute(f"""SELECT n,count(*) FROM (SELECT count(*) AS n FROM {table}
                    WHERE {es}<? AND {lb}='' GROUP BY {group}) GROUP BY n""",[day]).fetchall())
            totals=[sum(n*k for n,k in hist) for hist in histories]
            result[str(day)][name]={key:thin_histogram(hist,min(totals)/total) for key,hist,total in zip(('source','generated'),histories,totals)}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('work','generated','output'):
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    files,run=generated_files(a.generated)
    with duckdb.connect(str(a.work/'source_profiles.duckdb'),read_only=True,config={'threads':3,'memory_limit':'2GB'}) as con:
        con.register('fresh',con.read_parquet(files))
        result=compare(con)
    a.output.write_text(json.dumps({'scope':'Unlabelled, cumulative earlier windows, expected common row exposure after Bernoulli thinning.',
       'model_sha256':run['model_sha256'],'source_sha256':run['calibration_source_sha256'],'windows':result},indent=2)+'\n')


if __name__=='__main__':
    main()

