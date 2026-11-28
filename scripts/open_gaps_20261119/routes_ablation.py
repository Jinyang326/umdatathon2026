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

def month(con, m):
    cut,end=unix(m),unix(m+1)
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
      x.pc AS visible_banks, (len(x.pieces)-x.pc) AS route_marker_count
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
    m6=month(con,6);print('June',len(m6),int(m6.y.sum()),flush=True)
    m7=month(con,7);print('July',len(m7),int(m7.y.sum()),flush=True)
models={}
groups = {
  'earlier_direct_and_reverse':['direct_n','rev_volume','rev_cover'],
  'country_pair_only':['cor_n','cor_rate'],
  'endpoint_bank_histories':['src_n','src_pos','src_rate','dest_n','dest_pos','dest_rate'],
  'endpoint_banks_and_country':['src_n','src_pos','src_rate','dest_n','dest_pos','dest_rate','cor_n','cor_rate','sr_n','sr_rate','rs_n','rs_rate'],
}
for k,cols in groups.items():
    estimator=HistGradientBoostingClassifier(max_iter=120,max_leaf_nodes=15,min_samples_leaf=80,l2_regularization=2,random_state=13)
    estimator.fit(m6[cols],m6.y)
    prob=estimator.predict_proba(m7[cols])[:,1]
    models[k]=score(m7.y.to_numpy(),prob)
    perfect=int(((prob>=.5)==m7.y).sum())
    models[k]['p50_confusion']={'flagged':int((prob>=.5).sum()),'correct_covered':int(((prob>=.5)&(m7.y==1)).sum()),'n_correct':perfect}
result={'june':[len(m6),int(m6.y.sum())],'july':[len(m7),int(m7.y.sum())],
        'reverse_july':[int((m7.rev_cover==1).sum()),int(((m7.rev_cover==1)&(m7.y==1)).sum())],
        'models':models}
Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
print(result,flush=True)
