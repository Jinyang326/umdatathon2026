"""Shape of the joined account network of one million payments (senders and receivers as one set of nodes).

    python scripts/account_network_shape.py SOURCE OUT.json

SOURCE: a generated output.csv, or a parquet of Swift (s, r) account pairs. Measures: nodes, edges, share of edges with a
payment back, triangles and average clustering of the undirected graph, and histograms of undirected degree, k-core
number and PageRank (unweighted and weighted by payments). Needs networkx. Writes counts and histograms only.
"""
import sys, json
import duckdb, numpy as np, networkx as nx, scipy.sparse as sp
src, out = sys.argv[1], sys.argv[2]
c = duckdb.connect(); c.execute("SET threads=1")
rel = (f"(SELECT ORDERING_ACCOUNT s, BENEFICIARY_ACCOUNT r FROM read_csv('{src}', header=true, all_varchar=true))"
       if src.endswith('.csv') else f"'{src}'")
c.execute(f"CREATE TABLE e AS SELECT s, r, count(*)::INT w FROM {rel} WHERE s<>r GROUP BY 1,2")
c.execute("CREATE TABLE ids AS SELECT a, (row_number() OVER (ORDER BY a)) - 1 id FROM (SELECT s a FROM e UNION SELECT r FROM e)")
d = c.execute("SELECT i.id, j.id, e.w FROM e JOIN ids i ON e.s=i.a JOIN ids j ON e.r=j.a").fetchnumpy()
u, v, w = (np.asarray(x) for x in d.values())
N = int(c.execute("SELECT count(*) FROM ids").fetchone()[0])
st = {'nodes': N, 'edges': int(len(u))}
key = u.astype(np.int64) * N + v; rkey = v.astype(np.int64) * N + u
st['reciprocal_edge_share'] = float(np.isin(rkey, key).mean())
G = nx.Graph(); G.add_nodes_from(range(N)); G.add_edges_from(zip(u.tolist(), v.tolist()))
tri = nx.triangles(G)
st['triangles'] = int(sum(tri.values()) // 3)
deg = np.array([G.degree(i) for i in range(N)])
t = np.array([tri[i] for i in range(N)], dtype=float)
local = np.where(deg > 1, 2 * t / np.maximum(deg * (deg - 1), 1), 0.0)
st['average_clustering'] = float(local.mean())
core = nx.core_number(G); kc = np.array([core[i] for i in range(N)])
# PageRank, directed, unweighted and weighted
def pagerank(weights):
    A = sp.csr_matrix((weights.astype(float), (u, v)), shape=(N, N))
    out_w = np.asarray(A.sum(1)).ravel(); dang = out_w == 0
    P = sp.diags(np.where(dang, 0, 1 / np.where(dang, 1, out_w))) @ A
    x = np.full(N, 1 / N)
    for _ in range(100):
        nxt = 0.85 * (P.T @ x + x[dang].sum() / N) + 0.15 / N
        if np.abs(nxt - x).sum() < 1e-10: x = nxt; break
        x = nxt
    return x * N
H = {}
edges_deg = sorted(set(list(range(1, 11)) + [int(2 ** k) for k in np.arange(3.5, 22, 0.5) if 2 ** k > 10])) + [10 ** 12]
H['undirected_degree'] = np.histogram(deg, bins=edges_deg)[0].tolist()
H['k_core'] = np.bincount(np.minimum(kc, 60)).tolist()
pr_bins = np.concatenate([[0], np.logspace(-1, 4, 51), [1e12]])
H['pagerank_unweighted'] = np.histogram(pagerank(np.ones_like(w)), bins=pr_bins)[0].tolist()
H['pagerank_weighted'] = np.histogram(pagerank(w), bins=pr_bins)[0].tolist()
json.dump({'source': src, 'stats': st, 'hist': H}, open(out, 'w'))
print(out, json.dumps(st))
