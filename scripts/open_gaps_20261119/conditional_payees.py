import datetime as dt
import json
from pathlib import Path
import duckdb

WORK='/Volumes/Backup/Datathon-generation-20261116/calibration/source_profiles.duckdb'

def month(con,m):
    stamp=lambda m: int(dt.datetime(2023,m,1,tzinfo=dt.timezone.utc).timestamp())
    cut,end=stamp(m),stamp(m+1)
    r=con.execute("""
    WITH earlier AS (SELECT * FROM src.pay WHERE es < ?),
    older_clean AS (SELECT * FROM earlier WHERE label=''),
    sender AS (SELECT DISTINCT sacct FROM older_clean),
    edges AS (SELECT DISTINCT sacct,racct FROM older_clean),
    seen_recipient AS (
       SELECT racct, bool_or(label='') AS previously_clean FROM earlier GROUP BY 1
    ), historic_any_role AS (
       SELECT sacct AS k FROM earlier UNION SELECT racct AS k FROM earlier
    ), bank_traffic AS (
       SELECT ob,bb,racct,count(*) AS n,max(es) AS last_es FROM older_clean GROUP BY 1,2,3
    ), by_bank_pair AS (
       SELECT ob,bb,arg_max(racct,struct_pack(n:=n,t:=last_es,id:=racct)) AS guess FROM bank_traffic GROUP BY 1,2
    ), sender_bank_counts AS (
       SELECT sacct,bb,racct,count(*) AS n,max(es) AS last_es FROM older_clean GROUP BY 1,2,3
    ), sender_at_bank AS (
       SELECT sacct,bb,arg_max(racct,struct_pack(n:=n,t:=last_es,id:=racct)) AS pick FROM sender_bank_counts GROUP BY 1,2
    ), beneficiary_bank_counts AS (
       SELECT bb,racct,count(*) AS n,max(es) AS last_es FROM older_clean GROUP BY 1,2
    ), payee_at_bank AS (
       SELECT bb,arg_max(racct,struct_pack(n:=n,t:=last_es,id:=racct)) AS common FROM beneficiary_bank_counts GROUP BY 1
    ), current AS (
       SELECT sacct,racct,ob,bb FROM src.pay WHERE label='' AND es>=? AND es<?
    )
    SELECT count(*) AS known_senders,
       count_if(edges.sacct IS NOT NULL) AS prior_sender_payee,
       count_if(seen_recipient.previously_clean) AS prior_clean_receiver_in_file,
       count_if(seen_recipient.racct IS NOT NULL) AS prior_receiver_in_file_any_label,
       count_if(historic_any_role.k IS NOT NULL) AS prior_account_either_role,
       count_if(guess=c.racct) AS guess_given_receiver_bank_correct,
       count_if(guess IS NOT NULL) AS guess_given_receiver_bank_available,
       count_if(coalesce(pick,guess,common)=c.racct) AS backed_off_known_bank_correct,
       count_if(coalesce(guess,common)=c.racct) AS bank_pair_backoff_correct,
       count_if(common=c.racct) AS beneficiary_bank_only_correct,
       count_if(pick IS NOT NULL) AS sender_at_bank_available
    FROM current c JOIN sender USING(sacct)
    LEFT JOIN edges USING(sacct,racct)
    LEFT JOIN seen_recipient USING(racct)
    LEFT JOIN historic_any_role ON k=c.racct
    LEFT JOIN by_bank_pair USING(ob,bb)
    LEFT JOIN sender_at_bank USING(sacct,bb)
    LEFT JOIN payee_at_bank USING(bb)""",[cut,cut,end])
    return dict(zip([d[0] for d in r.description],r.fetchone()))

out={}
with duckdb.connect(config={'threads':4,'memory_limit':'4GB'}) as con:
    con.execute(f"ATTACH '{WORK}' AS src (READ_ONLY)")
    for m in (6,7):
        result=month(con,m);out[m]=result;print(m,result,flush=True)
Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n')
