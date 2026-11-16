"""Fit, independently generate, and validate a full-schema synthetic dataset."""
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from synthetic_generator import prepare_source,fit_model,save_model


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    fit=sub.add_parser('fit');fit.add_argument('--source',type=Path,required=True);fit.add_argument('--work',type=Path,required=True)
    fit.add_argument('--model',type=Path,required=True)
    gen=sub.add_parser('generate');gen.add_argument('--model',type=Path,required=True);gen.add_argument('--output',type=Path,required=True)
    gen.add_argument('--rows',type=int,default=10_000_000);gen.add_argument('--seed',type=int,default=2026)
    gen.add_argument('--chunk-size',type=int,default=200_000)
    check=sub.add_parser('validate');check.add_argument('--work',type=Path,required=True);check.add_argument('--generated',type=Path,required=True)
    check.add_argument('--output',type=Path,required=True)
    extra=sub.add_parser('extras');extra.add_argument('--work',type=Path,required=True);extra.add_argument('--generated',type=Path,required=True);extra.add_argument('--output',type=Path,required=True)
    run=sub.add_parser('run');run.add_argument('--work',type=Path,required=True);run.add_argument('--model',type=Path,required=True);run.add_argument('--output',type=Path,required=True)
    run.add_argument('--rows',type=int,default=10_000_000);run.add_argument('--secondary-rows',type=int,default=1_000_000);run.add_argument('--chunk-size',type=int,default=200_000)
    refine=sub.add_parser('refine');refine.add_argument('--base-model',type=Path,required=True);refine.add_argument('--work',type=Path,required=True);refine.add_argument('--output',type=Path,required=True)
    refine.add_argument('--formats-only',action='store_true')
    args=parser.parse_args()
    if args.command=='fit':
        con,identity=prepare_source(args.source,args.work)
        model=fit_model(con,identity)
        from generation_refinements import fit_refinements
        model=fit_refinements(con,model,args.work/'official_source.csv');summary=save_model(model,args.model)
        print(json.dumps({k:summary[k] for k in ['version','train_rows','train_end_exclusive_utc','banks','countries','schema_columns','generation_requires_source_rows']},indent=2));con.close()
    elif args.command=='generate':
        from synthetic_generator import generate_dataset
        generate_dataset(args.model,args.output,args.rows,args.seed,args.chunk_size)
    elif args.command=='validate':
        from synthetic_generator import validate_dataset
        validate_dataset(args.work,args.generated,args.output)
    elif args.command=='extras':
        from synthetic_generator import extra_diagnostics
        extra_diagnostics(args.work,args.generated,args.output)
    elif args.command=='refine':
        import pickle,duckdb
        from generation_refinements import fit_refinements,fit_account_formats
        con=duckdb.connect(str(args.work/'source_profiles.duckdb'));con.execute("SET memory_limit='3GB'");con.execute('SET threads=4')
        model=pickle.loads((args.base_model/'model.pkl').read_bytes())
        model=(fit_account_formats if args.formats_only else fit_refinements)(con,model,args.work/'official_source.csv')
        summary=save_model(model,args.output);con.close()
        print(json.dumps({k:summary[k] for k in ['version','train_rows','format_fit_summary','activity_moment_fits'] if k in summary},indent=2))
    else:
        from synthetic_generator import generate_dataset,validate_dataset,extra_diagnostics
        results=[]
        for seed,rows in [(2026,args.rows),(7,args.secondary_rows),(42,args.secondary_rows)]:
            generated=args.output/f'run-{seed}';validated=args.output/f'validation-{seed}'
            generation=generate_dataset(args.model,generated,rows,seed,args.chunk_size)
            result=validate_dataset(args.work,generated,validated)
            if not result['all_hard_checks_passed']:raise RuntimeError(f'Structural validation failed for seed {seed}')
            if seed==2026:extra_diagnostics(args.work,generated,validated)
            results.append({'seed':seed,'rows':rows,'generated':str(generated),'validation':str(validated),
                            'model_sha256':generation['model_sha256'],'hard_checks_passed':True})
        (args.output/'experiment.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':main()
