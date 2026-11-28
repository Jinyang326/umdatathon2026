# Follow-up tests on the open gaps (19 November 2026)

Scripts behind three review notes written after the preliminary-round PDFs were final:

| Note | Scripts |
|---|---|
| [`reviews/open_gaps_follow_up_20261119.md`](../../reviews/open_gaps_follow_up_20261119.md) | the scripts at the top level of this folder |
| [`reviews/reconstruction_control_tests_20261119.md`](../../reviews/reconstruction_control_tests_20261119.md) | `control-tests/` |
| [`reviews/banking_hypothesis_tests_20261119.md`](../../reviews/banking_hypothesis_tests_20261119.md) | `banking-hypotheses/` |

The scripts are kept as they ran. Each reads a local DuckDB database built from the payment file (the path in
`WORK`, on the Backup drive; not in Git) and writes a JSON file of aggregate results beside itself. Those
results are in [`outputs/open_gaps_20261119/`](../../outputs/open_gaps_20261119/) under the same names.
The package versions used are in `dependency_versions.txt`.
