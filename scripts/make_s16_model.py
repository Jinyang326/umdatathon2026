"""s16 model: s15's model with the busiest receivers' countries and the country mix fitted again without them.
python make_s16_model.py S15_MODEL.pkl FIT_FOLDER OUT.pkl"""
import pickle, sys, json
import numpy as np, pandas as pd
src, fit, out = sys.argv[1:4]
sys.path.insert(0, '.')
from synthetic_generator import RaggedAlias
m = pickle.load(open(src, 'rb'))
names = m['residence_names']; ni = {c: i for i, c in enumerate(names)}
countries = m['countries']; codes = list(m['bank_codes']); bi = {c: i for i, c in enumerate(codes)}
top = pd.read_csv(f'{fit}/top1_country_explicit_before_july.csv', keep_default_na=False)
table = np.full((m['nb'], 2), 255, dtype=np.uint8)
skipped = {'bank': 0, 'country': 0}
for row in top.itertuples():
    if row.bb not in bi: skipped['bank'] += 1; continue
    if row.rc not in ni or ni[row.rc] >= 255: skipped['country'] += 1; continue
    table[bi[row.bb], int(bool(row.rb))] = ni[row.rc]
old = m['residence_by_type']
def old_table(key):
    o, s = int(old.offset[key]), int(old.size[key])
    vals = old.values[o:o + s].astype(np.int64); th = old.threshold[o:o + s].astype(float); al = old.alias[o:o + s].astype(np.int64) - o
    p = th.copy()
    for j in range(s): p[al[j]] += 1 - th[j]
    return vals, p / s
mix = pd.read_csv(f'{fit}/country_mix_explicit_before_july_without_top1.csv', keep_default_na=False)
mix = mix[(mix.payments >= 5) & mix.rc.isin(names) & mix.bc.isin(countries)]
tables, kept_old = {}, 0
for key in range(len(old.size)):
    bc, rb = countries[key // 2], bool(key % 2)
    sub = mix[(mix.bc == bc) & (mix.rb == rb)]
    if len(sub):
        tables[key] = (np.array([ni[c] for c in sub.rc], dtype=np.int64), sub.payments.to_numpy(dtype=float))
    else:
        kept_old += 1
        tables[key] = old_table(key) if old.size[key] else (np.array([0]), np.array([1.0]))
total = mix.groupby('rc').payments.sum()
fallback = (np.array([ni[c] for c in total.index], dtype=np.int64), total.to_numpy(dtype=float))
new = RaggedAlias(tables, fallback)
# the same compact types as the stored table
new.offset = new.offset.astype(old.offset.dtype); new.size = new.size.astype(old.size.dtype)
new.values = new.values.astype(old.values.dtype); new.threshold = new.threshold.astype(old.threshold.dtype); new.alias = new.alias.astype(old.alias.dtype)
m['residence_by_type'] = new
m['top_receiver_residence'] = table
m['s16_fit'] = {'cutoff': 1688169600, 'top_receivers_pinned': int((table < 255).sum()), 'skipped': skipped,
                'residence_by_type_keys_refitted': len(old.size) - kept_old, 'residence_by_type_keys_kept': kept_old,
                'source': 'whole Swift file before 1 July 2023, unlabelled payments, explicit country markers'}
pickle.dump(m, open(out, 'wb'), protocol=pickle.HIGHEST_PROTOCOL)
print(json.dumps(m['s16_fit']))
