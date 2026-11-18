"""Measure party layout rates and protect all non-text columns on matched populations."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from synthetic_generator import CUT, generated_files, sql_literal


def layout_rates(con,table):
    query=f"""WITH p AS (SELECT unnest([0,1]) AS role,unnest([ORDERING_DETAILS,BENEFICIARY_DETAILS]) AS detail,
                unnest([ORDERING_TOKENS,BENEFICIARY_TOKENS]) AS tokens FROM {table} WHERE EPOCH_SECONDS>={CUT})
        SELECT role,count(*),sum(contains(detail,chr(10)||'1/')::INT),
        sum((list_max(list_transform(string_split(detail,chr(10)),s->length(s)))>35)::INT),
        sum(contains(tokens,'<iban:')::INT) FROM p GROUP BY 1 ORDER BY 1"""
    return {('sender','receiver')[r]:{'rows':n,'structured':s,'overlong':l,'iban_tokens':i,
            'structured_pct':100*s/n,'overlong_pct':100*l/n,'iban_pct':100*i/n} for r,n,s,l,i in con.execute(query).fetchall()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--parent',type=Path,action='append',required=True)
    parser.add_argument('--candidate',type=Path,action='append',required=True)
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    identity=json.loads((a.work/'source_identity.json').read_text())
    results=[]
    with TemporaryDirectory() as tmp,duckdb.connect(config={'threads':4,'memory_limit':'2GB','temp_directory':tmp}) as con:
        source=layout_rates(con,'read_csv('+sql_literal(a.work/'official_source.csv')+')')
        for parent,candidate in zip(a.parent,a.candidate,strict=True):
            earlier,x=generated_files(parent)
            newer,y=generated_files(candidate)
            if (any(x[k]!=y[k] for k in ('rows','seed','schema','chunk_size','window_total_supplied','calibration_source_sha256'))
                or y['model_summary']['city_layout_fit']['parent_sha256']!=x['model_sha256']
                or y['calibration_source_sha256']!=identity['sha256'] or [p['rows'] for p in x['parts']]!=[p['rows'] for p in y['parts']]):
                raise ValueError('Mismatched party-layout benchmark')
            con.register('parent_run',con.read_parquet(earlier))
            con.register('candidate_run',con.read_parquet(newer))
            layouts={k:layout_rates(con,t) for k,t in [('parent','parent_run'),('candidate','candidate_run')]}
            differences=[0,0]
            for left,right in zip(earlier,newer,strict=True):
                p,q=[f"SELECT * EXCLUDE(ORDERING_DETAILS,ORDERING_TOKENS,BENEFICIARY_DETAILS,BENEFICIARY_TOKENS) FROM read_parquet({sql_literal(f)})" for f in (left,right)]
                d=con.execute(f"SELECT (SELECT count(*) FROM ({p} EXCEPT ALL {q})),(SELECT count(*) FROM ({q} EXCEPT ALL {p}))").fetchone()
                differences=[n+k for n,k in zip(differences,d)]
            results.append({'seed':y['seed'],'rows':y['rows'],'parent_sha256':x['model_sha256'],'model_sha256':y['model_sha256'],
                            'nontext_differences':differences,'layouts':layouts})
    a.output.write_text(json.dumps({'source':identity,'july_source_layouts':source,'comparisons':results},indent=2)+'\n')


if __name__=='__main__':
    main()

