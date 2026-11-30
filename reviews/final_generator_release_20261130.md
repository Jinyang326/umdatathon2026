# Grand Finale generator and pitch

The frozen pooled V10 model is 761,087,909 bytes. The final-round package uses a smaller fit derived from its reference distributions. It contains a root `main.py` with callable `__main__()`, writes `output.csv` beside it, and exports the 20 source columns after removing `DISCLAIMER`. Generation uses NumPy, pandas, SciPy, Faker and Python’s SQLite and CSV modules.

## Model and calibration

The compact fit keeps the country, payment size, calendar and event parameters. It reduces the endpoint catalogue to a weighted subset, prunes the intermediate-bank tables and narrows the array types. Account format probabilities share a table by role, party type and country. The removed bank- and account-level tables explain some of the fidelity trade-offs from the size limit. The full pooled V10 fit remains the research comparison.

The routing experiment fits singleton and repeat rates on a deterministic one-tenth sample of the pre-July file. It uses 16–30 June as the later fit window and keeps the start bank, destination country and route length for each proposed replacement. The generator draws one-off pairs from unused endpoint combinations and tracks a separate pool for recurring pairs. It applies the existing payment-type and currency rules on the resulting route. The July comparison uses a previously explored period.

## Reproduce the comparison

Fit locally using the organiser’s calibration database and the pooled V10 parameters whose SHA-256 begins `76d23791`.

```bash
python scripts/compact_final_model.py /path/to/pooled/model.pkl compact-text.pkl
python scripts/fit_endpoint_novelty.py /path/to/source_profiles.duckdb compact-text.pkl v12-exposure.pkl
python scripts/build_final_zip.py compact-text.pkl PEARSEN_compact.zip
python scripts/build_final_zip.py v12-exposure.pkl PEARSEN_v12.zip
```

Extract each ZIP and call `main.__main__()` in the extracted root. For additional seeds, call
`main.write_csv(model, output, seed=seed)` with the fitted model loaded in the local environment.
Evaluate each CSV against the organiser’s file at the matching seed.

```bash
python scripts/evaluate_final_generator.py /path/to/official_source.csv output.csv report.json --seed 2026 --exact-overlap
```

The evaluator reports Jensen–Shannon distance for individual, text and graph features, and absolute differences in directional Theil’s U. Equal-sized source samples provide a reference for sampling variation. The graph metrics count new July endpoint pairs on routes with at least three banks, with the earlier records present in each sample. Swift’s exact feature transformations and weights are unspecified.

The candidate must lower both the new-pair and single-use-pair errors on every seed. For each protected route distribution, the permitted increase in Jensen–Shannon distance is the greater of source-to-source variation at that seed and the baseline’s range across seeds. The summary script compares the complete reports. The live deck reads the resulting summary and its package measurements.

## Comparison and release decision

Medians across seeds 2026, 7 and 42. Each generated file and each original reference sample has 1,000,000 rows.

| Measure | Swift sample | Full pooled V10 | Compact baseline | Compact V12 |
|---|---:|---:|---:|---:|
| New July endpoint pairs, routes of three or more banks | 34,727 | 30,192 | 119 | 39,330 |
| Of those, used once in July | 32,293 | 27,722 | 47 | 38,712 |
| July unlabelled payments going to each bank’s most-used receiver, payment-weighted across banks | 18.13% | 11.68% | 4.51% | 8.35% |
| Median Jensen–Shannon distance across compared features | — | 0.0090 | 0.1054 | 0.1055 |
| Median absolute gap across directional Theil’s U comparisons | — | 0.00029 | 0.00249 | 0.00247 |

Compact V12 reduces both pair-count errors on all three seeds and passes the routing checks. It generates too many new pairs in July. Full V10 is closer on the overall distance measure and exceeds the package limit. The receiver-popularity and party-text gaps also remain in the compact package. The [comparison JSON](../outputs/final_round_20261130/) contains the individual seeds and baseline sampling variation.

## Package verification

The selected ZIP weighs **4,669,186 bytes uncompressed**. Two network-disabled runs of its extracted root in `quay.io/jupyter/scipy-notebook` with the five additions listed by Swift produced **1,000,000 rows and 20 columns** in **25.5 and 26.4 seconds**. Both outputs have the same SHA-256. The exact-record check compared all 20 parsed fields against the full Swift file and found **zero matches**. The Docker run also replicated the local seed-2026 routing counts. The three-seed similarity table uses the local evaluation environment. The [verification manifest](../outputs/final_round_20261130/summary.json) records the image digest, the package and output hashes, and the library versions.

The generator ZIP and versioned pitch are backed up under PEARSEN Final Round Working Backup in Documents. The repository contains the build scripts, the pitch and aggregate evaluation results.

## Pitch

Superseded on 30 November 2026: the [aligned package](final_generator_alignment_results_20261130.md) replaced this
package, and the live pitch now has 13 slides on it (see [slides/v5/README.md](../slides/v5/README.md)). The two
paragraphs below describe the nine-slide pitch of 29 November.

The nine-slide [live pitch](../slides/v5/out/UMDAC_2026_PEARSEN_final_pitch.pdf) traces one payment through the generator and illustrates the routing rule with a three-bank example. A paired dot plot compares romance-scam opening amounts across three seeds. A table distinguishes the historical new-pair estimate from generated counts. The bar chart compares one-off pairs at the one-million-payment submission scale.

The [hourly audit](../outputs/final_round_20261130/clock_comparison.json) supplies the UTC chart on slide 7. In the seed-2026 sample, 18.7083% of Swift payments started from 19:00 through 23:59 UTC, compared with 0.0013% in packaged V12. A separate build that widens the integer used for hour arithmetic generated 18.7533%. Across all three seeds, the correction improved the hourly distribution and preserved the multiset of the other 19 fields. Slide 8 reports the measurements for the V12 ZIP in the working Submission folder. The PowerPoint speaker notes allocate 14 minutes, leaving one minute for transitions. The [V5 evidence deck](../slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf) supports questions.
