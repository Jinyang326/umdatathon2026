# Running and interpreting the reconstruction

`final_rules_rebuild.ipynb` combines the nine feature groups. The dedicated
`amounts_rebuild_test.ipynb` uses the same engine in `notebook_support.py`.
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
volume, complete text rendering, recipient replacement and CUSTOMER_RECALL.
