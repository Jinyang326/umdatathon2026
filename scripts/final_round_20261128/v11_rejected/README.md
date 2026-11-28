# Generator change V11 (tested and rejected)

Card V11 in [`reviews/final_round_test_cards_20261128.md`](../../../reviews/final_round_test_cards_20261128.md);
result in [`reviews/final_round_results_20261128.md`](../../../reviews/final_round_results_20261128.md).
The change did not meet its pass mark, so it is kept here and the generator files in the repository root are
unchanged (version 10).

To repeat the run, from the repository root:

```sh
git apply scripts/final_round_20261128/v11_rejected/generator_hooks.patch
cp scripts/final_round_20261128/v11_rejected/v11_fidelity.py .
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" --base-model "$V10_WORK/model" \
  --route-candidate v11-fidelity --output "$V11_WORK/model"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$V11_WORK/model" --seed "$seed" --rows 10000000 --output "$V11_WORK/run-$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" --generated "$V11_WORK/run-$seed" --output "$V11_WORK/validation-$seed"
done
```

`$V10_WORK/model` is the final version 10 model (`model_sha256` beginning `76d23791`). Afterwards run
`generated_checks.py generated_checks_v11 ...` and `v11_report.py` from `scripts/final_round_20261128/`, then
undo the patch with `git checkout synthetic_generator.py scripts/regenerate_dataset.py` and remove the copied file.
`test_v11_fidelity.py` holds the unit tests of the change.
