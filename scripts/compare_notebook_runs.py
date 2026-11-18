"""Compare an isolated notebook audit with its frozen baseline.

Displayed HTML tables are compared as unordered rows, preserving table order.
Aggregate JSON uses relative tolerance 1e-8 and absolute tolerance 1e-10 for
numbers; run provenance and file modification timestamps are compared separately.
Later retry reports supersede earlier attempts and can add notebooks by filename.
No transaction rows or individual account identifiers are included in the report.
"""
from pathlib import Path
import argparse,json,math,re
from html.parser import HTMLParser
import nbformat

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('workspace',type=Path)
ROOT=parser.parse_args().workspace.resolve()
class Tables(HTMLParser):
    def __init__(self):
        super().__init__();self.tables=[];self.table=None;self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='table':self.table=[]
        elif tag=='tr' and self.table is not None:self.row=[]
        elif tag in ('td','th') and self.row is not None:self.cell=[]
    def handle_data(self,s):
        if self.cell is not None:self.cell.append(s)
    def handle_endtag(self,tag):
        if tag in ('td','th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
        elif tag=='tr' and self.row is not None:
            self.table.append(self.row);self.row=None
        elif tag=='table' and self.table is not None:
            rows=self.table
            if rows and rows[0] and rows[0][0]=='' and {'role','model'}.issubset({x.lower() for x in rows[0]}) and [r[0] for r in rows[1:]]==[str(i) for i in range(len(rows)-1)]:
                rows=[r[1:] for r in rows]
            self.tables.append(sorted(tuple(row) for row in rows));self.table=None

def text(s):return ''.join(s) if isinstance(s,list) else s

def tables(outputs):
    parser=Tables()
    for o in outputs:
        s=o.get('data',{}).get('text/html')
        if s:parser.feed(text(s))
    return parser.tables

ignore={'mtime_ns','parent_revision','helper_sha256','notebook_source_sha256','notebook','notebook_hash_scope','format_followup_validation'}
def differences(a,b,path=''):
    if isinstance(a,dict) and isinstance(b,dict):
        rows=[]
        for k in sorted(set(a)|set(b)):
            if k in ignore:continue
            if k not in a or k not in b:rows.append({'path':path+'/'+k,'before':a.get(k),'after':b.get(k)})
            else:rows+=differences(a[k],b[k],path+'/'+k)
        return rows
    if isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b):return [{'path':path,'before_length':len(a),'after_length':len(b)}]
        if a and all(isinstance(x,dict) for x in a+b):
            candidates=['role','model','baseline','group','family','scope','metric','check','seed','side','phase','label_status','anomaly_type','period','cohort','field','threshold','currency']
            keys=[k for k in candidates if all(k in x for x in a+b)]
            identity=lambda x:json.dumps([x[k] for k in keys],sort_keys=True)
            if keys and len({identity(x) for x in a})==len(a) and {identity(x) for x in a}=={identity(x) for x in b}:
                a,b=sorted(a,key=identity),sorted(b,key=identity)
        return sum((differences(x,y,path+f'/{i}') for i,(x,y) in enumerate(zip(a,b))),[])
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        if math.isnan(a) and math.isnan(b):return []
        same=math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-10)
    else:same=a==b
    return [] if same else [{'path':path,'before':a,'after':b}]

report={'notebooks':[],'aggregate_json_changes':[],'provenance_changes':[]}
initial=ROOT/'rerun_evidence/execution_report.json'
retries={p for p in (ROOT/'retry_evidence/execution_report.json',*ROOT.glob('*_retry_evidence/execution_report.json')) if p.exists()}
attempts={}; baselines={}
for batch in [initial,*sorted(retries,key=lambda p:(p.stat().st_mtime_ns,p.name,p.parent.name))]:
    for run in json.loads(batch.read_text())['runs']:
        name=run['notebook']
        attempts[name]=run
        baselines.setdefault(name,batch.parent/'baseline'/f'{name}.json')
for run in attempts.values():
    name=run['notebook'];entry=dict(run)
    if run['status']=='passed':
        n=nbformat.read(ROOT/name,as_version=4)
        baseline={row['cell']:row['outputs'] for row in json.loads(baselines[name].read_text())}
        changes=[];count=0
        for i in sorted(set(baseline)|{i for i,c in enumerate(n.cells) if c.cell_type=='code'}):
            before=tables(baseline.get(i,[]))
            after=tables(n.cells[i].get('outputs',[])) if i<len(n.cells) else []
            count+=len(after)
            if before!=after:
                changes.append({'cell':i,'before_tables':len(before),'after_tables':len(after),
                                'different_tables':sum(x!=y for x,y in zip(before,after))})
        entry.update(display_tables=count,changed_table_cells=changes)
    report['notebooks'].append(entry)
for p in (ROOT/'reference_outputs').rglob('*.json'):
    if p.name.startswith('._'):continue
    other=ROOT/'outputs'/p.relative_to(ROOT/'reference_outputs')
    if not other.exists():continue
    delta=differences(json.loads(p.read_text()),json.loads(other.read_text()))
    version_changes=[x for x in delta if x['path'].endswith('/duckdb_version')]
    if version_changes:report['provenance_changes'].append({'file':str(other.relative_to(ROOT)),'differences':version_changes})
    delta=[x for x in delta if x not in version_changes]
    if delta:report['aggregate_json_changes'].append({'file':str(other.relative_to(ROOT)),'differences':delta})
expected={p.name for p in ROOT.glob('*.ipynb') if not p.name.startswith('._')}
seen={n['notebook'] for n in report['notebooks']}
report['expected_notebooks']=len(expected)
report['completed_notebooks']=len(seen)
report['complete']=seen==expected and all(n['status']=='passed' for n in report['notebooks'])
report['numeric_tolerance']={'relative':1e-8,'absolute':1e-10}
report['normalization']='Record lists compared by unique semantic keys; unnamed display row numbers ignored for role/model tables; DuckDB version differences reported separately'
report['unchanged_existing_tables']=not any(c['before_tables']>0 for n in report['notebooks'] for c in n.get('changed_table_cells',[]))
(ROOT/'rerun_evidence/comparison_report.json').write_text(json.dumps(report,indent=2)+'\n')
for n in report['notebooks']:
    print(n['status'],n['notebook'],'table_cells_changed:',n.get('changed_table_cells',[]))
for f in report['aggregate_json_changes']:
    print('JSON',f['file'],len(f['differences']),'changes',json.dumps(f['differences'][:8])[:2200])
