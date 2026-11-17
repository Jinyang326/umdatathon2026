"""Compare matched-size population experiments using aggregate reports only."""
from pathlib import Path
import argparse
import json
import shutil
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.report_regeneration import load_country_groups


def compare(baseline,candidate,output,calendar_experiment=None):
    output.mkdir(parents=True,exist_ok=True)
    rows=[];targets=[];calendars=[];primary={}
    for seed in [2026,7,42]:
        data={};validations={}
        for label,root in [('v2',baseline),('v3',candidate)]:
            p=root/f'validation-{seed}'
            validations[label]=json.loads((p/'validation.json').read_text())
            assert validations[label]['rows']==10_000_000 and validations[label]['all_hard_checks_passed']
            data[label]=json.loads((p/'additional_diagnostics.json').read_text())
            if label=='v3':shutil.copyfile(p/'additional_diagnostics.json',output/f'additional_diagnostics_seed_{seed}.json')
        topology={label:{(x['population'],x['role']):x for x in d['topology']} for label,d in data.items()}
        measurements=[]
        for role in ['sender','receiver']:
            for field,name,unit,scale in [('distinct_entities_or_pairs','entities','accounts',1),
                ('singleton_entities_or_pairs','singletons','accounts',1),('largest_payment_count','largest_activity','payments',1),
                ('repeated_payment_share','repeated_payment_share','percent',100)]:
                measurements.append((f'{role}_{name}','All records',unit,
                    topology['v2']['source',role][field]*scale,topology['v2']['generated',role][field]*scale,topology['v3']['generated',role][field]*scale))
        measurements.append(('repeated_pair_share','All records','percent',*[topology[l][p,'pair']['repeated_payment_share']*100 for l,p in [('v2','source'),('v2','generated'),('v3','generated')]]))
        pools={label:{x['population']:x for x in d['previous_scam_receiver_share']} for label,d in data.items()}
        measurements.append(('prior_scam_receiver_share','July scam-labelled records','percent',pools['v2']['source']['share']*100,pools['v2']['generated']['share']*100,pools['v3']['generated']['share']*100))
        source_july=validations['v2']['population_sizes'][1]['source']/10_000_000*100
        shares={label:v['population_sizes'][1]['generated']/10_000_000*100 for label,v in validations.items()}
        measurements.append(('July_share','All records','percent',source_july,shares['v2'],shares['v3']))
        for metric,scope,unit,source,v2,v3 in measurements:
            rows.append(dict(seed=seed,metric=metric,population=scope,unit=unit,source=source,v2=v2,v3=v3,
                             absolute_gap_v2=abs(v2-source),absolute_gap_v3=abs(v3-source)))
        current={x[0]:x for x in measurements}
        for metric,limit,relative in [('sender_entities',5.,True),('receiver_entities',5.,True),
                ('repeated_pair_share',1.,False),('receiver_repeated_payment_share',1.,False),('July_share',1.,False)]:
            _,_,_,source,_,value=current[metric]
            gap=abs(value/source-1)*100 if relative else abs(value-source)
            targets.append(dict(seed=seed,metric=metric,gap=gap,unit='relative_percent' if relative else 'percentage_points',
                                proposed_limit=limit,met=bool(gap<=limit)))
        if calendar_experiment:
            v=json.loads((calendar_experiment/f'validation-{seed}/validation.json').read_text())
            calendars.append(dict(seed=seed,source_July_percent=source_july,v2_July_percent=shares['v2'],
                candidate_v3_July_percent=shares['v3'],experimental_weekly_July_percent=v['population_sizes'][1]['generated']/10_000_000*100))
        if seed==2026:primary=validations
    frame=pd.DataFrame(rows);frame.to_csv(output/'population_comparison.csv',index=False)
    status={'targets':targets,'all_proposed_targets_met':all(x['met'] for x in targets),
            'interpretation':'Proposed limits are engineering objectives; matching them does not identify the original generator.'}
    (output/'target_status.json').write_text(json.dumps(status,indent=2)+'\n')
    if calendars:pd.DataFrame(calendars).to_csv(output/'calendar_experiment.csv',index=False)
    a=load_country_groups(baseline/'validation-2026/country_type_amount_medians.csv')
    b=load_country_groups(candidate/'validation-2026/country_type_amount_medians.csv')
    common=a.merge(b,on=['sc','sb','rb'],suffixes=('_v2','_v3'))
    common=common[(common.n_source_v2>=300)&(common.n_generated_v2>=300)&(common.n_generated_v3>=300)]
    assert np.array_equal(common.n_source_v2,common.n_source_v3)
    common.to_csv(output/'common_amount_groups.csv',index=False)
    counts={'eligible_common_groups':len(common),**{label:int(common[f'generated_to_source_median_{label}'].between(.75,1.25).sum()) for label in ['v2','v3']}}
    (output/'common_amount_summary.json').write_text(json.dumps(counts,indent=2)+'\n')
    shutil.copyfile(candidate/'validation-2026/population_diagnostics.json',output/'population_diagnostics.json')
    shutil.copyfile(candidate/'validation-2026/daily_counts.csv',output/'daily_counts.csv')
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    specs=[('sender_entities','Unique sender accounts',1e6,'Millions of accounts'),('receiver_entities','Unique receiver accounts',1e6,'Millions of accounts'),
           ('repeated_pair_share','Payments on repeated sender–receiver pairs',1,'Payments (%)'),('receiver_repeated_payment_share','Payments on repeated receiver accounts',1,'Payments (%)')]
    for ax,(metric,title,divisor,ylabel) in zip(axes.flat,specs):
        r=frame[(frame.seed==2026)&(frame.metric==metric)].iloc[0];values=np.array([r.source,r.v2,r.v3])/divisor
        ax.bar(['Original','V2','V3'],values,color=['#0868dc','#a7b0bd','#cc6900'])
        for i,value in enumerate(values):ax.text(i,value+max(values)*.025,f'{value:.3f}' if divisor>1 else f'{value:.2f}%',ha='center',weight='bold')
        ax.set_title(title,loc='left');ax.set_ylabel(ylabel);ax.set_ylim(0,max(values)*1.2);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Global actor profiles improve population counts and reuse; gaps remain',weight='bold',fontsize=16)
    fig.text(.5,-.025,'Primary seed 2026; 10 million records in each generated population. All labels included. V2 and V3 each tested at 10 million rows for three fixed seeds.',ha='center',fontsize=9)
    fig.savefig(output/'population_upgrade.png',dpi=150,bbox_inches='tight');plt.close(fig)
    print(output/'population_comparison.csv')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['baseline','candidate','output']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--calendar-experiment',type=Path)
    a=p.parse_args();compare(a.baseline,a.candidate,a.output,a.calendar_experiment)
