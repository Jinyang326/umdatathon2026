"""Cross-check V9 sender histories and route consistency on retained payment files."""
import argparse
import json
from pathlib import Path
import sys

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic_generator import CUT, generated_files, sql_literal


def histories(con, table):
    # Combine simultaneous payments before scanning strictly earlier seconds.
    # An unlabelled payment at the same second must not count as prior history.
    rows = con.execute(f"""
        WITH observations AS (
            SELECT sacct, es, bool_or(label='') AS unlabelled,
                   bool_or(label='CEO_SCAM') AS ceo, bool_or(label='ROMANCE_SCAM') AS romance,
                   bool_or(label='ACCOUNT_REPLACEMENT_SCAM') AS replacement
            FROM {table} GROUP BY sacct, es
        ), timeline AS (
            SELECT *, coalesce(bool_or(unlabelled) OVER (
                PARTITION BY sacct ORDER BY es ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
            ), false) AS prior FROM observations
        ), first_events AS (
            SELECT DISTINCT ON (sacct, kind, july) sacct, kind, es >= ? AS july, prior
            FROM timeline, LATERAL (VALUES ('CEO_SCAM', ceo), ('ROMANCE_SCAM', romance),
                 ('ACCOUNT_REPLACEMENT_SCAM', replacement)) labels(kind, active)
            WHERE active ORDER BY sacct, kind, july, es
        )
        SELECT july, kind, count(*), sum(prior::INT)::BIGINT FROM first_events GROUP BY 1, 2 ORDER BY 1, 2
    """, [CUT]).fetchall()
    return {('july' if july else 'before_july') + ' ' + label: {'accounts': n, 'prior': matched}
            for july, label, n, matched in rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', required=True, type=Path, help='Original calibration directory')
    parser.add_argument('--candidate', required=True, type=Path, nargs='+', help='V9 generated run directories')
    parser.add_argument('--reports', required=True, type=Path, help='Directory with final-<seed>.json reports')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    identity = json.loads((args.work / 'source_identity.json').read_text())
    with duckdb.connect(config={'threads': 4, 'memory_limit': '2GB'}) as con:
        con.execute(f"ATTACH {sql_literal(args.work / 'source_profiles.duckdb')} AS src (READ_ONLY)")
        source = histories(con, 'src.pay')
        runs = {}
        for folder in args.candidate:
            files, manifest = generated_files(folder)
            seed = manifest['seed']
            report = json.loads((args.reports / f'final-{seed}.json').read_text())
            if (seed in runs or manifest['model_version'] != 9 or manifest['model_sha256'] != report['model_sha256']
                    or identity['sha256'] != report['source_sha256'] or manifest['rows'] != report['rows']):
                raise ValueError(f'Incompatible run or report for seed {seed}')
            con.read_parquet(files).create_view('records', replace=True)
            con.execute("""CREATE OR REPLACE TEMP VIEW generated AS SELECT ORDERING_ACCOUNT AS sacct,
                           EPOCH_SECONDS AS es, ANOMALY_TYPE AS label FROM records""")
            actual = histories(con, 'generated')
            for population, result in [('source', source), ('v9', actual)]:
                expected = {f'{period} {label}': {key: row[key] for key in ('accounts', 'prior')}
                            for period, labels in report['history'][population].items() for label, row in labels.items()}
                if result != expected:
                    raise ValueError(f'Sender history differs for {population}, seed {seed}')
            mixed = con.execute("""SELECT count(*) FROM (
                SELECT left(BIC8_PATH, 8), right(BIC8_PATH, 8) FROM records WHERE PARTICIPANT_COUNT >= 3
                GROUP BY 1, 2 HAVING count(DISTINCT TRANSACTION_TYPE_CODE) > 1)""").fetchone()[0]
            if mixed:
                raise ValueError(f'{mixed} ordered multi-bank pairs mix route types for seed {seed}')
            runs[seed] = {'history': actual, 'mixed_multibank_endpoint_pairs': mixed}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'source': source, 'runs': runs}, indent=2) + '\n')


if __name__ == '__main__':
    main()
