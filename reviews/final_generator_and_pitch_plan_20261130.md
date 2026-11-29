# PEARSEN final-round generator and pitch plan

30 November 2026 · Baseline `fd98f96` on `final-round`. V10 is the research baseline. V11 was [tested and rejected](../scripts/final_round_20261128/v11_rejected/README.md). V12 is the proposed routing experiment. The [release notes](final_generator_release_20261130.md) record the completed comparison and the live pitch.

## 1. Get a runnable baseline to the judges

Start the ZIP entry point, CSV header test and pitch outline immediately. The external Backup volume was unmounted during planning. Reconnect it to measure the frozen V10 model and access the original data for comparisons.

- Inventory uncompressed bytes by module and parameter table. If the fitted model exceeds the remaining budget, measure which tables dominate. Try sparse counts and shared lookup tables first. If a smaller representation changes sampling, score that change separately before testing new routes.
- Package the complete Python source and required reference data. Have root `main.py` expose a no-argument `__main__()` and write root `output.csv` in chunks. Check DuckDB availability in the specified Jupyter SciPy image. If necessary, port the output renderer to available libraries and compare small seeded runs against the research renderer, including multiline party text, empty labels and tokens.
- Test the extracted ZIP in the judging environment on laptop-class hardware. Record the image digest, uncompressed bytes, elapsed time and output fingerprint. Read the output with a CSV parser. Require 1,000,000 data records, the 20 source fields in order after removing `DISCLAIMER`, a total package size within 5 MB, and a run within 60 minutes. Repeat the fixed-seed run to check reproducibility. Compare all 20 fields with the source for exact overlap, confirming any hash hits by comparing full records. Keep the passing ZIP as the fallback.

## 2. Measure the baseline before changing the model

Build a local approximation of Swift’s evaluation. Record sampling, bins, null handling and feature definitions before comparing candidates. Use equal-sized source and generated samples, covering the same date span. Repeat source-to-source comparisons to show ordinary sampling variation. For new links and repeat activity, preserve time order and match both historical and later payment counts. July results are retrospective.

| What to measure | First comparisons |
|---|---|
| Individual features and text | Jensen–Shannon distance for categorical frequencies and numeric histograms with shared bins. For addresses and tokens, start with missingness, characters, lines and digits. Report rare anomaly categories separately. |
| Dependencies | Directional Theil’s U in both directions for meaningful feature pairs, including party type and amount band, route geography and currency, and route length and duration band. |
| Graph structure | New and single-use endpoint pairs, recurring-pair frequency, corridor shares, bank degree, top-one and top-ten receiver shares, and sender–payee repeats. |

Save per-metric results for seeds 2026, 7 and 42. Retain the historical structural and distribution checks. Publish the local results separately from a leaderboard score, since Swift has not supplied its exact feature transformations or weights.

## 3. Run one routing experiment

V10 generates 31,494–31,699 new July endpoint pairs seen once on routes with at least three banks. The file has 85,902. At the observed July payment volume, earlier frequencies estimate 85,974. This gives us a target for how many pairs should emerge. We still need a way to generate plausible endpoints. [Recovery evidence](recovery_followup_20261129.md)

1. Fit the rate of new pairs and their repeat frequencies on earlier windows. Reuse established pairs for recurring traffic. For new pairs, draw compatible endpoints within a country corridor, track their identities, and allow the fitted fraction to recur. Derive the target for the exposure in each run.
2. Compare V12 against the packaged baseline at one million rows per seed. Before inspecting V12, set the acceptable regression ranges from source-sample variability and baseline seed spread. Compare absolute errors in new and single-use pairs. Also check route length, corridors, Covered transfers, conversions, duration, structural checks, size and runtime.
3. Adopt V12 if both target errors shrink consistently across the three seeds and the protected measures stay within the agreed ranges. Otherwise retain the passing baseline and document what worsened. If time permits, select **one** further experiment from the measured gaps. A receiver experiment must check popularity, country mix, new links and sender repeats together. An address experiment must improve text statistics while preserving account identity and country relationships.

## 4. Rebuild the live pitch around generator decisions

Draft blocks 1–3 alongside packaging. Populate the final two blocks from the exact release candidate. Use the [current 15-slide pitch](../slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf) as the source material. The blocks below total 14 minutes, leaving one minute for transitions.

| Minutes | What the audience sees | Use from the current pitch |
|---|---|---|
| 0–2 | The challenge, followed by a diagram tracing one payment from its route and currency through its parties, amount, duration and output fields. Follow the code’s draw order. | Rework the opening. Bring the generator forward from slide 11. |
| 2–5 | Routing and currency. Show one chart, the business interpretation, the simpler explanation tested, and the exact generator decision the evidence supports. | Combine slides 4–5. Keep “How we found and tested it.” |
| 5–8 | A second design choice with measured consequences. Use the romance-scam opening amount. Show the source and the V9/V10 comparison, with its sample and period. Explain why the opening draw and subsequent growth are modelled separately. | Adapt slide 9 using the [matched experiment](v10_20261119.md). Move the operational fraud-review example on slide 13 to backup. |
| 8–12 | The as-submitted ZIP and its results. Show measured size, runtime, reproducibility, overlap and a compact fidelity comparison. Include a chart of source, baseline and routing candidate at the same exposure, even if the baseline wins. | Rework slides 11–12. Use an official leaderboard score only after one is returned. |
| 12–14 | Which relationships the selected generator reproduces, its largest remaining miss, and the evidence behind the team’s release decision. | Use slides 2–3 and 14–15 for relevant methods and citations. Put additional feature charts, full results, references and Tableau lookup in backup for questions. |

The rule examples cover insight quality (30%) and economic reasoning (10%). The measured output covers generator performance (25%). Matched comparisons, rejected alternatives and the overlap test support evidence and data integrity (20%). One diagram, legible charts and two timed rehearsals support communication (15%). Export the live deck to PDF and check every chart against the saved run.

## Release decision

Keep a manifest linking the ZIP fingerprint, code revision, evaluation results and deck. Confirm the leaderboard cutoff with the organisers. Allow 60–120 minutes for feedback and time to act before that cutoff. At most three uploads are available. The first two scores are public and the third submission is final. Reserve the final attempt for the selected, locally verified ZIP. Stop development when further changes cannot be tested and rehearsed in the time available.
