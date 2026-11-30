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
    fit.add_argument('--population',action='store_true',help='Opt in to the v3 actor candidate; v2 remains the default')
    fit.add_argument('--experimental-weekly',action='store_true',help='Enable the experimental uncertain future-week calendar')
    gen=sub.add_parser('generate');gen.add_argument('--model',type=Path,required=True);gen.add_argument('--output',type=Path,required=True)
    gen.add_argument('--rows',type=int,default=10_000_000);gen.add_argument('--seed',type=int,default=2026)
    gen.add_argument('--chunk-size',type=int,default=200_000)
    gen.add_argument('--window-total',type=int,help='Optional known full-period population size for the V7 conditional calendar')
    check=sub.add_parser('validate');check.add_argument('--work',type=Path,required=True);check.add_argument('--generated',type=Path,required=True)
    check.add_argument('--output',type=Path,required=True)
    extra=sub.add_parser('extras');extra.add_argument('--work',type=Path,required=True);extra.add_argument('--generated',type=Path,required=True);extra.add_argument('--output',type=Path,required=True)
    run=sub.add_parser('run');run.add_argument('--work',type=Path,required=True);run.add_argument('--model',type=Path,required=True);run.add_argument('--output',type=Path,required=True)
    run.add_argument('--rows',type=int,default=10_000_000);run.add_argument('--secondary-rows',type=int,default=1_000_000);run.add_argument('--chunk-size',type=int,default=200_000)
    refine=sub.add_parser('refine');refine.add_argument('--base-model',type=Path,required=True);refine.add_argument('--work',type=Path,required=True);refine.add_argument('--output',type=Path,required=True)
    refine.add_argument('--formats-only',action='store_true')
    refine.add_argument('--population',action='store_true',help='Fit v3 global actors and calendar from a frozen v2 model')
    refine.add_argument('--route-candidate',choices=['all','currency','middle','accounts','three-bank-joint','three-bank-middle','three-bank-joint-known-delays','two-bank-currency','payment-fidelity','supported-fidelity','additive-fidelity','bounded-fidelity','receiver-identity','receiver-affiliations','party-layout','v8-fidelity','v9-fidelity','v10-fidelity'],help='Fit an isolated route refinement from its frozen predecessor')
    refine.add_argument('--v8-components',default='weeks,scam_routes',help='Comma-separated V8 components: weeks and scam_routes (released); top_receivers and layouts (tested and rejected)')
    refine.add_argument('--baseline-run',type=Path,help='Frozen simulation used for the selected V7 calibration stage')
    refine.add_argument('--two-bank-v5-share',type=float,default=0.,help='Share of two-bank draws that retain the frozen V5 currency')
    refine.add_argument('--experimental-weekly',action='store_true',help='Enable the experimental uncertain future-week calendar')
    args=parser.parse_args()
    if args.command in ('fit','refine') and args.experimental_weekly and not args.population:
        parser.error('--experimental-weekly requires --population')
    if args.command=='refine' and args.two_bank_v5_share and args.route_candidate!='two-bank-currency':
        parser.error('--two-bank-v5-share requires --route-candidate two-bank-currency')
    if args.command=='refine' and args.route_candidate!='v9-fidelity' and bool(args.baseline_run)!=(args.route_candidate in ('payment-fidelity','supported-fidelity','additive-fidelity','bounded-fidelity','receiver-identity','receiver-affiliations','party-layout','v8-fidelity')):
        parser.error('V7 calibration stages require --baseline-run; other stages do not accept it')
    if args.command=='fit':
        con,identity=prepare_source(args.source,args.work)
        model=fit_model(con,identity)
        from generation_refinements import fit_refinements
        model=fit_refinements(con,model,args.work/'official_source.csv')
        if args.population:
            from population_refinements import fit_population
            model=fit_population(con,model,args.experimental_weekly)
        summary=save_model(model,args.model)
        print(json.dumps({k:summary[k] for k in ['version','train_rows','train_end_exclusive_utc','banks','countries','schema_columns','generation_requires_source_rows']},indent=2));con.close()
    elif args.command=='generate':
        from synthetic_generator import generate_dataset
        generate_dataset(args.model,args.output,args.rows,args.seed,args.chunk_size,args.window_total)
    elif args.command=='validate':
        from synthetic_generator import validate_dataset
        validate_dataset(args.work,args.generated,args.output)
    elif args.command=='extras':
        from synthetic_generator import extra_diagnostics
        extra_diagnostics(args.work,args.generated,args.output)
    elif args.command=='refine':
        import hashlib,pickle,duckdb
        from generation_refinements import fit_refinements,fit_account_formats
        con=duckdb.connect(str(args.work/'source_profiles.duckdb'),read_only=True);con.execute("SET memory_limit='3GB'");con.execute('SET threads=4')
        base_model=(args.base_model/'model.pkl').read_bytes()
        model=pickle.loads(base_model)
        identity=json.loads((args.work/'source_identity.json').read_text())
        if identity['sha256']!=model['source_sha256']:
            con.close();raise ValueError('The refinement cache and frozen model belong to different source datasets')
        from notebook_support import fingerprint
        actual=fingerprint(args.work/'official_source.csv')
        if actual['sha256']!=identity['sha256']:
            con.close();raise ValueError('The actual source CSV no longer matches the refinement cache')
        if args.route_candidate:
            if args.population or args.formats_only:parser.error('--route-candidate is a separate refinement')
            if args.output.exists():raise FileExistsError(f'Choose a new model directory: {args.output}')
            parent_hash=hashlib.sha256(base_model).hexdigest()
            if args.route_candidate=='v10-fidelity':
                from romance_first_payment import fit_v10
                model=fit_v10(con,model,parent_hash)
            elif args.route_candidate=='v9-fidelity':
                from scam_senders import fit_v9
                model=fit_v9(con,model,parent_hash,args.baseline_run)
            elif args.route_candidate=='v8-fidelity':
                from weekly_targets_and_scam_routes import fit_v8
                model=fit_v8(con,model,args.baseline_run,parent_hash,[c.strip() for c in args.v8_components.split(',') if c.strip()])
            elif args.route_candidate=='party-layout':
                from party_city_fidelity import fit_party_layout
                model=fit_party_layout(con,model,args.baseline_run,parent_hash,args.work/'official_source.csv')
            elif args.route_candidate=='receiver-affiliations':
                from receiver_affiliations import fit_affiliations
                model=fit_affiliations(con,model,args.baseline_run,parent_hash)
            elif args.route_candidate=='receiver-identity':
                from supported_fidelity import fit_identity
                model=fit_identity(con,model,args.baseline_run,parent_hash)
            elif args.route_candidate=='bounded-fidelity':
                from additive_fidelity import fit_bounded
                model=fit_bounded(con,model,args.baseline_run,parent_hash)
            elif args.route_candidate=='additive-fidelity':
                from additive_fidelity import fit_additive
                model=fit_additive(con,model,args.baseline_run,parent_hash)
            elif args.route_candidate=='supported-fidelity':
                from supported_fidelity import fit_supported
                model=fit_supported(con,model,args.baseline_run,parent_hash)
            elif args.route_candidate=='payment-fidelity':
                from payment_fidelity import fit_fidelity
                model=fit_fidelity(con,model,args.baseline_run,parent_hash)
            elif args.route_candidate=='two-bank-currency':
                from two_bank_currency import fit_two_bank_currency
                model=fit_two_bank_currency(con,model,v5_share=args.two_bank_v5_share)
                model['two_bank_currency_parent_sha256']=parent_hash
            elif args.route_candidate.startswith('three-bank-'):
                from three_bank_routes import fit_three_bank_routes
                model=fit_three_bank_routes(con,model,joint=args.route_candidate!='three-bank-middle')
                model['three_bank_parent_sha256']=parent_hash
                model['three_bank_known_delays_only']=args.route_candidate=='three-bank-joint-known-delays'
            else:
                from route_refinements import fit_route_candidate
                components=('currency','middle','accounts') if args.route_candidate=='all' else (args.route_candidate,)
                model=fit_route_candidate(con,model,components)
                model['base_model_sha256']=parent_hash
        elif args.population:
            if args.formats_only:parser.error('--population and --formats-only are mutually exclusive')
            from population_refinements import fit_population
            model=fit_population(con,model,args.experimental_weekly)
        else:model=(fit_account_formats if args.formats_only else fit_refinements)(con,model,args.work/'official_source.csv')
        summary=save_model(model,args.output);con.close()
        print(json.dumps({k:summary[k] for k in ['version','train_rows','format_fit_summary','activity_moment_fits','v8_fit','v9_fit','v10_fit'] if k in summary},indent=2,default=str))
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
