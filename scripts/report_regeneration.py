"""Publish aggregate diagnostics and a readable figure, never synthetic row data."""
from pathlib import Path
import argparse
import json
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def load_country_groups(path):
    """Preserve literal country code NA while retaining missing numeric cells."""
    frame=pd.read_csv(path,keep_default_na=False)
    return frame.assign(**{column:pd.to_numeric(frame[column],errors='coerce') for column in frame.columns
                           if column not in ['sc','sb','rb','eligible']})


def relationship_metrics(extra):
    topology={(r['population'],r['role']):r for r in extra['topology']}
    pools={r['population']:r for r in extra['previous_scam_receiver_share']}
    iban=next(r for r in extra['source_iban_shares'] if r['july'])
    return [
        ('Repeated sender–receiver pairs', 'All payments', topology['source','pair']['repeated_payment_share'],topology['generated','pair']['repeated_payment_share']),
        ('Repeated receiver accounts', 'All payments', topology['source','receiver']['repeated_payment_share'],topology['generated','receiver']['repeated_payment_share']),
        ('Previously used scam receivers', 'July scam-labelled payments', pools['source']['share'],pools['generated']['share']),
        ('Sender IBAN-style tokens', 'July payments', iban['sender_iban_share'],extra['generated_July_iban_shares']['sender']),
        ('Receiver IBAN-style tokens', 'July payments', iban['receiver_iban_share'],extra['generated_July_iban_shares']['receiver'])]


def report(runs,output,baseline=None,baseline_label='V1',candidate_label='V2'):
    output.mkdir(parents=True,exist_ok=True)
    results=[json.loads((p/'validation.json').read_text()) for p in runs]
    metrics=[]
    for run in results:
        shutil.copyfile(runs[results.index(run)]/'validation.json',output/f'validation_seed_{run["seed"]}.json')
        for row in run['fidelity_metrics']:
            metrics.append(dict(seed=run['seed'],generated_rows=run['rows'],**row))
    metrics=pd.DataFrame(metrics);metrics.to_csv(output/'fidelity_metrics.csv',index=False)
    full=results[0];full_seed=full['seed'];j=metrics[(metrics.seed==full_seed)&(metrics.period=='July')].set_index('feature')
    if (runs[0]/'additional_diagnostics.json').exists():
        shutil.copyfile(runs[0]/'additional_diagnostics.json',output/'additional_diagnostics.json')
        extra=json.loads((runs[0]/'additional_diagnostics.json').read_text())
        topology={(r['population'],r['role']):r for r in extra['topology']}
        pools={r['population']:r for r in extra['previous_scam_receiver_share']}
        iban=next(r for r in extra['source_iban_shares'] if r['july'])
        gap_rows=[('Payments on repeated sender-receiver pairs\nAll records',topology['source','pair']['repeated_payment_share'],topology['generated','pair']['repeated_payment_share']),
                  ('Payments on repeated receiver accounts\nAll records',topology['source','receiver']['repeated_payment_share'],topology['generated','receiver']['repeated_payment_share']),
                  ('Scams paid to a previously known scam receiver\nJuly scam-labelled records',pools['source']['share'],pools['generated']['share']),
                  ('Sender records with IBAN token family\nJuly',iban['sender_iban_share'],extra['generated_July_iban_shares']['sender']),
                  ('Receiver records with IBAN token family\nJuly',iban['receiver_iban_share'],extra['generated_July_iban_shares']['receiver'])]
        fig,ax=plt.subplots(figsize=(13,6),layout='constrained');y=np.arange(len(gap_rows));blue,orange='#0868dc','#cc6900'
        ax.barh(y-.18,[100*r[1] for r in gap_rows],height=.32,color=blue,label='Original')
        ax.barh(y+.18,[100*r[2] for r in gap_rows],height=.32,color=orange,label='Generated',hatch='//')
        for i,(_,a,b) in enumerate(gap_rows):
            ax.text(100*a+.6,i-.18,f'{100*a:.1f}%',va='center',fontsize=10)
            ax.text(100*b+.6,i+.18,f'{100*b:.1f}%',va='center',fontsize=10)
        ax.set_yticks(y,[r[0] for r in gap_rows]);ax.invert_yaxis();ax.set_xlim(0,108);ax.set_xlabel('Share within the stated population (%)')
        ax.set_title('Account relationships and format coverage: measured residual gaps',loc='left',weight='bold',fontsize=15)
        ax.legend(loc='lower right');ax.spines[['top','right']].set_visible(False)
        fig.savefig(output/'remaining_gaps.png',dpi=150,bbox_inches='tight');plt.close(fig)
        if baseline:
            before=relationship_metrics(json.loads((baseline/'additional_diagnostics.json').read_text()))
            after=relationship_metrics(extra)
            rows=[];base_col=baseline_label.lower()+'_percent';candidate_col=candidate_label.lower()+'_percent'
            for old,new in zip(before,after):
                assert old[:3]==new[:3], 'Baseline must use the same source population and definitions'
                name,scope,source,value=new
                rows.append(dict(metric=name,population=scope,source_percent=100*source,
                                 **{base_col:100*old[3],candidate_col:100*value,
                                    baseline_label.lower()+'_absolute_gap_pp':100*abs(source-old[3]),candidate_label.lower()+'_absolute_gap_pp':100*abs(source-value)}))
            comparison=pd.DataFrame(rows);comparison.to_csv(output/'refinement_comparison.csv',index=False)
            fig,ax=plt.subplots(figsize=(13,6),layout='constrained');y=np.arange(len(rows))
            for shift,col,color,label in [(-.25,'source_percent',blue,'Original'),(0,base_col,'#a7b0bd',baseline_label),(.25,candidate_col,orange,candidate_label)]:
                ax.barh(y+shift,comparison[col],height=.22,color=color,label=label)
                for i,value in enumerate(comparison[col]):ax.text(value+.5,i+shift,f'{value:.2f}%',va='center',fontsize=9)
            ax.set_yticks(y,[f'{r["metric"]}\n{r["population"]}' for r in rows]);ax.invert_yaxis();ax.set_xlim(0,110)
            ax.set_xlabel('Share within the stated population (%)');ax.spines[['top','right']].set_visible(False)
            ax.set_title('Component comparison: relationships and account-format coverage',loc='left',weight='bold',fontsize=15)
            ax.legend(loc='lower right');fig.savefig(output/'refinement_comparison.png',dpi=150,bbox_inches='tight');plt.close(fig)
    if 'cohort_counts' in full:
        cohorts=pd.DataFrame(full['cohort_counts']);cohorts.to_csv(output/'cohort_counts.csv',index=False)
        assert cohorts.records.sum()==full['rows']
    d=pd.read_csv(runs[0]/'distributions.csv',keep_default_na=False)
    chosen=['route_length','weekday','hour','currency','party_types','anomaly','duration_band','amount_band']
    marginals=d[(d.period=='July')&d.feature.isin(chosen)].copy()
    marginals.to_csv(output/'comparison_marginals.csv',index=False)
    country_groups=load_country_groups(runs[0]/'country_type_amount_medians.csv')
    country_groups.loc[(country_groups.n_source>=300)&(country_groups.n_generated>=300)].to_csv(output/'country_type_amount_medians.csv',index=False)
    blue,orange,grey='#0868dc','#cc6900','#b1b9c5'
    plt.rcParams.update({'font.size':10,'axes.titlesize':13,'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(2,3,figsize=(18,10),layout='constrained')
    for ax,feature,title in [(axes[0,0],'amount_cdf','Amount distribution'),(axes[0,1],'duration_cdf','Duration distribution')]:
        rows=metrics[(metrics.feature==feature)&(metrics.period=='July')]
        x=np.arange(len(rows));ax.bar(x,rows.percentage_points,color=blue,width=.55)
        for i,r in enumerate(rows.itertuples()):
            ax.text(i,r.percentage_points+.03,f'{r.percentage_points:.2f}',ha='center',weight='bold')
        ax.set_xticks(x,[f'Seed {r.seed}\n{r.generated_rows/1e6:g}M total rows' for r in rows.itertuples()])
        ax.set_title(title,loc='left');ax.set_ylabel('Maximum cumulative share gap (percentage points)')
        ax.set_ylim(0,max(rows.percentage_points)*1.25+.1);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    names={'currency':'Currency','party_types':'Customer types','route_length':'Banks per route','transaction_type':'Routing type',
           'conversions':'Conversion count','continuity':'Hidden-route flag','weekday':'Day of week','hour':'Hour of day'}
    subset=j.loc[list(names)]
    ax=axes[0,2];y=np.arange(len(subset));ax.barh(y,subset.percentage_points,color=blue)
    ax.set_yticks(y,[names[k] for k in subset.index]);ax.invert_yaxis();ax.set_title('Individual distributions',loc='left')
    for i,v in enumerate(subset.percentage_points):ax.text(v+.03,i,f'{v:.2f}',va='center')
    ax.set_xlabel('Total variation gap (percentage points)');ax.set_xlim(0,max(subset.percentage_points)*1.3+.1)
    joint_names={'sender_country x currency':'Sender country / currency',
        'sender_country x receiver_bank_country':'Sender / receiver bank country',
        'sender_country x receiver_country':'Sender / receiver residence',
        'party_types x amount_band':'Customer types / amount',
        'route_length x duration_band':'Route length / duration',
        'route_length x conversions':'Route length / conversions'}
    sub=j.loc[list(joint_names)];ax=axes[1,0];y=np.arange(len(sub))
    ax.barh(y+.17,100*sub.independent_marginals_baseline,height=.32,color=grey,label='Independent-column baseline',hatch='//')
    ax.barh(y-.17,sub.percentage_points,height=.32,color=blue,label='Generated vs original')
    ax.set_yticks(y,[joint_names[k] for k in sub.index]);ax.invert_yaxis()
    ax.set_title('Relationships between fields',loc='left');ax.set_xlabel('Total variation gap (percentage points)')
    ax.legend(fontsize=8,loc='lower right')
    for ax,feature,title in [(axes[1,1],'route_length','Number of banks on each route'),(axes[1,2],'weekday','Day-of-week mix')]:
        values=marginals[marginals.feature==feature].copy();values=values.assign(order=values.k0.astype(int)).sort_values('order')
        x=np.arange(len(values));w=.38
        ax.bar(x-w/2,100*values.p_source,w,color=blue,label='Original July')
        ax.bar(x+w/2,100*values.p_generated,w,color=orange,label='Generated July',hatch='//')
        labels=values.k0 if feature=='route_length' else [dict(enumerate(['Mon','Tue','Wed','Thu','Fri','Sat','Sun']))[i] for i in values.order]
        ax.set_xticks(x,labels);ax.set_title(title,loc='left');ax.set_ylabel('Payments (%)');ax.legend(fontsize=8)
        ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    sizes=next(x for x in full['population_sizes'] if x['period']=='July')
    fig.suptitle('Fresh synthetic payments: close distributions do not establish complete generator recovery',fontsize=19,weight='bold')
    fig.text(.5,-.02,f'Primary run: {full["rows"]:,} generated records; July comparison: {sizes["source"]:,} original / {sizes["generated"]:,} generated. '
             'Model calibrated before July; July had previously been explored. Lower gaps are better. No single accuracy score.',ha='center',fontsize=10)
    fig.savefig(output/'standalone_validation.png',dpi=150,bbox_inches='tight');plt.close(fig)
    summary={'primary_seed':full_seed,'primary_generated_rows':full['rows'],
             'seed_runs':[{'seed':r['seed'],'rows':r['rows'],'all_hard_checks_passed':r['all_hard_checks_passed']} for r in results],
             'source_sha256':full['source_sha256'],'model_sha256':full['model_sha256'],
             'interpretation':full['interpretation'],'limitations':full['limitations']}
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(output/'standalone_validation.png')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runs',nargs='+',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--baseline',type=Path,help='Published v1 aggregate evidence for a before/after comparison')
    p.add_argument('--baseline-label',default='V1');p.add_argument('--candidate-label',default='V2')
    a=p.parse_args();report(a.runs,a.output,a.baseline,a.baseline_label,a.candidate_label)
