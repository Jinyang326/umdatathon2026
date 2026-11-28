import datetime as dt
import json
from pathlib import Path
import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

WORK='/Volumes/Backup/Datathon-generation-20261116/calibration/source_profiles.duckdb'
def unix(m):
    return int(dt.datetime(2023,m,1,tzinfo=dt.timezone.utc).timestamp())

def month(con, m, day=1):
    cut,end=unix(m)+(day-1)*86400,unix(m+1)
    con.execute("""CREATE OR REPLACE TEMP TABLE prior_pairs AS
       SELECT f,l, bool_or(covered) AS cover, count(*) AS volume
       FROM routes WHERE es<? GROUP BY f,l""",[cut])
    con.execute("""CREATE OR REPLACE TEMP TABLE first_new AS
       SELECT f,l,covered,pieces,pc,ob,bb,cur,es
       FROM routes AS r ANTI JOIN prior_pairs AS p USING(f,l)
       WHERE es>=? AND es<? QUALIFY row_number() OVER (
       PARTITION BY f,l ORDER BY es,pc,pieces,ob,bb,cur)=1""",[cut,end])
    con.execute("""CREATE OR REPLACE TEMP TABLE pairs_near AS
        SELECT pieces[1] AS f,pieces[2] AS l,count(*) AS n, avg(covered::INT) AS rate
        FROM routes WHERE es<? GROUP BY 1,2""",[cut])
    con.execute("""CREATE OR REPLACE TEMP TABLE pairs_far AS
        SELECT pieces[-2] AS f,pieces[-1] AS l,count(*) AS n,avg(covered::INT) AS rate
        FROM routes WHERE es<? GROUP BY 1,2""",[cut])
    con.execute("""CREATE OR REPLACE TEMP TABLE seen_direct AS
        SELECT left(route,8) f,right(route,8) l,count(*) AS n
        FROM src.pay WHERE pc=2 AND es<? GROUP BY 1,2""",[cut])
    con.execute("""
        CREATE OR REPLACE TEMP TABLE send_gateway AS
        WITH traffic AS (
          SELECT f,cur,pieces[2] AS hub,count(*) AS n FROM routes WHERE es<? GROUP BY 1,2,3
        ) SELECT f,cur,count(*) AS gateways,sum(n) AS volume,max(n)/sum(n) AS main_share,
          arg_max(hub, struct_pack(n:=n,b:=hub)) AS most_used FROM traffic GROUP BY f,cur
    """,[cut])
    con.execute("""
        CREATE OR REPLACE TEMP TABLE recv_gateway AS
        WITH traffic AS (
          SELECT l,cur,pieces[-2] AS hub,count(*) AS n FROM routes WHERE es<? GROUP BY 1,2,3
        ) SELECT l,cur,count(*) AS gateways,sum(n) AS volume,max(n)/sum(n) AS main_share,
          arg_max(hub, struct_pack(n:=n,b:=hub)) AS most_used FROM traffic GROUP BY l,cur
    """,[cut])
    con.execute("""
      CREATE OR REPLACE TEMP TABLE earlier_steps AS
        SELECT pieces[i] AS origin,pieces[i+1] AS destination,cur,count(*) n
        FROM routes, LATERAL range(1,len(pieces)) AS step(i)
        WHERE es<? AND pieces[i]<>'...' AND pieces[i+1]<>'...' GROUP BY 1,2,3;
    """,[cut])
    con.execute("""
      CREATE OR REPLACE TEMP TABLE prior_out AS SELECT origin,cur,list(destination) peers
        FROM earlier_steps GROUP BY 1,2;
      CREATE OR REPLACE TEMP TABLE prior_in AS SELECT destination,cur,list(origin) peers
        FROM earlier_steps GROUP BY 1,2;
    """)
    return con.execute("""
    WITH
      send AS (SELECT f,count(*) AS n, sum(cover::INT) AS nc, avg(cover::INT) AS rate FROM prior_pairs GROUP BY f),
      recv AS (SELECT l,count(*) AS n, sum(cover::INT) AS nc, avg(cover::INT) AS rate FROM prior_pairs GROUP BY l),
      corridor AS (SELECT substr(f,5,2) a,substr(l,5,2) b,count(*) AS n,avg(cover::INT) AS rate FROM prior_pairs GROUP BY 1,2),
      sr AS (SELECT f,substr(l,5,2) b,count(*) AS n,avg(cover::INT) AS rate FROM prior_pairs GROUP BY 1,2),
      rs AS (SELECT substr(f,5,2) a,l,count(*) AS n,avg(cover::INT) AS rate FROM prior_pairs GROUP BY 1,2),
      middle AS (SELECT pieces[2] AS bic,count(*) AS n,avg(covered::INT) AS rate FROM routes WHERE es<? GROUP BY 1)
    SELECT x.covered::INT AS y,
      send.n AS src_n,send.nc AS src_pos,send.rate AS src_rate,recv.n AS dest_n,recv.nc AS dest_pos,recv.rate AS dest_rate,
      corridor.n AS cor_n,corridor.rate AS cor_rate,sr.n AS sr_n,sr.rate AS sr_rate,rs.n AS rs_n,rs.rate AS rs_rate,
      rev.volume AS rev_volume, rev.cover::INT AS rev_cover, direct.n AS direct_n,
      near.n AS near_n,near.rate AS near_rate,far.n AS far_n,far.rate AS far_rate,
      mid.n AS mid_n,mid.rate AS mid_rate,
      (substr(x.f,5,2)=substr(x.l,5,2))::INT AS domestic,
      (x.f=x.ob)::INT AS has_ordering,(x.l=x.bb)::INT AS has_beneficiary,
      x.pc AS visible_banks, 0 AS route_marker_count,
      sg.gateways AS sending_gateways,rg.gateways AS receiving_gateways,
      sg.volume AS sender_currency_volume,rg.volume AS receiver_currency_volume,
      sg.main_share AS sender_gateway_share,rg.main_share AS receiver_gateway_share,
      (sg.most_used=rg.most_used)::INT AS same_main_gateway,
      len(list_intersect(outward.peers,inward.peers)) AS common_two_hop,
      len(outward.peers) AS n_currency_out, len(inward.peers) AS n_currency_in,
      len(list_intersect(outward.peers,inward.peers)) / nullif(least(len(outward.peers),len(inward.peers)),0) AS common_share,
      directcc.n AS direct_adjacent_observations
    FROM first_new x
    LEFT JOIN send USING(f) LEFT JOIN recv USING(l)
    LEFT JOIN corridor ON a=substr(x.f,5,2) AND corridor.b=substr(x.l,5,2)
    LEFT JOIN sr ON sr.f=x.f AND sr.b=substr(x.l,5,2)
    LEFT JOIN rs ON rs.l=x.l AND rs.a=substr(x.f,5,2)
    LEFT JOIN prior_pairs rev ON rev.f=x.l AND rev.l=x.f
    LEFT JOIN seen_direct direct ON direct.f=x.f AND direct.l=x.l
    LEFT JOIN pairs_near near ON near.f=x.f AND near.l=x.pieces[2]
    LEFT JOIN pairs_far far ON far.f=x.pieces[-2] AND far.l=x.l
    LEFT JOIN middle mid ON mid.bic=x.pieces[2]
    LEFT JOIN send_gateway sg ON sg.f=x.f AND sg.cur=x.cur
    LEFT JOIN recv_gateway rg ON rg.l=x.l AND rg.cur=x.cur
    LEFT JOIN prior_out outward ON outward.origin=x.f AND outward.cur=x.cur
    LEFT JOIN prior_in inward ON inward.destination=x.l AND inward.cur=x.cur
    LEFT JOIN earlier_steps directcc ON directcc.origin=x.f AND directcc.destination=x.l AND directcc.cur=x.cur
    ORDER BY x.f,x.l""",[cut]).df()

def score(y,p):
    order=np.argsort(-p,kind='stable')
    ranking={}
    for fraction in (.01,.05,.10):
        n=round(len(y)*fraction); pos=int(y[order[:n]].sum())
        ranking[str(fraction)]={'flagged':n,'covered':pos,'precision':pos/n,'recall':pos/int(sum(y))}
    return {'average_precision':float(average_precision_score(y,p)),'roc_auc':float(roc_auc_score(y,p)),
            'top_fractions':ranking}

with duckdb.connect(config={'threads':4,'memory_limit':'3GB'}) as con:
    con.execute(f"ATTACH '{WORK}' AS src (READ_ONLY)")
    con.execute("""CREATE TEMP TABLE routes AS SELECT es,left(route,8) f,right(route,8) l,
      ttype='Covered' AS covered,str_split(route,';') AS pieces,pc,ob,bb,cur FROM src.pay WHERE pc>=3""")
    print('delimiter check',con.execute('SELECT min(len(pieces)),max(len(pieces)),count_if(len(pieces)>=pc) FROM routes').fetchone(),flush=True)

    may=month(con,5,15)
    june=month(con,6)
    july=month(con,7)
    print('Pair counts',[(len(frame),int(frame.y.sum())) for frame in (may,june,july)],flush=True)

base=list(may.columns[1:14])
paths=list(may.columns[-5:])
results={}
for name,fit,check in [('may_to_june',may,june),('june_to_july',june,july)]:
  y=check.y.to_numpy()
  counts={}
  for label,cond in [('observed_shared_intermediary',check.common_two_hop>0),
                     ('no_common_observed_intermediary',check.common_two_hop==0),
                     ('history_missing_for_at_least_one_bank',check.common_two_hop.isna())]:
      cond=cond.fillna(False).to_numpy(dtype=bool)
      counts[label]=dict(n=int(cond.sum()),covered=int(y[cond].sum()))
  results[name]={'gateway_counts':counts}
  for k,cols in [('earlier_network',base),('network_plus_currency_paths',base+paths),
                 ('currency_paths_only',paths)]:
    model=HistGradientBoostingClassifier(max_iter=120,max_leaf_nodes=15,min_samples_leaf=80,l2_regularization=2,random_state=13)
    model.fit(fit[cols],fit.y)
    results[name][k]=score(y,model.predict_proba(check[cols])[:,1])
  print(name,counts, {k:{'ap':v['average_precision'],'top1':v['top_fractions']['0.01']} for k,v in results[name].items() if k!='gateway_counts'},flush=True)
Path(__file__).with_suffix('.json').write_text(json.dumps(results,indent=2)+'\n')
