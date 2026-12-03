"""Distance of company keyword lengths (<company_keyword:N> in the TOKENS columns) to a Swift tenth, for generated files."""
import json, sys, duckdb, numpy as np
from collections import Counter
from scipy.spatial.distance import jensenshannon as J
S = json.load(open('/mnt/user-data/uploads/Datathon-References/Claude outputs/review_20261202/s19/token_values_swift.json'))
def lengths(d):
    out = Counter()
    for k, v in d.items():
        p = k.split(':')
        if p[0] == 'company_keyword': out[int(p[1])] += v
    return out
def jd(a, b):
    keys = sorted(set(a) | set(b)); return float(J(np.array([a[k] for k in keys], float), np.array([b[k] for k in keys], float), base=2))
res = {"measure": "Jensen-Shannon distance (base 2) of company keyword lengths in ORDERING_TOKENS and BENEFICIARY_TOKENS; reference: Swift rows with hash(blk, r) % 10 = 3, floor: % 10 = 7", "files": {}}
for role, col in (('sender', 'ORDERING_TOKENS'), ('receiver', 'BENEFICIARY_TOKENS')):
    r, f = lengths(S['3']['sender' if role == 'sender' else 'beneficiary']), lengths(S['7']['sender' if role == 'sender' else 'beneficiary'])
    res.setdefault('swift', {})[role] = {"longest": max(r), "floor": round(jd(r, f), 4)}
for name, path in zip(sys.argv[2::2], sys.argv[3::2]):
    con = duckdb.connect(); con.execute("SET threads=2")
    out = {}
    for role, col in (('sender', 'ORDERING_TOKENS'), ('receiver', 'BENEFICIARY_TOKENS')):
        g = Counter(dict(con.execute(f"SELECT CAST(w AS INT), count(*) FROM (SELECT unnest(regexp_extract_all({col}, '<company_keyword:([0-9]+)>', 1)) w FROM read_csv('{path}', all_varchar=true)) GROUP BY 1").fetchall()))
        r = lengths(S['3']['sender' if role == 'sender' else 'beneficiary'])
        out[role] = {"distance": round(jd(r, g), 4), "longest": max(g)}
    res['files'][name] = out
Path = __import__('pathlib').Path
Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps(res))
