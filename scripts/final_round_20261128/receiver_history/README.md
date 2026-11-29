# Receiver country from earlier address history

This experiment fits receiver profiles from the visible country recorded against each pre-July account. The source account keys are used locally to link the records and assign anonymous ranks. They are discarded after fitting. A separate receiver group covers accounts that show no country before July.

The three-seed test starts from the pooled V10 parent whose model SHA-256 begins `76d23791d4e47a82`. See the [test card](../../../reviews/receiver_history_test_card_20261129.md) for the measures and pass criteria. The experiment uses the same 10-million-row exposure, seeds and 44 distribution comparisons as V10, plus both address measures from the T9 audit.

To reproduce, use a fresh worktree at `55a2f88` and the existing generator Python environment. Copy this directory to a temporary location accessible from the worktree and set `EXPERIMENT_CODE` to that path. Set `CALIBRATION` to the source cache directory, `V10_POOLED` to the directory containing the pooled V10 model, runs and validations, and `RECEIVER_TRIAL` to an empty output directory with space for the model and generated Parquets.

```sh
git apply "$EXPERIMENT_CODE/generator_hooks.patch"
cp "$EXPERIMENT_CODE/receiver_history_fidelity.py" .
cp "$EXPERIMENT_CODE/receiver_history_report.py" .
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" \
  --base-model "$V10_POOLED/model" --route-candidate receiver-history --output "$RECEIVER_TRIAL/model"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$RECEIVER_TRIAL/model" \
    --seed "$seed" --rows 10000000 --output "$RECEIVER_TRIAL/run-$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" \
    --generated "$RECEIVER_TRIAL/run-$seed" --output "$RECEIVER_TRIAL/validation-$seed"
done
python scripts/regenerate_dataset.py validate --work "$CALIBRATION" \
  --generated "$V10_POOLED/run-2026" --output "$RECEIVER_TRIAL/v10-revalidation-2026"
python receiver_history_report.py "$CALIBRATION/official_source.csv" "$V10_POOLED" \
  "$RECEIVER_TRIAL" "$RECEIVER_TRIAL/receiver_history_report.json"
```
