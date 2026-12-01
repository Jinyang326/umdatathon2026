# Sender company name length candidate

The patch draws company-name lengths for senders from the observed length distribution. It keeps the original generated name whenever a replacement would change the number of output lines or the positions of wrap markers. The row-by-row check found changes only in `ORDERING_DETAILS` and `ORDERING_TOKENS`.

| Local team score | Before | After | Gain |
| --- | ---: | ---: | ---: |
| Seed 7 | 91.827 | 91.862 | +0.035 |
| Seed 42 | 91.806 | 91.833 | +0.028 |

Each run generated one million payments. The 23 workshop checks produced identical results. The default one-million-row output had zero full-row matches against all ten million source payments. The package passed 14 local tests and ran in all three entry-point forms. These numbers come from the team's local evaluator.

- [Patch](sender-company-length.patch) for `party_text.py`. `git apply --check` passed against the code in Package 2 at `47f4983`. The benchmark was run on the locally rebuilt `9ef760d` baseline. Package 2 with the patch still needs a fresh benchmark and a judging-image run.
- [Local candidate ZIP](PEARSEN_sender_company_length_local.zip) used in the checks. It is 4,513,564 bytes uncompressed. Keep it inside the private team repository.
- [Verification](verification.json) and [workshop checks](targeted-verification.json).

Apply the patch to a copy of the selected package before benchmarking it. The official submission package remains under `submission/`.
