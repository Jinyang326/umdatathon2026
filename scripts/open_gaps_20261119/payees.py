import datetime as dt
import json
from pathlib import Path
import duckdb

WORK='/Volumes/Backup/Datathon-generation-20261116/calibration/source_profiles.duckdb'

def unix(m):
    return int(dt.datetime(2023,m,1,tzinfo=dt.timezone.utc).timestamp())

def month(con,m):
    start,end=unix(m),unix(m+1)
    con.execute("""CREATE OR REPLACE TEMP TABLE earlier AS
       SELECT sacct,racct,ob,cur,sb,es, floor(log10(amt))::INT amount_band FROM src.pay
       WHERE label='' AND es<?""",[start])
    con.execute("""CREATE OR REPLACE TEMP TABLE edges AS
       SELECT sacct,racct,count(*) AS n,max(es) AS most_recent FROM earlier GROUP BY 1,2""")
    con.execute("""CREATE OR REPLACE TEMP TABLE sender_anchor AS
       SELECT sacct,arg_max(racct,struct_pack(n:=n,t:=most_recent,r:=racct)) AS anchor,
          count(*) AS degree FROM edges GROUP BY sacct""")
    # Each sender contributes at most one count per anchor/payee. The graph score
    # is the most frequent other payee among senders who share a historical favourite.
    con.execute("""CREATE OR REPLACE TEMP TABLE peer AS WITH overlap AS (
       SELECT anchor,edges.racct, count(*) AS s
       FROM sender_anchor a JOIN edges USING(sacct) WHERE a.anchor<>edges.racct
       GROUP BY a.anchor,edges.racct)
       SELECT anchor,arg_max(racct,struct_pack(n:=s,r:=racct)) AS rec
       FROM overlap GROUP BY anchor""")
    con.execute("""CREATE OR REPLACE TEMP TABLE bank_rank AS
       SELECT ob,arg_max(racct,struct_pack(n:=n,t:=recent,r:=racct)) AS rec FROM
       (SELECT ob,racct,count(*) AS n,max(es) AS recent FROM earlier GROUP BY 1,2)
       GROUP BY ob""")
    con.execute("""CREATE OR REPLACE TEMP TABLE context_rank AS
       SELECT ob,cur,sb,amount_band,arg_max(racct,struct_pack(n:=n,t:=recent,r:=racct)) AS rec
       FROM (SELECT ob,cur,sb,amount_band,racct,count(*) AS n,max(es) AS recent FROM earlier GROUP BY 1,2,3,4,5)
       GROUP BY 1,2,3,4""")
    con.execute("""CREATE OR REPLACE TEMP TABLE sender_context AS
       SELECT sacct,cur,amount_band,arg_max(racct,struct_pack(n:=n,t:=recent,r:=racct)) AS rec
       FROM (SELECT sacct,cur,amount_band,racct,count(*) AS n,max(es) AS recent FROM earlier GROUP BY 1,2,3,4)
       GROUP BY 1,2,3""")
    res=con.execute("""
       WITH test AS (
         SELECT sacct,racct,ob,cur,sb,floor(log10(amt))::INT amount_band FROM src.pay
         WHERE label='' AND es>=? AND es<?
       ), scored AS (
         SELECT (s.anchor=t.racct) AS his,
           (bank.rec=t.racct) AS bank,
           (coalesce(ctx.rec,bank.rec)=t.racct) AS bank_context,
           (coalesce(sc.rec,s.anchor)=t.racct) AS sender_context,
           (sc.rec IS NOT NULL) AS sender_context_coverage,
           (ctx.rec IS NOT NULL) AS bank_context_coverage,
           (p.rec=t.racct) AS graph,
           (p.rec IS NOT NULL) AS graph_coverage,
           (e.n IS NOT NULL) AS seen_payee
         FROM test t JOIN sender_anchor s USING(sacct)
         LEFT JOIN bank_rank bank USING(ob)
         LEFT JOIN context_rank ctx USING(ob,cur,sb,amount_band)
         LEFT JOIN sender_context sc USING(sacct,cur,amount_band)
         LEFT JOIN peer p USING(anchor)
         LEFT JOIN edges e USING(sacct,racct))
       SELECT count(*) AS known_senders,count_if(seen_payee) AS previously_seen_payee,
          count_if(his) AS sender_hits,count_if(bank) AS bank_hits,
          count_if(sender_context_coverage) AS sender_context_eligible,
          count_if(sender_context) AS sender_context_hits,
          count_if(bank_context) AS bank_context_hits,count_if(bank_context_coverage) AS bank_context_eligible,
          count_if(graph_coverage) AS graph_eligible,
          count_if(graph AND NOT seen_payee) AS graph_new_hits,
          count_if(bank AND NOT seen_payee) AS bank_new_hits,
          count_if(bank_context AND NOT seen_payee) AS bank_context_new_hits,
          count_if(graph) AS graph_hits
       FROM scored""",[start,end])
    return dict(zip([d[0] for d in res.description],res.fetchone()))

out={}
with duckdb.connect(config={'threads':4,'memory_limit':'3GB'}) as con:
    con.execute(f"ATTACH '{WORK}' AS src (READ_ONLY)")
    for m in (6,7):
        v=month(con,m);out[m]=v
        print(m,v,flush=True)
Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n')
