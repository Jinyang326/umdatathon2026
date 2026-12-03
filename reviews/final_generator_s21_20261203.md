# s21: the third and final upload (3 December 2026)

| | |
|---|---|
| Package | `submission/PEARSEN_generator.zip`, SHA-256 `c11f11ed9bc8d41c0ec0398a9ab01664feffdd71a857ec9f66668204bdbfe8df` |
| Size | 17 files, 4,950,690 bytes uncompressed (limit 5,000,000), 2,277,890 compressed |
| Leaderboard | **96.05** (second upload, s15: 95.94; first scored upload: 95.83). The three group scores of the third upload are not recorded here |
| Our scale, seeds 2026, 7, 42 | 93.9294, 93.9078, 93.8851 (s20: 93.9237, 93.8952, 93.8730); two Swift samples: 94.319 |
| Keep rule | Better on all three seeds; no check worse than the difference between two Swift samples on any seed |

The package was built by a teammate's tool outside this repository, starting from s20, and uploaded before it was checked
here. The checks below were run afterwards on the uploaded file.

## What changed against s20

| Change | Where | Table in `model.pkl` |
|---|---|---|
| IBAN check digits are the last six digits modulo 97; one serial per account | `generation_refinements.py` | `iban_mod97_s21` |
| Receiver swap rewritten: a first pass without text plans the swaps on the whole account network (payments back, triangles, small groups) | `account_swap.py`, `main.py` | `account_swap_s16` (new targets) |
| Durations of Covered payments by number of banks | `synthetic_generator.py` | `v7_duration_covered` |
| Scam routes by event and scam durations | `payment_fidelity.py`, `synthetic_generator.py` | `event_routing_s16`, `scam_duration_quantiles` |
| Last day of the file: hours of the day up to the last payment | `synthetic_generator.py` | `source_end`, `last_day_hour_p` |
| Non-USD amounts rounded to units | `notebook_support.py` | `amount.p_sig2_nonusd`, `amount.p_whole_nonusd` |
| Numbered lines by country | `party_text.py` | `party_text.country_numbered_prob` |

The calibration of durations now acts before a duration is rounded to whole seconds; the unit test allows one second.

## The IBAN rule

In the Swift file the two check digits of an IBAN equal its last six digits modulo 97 in all 10,847,666 IBAN places
(sender before July 3,867,493; sender in July 1,575,138; receiver before July 3,839,265; receiver in July 1,565,770).
s20 followed the rule in 3,493 of 544,971 sender places (0.64%). Writing the check digits from the serial alone made
2,473 of 234,109 IBAN accounts identical and lowered our total by 0.0126 and 0.0077 on two seeds; s21 gives each account
of a bank its own serial, and all 1,085,343 IBAN places of its seed 2026 output follow the rule.

## Checks on the uploaded file

- **Run.** Linux, the organisers' library versions: 226 to 324 seconds on two cores (the longer runs had scoring jobs
  alongside), peak memory 1,350 MB; 73 seconds and 1,379 MB on the Mac. The run writes `output.csv` and nothing else.
- **Repeat.** A second run on the same machine gives the same file (cloud `3c263912…`, Mac `c8bc2b61…`). Between the two
  machines the account numbers differ and the other 16 columns are identical: the order in which a bank's accounts get
  their serials comes from a sort that is not stable. This does not change any score; a stable sort
  (`np.argsort(..., kind='stable')`) removes it and was not in the uploaded file.
- **Swift records.** None of the 10,000,000 Swift records shares time, sender account and receiver account with a
  generated record.
- **Scale.** Mean distance over the 70 checks, seed 2026: 0.0357 (two Swift samples 0.0294). Theil's U mean gap 0.00082,
  0.00075 and 0.00089 on the three seeds.
- **Rebuild.** `scripts/build_s21_zip.py` writes the same 17 files; the compressed bytes depend on the machine's zlib
  (2,277,890 on the Mac that built the upload, 2,319,750 in the cloud).

Records: [`outputs/final_round_20261203/s21/`](../outputs/final_round_20261203/s21/).

## Not uploaded

- s21c (`8b7bad3f…`): the first stage of the same build with the stable sort; 93.9242, 93.8963, 93.8733 on our scale.
- Check digits from the serial alone (`2193f70e…`): rejected, see above.
- City join and post codes by role (text variants): not kept.

## Still open

Sender text (letters, characters, words), city and post-code lengths by country, a sender's reference line on every
payment or none, anomaly type by sending bank, and the cents of USD amounts.
