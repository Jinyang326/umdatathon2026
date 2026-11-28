# Generator change P5: the receiver is chosen before its address shows a country (tested, not passed)

Card P5 in [`reviews/final_round_test_cards_20261128.md`](../../../reviews/final_round_test_cards_20261128.md);
result in [`reviews/final_round_results_20261128.md`](../../../reviews/final_round_results_20261128.md).
The change raised the share of a bank's July payments to its busiest earlier receiver from 10.1% to 12.4% (the file:
17.0%), but four comparisons on the receiver's country got worse by more than the card allows (up to 0.45 points).
It is kept here; the generator files in the repository root are unchanged (version 10).

To repeat the run, from a clean checkout of the repository root:

```sh
git apply scripts/final_round_20261128/p5_receiver_repair/generator_hooks.patch
cp scripts/final_round_20261128/p5_receiver_repair/p5_fidelity.py .
python scripts/regenerate_dataset.py refine --work "$CALIBRATION" --base-model "$V10_WORK/model" \
  --route-candidate p5-fidelity --output "$P5_WORK/model"
for seed in 2026 7 42; do
  python scripts/regenerate_dataset.py generate --model "$P5_WORK/model" --seed "$seed" --rows 10000000 --output "$P5_WORK/run-$seed"
  python scripts/regenerate_dataset.py validate --work "$CALIBRATION" --generated "$P5_WORK/run-$seed" --output "$P5_WORK/validation-$seed"
done
python scripts/regenerate_dataset.py validate --work "$CALIBRATION" --generated "$V10_WORK/run-2026" --output "$P5_WORK/v10-revalidation-2026"
```

`$V10_WORK/model` is the final version 10 model (`model_sha256` beginning `76d23791`). The last command checks that
the patched validator gives the same results on a version 10 file. Afterwards run, from `scripts/final_round_20261128/`,
`generated_checks.py generated_checks_p5 p5-seed-2026=... p5-seed-7=... p5-seed-42=...`, `receiver_concentration.py`
and `p5_report.py $V10_WORK $P5_WORK`, then undo the patch with
`git checkout synthetic_generator.py scripts/regenerate_dataset.py` and remove the copied file.

The patch changes three places:
- `synthetic_generator.py`, generation: the receiver's country from addresses that show a country; after the
  account is chosen, the address of the pair leaves the country out (no country line, no city, no street).
- `synthetic_generator.py`, validation: the receiver's country read as in the calibration database; an account
  counts as showing two countries only when two are written.
- `scripts/regenerate_dataset.py`: the `p5-fidelity` refinement.
