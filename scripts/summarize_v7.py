"""Assemble the V7 release evidence from the three matched reports and independent audits."""
import argparse
import json
from pathlib import Path


def summarize(directory):
    def load(name):
        return json.loads((directory/name).read_text())
    names=[f'city-{s}.json' for s in (2026,7,42)]
    runs=[load(name) for name in names]
    first=runs[0]
    layout=load('city_layout_audit.json')
    transfer=load('final_timing_fx.json')
    conditional=load('city-known-total.json')
    source=first['source']
    if conditional['model_sha256']!=first['model_sha256'] or conditional['run']['window_total_supplied']!=10_000_000:
        raise ValueError('The conditioned calendar belongs to another model or total')
    if transfer['model_sha256']!=first['model_sha256'] or layout['source']!=source:
        raise ValueError('Supporting audits have a different model or source')
    seed_rows=[]
    for i,(run,l) in enumerate(zip(runs,layout['comparisons'],strict=True)):
        if (run['model_sha256']!=first['model_sha256'] or run['source']!=source or run['seed']!=(2026,7,42)[i]
            or run['rows']!=10_000_000 or run['run']['window_total_supplied'] is not None or l['seed']!=run['seed']
            or l['model_sha256']!=run['model_sha256'] or l['nontext_differences']!=[0,0] or not all(run['gates'].values())):
            raise ValueError('The independent release gates, lineage or layout comparison failed')
        m=run['metrics']
        error=lambda k:abs(m[k]['v7']-m[k]['source'])
        gaps={(r['period'],r['feature']):r for r in run['distribution_gaps']}
        actor_parent=load(f"selected-{run['seed']}.json")
        if actor_parent['model_sha256']!=run['variant']['affiliation_fit']['parent_sha256']:
            raise ValueError('Incorrect affiliation parent')
        source_mb=m['receiver_multibank']['source']
        amount=run['paired_amount_groups']
        party=l['layouts']['candidate']
        gates={
          'receiver_and_sender_population_within_5pct':all(error(k)/m[k]['source']<=.05 for k in ('receiver_accounts','sender_accounts')),
          'pair_and_receiver_reuse_within_1pp':all(error(k)<=1 for k in ('pair_repeated_pct','receiver_repeated_pct')),
          'multibank_count_gap_more_than_halved':error('receiver_multibank')<=.5*abs(source_mb-actor_parent['metrics']['receiver_multibank']['v7']),
          'secondary_payment_share_and_time_to_second_bank':error('secondary_bank_payment_pct')<=.25 and error('days_to_second_bank_p50')<=7,
          'duration_cdf_and_median':gaps['July','duration_cdf']['v7_gap_pp']<=1.5 and error('overall_duration_p50')<=.1*m['overall_duration_p50']['source'],
          'amount_cdf_under_0_6pp':gaps['July','amount_cdf']['v7_gap_pp']<=.6,
          'more_paired_country_type_amount_medians_within_25pct':amount['v7_within_25pct']>amount['v6_within_25pct'],
          'structured_and_iban_within_0_25pp':all(abs(party[role][key]-layout['july_source_layouts'][role][key])<=.25 for role in ('sender','receiver') for key in ('structured_pct','iban_pct')),
          'detail_length_median_and_p90_within_2_chars':all(error(role+'_text_'+q)<=2 for role in ('sender','receiver') for q in ('p50','p90')),
          'unconditional_july_share_within_1pp':error('july_share_pct')<=1,
          'scam_receiver_reuse_within_1pp':error('scam_prior_pct')<=1}
        seed_rows.append({'seed':run['seed'],'integrity_checks':len(run['structural_checks']),'distribution_comparisons':len(gaps),
                          'maximum_distribution_gap_increase_pp':max(x['change_pp'] for x in gaps.values()),
                          'target_status':gates})
    return {'accepted_reports':names,'model_sha256':first['model_sha256'],'source':source,
            'rows_per_seed':first['rows'],'calendar_mode':'unconditional','seed_results':seed_rows,
            'conditional_report':'city-known-total.json','conditional_rows':conditional['rows'],
            'supplied_total_july_pct':conditional['metrics']['july_share_pct']['v7'],
            'timing_fx_audit':'final_timing_fx.json','layout_audit':'city_layout_audit.json',
            'amount_control':'amount_median_transfer.json','interpretation':'Passing scoped integrity checks and reducing distribution gaps do not identify the original generating program.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    a=p.parse_args()
    result=summarize(a.directory)
    (a.directory/'scorecard.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')

