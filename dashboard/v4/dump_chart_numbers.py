"""Re-create the two chart tables in data/ by running the first cells of two notebooks unchanged (no other output).
R006 cell 6: payments by distance from the expected amount (the bell curve, log scale).
R018 cell 10: share of payments in another currency, by country of the first bank, before July and in July.

Usage, from the repository root, with the provided CSV in the folder given by DATA_DIR:
    DATA_DIR=/path/to/folder python dashboard/v4/dump_chart_numbers.py r006
    DATA_DIR=/path/to/folder python dashboard/v4/dump_chart_numbers.py r018"""
import json, os, sys, tempfile
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.show = lambda *a, **k: None

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
CSV = 'swift_umdac_datathon_2026_fictitious_payment_data.csv'
RUN = Path(tempfile.mkdtemp(prefix='nbrun_'))
os.symlink(Path(os.environ['DATA_DIR']) / CSV, RUN / CSV)
os.chdir(RUN); sys.path.insert(0, str(REPO))

def run(nb_name, last):
    ns = {'__name__': '__main__'}
    cells = json.loads((REPO / nb_name).read_text())['cells']
    for i, c in enumerate(cells[:last + 1]):
        if c['cell_type'] != 'code': continue
        src = '\n'.join(l for l in ''.join(c['source']).splitlines() if not l.lstrip().startswith(('%', '!')))
        exec(compile(src, f'{nb_name}:cell{i}', 'exec'), ns)
        plt.close('all')
    return ns

which = sys.argv[1]
if which == 'r006':
    ns = run('R006_random_remainder.ipynb', 6); h = ns['h']
    out = {'what': 'R006 cell 6: payments by distance from the expected amount, in steps of 0.2 standard deviations of the log scatter (log base 10).',
           'sd_log10': float(ns['sd']), 'payments': int(ns['n_e']), 'within_one_sd': float(ns['within']), 'above': float(ns['above']), 'below': float(ns['below']),
           'z': [float(v) for v in h['z']], 'n': [int(v) for v in h['n']]}
elif which == 'r018':
    ns = run('R018_currency_of_first_bank.ipynb', 10); cc = ns['cc']
    out = {'what': 'R018 cell 10: share of payments without a label in another currency than the home currency of the first bank, by country of the first bank; '
                   'countries with 3,000+ payments before July and 1,000+ in July.',
           'correlation': float(ns['r_cc']), 'countries': int(len(cc)),
           'rows': [{'country': str(r.fc), 'before': float(r.before), 'july': float(r.july), 'n_before': int(r.n0), 'n_july': int(r.n1)} for r in cc.itertuples()]}
else:
    raise SystemExit('usage: dump_chart_numbers.py r006|r018')
(HERE / 'data' / f'{which}_chart_numbers.json').write_text(json.dumps(out, indent=1))
print('written', HERE / 'data' / f'{which}_chart_numbers.json')
