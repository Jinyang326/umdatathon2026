"""Account-network measures for one payment file or a sample of the Swift file.
Usage: graphm.py <source> <out.json> [sample_mod sample_rem]
source: a CSV (generated output) or a parquet glob (Swift file; sampled by hash of blk, r)."""
import sys, json
import duckdb, numpy as np

src, out = sys.argv[1], sys.argv[2]
c = duckdb.connect(); c.execute("SET threads=2; SET memory_limit='2GB'")
if src.endswith('.csv'):
    rel = f"read_csv('{src}', all_varchar=true)"
    where = ""
else:
    mod, rem = int(sys.argv[3]), int(sys.argv[4])
    rel = f"read_parquet('{src}')"
    where = f"WHERE hash(blk, r) % {mod} = {rem}"
c.execute(f"CREATE TABLE p AS SELECT ORDERING_ACCOUNT s, BENEFICIARY_ACCOUNT r, ORDERING_TYPE st, BENEFICIARY_TYPE rt FROM {rel} {where}")
n = c.execute("SELECT count(*) FROM p").fetchone()[0]
c.execute("CREATE TABLE e AS SELECT s, r, count(*)::INT w FROM p GROUP BY 1,2")
c.execute("CREATE TABLE so AS SELECT s a, count(*)::INT deg, sum(w)::INT str FROM e GROUP BY 1")
c.execute("CREATE TABLE ri AS SELECT r a, count(*)::INT deg, sum(w)::INT str FROM e GROUP BY 1")
stats = {}
stats['rows'] = n
stats['edges'] = c.execute("SELECT count(*) FROM e").fetchone()[0]
stats['sender_accounts'] = c.execute("SELECT count(*) FROM so").fetchone()[0]
stats['receiver_accounts'] = c.execute("SELECT count(*) FROM ri").fetchone()[0]
stats['shared'] = c.execute("SELECT count(*) FROM so JOIN ri USING(a)").fetchone()[0]
stats['nodes'] = stats['sender_accounts'] + stats['receiver_accounts'] - stats['shared']
stats['sent_by_shared'] = c.execute("SELECT sum(str)/? FROM so WHERE a IN (SELECT a FROM ri)", [n]).fetchone()[0]
stats['received_by_shared'] = c.execute("SELECT sum(str)/? FROM ri WHERE a IN (SELECT a FROM so)", [n]).fetchone()[0]
stats['reciprocal_pairs'] = c.execute("SELECT count(*)/(SELECT count(*) FROM e) FROM e x JOIN e y ON x.s=y.r AND x.r=y.s").fetchone()[0]
stats['self_payments'] = c.execute("SELECT count(*) FROM p WHERE s=r").fetchone()[0]
stats['shared_same_type'] = c.execute("""SELECT avg((a.t=b.t)::INT) FROM (SELECT s, mode(st) t FROM p GROUP BY 1) a
   JOIN (SELECT r, mode(rt) t FROM p GROUP BY 1) b ON a.s=b.r""").fetchone()[0]
# both-role degrees: in-degree of accounts that also send, against their out-degree (rank correlation)
both = np.array(c.execute("SELECT so.deg, ri.deg, so.str, ri.str FROM so JOIN ri USING(a)").fetchall(), dtype=float)
def spearman(x, y):
    if len(x) < 3: return None
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    return float(np.corrcoef(rx, ry)[0, 1])
stats['shared_strength_rank_corr'] = spearman(both[:, 2], both[:, 3]) if len(both) else None

# weakly connected components over the joined account network (union-find)
pairs = c.execute("""WITH ids AS (SELECT a, row_number() OVER () - 1 id FROM (SELECT s a FROM e UNION SELECT r FROM e))
  SELECT i.id, j.id FROM e JOIN ids i ON e.s=i.a JOIN ids j ON e.r=j.a""").fetchnumpy()
u = np.asarray(list(pairs.values())[0], dtype=np.int64); v = np.asarray(list(pairs.values())[1], dtype=np.int64)
N = int(max(u.max(), v.max())) + 1
parent = np.arange(N)
def find(x):
    root = x
    while parent[root] != root: root = parent[root]
    while parent[x] != root:
        parent[x], x = root, parent[x]
    return root
for a, b in zip(u.tolist(), v.tolist()):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
roots = np.array([find(i) for i in range(N)])
_, comp_size_by_root = np.unique(roots, return_counts=True)
sizes = comp_size_by_root[np.unique(roots, return_inverse=True)[1]]
stats['components'] = int(len(comp_size_by_root))
stats['largest_component_share'] = float(comp_size_by_root.max() / N)

def hist(values):
    values = np.asarray(values, dtype=np.int64)
    edges = list(range(1, 11)) + [int(2 ** k) for k in np.arange(3.5, 22, 0.5) if 2 ** k > 10]
    edges = sorted(set(edges)) + [10 ** 12]
    h, _ = np.histogram(values, bins=edges)
    return h.tolist()
H = {
    'out_degree': hist(c.execute("SELECT deg FROM so").fetchnumpy()['deg']),
    'in_degree': hist(c.execute("SELECT deg FROM ri").fetchnumpy()['deg']),
    'out_strength': hist(c.execute("SELECT str FROM so").fetchnumpy()['str']),
    'in_strength': hist(c.execute("SELECT str FROM ri").fetchnumpy()['str']),
    'edge_weight': hist(c.execute("SELECT w FROM e").fetchnumpy()['w']),
    'component_size': hist(sizes),
}
json.dump({'source': src, 'stats': stats, 'hist': H}, open(out, 'w'), indent=1)
print(json.dumps(stats, indent=1))
