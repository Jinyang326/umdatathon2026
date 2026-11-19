# Running and interpreting the reconstruction

`final_rules_rebuild.ipynb` combines our nine overlapping business-topic groups.
The organiser permits columns to appear in multiple groups and leaves group
definitions to the team; see [organiser clarifications](ORGANISER_CLARIFICATIONS.md).
The dedicated
`amounts_rebuild_test.ipynb` uses the same engine in `notebook_support.py`.
The submitted dashboards and slides present ten groups by separating Scams and Payment errors;
the analytical ledger retains its combined Anomalies group. This is a presentation
mapping, not an additional recovered rule.
No downloaded reference code or outside training data enters these calculations.

## Evaluation scope

Exact representation checks, historical lookups, numerical predictions,
distributional reconstructions and retrospective anomaly signatures answer
different questions. They are not averaged into one accuracy score. Integer
errors take precedence over rounded percentages: 100.00% can hide a small
nonzero error count.

July has already been explored. Earlier-period fits followed by July checks
support stability within their stated scope; they are not newly blind discovery
tests. Amount writing conditions on daily FX mantissas inferred from
contemporaneous payments. The paired rate check estimates rates on account half 0
and evaluates half 1 on the intersection supported by both rate estimates.
Whole-unit rounding is applied only to USD; absolute non-USD scales remain partly
unresolved. Three fixed seeds report simulation variation without selecting a
winner, not parameter confidence intervals.

Time profiles condition on actual July weekly/country totals. Learned country
offsets are not verified time zones. Fitted bank duration contributions are not
independently measured service times. Batch anomaly classification uses completed
groups; prefix checks retain the recorded route and do not measure intervention
success. Unlabelled payments have unknown status.

Jinyang's completed R009/R010 structured-format refinements remain **Supported /
High within their explicit scopes**. The final notebook includes his committed
aggregate artifact, its source identity and wrong-width controls. It does not
claim to independently rerun his full Python name/address scan. The complete
free-text generator is still open. Dated review numbers map to current IDs in
`reviews/RULE_NUMBERS.md`.

## Fresh execution

Obtain the participant dataset separately and keep it unchanged. The shared loader
accepts `DATATHON_DATA` naming the official CSV or inner dataset ZIP, or the named
CSV/ZIP in `data/raw/`, beside the notebook or a parent directory. It does not
silently reuse an unverified historical temporary CSV.

ZIP caches are identified and checked by member size/CRC. Each run records the
actual CSV SHA-256. If an adjacent/source ZIP is available, the CSV is checked
against its member and the ZIP SHA-256 is recorded too. Only scratch storage and
the repository's aggregate outputs are written. The source directory is read only.

The tested reconstruction environment is macOS with Python 3.14.0rc2. Direct package
versions are in `requirements.txt`; the full tested environment is captured in
`requirements-lock.txt`. Platform-specific packages may need adjustment elsewhere.
The scratch loader uses a symlink so brackets in a dataset directory are not
interpreted by DuckDB as glob characters.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ipykernel install --prefix .venv --name datathon-validation
export DATATHON_DATA="/absolute/path/to/swift_umdac_datathon_2026_fictitious_payment_data.csv"
# Optional: select a drive with sufficient working space.
export DATATHON_WORK_DIR="/absolute/path/to/scratch"
JUPYTER_PATH="$PWD/.venv/share/jupyter" DATATHON_KERNEL=datathon-validation \
  python scripts/run_reconstruction.py
```

The script executes both reconstruction notebooks sequentially in fresh kernels,
with outputs saved only after success. It accepts notebook filenames as arguments
to run a subset. In VS Code, select `.venv`, start from the repository root and
run all cells in order. Keep the helper beside the notebooks.

Run focused calculation tests with:

```bash
python -m unittest discover -s tests -v
```

The tests check empirical-CDF ties, unequal sample sizes and tail jumps, plus
separate accuracy/coverage denominators and invalid ledger counts. Full execution
also checks the source population and paired evaluation cohorts.

## Complete local notebook audit

`scripts/run_all_notebooks.py` executes the current 26 top-level notebooks, including every cell of
`read_data.ipynb`, in fresh kernels in a separately prepared checkout. It runs the
formatting follow-up before the original party-text notebook, which reads that
follow-up's aggregate artifact. Jinja2 is included in the pinned dependencies
because the individual notebooks use pandas styled tables.
The historical 23-notebook audit used its own frozen revision. Review copies under
`reviews/` are excluded from the live inventory. R021 exports its own evidence;
it does not change the dashboard's existing ledger.

Prepare an isolated checkout with the official CSV linked at its root and both
the official CSV and inner ZIP linked under `data/raw/`. The initial audit and
some text studies explicitly read the ZIP. Keep temporary storage on a drive
with sufficient space. For example, after preparing those links:

```bash
export AUDIT_DIR="/absolute/path/to/isolated/checkout"
mkdir -p "$AUDIT_DIR/tmp" "$AUDIT_DIR/scratch"
export TMPDIR="$AUDIT_DIR/tmp"
export DATATHON_WORK_DIR="$AUDIT_DIR/scratch"
export DATATHON_DATA="$AUDIT_DIR/swift_umdac_datathon_2026_fictitious_payment_data.csv"
export PIP_CONSTRAINT="$PWD/requirements-lock.txt"
JUPYTER_PATH="$PWD/.venv/share/jupyter" DATATHON_KERNEL=datathon-validation \
  python scripts/run_all_notebooks.py "$AUDIT_DIR"
```

The runtime bootstrap enables inline charts and sets default DuckDB resource
limits (2 GB and four threads); notebooks can set their own limits.
The original source cells, including legacy installation cells, execute unchanged.
`PIP_CONSTRAINT` keeps those installation cells on the tested package versions.
R012 retains its original `1500MB` default; `DATATHON_PROFILE_MEMORY=6GB` selects
a larger local budget to reduce disk spill during account aggregation. This
changes a runtime setting, not its grouping, country extraction or comparisons.
Use fast temporary storage for that profile database; external-drive writes made
the first two local attempts much slower. The successful audit kept the input on
the backup drive and the temporary profile database on the local drive.
Each attempt records status, timing and a hash of the original source cells under
`rerun_evidence/`. Failures are retained separately and do not replace the last
successful notebook. Use `--evidence-dir "$AUDIT_DIR/retry_evidence"` for a retry
batch with selected filenames, preserving the first attempt's evidence.
Additional retry folders ending in `_retry_evidence` are also included by the
comparison script.

A successful execution is not by itself numerical agreement: compare aggregate
JSON and displayed tables against the frozen checkout, inspect any changes, and
report new checks separately from changed results. Execution evidence does not
assign another team member's review approval or mark a dashboard Ready.

```bash
python scripts/compare_notebook_runs.py "$AUDIT_DIR"
```

The comparison reports whether all expected notebooks have passed, includes
successful retries, compares displayed HTML tables as unordered rows, and checks
aggregate JSON numbers with relative tolerance `1e-8` and absolute tolerance
`1e-10`. File timestamps and run-provenance fields are excluded from the numerical
comparison; source hashes and dataset identities must be checked separately.
Record lists with unique semantic keys are aligned by those keys; an unnamed
display row number is ignored for role/model tables. This reconciles R012's
changed sender/receiver display order without discarding any count or percentage.

The [16 November audit](reviews/local_rerun_20261116.md) records 23 successful
notebooks, 168 original code cells and 178 checked displayed tables (171 existing
tables and seven newly executed quality-audit tables).
The [18 November audit](reviews/notebook_audit_20261118.md) records 26 successful
notebooks, 189 code cells and 216 checked tables, including six new evidence tables.

## Generated evidence

The two output folders, `outputs/final/` and `outputs/amounts_rebuild_test/`, contain:

- `results_ledger.json` / `.csv`: metric value/unit, numerator/denominator where
  applicable, eligible/total population, exclusions, coverage, baseline,
  validation design and conditions;
- `amount_validation.json` and `amount_*.csv`: exact CDF distances, simulation
  seeds, paired rate checks, coverage, tails, subgroup medians/CDF gaps and
  round-value diagnostics;
- `run_manifest.json`: source identities, Python/packages, seeds, parent Git
  revision, source-cell hash and helper hash. The notebook hash excludes outputs;
- regenerated chart PNGs.

The simpler amount model and the version with FX scaling/rounding share the same
fitted levels, records and latent draws. Both outcomes remain visible even if the
added mechanism fits worse. The exact CDF distance checks all empirical jumps;
it is a descriptive distance, not a KS hypothesis-test p-value. Country/type
groups require 300 records and currency groups 5,000. Quantiles, one-cent values,
million-dollar values and fixed round spikes expose failures hidden by aggregate
fit. Threshold roundness checks retain their distinct observed/generated counts.

No transaction rows, account identifiers, raw bank identifiers or fitted
bank/account parameter tables are exported. Country/currency subgroup tables
contain aggregates only.

Routes, identities, contemporaneous daily-rate estimates and timing totals are
stated conditions, not generated inputs. Unresolved mechanisms include who pays
whom, unseen Covered-pair assignments, alternative-currency selection, weekly
volume, complete text rendering, recipient replacement and the selection of
CUSTOMER_RECALL payments. The organiser now defines CUSTOMER_RECALL as an ordering
customer's recall/reimbursement request with no required explanation. The reason
and reimbursement outcome cannot be inferred from the label; a rate-only
simulation is a baseline rather than a recovered selection process.

## Separate standalone generation experiment

The later [standalone generator](GENERATION.md) creates fresh values for all 21
columns from a frozen pre-July model, including newly generated identities and
explicit approximations for unresolved mechanisms. Its population-comparison
metrics are distinct from the conditional reconstruction scores above. See
`standalone_regeneration.ipynb` and `outputs/generation_v10/` (version 10, the final generator) for its
current evidence; the experiment does not establish complete recovery of Swift's generator.
The v1 baseline remains in `outputs/generation/`. The [v2 refinement report](reviews/generation_refinements_20261116.md)
compares relationship and account-format improvements and retains unresolved
global account counts, calendar volume, victim selection and recall mechanisms.
