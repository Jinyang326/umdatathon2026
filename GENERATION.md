# Standalone dataset generation

This experiment extends the conditional reconstruction into a generator for all **21 source-schema columns**. Generation takes a frozen model and a seed; it does not read or resample original transaction rows. Banks, accounts, names, addresses, amounts, timestamps, routes and labels are newly generated. This is a complete-schema simulation with explicit approximations, rather than proof that Swift's original generator has been recovered.

The original 23-notebook audit and its metrics remain a separate result. The newer generator is judged by comparing freshly generated populations with the original population, not by predicting the original row values.

## What is fitted and what is approximated

All parameter fitting uses the **7,100,721 records before 1 July 2023**. July was already explored during earlier rule discovery and pilot validation; the later-period comparisons are consistency checks, not blind discovery tests. The pilot exposed missing joint relationships and motivated the endpoint/length and receiver-residence conditionals below. No seed is chosen for the best July score.

| Component | Implementation | Interpretation |
|---|---|---|
| Bank universe | New eight-character codes retaining fitted country composition | Fresh identifiers; fitted bank roles remain a relabelled structural model |
| Payment flow | Pre-July joint endpoint/route-length frequencies; new intermediate Markov walks | Empirical approximation; route choice and unseen bank behaviour remain unresolved |
| Customer types | Country-conditional type mixture; account identity encodes stable type | Stable attributes are supported; entity selection is approximated |
| Receiver residence | Sender-country / receiver-bank-country conditional distribution and residence-specific account pools | Empirical approximation to who pays whom |
| Currency and conversions | Currency conditional on first-bank country; zone crossings computed from the generated route | Reuses R004/R018 mechanisms; alternative-currency selection remains empirical |
| Duration | R015 fitted bank contributions, length correction, known pair residuals, stable approximate unseen-pair delays and residual noise | Additive mechanism supported; individual times are estimates and long-route pair-delay transfer is approximate |
| Amount | R001/R005–R008 level, type multipliers, bank effect, log scatter and rounding | NumPy sampling; pre-July currency median mantissas replace unknown future FX dynamics |
| Timing | Country-specific hourly mixture and complete-week weekday weights | Future weekly volume and changes in activity are not recovered; the requested row count is a run configuration |
| Accounts | New role/bank/type/residence-specific numbers; counts fitted before July | Uniform reuse within each pool approximates the unresolved account activity distribution |
| Party text | Seeded Faker 40.54.0 names/companies/addresses, ASCII rendering, 33-character structured chunks, matching engineered tokens | English-language lexical placeholders and one account-pattern family; IBAN variants, original dictionaries, locale choice and full renderer remain unresolved |
| Duplicates | Fitted 2–5 payment group sizes; copied fields, up to two hours | Supported group signature; event selection and within-window timing are approximations |
| Romance scams | Fitted 2–8 payment group sizes; individual sender, fresh victim pair, shared receiver pool, about 1.5× amount growth | Supported sequence structure; victim/pool growth and timing/noise are approximations |
| Typing mistakes | Pre-July fitted mixture of decimal shifts, applied to generated base amounts | Supported mixture; intended amount is latent, not observed |
| CEO/account-replacement scams | Receiver pool plus sender constraint for CEO scams | Partial mechanism; victim selection is approximated |
| Customer recall | Pre-July label rate, otherwise no special mechanism | Unresolved; rate-only injection is a placeholder |

Faker and NumPy are implementation tools, not evidence of which libraries Swift or Exactpro used. Exactpro's published objective of preserving financial distributions and relationships is a methodological reference; no Exactpro code or outside primary dataset is used here. [Exactpro research description](https://exactpro.com/ideas/research-papers/approach-create-synthetic-financial-transactions-dataset-based-nda-protected).

The prototype's explicit scaffolding choices include approximately 1,200 scam-pool accounts per 10 million requested rows (minimum 32), evenly spaced pool birth times, a recency exponent of 0.4, 75% business receivers in that pool, exponential romance gaps with a 216-second mean, uniform duplicate delays inside two hours, and log-noise of 0.25 around romance growth. These choices are **not recovered business rules**. Their consequences are measured in the topology, pool and timing diagnostics. Faker's four 4,096-entry name/company/address/city pools are likewise placeholders, not inferred source dictionaries.

## Reproduce

Install the pinned base environment and Faker:

```bash
.venv/bin/python -m pip install -r requirements-generator.txt
```

Keep the source read-only. Put calibration databases, frozen models and generated transaction files **outside the repository**. The model contains fitted bank-network parameters and must remain local. The model file is a Python pickle produced by this code; load only your own fitted model.

```bash
.venv/bin/python scripts/regenerate_dataset.py fit \
  --source /absolute/path/to/official_source.csv \
  --work /absolute/path/to/local/calibration \
  --model /absolute/path/to/local/model

.venv/bin/python scripts/regenerate_dataset.py generate \
  --model /absolute/path/to/local/model \
  --output /absolute/path/to/local/full-2026 \
  --rows 10000000 --seed 2026 --chunk-size 200000

.venv/bin/python scripts/regenerate_dataset.py validate \
  --work /absolute/path/to/local/calibration \
  --generated /absolute/path/to/local/full-2026 \
  --output /absolute/path/to/local/validation-2026

.venv/bin/python scripts/regenerate_dataset.py extras \
  --work /absolute/path/to/local/calibration \
  --generated /absolute/path/to/local/full-2026 \
  --output /absolute/path/to/local/validation-2026
```

Run the additional seeds with separate output directories. The recorded experiment uses 10 million rows for seed 2026 and 1 million each for seeds 7 and 42. Those smaller runs demonstrate simulation variation with larger sampling error; they are not equal-size confidence intervals. Reproducibility requires the same frozen model, package versions, seed and chunk size. Existing output directories are never overwritten.

After fitting, this single command runs that entire three-seed experiment, including primary topology/text diagnostics, in order:

```bash
.venv/bin/python scripts/regenerate_dataset.py run \
  --work /absolute/path/to/local/calibration \
  --model /absolute/path/to/local/model \
  --output /absolute/path/to/local/final-experiment
```

Generated data are Zstandard-compressed Parquet parts in the exact 21-column order. Read the explicit file list in `run_manifest.json`, rather than globbing `*.parquet`: macOS may create `._` resource-fork files on an external drive. All-row output includes every label, while amount/duration CDF comparisons use unlabelled records and state their own counts. CDF distance and total variation are descriptive distribution gaps, not classification accuracy or hypothesis-test p-values.

```bash
.venv/bin/python scripts/report_regeneration.py \
  --runs /absolute/path/to/local/validation-2026 \
         /absolute/path/to/local/validation-7 \
         /absolute/path/to/local/validation-42 \
  --output outputs/generation

.venv/bin/python -m unittest discover -s tests -v
```

## Validation and interpretation

The validator separates hard structural checks from statistical fidelity. Hard checks include row count/schema, positive finite amounts, route-derived fields, stable account attributes, token/account agreement, text line widths, anomaly group signatures and exact source-identifier overlap. Their success is a programming/integrity result, not proof of realistic payment behaviour.

The placeholder renderer's line-width contract is **not** an inferred rule for the source. R009/R010 already shows that source lines can exceed 35 characters. The extra diagnostics explicitly report IBAN-family coverage and source/generated overlong-line shares, account/pair reuse and prior scam-receiver reuse. The simulator does not supersede Jinyang's supported structured-format findings.

Fidelity diagnostics compare full-period and July marginal distributions, six joint distributions, exact amount/duration CDFs, country/type amount medians and amount tails. Joint diagnostics include an independent-column baseline constructed from original marginals: it shows how much relationship information would be lost even if individual distributions matched perfectly. It is a separate analytical baseline, not another generated dataset.

Only aggregate diagnostics and plots belong in `outputs/generation/`. The generated rows, source cache, fitted model and original identifiers are excluded from version control. See the dated execution report under `reviews/` for measured results and remaining mismatches.

The published country/type median table includes only groups with at least 300 original and 300 generated July records. Smaller-cell medians remain in local validation files and are not published as evidence.
