"""Fit the probability of drawing a scam sender from the ordinary synthetic roster."""
import hashlib
from pathlib import Path

import numpy as np

from population_refinements import sender_ids
from synthetic_generator import CUT, generated_files, mix64

LABELS = ('CEO_SCAM', 'ROMANCE_SCAM')


def fit_v9(con, model, parent_hash, calibration_run=None):
    if model.get('version') != 8 or set(model.get('v8_fit', {}).get('components', ())) != {'weeks', 'scam_routes'}:
        raise ValueError('Use the released V8 parent with weekly targets and scam routes.')
    # Count each labelled sender once per label. Weight the controls by the victim
    # cohort's bank, customer type and UTC day to account for the observation window.
    rows = con.execute("""
        WITH earlier AS (SELECT * FROM train WHERE es < ?),
        first_blank AS (SELECT sacct, min(es) AS first_es FROM earlier WHERE label='' GROUP BY sacct),
        ordinary AS (
            SELECT ob,sb,dy,avg((es > first_es)::INT) AS history
            FROM earlier JOIN first_blank USING (sacct) WHERE label='' GROUP BY ALL),
        events AS (
            SELECT DISTINCT ON (label,sacct) label,sacct,es,ob,sb,dy FROM earlier
            WHERE label IN (?,?) ORDER BY label,sacct,es,ob,sb),
        matched AS (
            SELECT label, history, coalesce(es > first_es,false)::INT AS prior
            FROM events LEFT JOIN first_blank USING (sacct) LEFT JOIN ordinary USING (ob,sb,dy))
        SELECT label,count(*),count(history),sum(prior) FILTER (WHERE history IS NOT NULL),sum(history)
        FROM matched GROUP BY label ORDER BY label""", [CUT, *LABELS]).fetchall()
    parameters = {}
    for label, total, matched, prior, expected in rows:
        if not matched or not expected:
            raise ValueError(f'No matched pre-July controls for {label}')
        parameters[label] = {'accounts': total, 'matched': matched, 'prior': prior,
                             'expected_prior': expected, 'roster_probability': min(1., prior / expected)}
    if set(parameters) != set(LABELS):
        raise ValueError('Missing scam cohort')
    fit = {'cutoff': CUT, 'parent_sha256': parent_hash, 'labels': parameters,
           'fit_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if calibration_run is not None:
        # The ordinary simulation's roster need not reproduce matched source controls.
        # Estimate its realised response using only earlier rows from the first fit.
        files, run = generated_files(calibration_run)
        trial = run['model_summary'].get('v9_fit', {})
        if (run['model_version'] != 9 or trial.get('parent_sha256') != parent_hash
                or trial.get('calibration') or run['calibration_source_sha256'] != model['source_sha256']
                or run.get('window_total_supplied') is not None
                or any(abs(trial['labels'][k]['roster_probability']-parameters[k]['roster_probability'])>1e-9 for k in LABELS)):
            raise ValueError('The response calibration needs a first-pass V9 run of this V8 parent.')
        con.register('trial_records',con.read_parquet(files))
        fit['calibration'] = {'model_sha256':run['model_sha256'],'seed':run['seed'],'rows':run['rows']}
        con.execute("CREATE TEMP VIEW trial_earlier AS SELECT ORDERING_ACCOUNT AS sacct,EPOCH_SECONDS AS es,ANOMALY_TYPE AS label FROM trial_records")
        for table, key in [('train','source_earlier'),('trial_earlier','trial_earlier')]:
            result = con.execute(f"""
                WITH a AS (SELECT sacct,min(es) AS t FROM {table} WHERE es<? AND label='' GROUP BY 1),
                events AS (SELECT label,sacct,min(es) AS t0 FROM {table} WHERE es<? AND label IN (?,?) GROUP BY 1,2)
                SELECT label,count_if(t<t0),count(*) FROM events LEFT JOIN a USING(sacct) GROUP BY 1
                """,[CUT,CUT,*LABELS]).fetchall()
            for label, hits, total in result:
                parameters[label][key] = [int(hits or 0),total]
        for row in parameters.values():
            hits,total=row['source_earlier']
            sim_hits,sim_total=row['trial_earlier']
            if not sim_hits:
                raise ValueError('Calibration run has no earlier sender history in this cohort')
            row['first_pass_probability']=row['roster_probability']
            row['roster_probability']=min(1.,row['roster_probability']*(hits/total)/(sim_hits/sim_total))
    return dict(model,version=9,v9_fit=fit)


def scam_senders(model, kind, bank, business, tags, fresh_ids, seed):
    """One seeded decision per event. The ordinary roster supplies stable identities."""
    tags = np.asarray(tags, dtype=np.uint64)
    draw = (mix64(tags + np.uint64(seed + 910031)) % 2**32) / 2**32
    use = draw < model['v9_fit']['labels'][kind]['roster_probability']
    result = fresh_ids.copy()
    result[use] = sender_ids(model, bank[use], business[use], tags[use], seed)
    return result
