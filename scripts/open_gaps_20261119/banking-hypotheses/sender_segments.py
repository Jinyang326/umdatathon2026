import datetime as dt
import json
from pathlib import Path
import duckdb

WORK='/Volumes/Backup/Datathon-generation-20261116/calibration/source_profiles.duckdb'
def period(month):
    return int(dt.datetime(2023,month,1,tzinfo=dt.timezone.utc).timestamp())

def month(c, m):
    cut,end=period(m),period(m+1)
    c.execute("""
        CREATE OR REPLACE TEMP TABLE before_month AS
        SELECT sacct,racct,ob,bb,right(route,8) AS last_bic,sb,es
        FROM src.pay WHERE label='' AND es<?
    """,[cut])
    c.execute("""
        CREATE OR REPLACE TEMP TABLE test_month AS
        SELECT p.sacct,p.racct,p.ob,p.bb,right(p.route,8) AS last_bic,p.sb
        FROM src.pay p SEMI JOIN (SELECT DISTINCT sacct FROM before_month) s USING(sacct)
        WHERE p.label='' AND p.es>=? AND p.es<?
    """,[cut,end])
    c.execute("""
        CREATE OR REPLACE TEMP TABLE global_seen AS SELECT DISTINCT racct FROM before_month;
        CREATE OR REPLACE TEMP TABLE by_route AS
          WITH counts AS (SELECT last_bic,racct,count(*) AS n,max(es) AS latest
                         FROM before_month GROUP BY last_bic,racct)
          SELECT last_bic,
              list_slice(list(racct ORDER BY n DESC,latest DESC,racct DESC),1,10) AS choices,
              max(n)/sum(n) AS share, sum(n) AS earlier
          FROM counts GROUP BY last_bic;
        CREATE OR REPLACE TEMP TABLE by_route_type AS
          WITH counts AS (SELECT last_bic,sb,racct,count(*) AS n,max(es) AS latest
                         FROM before_month GROUP BY last_bic,sb,racct)
          SELECT last_bic,sb,list_slice(list(racct ORDER BY n DESC,latest DESC,racct DESC),1,10) AS choices
          FROM counts GROUP BY last_bic,sb;
        CREATE OR REPLACE TEMP TABLE by_route_sender AS
          WITH counts AS (SELECT last_bic,sacct,racct,count(*) AS n,max(es) AS latest
                         FROM before_month GROUP BY last_bic,sacct,racct)
          SELECT last_bic,sacct,arg_max(racct,struct_pack(n:=n,t:=latest,r:=racct)) AS choice,
             list_slice(list(racct ORDER BY n DESC,latest DESC,racct DESC),1,10) AS history
          FROM counts GROUP BY last_bic,sacct;
        CREATE OR REPLACE TEMP TABLE by_sender AS
          WITH counts AS (SELECT sacct,racct,count(*) AS n,max(es) AS latest FROM before_month GROUP BY sacct,racct)
          SELECT sacct, list_slice(list(racct ORDER BY n DESC,latest DESC,racct DESC),1,10) AS history
          FROM counts GROUP BY sacct;
        CREATE OR REPLACE TEMP TABLE by_route_bank AS
          WITH counts AS (SELECT last_bic,ob,racct,count(*) AS n,max(es) AS latest
                         FROM before_month GROUP BY last_bic,ob,racct)
          SELECT last_bic,ob,arg_max(racct,struct_pack(n:=n,t:=latest,r:=racct)) AS choice
          FROM counts GROUP BY last_bic,ob;
        CREATE OR REPLACE TEMP TABLE by_instructed_bank AS
          WITH counts AS (SELECT bb,racct,count(*) AS n,max(es) AS latest
                         FROM before_month GROUP BY bb,racct)
          SELECT bb,arg_max(racct,struct_pack(n:=n,t:=latest,r:=racct)) AS choice
          FROM counts GROUP BY bb;
    """)
    res=c.execute("""
        WITH scored AS (
          SELECT r.last_bic=t.bb AS endings_agree, t.bb=t.last_bic AS true_end_visible,
            r.earlier,r.share,r.choices[1]=t.racct AS visible_end_top1,
            list_contains(list_slice(r.choices,1,3),t.racct) AS visible_end_top3,
            list_contains(r.choices,t.racct) AS visible_end_top10,
            coalesce(s.choice,r.choices[1])=t.racct AS sender_then_visible,
            coalesce(b.choice,r.choices[1])=t.racct AS origin_then_visible,
            original.choice=t.racct AS true_bank_top1,
            g.racct IS NOT NULL AS historical_payee,
            (r.last_bic IS NOT NULL) AS supplied_bank_seen,
            list_contains(a.sender1, t.racct) AS route_then_sender1,
            list_contains(a.sender2, t.racct) AS route_then_sender2,
            list_contains(a.sender4, t.racct) AS route_then_sender4,
            list_contains(a.anywhere2, t.racct) AS route_then_anywhere2,
            list_contains(a.business2,t.racct) AS use_type_with_sender,
            list_contains(typed,t.racct) AS use_type_without_sender
          FROM test_month t LEFT JOIN by_route r USING(last_bic)
          LEFT JOIN by_route_sender s USING(last_bic,sacct)
          LEFT JOIN by_route_bank b USING(last_bic,ob)
          LEFT JOIN by_instructed_bank original USING(bb)
          LEFT JOIN global_seen g USING(racct)
          LEFT JOIN by_sender anysel USING(sacct)
          LEFT JOIN by_route_type rt USING(last_bic,sb),
          LATERAL (SELECT coalesce(r.choices,[]::UBIGINT[]) AS e,
                          coalesce(s.history,[]::UBIGINT[]) AS h,
                          coalesce(anysel.history,[]::UBIGINT[]) AS p,
                          coalesce(rt.choices,r.choices,[]::UBIGINT[]) AS typed) candidates,
          LATERAL (SELECT list_filter(h, x -> NOT list_contains(e,x)) AS extra,
                          list_filter(p, x -> NOT list_contains(e,x)) AS extras_global,
                          list_filter(h, x -> NOT list_contains(typed,x)) AS extras_typed) h1,
          LATERAL (
             SELECT list_concat(list_slice(e,1,10-least(1,len(extra))),list_slice(extra,1,1)) AS sender1,
                    list_concat(list_slice(e,1,10-least(2,len(extra))),list_slice(extra,1,2)) AS sender2,
                    list_concat(list_slice(e,1,10-least(4,len(extra))),list_slice(extra,1,4)) AS sender4,
                    list_concat(list_slice(e,1,10-least(2,len(extras_global))),list_slice(extras_global,1,2)) AS anywhere2,
                    list_concat(list_slice(typed,1,10-least(2,len(extras_typed))),list_slice(extras_typed,1,2)) AS business2
          ) a
        )
        SELECT k.cohort,count(*) n,
          count_if(visible_end_top1) AS hit1,count_if(visible_end_top3) AS hit3,
          count_if(visible_end_top10) AS hit10,
          count_if(sender_then_visible) AS sender_then_visible,
          count_if(origin_then_visible) AS origin_then_visible,
          count_if(true_bank_top1) AS true_bank_top1,
          count_if(historical_payee) AS exists,
          count_if(supplied_bank_seen) AS known_last_bic,
          count_if(route_then_sender1) AS route_then_sender1,
          count_if(route_then_sender2) AS route_then_sender2,
          count_if(route_then_sender4) AS route_then_sender4,
          count_if(route_then_anywhere2) AS route_then_anywhere2,
          count_if(use_type_with_sender) AS type_and_sender,
          count_if(use_type_without_sender) AS type_only
        FROM scored,
        LATERAL (VALUES ('all',true),('endpoint_is_beneficiary',true_end_visible),
                  ('endpoint_is_different',NOT true_end_visible),
                  ('prior_bank_share_at_least_80%', earlier>=50 AND share>=.8),
                  ('prior_bank_share_at_least_90%', earlier>=50 AND share>=.9),
                  ('prior_bank_share_at_least_95%', earlier>=50 AND share>=.95)) k(cohort,included)
        WHERE k.included GROUP BY k.cohort ORDER BY n DESC
    """)
    names=[x[0] for x in res.description]
    return [dict(zip(names,r)) for r in res.fetchall()]

results={}
with duckdb.connect(config={'threads':4,'memory_limit':'4GB'}) as c:
    c.execute(f"ATTACH '{WORK}' AS src (READ_ONLY)")
    for m in (6,7):
        results[m]=month(c,m);print(m,results[m],flush=True)
Path(__file__).with_suffix('.json').write_text(json.dumps(results,indent=2)+'\n')
