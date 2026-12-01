# Short-duration candidate

A local candidate based on Package 2 at `47f4983`. It redistributes crowded duration values within 1–60 seconds for payments without an anomaly label, grouped by participant count. The model uses pre-July observations and a separate generated run for calibration. The sender company-name candidate is separate.

| Local team score | Before | After | Gain |
| --- | ---: | ---: | ---: |
| Seed 2026 | 91.848 | 91.954 | +0.106 |
| Seed 42 | 91.806 | 91.913 | +0.108 |

Both checks generated one million payments and verified row by row that only `TOTAL_DURATION` changed. The July short-duration distribution improved for every participant group measured. The association between duration and each endpoint bank weakened slightly.

The ZIP is 4,516,833 bytes uncompressed. It passed 14 local tests. The default output had zero full-row matches against all ten million source payments. The candidate still needs a run in the judging image.

- [Candidate ZIP](PEARSEN_short_duration_candidate.zip), containing the code and fitted calibration tables. Keep it in the private team repository.
- [Code patch](short-duration.patch), which needs the new `short_duration_curves` table in `model.pkl` to enable the adjustment.
- [Verification](verification.json), including score comparisons and the bank relationship checks.
