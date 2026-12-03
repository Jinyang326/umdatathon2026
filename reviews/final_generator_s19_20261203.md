# s19: July exchange rates and fitted text lengths written exactly (3 December 2026)

s19 replaces s18 as the third and final upload. ZIP `submission/PEARSEN_generator.zip`, SHA-256
`96174e2ad99f5455361fee6d6b04beda1074730eeae2bf8dd6d62b114a8f2742`, 17 files, 4,981,783 of 5,000,000 bytes.
[Verification](../outputs/final_round_20261203/s19/verification.json) · [Records](../outputs/final_round_20261203/s19/) ·
model built by `python scripts/make_s19_model.py S18_MODEL.pkl outputs/final_round_20261203/s19/day_rates_whole_file.csv OUT.pkl`.

## What was found and what changed

1. **Exchange rates of July.** `v7_rates` held 62 days, May and June. The generator filled July with random seven-day
   blocks of those days. The file's July rates drift: EUR goes from 1.14 to 1.20, GBP from 1.32 to 1.22. Reading the rates
   of the whole file with the same method (`notebook_support.infer_rates`) gives back the fitted May and June rates
   (median relative difference 0.00002) and 1,254 July cells with five or more supporting payments in 70 currencies.
   s19 keeps May and June and takes July from July; a July cell without support carries the day before. Daily rates are
   reference data of the file, one rate per currency and day.
2. **Fitted lengths written exactly.** The text pools are indexed by length, and a fitted length with no value of its own
   took the nearest length. A busy Martinique sender wrote a three-letter name 2,230 times where the file has two
   letters, which shifted sender texts of 16 and 17 characters and of 4 and 5 uppercase letters. With
   `party_text.exact_cut_lengths`, a missing length takes longer single words cut to that length (cuts across spaces
   changed word counts and were not kept).
3. **Unused table dropped.** `v7_text` is not read when `party_text` is in the model; 150,000 rows with and without it
   give the same file. 27 KB freed.

## Results on our scale (one million payments, leaderboard weights)

| Seed | s15 (scored 95.94) | s18 | s19 |
|---|---|---|---|
| 2026 | 93.869 | 93.912 | 93.923 |
| 7 | 93.848 | 93.886 | 93.895 |
| 42 | 93.831 | 93.862 | 93.873 |

- Against s18: text +0.030 to +0.038 (sender characters 0.051 → 0.040, uppercase 0.035 → 0.032 on seed 2026);
  features +0.007 to +0.009 (cents of USD_AMOUNT 0.0112 → 0.0095, floor 0.0060); graph unchanged (accounts and routes
  are the same as s18's). No check worse by more than the two-sample floor.
- Workshop 2 targeted checks (reference profiles rebuilt from the whole Swift file, rows with hash(blk, r) % 10 = 3, floor
  % 10 = 7), seed 2026: accounts 0.0089 (floor 0.0021), banks and routes 0.0104 (0.0101), party text 0.0083 (0.0020).
  Largest gaps: zeros in the account 0.029 sender and 0.020 receiver (floor 0.003 and 0.002), tokens per field, sender
  0.015 (0.002), payment share by account rank, sender 0.011 (0.002).

## Tested and left out

- **More one-time individual senders** (share 0.008 to 0.015, own random stream): payments per sender 0.0099 → 0.0092 and
  our totals +0.002 to +0.007, but the payment share by account rank of senders, the ranked curve the organisers named at
  Workshop 2, went 0.0112 → 0.0128 (0.011 gave 0.0118). Left out.

- **Event counts as expected.** Each event kind given its expected count over the run, instead of a Poisson count per
  chunk: ANOMALY_TYPE 0.0025 → 0.0009, but the draws after the events shift, and on seed 2026 the share of a bank's
  payments to its busiest receiver went 0.0243 → 0.0402 (seeds 7 and 42 have 0.031 and 0.043 for this check). Total
  −0.046 on seed 2026. Left out.
- **Sender counts by bank.** K scaled 0.95 and 1.05, business senders' K 0.95, individual senders' K 0.96, a larger
  spread of sender activity (1.08, 1.16): all worse on the graph checks.
- **Receivers.** Busiest receiver's share 0.64 and 0.72 (0.68 kept), more repeats to the tail (0.42): worse.

## Gaps that are not closable as measured

- **Bank codes (0.18 points above the floor on our scale).** The two Swift reference samples are random tenths of the
  file and share about a tenth of their rows. 99.8% of routes of four or more banks occur once in the file, so the
  second sample finds 10% of such payments' exact routes in the first, and a generator finds none. Two-bank routes:
  77.5% of the package's payments have a route seen in the reference against 78.5% for the second sample.

## Checks

- Only `output.csv` written, mode 0644, on three seeds; 168 to 172 seconds on two cores.
- Seed 2026 twice: the same file, SHA-256 beginning `fe244c44`.
- No Swift record of the whole file shares its time and sender account with a record of the seed 2026 output.
- `python scripts/build_s18_zip.py` on the root files and `model.pkl` gives the same ZIP; `scripts/make_s19_model.py`
  on s18's model gives the same model.
