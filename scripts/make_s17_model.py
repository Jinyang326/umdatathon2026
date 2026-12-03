"""s17 model: a model with business-name punctuation factors (the file's share of each class over the generator's) and no v7_text.
python make_s17_model.py BASE_MODEL.pkl FACTORS.json OUT.pkl"""
import json, pickle, sys
src, factors, out = sys.argv[1:4]
sys.path.insert(0, '.')
m = pickle.load(open(src, 'rb'))
f = json.load(open(factors))
m['party_text']['business_punct_factors'] = {k: round(float(v), 4) for k, v in f.items()}
m.pop('v7_text', None)
m['s17_fit'] = {'business_punct_factors': m['party_text']['business_punct_factors'],
                'source': 'business name pieces of senders and receivers: whole Swift file before 1 July 2023 (a seventh by hash) over s15 seed 2026'}
pickle.dump(m, open(out, 'wb'), protocol=pickle.HIGHEST_PROTOCOL)
print(json.dumps(m['s17_fit']))
