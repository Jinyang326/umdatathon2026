"""Compare scam sender histories and the existing release gates on matched V8/V9 runs."""
import argparse
import json
from pathlib import Path
import sys

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.report_payment_fidelity import projection
from scripts.report_route_candidate import validation_gaps
from synthetic_generator import COLUMNS, CUT, generated_files, sql_literal
from scam_senders import LABELS


def sender_history(con, table):
    rows = con.execute(f"""
        WITH first_blank AS (SELECT sacct,min(es) AS first_es FROM {table} WHERE label='' GROUP BY 1),
        events AS (SELECT es>=? AS july,label,sacct,min(es) AS event_es,count(*) AS payments
                   FROM {table} WHERE label IN ('CEO_SCAM','ROMANCE_SCAM','ACCOUNT_REPLACEMENT_SCAM') GROUP BY 1,2,3)
        SELECT july,label,count(*) AS accounts,count_if(first_es<event_es) AS prior,sum(payments) AS payments
        FROM events LEFT JOIN first_blank USING(sacct) GROUP BY 1,2 ORDER BY 1,2""", [CUT]).fetchall()
    return {period: {lab: {'accounts': n, 'prior': int(hit or 0), 'payments': pay, 'percent': 100*(hit or 0)/n}
                     for july, lab, n, hit, pay in rows if july == flag}
            for flag, period in [(False, 'before_july'), (True, 'july')]}


def protected_changes(con, before, after):
    # Compare multisets within each part. Null out only the three sender identity fields
    # on the two targeted labels. Hash for compact counting; report this as a hash check.
    allowed = {'ORDERING_ACCOUNT','ORDERING_DETAILS','ORDERING_TOKENS'}
    fields = ','.join(f"CASE WHEN ANOMALY_TYPE IN ('CEO_SCAM','ROMANCE_SCAM') THEN NULL ELSE {c} END"
                      if c in allowed else c for c in COLUMNS)
    missing, extra = 0, 0
    for a, b in zip(before, after, strict=True):
        x, y = [f'SELECT hash({fields}) AS digest FROM read_parquet({sql_literal(path)})' for path in (a,b)]
        lo, hi = con.execute(f"""WITH x AS ({x}), y AS ({y})
            SELECT (SELECT count(*) FROM (FROM x EXCEPT ALL FROM y)),
                   (SELECT count(*) FROM (FROM y EXCEPT ALL FROM x))""").fetchone()
        missing += lo
        extra += hi
    return [missing, extra]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('work','baseline','candidate','baseline-validation','candidate-validation','output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    old_files, old = generated_files(a.baseline)
    new_files, new = generated_files(a.candidate)
    fit = new['model_summary']['v9_fit']
    source = json.loads((a.work/'source_identity.json').read_text())
    for key in ('rows','seed','chunk_size','packages','schema','calibration_source_sha256','window_total_supplied'):
        if old[key] != new[key]:
            raise ValueError(f'Mismatched {key}')
    if (old['model_version'],new['model_version']) != (8,9) or old['model_sha256'] != fit['parent_sha256'] or source['sha256'] != new['calibration_source_sha256']:
        raise ValueError('Incompatible source or parent')
    checks = [json.loads((v/'validation.json').read_text()) for v in (a.baseline_validation,a.candidate_validation)]
    for run, report in zip((old,new),checks):
        if any(run[k] != report[k] for k in ('rows','seed','model_sha256')):
            raise ValueError('Validation belongs to another run')
    with duckdb.connect(config={'threads':4,'memory_limit':'2GB'}) as con:
        con.execute(f"ATTACH {sql_literal(a.work/'source_profiles.duckdb')} AS src (READ_ONLY)")
        projection(con,old_files,'v8')
        projection(con,new_files,'v9')
        hist = {k:sender_history(con,t) for k,t in [('source','src.pay'),('v8','v8'),('v9','v9')]}
        differences = protected_changes(con,old_files,new_files)
    gaps = [{'feature':r['feature'],'period':r['period'],'v8_pp':r['v3_gap_pp'],'v9_pp':r['v4_gap_pp'],
             'change_pp':r['change_pp']} for r in validation_gaps(*checks)]
    gates = {'26_structural':len(checks[1]['hard_checks'])==26 and checks[1]['all_hard_checks_passed'],
             '44_distributions':len(gaps)==44 and max(r['change_pp'] for r in gaps)<=.5,
             'protected_row_hashes':differences==[0,0],
             'targeted_history_closer': all(abs(hist['v9'][period][lab]['percent']-hist['source'][period][lab]['percent'])
                                          < abs(hist['v8'][period][lab]['percent']-hist['source'][period][lab]['percent'])
                                          for lab in LABELS for period in ('before_july','july')),
             'replacement_history_preserved': all(hist['v8'][k]['ACCOUNT_REPLACEMENT_SCAM']==hist['v9'][k]['ACCOUNT_REPLACEMENT_SCAM'] for k in hist['v8'])}
    summary = dict(seed=new['seed'], rows=new['rows'], source_sha256=source['sha256'], model_sha256=new['model_sha256'],
                   fit=fit,history=hist,gates=gates,protected_hash_differences=differences,
                   structural_checks=checks[1]['hard_checks'],distribution_gaps=gaps)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(gates)


if __name__ == '__main__':
    main()
