"""Card V11: version 11 against version 10 on the 26 structural checks, the 44 comparisons and S1 to S4.

Usage: v11_report.py V10_FOLDER V11_FOLDER   (validation reports: V10_FOLDER/val-SEED and V11_FOLDER/validation-SEED)
Needs outputs/final_round_20261128/generated_checks_v10.json and generated_checks_v11.json.
"""
import json
import sys
from pathlib import Path

from common import OUT, save

v10, v11 = Path(sys.argv[1]), Path(sys.argv[2])
SEEDS = (2026, 7, 42)
checks = {v: json.loads((OUT / f'generated_checks_{v}.json').read_text()) for v in ('v10', 'v11')}
file = checks['v10']['payment file']['T1_receivers_july']
KEYS = {'S1': 'S1_to_an_earlier_payee_pct', 'S2': 'S2_to_a_new_account_pct', 'S3': 'S3_to_the_bank_top_receiver_pct', 'S4': 'S4_to_the_bank_top_ten_pct'}
result = {'file_july': {s: file[k] for s, k in KEYS.items()}, 'runs': {}}
worst, structural, receivers = [], [], []
for seed in SEEDS:
    old = json.loads((v10 / f'val-{seed}' / 'validation.json').read_text())
    new = json.loads((v11 / f'validation-{seed}' / 'validation.json').read_text())
    manifest = json.loads((v11 / f'run-{seed}' / 'run_manifest.json').read_text())
    assert manifest['model_summary']['v11_fit']['parent_sha256'] == old['model_sha256'], 'version 11 was not fitted on this version 10 model'
    a = {(m['period'], m['feature']): m['percentage_points'] for m in old['fidelity_metrics']}
    b = {(m['period'], m['feature']): m['percentage_points'] for m in new['fidelity_metrics']}
    assert len(a) == len(b) == 44 and set(a) == set(b)
    rows = sorted(({'period': k[0], 'comparison': k[1], 'version_10': round(a[k], 3), 'version_11': round(b[k], 3), 'change': round(b[k] - a[k], 3)} for k in a),
                  key=lambda r: -r['change'])
    s = {v: {x: checks[v][f'{v}-seed-{seed}']['T1_receivers_july'][k] for x, k in KEYS.items()} for v in ('v10', 'v11')}
    part2 = (abs(s['v11']['S3'] - file[KEYS['S3']]) <= abs(s['v10']['S3'] - file[KEYS['S3']]) / 2
             and abs(s['v11']['S4'] - file[KEYS['S4']]) <= abs(s['v10']['S4'] - file[KEYS['S4']]) / 2
             and abs(s['v11']['S1'] - file[KEYS['S1']]) <= 1 and abs(s['v11']['S2'] - file[KEYS['S2']]) <= 1)
    result['runs'][str(seed)] = {
        'structural_checks': len(new['hard_checks']), 'structural_checks_passed': bool(new['all_hard_checks_passed']),
        'receivers_july': s, 'part_2_met': bool(part2),
        'comparisons_worse_by_more_than_0_2': [r for r in rows if r['change'] > 0.2],
        'largest_rises': rows[:5], 'largest_falls': rows[-5:][::-1],
        'comparisons_better': sum(r['change'] < 0 for r in rows), 'comparisons_worse': sum(r['change'] > 0 for r in rows),
        'country_type_medians_within_25_percent': [old['country_type_medians']['within_25_percent'], new['country_type_medians']['within_25_percent']],
        'all_44': rows}
    worst.append(rows[0]['change']); structural.append(new['all_hard_checks_passed']); receivers.append(part2)
result['pass_mark'] = {'1_structural_checks': bool(all(structural)), '2_receivers': bool(all(receivers)),
                       '3_no_comparison_worse_by_more_than_0_2': bool(max(worst) <= 0.2), 'largest_rise_points': max(worst)}
result['passed'] = bool(all(result['pass_mark'][k] for k in ('1_structural_checks', '2_receivers', '3_no_comparison_worse_by_more_than_0_2')))
result['version_11_fit'] = {k: v for k, v in manifest['model_summary']['v11_fit'].items()}
save('v11_report', result)
