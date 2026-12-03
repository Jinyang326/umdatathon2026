# s18: busiest senders' text by rank, receivers swapped for payments back, one-payment pairs closing triangles (3 December 2026)

s18 is the third and final upload. ZIP `submission/PEARSEN_generator.zip`, SHA-256
`31db4b13b9a8b578fc307d97fab44d711ac1461608552b47b6ad6e18a244ff87`, 17 files, 4,988,505 of 5,000,000 bytes.
[Verification](../outputs/final_round_20261203/s18/verification.json) ·
[Records](../outputs/final_round_20261203/s18/) · [Generator rules](../PACKAGE_RULE_MAP.md)

## What it is

- **Base: pkg11_s16** (SHA-256 `1df6afbd…`), a teammate's build on s15. Its fit record (`pkg11_s16_fit`) uses payments
  before 1 July 2023 only. It adds:
  - the 20 busiest senders of each bank write every piece of their name and address with the layout, length and
    character shape seen at their rank;
  - the 12 busiest receivers of each bank and customer type keep the country seen at their rank (1,163 banks and types);
  - whole USD amounts rounded to tens and hundreds at rates that depend on the size of the amount;
  - CEO-scam amounts from the file's deviations around the expected amount;
  - the first digit of receiver account numbers as in the file;
  - Swiss, Luxembourg and Belgian parties with German and French names, and company names cut only between whole
    words;
  - refitted amount levels and bank effects, the bank second-format share and the busiest receiver's share.
- **Added from candidate e1841de4** (another build of 3 December), only the two parts that do not touch the text code:
  - `account_swap.py` and its `main.py`: a first pass without text plans swaps of receiver accounts between receivers of
    the same bank, customer types, country, account format and number of zeros; the second pass writes `output.csv`.
    Every account keeps its number of payments, so all 70 of our checks and 182 Theil's U pairs are unchanged; only
    the joined account network changes. Targets: payments back 0.829% of account pairs, 568,000 triangles and rank
    correlation 0.715, values of a Swift sample of one million payments.
  - `bank_network.py` with `bank_clustering_swap_s16`: one-payment bank pairs are rewired inside the same pair of
    countries until banks that share partners close triangles as in the file (average clustering 0.457, a whole-file
    value); every bank keeps its number of partners and of payments back.
  - Two switches in `synthetic_generator.py` (`init_text`, `skip_text`) for the first pass.
- Not taken from e1841de4: its text, locale, scam routing and duration changes. They conflict with pkg11's
  `party_text.py`, and on our checks they made punctuation in the details worse on all three seeds and moved
  Theil's U gaps of the anomaly type the wrong way on two seeds.

## Results on our scale (one million payments, leaderboard weights)

| Seed | s15 (scored 95.94) | pkg11 | pkg11 + receiver swap | s18 |
|---|---|---|---|---|
| 2026 | 93.869 | 93.903 | 93.903 | 93.912 |
| 7 | 93.848 | 93.879 | 93.879 | 93.886 |
| 42 | 93.831 | 93.851 | 93.851 | 93.862 |

- s18 against pkg11: graph +0.041, +0.025, +0.044; features +0.003 on all seeds; text within ±0.0014. No check worse
  by more than the two-sample floor; Theil's U mean gap slightly lower on all three seeds.
- Largest single change: receiver accounts per receiving bank 0.0136 → 0.0110 (floor 0.0085), seed 2026.
- Sender text (pkg11's change): uppercase letters of ORDERING_DETAILS 0.056 → 0.035 on seed 2026 (floor 0.006).

## Joined account network, seed 2026

Jensen-Shannon distance to Swift sample 0; the second Swift sample is the floor
([records](../outputs/final_round_20261203/s18/account_network/), `scripts/account_network_shape.py`).

| | Degree | k-core | PageRank | PageRank, weighted | Payments back | Triangles | Average clustering |
|---|---|---|---|---|---|---|---|
| Second Swift sample | 0.0025 | 0.0223 | 0.0046 | 0.0042 | 0.832% | 590,957 | 0.0052 |
| s15 | 0.0127 | 0.0298 | 0.0260 | 0.0230 | 0.702% | 511,475 | 0.0045 |
| pkg11 | 0.0135 | 0.0275 | 0.0167 | 0.0155 | 0.728% | 531,333 | 0.0046 |
| s18 | 0.0115 | 0.0266 | 0.0153 | 0.0146 | 0.816% | 526,805 | 0.0058 |

Swift sample 0: payments back 0.827%, 588,227 triangles, average clustering 0.0054.

## Checks

- Only `output.csv` written, mode 0644, on three seeds; 159 and 161 seconds on two cores when run alone, peak memory 1,186 MB.
- Seed 2026 twice: the same file, SHA-256 beginning `d0b6b7c3`.
- No Swift record of the whole file shares its time and sender account with a record of the seed 2026 output.
- `python scripts/build_s18_zip.py` on the root files of the repository and `model.pkl` from the ZIP gives the same ZIP.
- 111 unit tests pass.

## Leaderboard

Not scored yet. The written rule is that the third upload counts as the team's output; its score is shown only to the
team. The slides give the second upload's score (95.94, fourth on 3 December, 0.31 behind first) until s18 is scored.
