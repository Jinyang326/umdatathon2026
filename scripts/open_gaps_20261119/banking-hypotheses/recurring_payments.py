import datetime as dt
import json
from pathlib import Path
import duckdb

WORK='/Volumes/Backup/Datathon-generation-20261116/calibration/source_profiles.duckdb'

def ts(m):
    return int(dt.datetime(2023,m,1,tzinfo=dt.timezone.utc).timestamp())

def month(c,m):
    cut,end=ts(m),ts(m+1)
    c.execute("""
    CREATE OR REPLACE TEMP TABLE earlier AS
      SELECT sacct,racct,es,es//86400 AS day,amt FROM src.pay WHERE es<? AND label='';
    """,[cut])
    c.execute("""
    CREATE OR REPLACE TEMP TABLE test AS
      SELECT sacct,racct,es//86400 AS day,amt,sb,ob FROM src.pay WHERE es>=? AND es<? AND label='';
    """,[cut,end])
    c.execute("""
    CREATE OR REPLACE TEMP TABLE sender_favorite AS
     WITH counts AS (SELECT sacct,racct,count(*) AS n,max(es) AS recent FROM earlier GROUP BY 1,2)
     SELECT sacct,arg_max(racct,struct_pack(n:=n,t:=recent,r:=racct)) AS choice FROM counts GROUP BY sacct;
    CREATE OR REPLACE TEMP TABLE bank_favorite AS
     WITH counts AS (SELECT ob,racct,count(*) AS n,max(es) AS recent
                      FROM src.pay WHERE es<? AND label='' GROUP BY 1,2)
     SELECT ob,arg_max(racct,struct_pack(n:=n,t:=recent,r:=racct)) AS choice FROM counts GROUP BY ob;
    """,[cut])
    c.execute("""
    CREATE OR REPLACE TEMP TABLE earlier_amount AS
     WITH counts AS (SELECT sacct,amt,racct,count(*) AS n,max(es) AS recent FROM earlier GROUP BY 1,2,3)
     SELECT sacct,amt,arg_max(racct,struct_pack(n:=n,t:=recent,r:=racct)) AS choice FROM counts GROUP BY sacct,amt;
    CREATE OR REPLACE TEMP TABLE earlier_pair AS
     WITH pair_days AS (SELECT DISTINCT sacct,racct,day FROM earlier),
       lags AS (SELECT *,day-lag(day) OVER(PARTITION BY sacct,racct ORDER BY day) AS gap FROM pair_days)
     SELECT sacct,racct,max(day) AS last_day,count_if(gap BETWEEN 6 AND 8) AS wk,
            count_if(gap BETWEEN 27 AND 33) AS mo FROM lags GROUP BY 1,2 HAVING wk>0 OR mo>0;
    """)
    c.execute("""
    CREATE OR REPLACE TEMP TABLE fixed_calendar AS
      WITH spec AS (
       SELECT sacct,racct,last_day,a.kind,a.support,a.days
       FROM earlier_pair
       CROSS JOIN LATERAL (VALUES ('week',wk,7),('month',mo,30)) a(kind,support,days)
       WHERE a.support>0
      ), forecasts AS (
       SELECT sacct,racct,last_day,s.kind,s.support,last_day+step*s.days AS expected
       FROM spec s,LATERAL range(1, (70//s.days)+1) j(step)
      ), expanded AS (
       SELECT sacct,racct,s.kind,s.support,s.last_day,s.expected+ctl.shift+tol.day_offset AS day,
              abs(tol.day_offset) AS error, ctl.control
       FROM forecasts s
       CROSS JOIN LATERAL (VALUES (false,0),(true,CASE s.kind WHEN 'week' THEN 3 ELSE 11 END)) ctl(control,shift)
       CROSS JOIN LATERAL range(CASE s.kind WHEN 'week' THEN -1 ELSE -2 END,
                                 CASE s.kind WHEN 'week' THEN 2 ELSE 3 END) tol(day_offset)
      ) SELECT sacct,day,control,arg_max(racct, struct_pack(n:=support,e:=-error,t:=last_day,r:=racct)) AS choice
        FROM expanded WHERE day>=? AND day<? GROUP BY 1,2,3
    """,[cut//86400,end//86400])
    rs=c.execute("""
    WITH s AS (
       SELECT t.sb,t.racct,f.choice AS favourite, b.choice AS bank,
             regular.choice AS calendar_guess,control.choice AS shifted_guess, a.choice AS amount_guess
        FROM test t JOIN sender_favorite f USING(sacct) LEFT JOIN bank_favorite b USING(ob)
        LEFT JOIN fixed_calendar regular ON regular.sacct=t.sacct AND regular.day=t.day AND NOT regular.control
        LEFT JOIN fixed_calendar control ON control.sacct=t.sacct AND control.day=t.day AND control.control
        LEFT JOIN earlier_amount a USING(sacct,amt)
    )
    SELECT cohort,count(*) n,count_if(favourite=racct) AS fav_hits,count_if(bank=racct) AS bank_hits,
       count_if(calendar_guess IS NOT NULL) AS calendar_candidates,count_if(calendar_guess=racct) AS calendar_hits,
       count_if(calendar_guess IS NOT NULL AND bank=racct) AS bank_hits_on_calendar,
       count_if(calendar_guess IS NOT NULL AND favourite=racct) AS fav_hits_on_calendar,
       count_if(shifted_guess IS NOT NULL) AS shifted_candidates,count_if(shifted_guess=racct) AS shifted_hits,
       count_if(coalesce(calendar_guess,bank)=racct) AS calendar_backoff_hits,
       count_if(amount_guess IS NOT NULL) AS amount_candidates,count_if(amount_guess=racct) AS amount_hits,
       count_if(amount_guess IS NOT NULL AND bank=racct) AS bank_hits_on_amount,
       count_if(coalesce(amount_guess,bank)=racct) AS amount_backoff_hits
    FROM s,LATERAL(VALUES ('all',true),('businesses',sb),('individuals',NOT sb)) t(cohort,eligible)
    WHERE eligible GROUP BY cohort ORDER BY n DESC
    """)
    return [dict(zip([a[0] for a in rs.description],v)) for v in rs.fetchall()]

result={}
with duckdb.connect(config={'threads':4,'memory_limit':'4GB'}) as c:
    c.execute(f"ATTACH '{WORK}' AS src (READ_ONLY)")
    for m in (6,7):
        result[m]=month(c,m)
        print(m,result[m],flush=True)
Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
