# Entry point, account layout check and pitch wording (30 November 2026, night)

## Entry point of the package

At the second workshop the organisers said the problem statement's wording on the entry point was unclear and
that they look for the usual pattern of calling a Python file. `main.py` now also names its entry function
`main` (`main = __main__`). Nothing else in the package changed: the 13 generator modules and `model.pkl` are
the same bytes as in the package before (SHA-256 beginning `14008a8a`).

| Check | Result |
|---|---|
| ZIP | SHA-256 `7a9fa9664b9f09c378353954d57cd0c59378ed0c0f8a958663c27068aeef6cd6`, 4,840,972 bytes uncompressed, 15 files |
| `python main.py`, run from another folder, in the judging image | exit 0, output SHA-256 beginning `1c17330c` |
| `import main; main.__main__()`, in the judging image | exit 0, the same output |
| `import main; main.main()`, in the judging image | exit 0, the same output |
| Seeds 7 and 42, Linux x86-64 | the recorded output bytes |
| Unit tests | 90 pass |

Record: [verification.json](../outputs/final_round_20261130/submitted/verification.json).

## Account layout

[`scripts/account_layout_check.py`](../scripts/account_layout_check.py) on the whole Swift file and the seed 2026
output ([account_formats.json](../outputs/final_round_20261130/submitted/account_formats.json)):

| Account column | IBAN share | IBANs of 28 characters | IBANs with the bank's four digits, eight zeros and six digits |
|---|---:|---:|---:|
| Swift, sender | 54.43% | all 5,442,631 | all 5,442,631 |
| Swift, beneficiary | 54.05% | all 5,405,035 | all 5,405,035 |
| Generated, sender | 54.43% | all 544,326 | 0 |
| Generated, beneficiary | 53.98% | all 539,786 | 0 |

- The IBAN share and the IBAN length already match, so the IBAN body does not cause the distance in the character
  count of the account columns (0.096 sender, 0.110 beneficiary). That distance comes from the other account
  formats, whose lengths come in a different mix (beneficiary, Swift then generated: 18 characters 11.1% and 13.0%;
  23: 9.3% and 13.6%; 15: 8.8% and 12.3%; 16: 8.3% and 6.3%; 26: 7.0% and 10.7%).
- The IBAN body is a second, separate gap: the file writes the first four characters of the party's bank code,
  eight zeros and six digits; the package writes random digits. The local scorer counts characters by class and
  does not see it.
- The six digits are not a running number: within a bank the highest value is far above the number of accounts
  (median ratio about 28,000; values from 0 to 999,994). 4,294 banks have IBAN accounts.
- The pitch named the IBAN body as the cause of the character-count distance. Slide 11 now names the mix of the
  other formats, and lists the IBAN body as a next step.

## Pitch wording

Sentences that repeated the task or the briefing, described the slides or how they were made, or carried a
disclaimer were rewritten as content or removed, on the slides and in the speaker notes. Slide 1 now states
three findings and the distance to the file. Slide 5 gives the count behind its claim: 957,725 of 1,065,699 July
payments on routes of three or more banks used a bank pair seen before July, and the pair gave the payment type
for every one. Slide 10 gives the leaderboard weights announced at the second workshop (feature distributions
65%, graph properties 20%, text 15%) in place of the sentence that said no weights were published. Our readings
on slides 5 and 6 carry the same label as on slide 7.
