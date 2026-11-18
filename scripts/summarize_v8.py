"""Assemble the V8 release evidence from the three matched reports (seeds 2026, 7 and 42)."""
import argparse
import json
from pathlib import Path


def targets(run):
    m = run['metrics']
    error = lambda k: abs(m[k]['v8'] - m[k]['source'])
    gaps = {(r['period'], r['feature']): r for r in run['distribution_gaps']}
    amount = run['paired_amount_groups']
    return {
        'receiver_and_sender_population_within_5pct': all(error(k) / m[k]['source'] <= .05 for k in ('receiver_accounts', 'sender_accounts')),
        'pair_and_receiver_reuse_within_1pp': all(error(k) <= 1 for k in ('pair_repeated_pct', 'receiver_repeated_pct')),
        'receiver_multibank_within_5pct': error('receiver_multibank') / m['receiver_multibank']['source'] <= .05,
        'secondary_payment_share_and_time_to_second_bank': error('secondary_bank_payment_pct') <= .25 and error('days_to_second_bank_p50') <= 7,
        'duration_cdf_and_median': gaps['July', 'duration_cdf']['v8_gap_pp'] <= 1.5 and error('overall_duration_p50') <= .1 * m['overall_duration_p50']['source'],
        'amount_cdf_under_0_6pp': gaps['July', 'amount_cdf']['v8_gap_pp'] <= .6,
        'paired_amount_groups_not_fewer_than_v7': amount['v8_within_25pct'] >= amount['v7_within_25pct'],
        'structured_and_iban_within_0_25pp': all(error(f'{r}_{k}') <= .25 for r in ('sender', 'receiver') for k in ('structured_pct', 'iban_pct')),
        'detail_length_median_and_p90_within_2_chars': all(error(f'{r}_text_{q}') <= 2 for r in ('sender', 'receiver') for q in ('p50', 'p90')),
        'unconditional_july_share_within_1pp': error('july_share_pct') <= 1,
        'scam_receiver_reuse_within_1pp': error('scam_prior_pct') <= 1,
        'july_weekday_gap_under_1pp': m['july_weekday_gap_pp']['v8'] < 1,
        'top10_receivers_within_0_2pp': error('receiver_top10_pct') <= .2}


def summarize(directory, prefix):
    names = [f'{prefix}-{s}.json' for s in (2026, 7, 42)]
    runs = [json.loads((directory / n).read_text()) for n in names]
    first = runs[0]
    rows = []
    for seed, run in zip((2026, 7, 42), runs, strict=True):
        if run['model_sha256'] != first['model_sha256'] or run['seed'] != seed or run['rows'] != 10_000_000 or run['window_total_supplied'] is not None:
            raise ValueError('The three matched V8 runs differ in model, seed, size or calendar mode')
        rows.append({'seed': seed, 'gates': run['gates'], 'all_gates': all(run['gates'].values()),
                     'integrity_checks': len(run['structural_checks']), 'distribution_comparisons': len(run['distribution_gaps']),
                     'maximum_distribution_gap_increase_pp': max(x['change_pp'] for x in run['distribution_gaps']),
                     'target_status': targets(run), 'calendar': run['calendar']})
    return {'accepted_reports': names, 'model_sha256': first['model_sha256'], 'parent_sha256': first['parent_sha256'],
            'source': first['source'], 'rows_per_seed': 10_000_000, 'calendar_mode': 'unconditional', 'seed_results': rows,
            'components': first['fit']['components'],
            'interpretation': 'Passing scoped integrity checks and reducing distribution gaps do not identify the original generating program.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--prefix', default='report-v8')
    a = p.parse_args()
    (a.directory / 'scorecard.json').write_text(json.dumps(summarize(a.directory, a.prefix), indent=2, allow_nan=False) + '\n')
