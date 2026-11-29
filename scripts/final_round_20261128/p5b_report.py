"""Card P5b: the second receiver repair against version 10 on the 26 structural checks, the 44 comparisons and S1 to S4.

Usage: p5_report.py V10_FOLDER P5B_FOLDER
  V10_FOLDER: the final version 10 work folder (val-SEED, and val of the patched validator in P5B_FOLDER/v10-revalidation-2026)
  P5B_FOLDER:  validation-SEED and run-SEED of the repaired generator
Needs outputs/final_round_20261128/generated_checks_v10.json and generated_checks_p5b.json.
Pass mark (card P5b, as P5): all 26 structural checks pass; no comparison worse than version 10 by more than 0.2 points;
S3 rises by at least 1 point on every seed. The receiver gap counts as closed only if S3 is within 3.4 points of the file.
"""
import json
import sys
from pathlib import Path

from common import OUT, STRUCTURAL_CHECKS, check_passed, save

v10, p5 = Path(sys.argv[1]), Path(sys.argv[2])
SEEDS = (2026, 7, 42)
checks = {v: json.loads((OUT / f'generated_checks_{v}.json').read_text()) for v in ('v10', 'p5b')}
file = checks['v10']['payment file']['T1_receivers_july']
KEYS = {'S1': 'S1_to_an_earlier_payee_pct', 'S2': 'S2_to_a_new_account_pct', 'S3': 'S3_to_the_bank_top_receiver_pct', 'S4': 'S4_to_the_bank_top_ten_pct'}


def metrics(path):
    v = json.loads(path.read_text())
    return v, {(m['period'], m['feature']): m['percentage_points'] for m in v['fidelity_metrics']}


# The patched validator reads the receiver country as the calibration database does. On a version 10 file it
# must give the same 44 numbers, or the comparison below would mix two readings.
_, before = metrics(v10 / 'val-2026' / 'validation.json')
_, again = metrics(p5 / 'v10-revalidation-2026' / 'validation.json')
reading_change = max(abs(before[k] - again[k]) for k in before)
assert set(before) == set(again) and reading_change == 0, 'the patched validator reads version 10 differently'
result = {'file_july': {s: file[k] for s, k in KEYS.items()}, 'patched_validator_on_version_10_largest_change_points': round(reading_change, 6), 'runs': {}}
worst, worst_full, structural, rises, s3_values = [], [], [], [], []
for seed in SEEDS:
    old_v, a = metrics(v10 / f'val-{seed}' / 'validation.json')
    new_v, b = metrics(p5 / f'validation-{seed}' / 'validation.json')
    manifest = json.loads((p5 / f'run-{seed}' / 'run_manifest.json').read_text())
    assert manifest['model_summary']['p5b_fit']['parent_sha256'] == old_v['model_sha256'], 'the repair was not fitted on this version 10 model'
    assert len(a) == len(b) == 44 and set(a) == set(b)
    hard = new_v['hard_checks']
    assert len(hard) == STRUCTURAL_CHECKS and bool(all(check_passed(k, v) for k, v in hard.items())) == bool(new_v['all_hard_checks_passed'])
    change = {k: b[k] - a[k] for k in a}   # full precision for the pass mark; the rows below are rounded for reading
    rows = sorted(({'period': k[0], 'comparison': k[1], 'version_10': round(a[k], 3), 'repair': round(b[k], 3), 'change': round(change[k], 3)} for k in a),
                  key=lambda r: -r['change'])
    over = {k for k in a if change[k] > 0.2}
    s = {v: {x: checks[v][f'{v}-seed-{seed}']['T1_receivers_july'][k] for x, k in KEYS.items()} for v in ('v10', 'p5b')}
    rise = s['p5b']['S3'] - s['v10']['S3']
    result['runs'][str(seed)] = {
        'structural_checks': len(new_v['hard_checks']), 'structural_checks_passed': bool(new_v['all_hard_checks_passed']),
        'failed_checks': {k: v for k, v in hard.items() if not check_passed(k, v)},
        'receivers_july': s, 'S3_rise_points': round(rise, 2),
        'comparisons_worse_by_more_than_0_2': [r for r in rows if (r['period'], r['comparison']) in over],
        'largest_rises': rows[:5], 'largest_falls': rows[-5:][::-1],
        'comparisons_better': sum(r['change'] < 0 for r in rows), 'comparisons_worse': sum(r['change'] > 0 for r in rows),
        'below_one_point': [sum(r['version_10'] < 1 for r in rows), sum(r['repair'] < 1 for r in rows)],
        'all_44': rows}
    worst.append(rows[0]['change']); worst_full.append(max(change.values())); structural.append(new_v['all_hard_checks_passed']); rises.append(rise); s3_values.append(s['p5b']['S3'])
result['pass_mark'] = {'1_structural_checks': bool(all(structural)), '2_no_comparison_worse_by_more_than_0_2': bool(max(worst_full) <= 0.2),
                       '3_S3_rises_by_1_point_on_every_seed': bool(min(rises) >= 1), 'largest_rise_points': max(worst), 'smallest_S3_rise': round(min(rises), 2)}
result['passed'] = bool(all(result['pass_mark'][k] for k in ('1_structural_checks', '2_no_comparison_worse_by_more_than_0_2', '3_S3_rises_by_1_point_on_every_seed')))
result['receiver_gap_closed'] = bool(result['passed'] and max(abs(x - file[KEYS['S3']]) for x in s3_values) <= 3.4)
result['p5b_fit'] = {k: v for k, v in manifest['model_summary']['p5b_fit'].items()}
save('p5b_report', result)
