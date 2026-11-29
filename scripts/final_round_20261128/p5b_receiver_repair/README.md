# Generator change P5b: receiver repair, second version (tested, not passed)

Card P5b in [`reviews/final_round_test_cards_20261128.md`](../../../reviews/final_round_test_cards_20261128.md);
result in [`reviews/final_round_results_20261128.md`](../../../reviews/final_round_results_20261128.md). The busiest
receiver's share rose to 12.2% (file 17.0%, version 10 10.1%), but four receiver-country comparisons got worse by up
to 1.09 points. The generator files in the repository root are unchanged (version 10).

To repeat, follow [`../p5_receiver_repair/README.md`](../p5_receiver_repair/README.md) with this folder's patch and
`p5b_fidelity.py`, the refinement `--route-candidate p5b-fidelity`, `generated_checks.py generated_checks_p5b ...` and
`p5b_report.py $V10_WORK $P5B_WORK`. The patch changes the same places as P5: the receiver's country is the home
country of the receiving account; afterwards, for payments whose country is not the bank's, the address of the pair
leaves the country out with a probability fitted for each pair of bank countries; the validator reads the receiver's
country as in P5.
