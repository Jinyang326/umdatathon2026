# s20: company keywords at their fitted length (3 December 2026)

s20 replaces s19 as the third and final upload. ZIP `submission/PEARSEN_generator.zip`, SHA-256
`bd803117ec557385bbdbcf0f225288797367b5be5e29609388bd5a2e6c3e5ce2`, 17 files, 4,988,396 of 5,000,000 bytes.
[Verification](../outputs/final_round_20261203/s20/verification.json) · [Records](../outputs/final_round_20261203/s20/) ·
model built by `python scripts/make_s20_model.py S19_MODEL.pkl OUT.pkl`.

## What was found and what changed

1. **Company keywords at their fitted length.** In the TOKENS columns of the file, `<company_keyword:N>` marks the word
   after a company's first word: `BIJEONSOPEUTEU` (14), `PANTOJA-VILLEGAS` (16), `<<KOMAROV-PETROV>>` (18),
   `WEONDEOJEONGBOTONGSIN` (21). In the file they go up to 29 characters (Korea, North Korea, Mexico, Ukraine and
   others); the package wrote at most 18, because a fitted length longer than any word of the pool took the longest one. With
   `party_text.exact_join_lengths = 40`, a company keyword longer than any pool word is a surname of that length or two
   surnames joined by a hyphen, as in the file.

   | Company keyword lengths (distance to a Swift tenth) | s19 | s20 | Two Swift tenths |
   |---|---|---|---|
   | Sender | 0.109 | 0.040 | 0.010 |
   | Receiver | 0.172 | 0.116 | 0.012 |

   Record: [`company_keyword_lengths.json`](../outputs/final_round_20261203/s20/company_keyword_lengths.json)
   (`scripts/company_keyword_lengths.py`).

Every column except the four party text columns is the same as s19's on seed 2026 (the other 16 columns of all
1,000,000 rows compared); 14,587 rows differ, all in party text.

## Results on our scale (one million payments, leaderboard weights)

| Seed | s15 (scored 95.94) | s19 | s20 |
|---|---|---|---|
| 2026 | 93.869 | 93.923 | 93.924 |
| 7 | 93.848 | 93.895 | 93.895 |
| 42 | 93.831 | 93.873 | 93.873 |

- Against s19, unrounded: +0.0007, +0.0001, +0.0003; text +0.0010 to +0.0046 points, graph and features unchanged. No
  check worse by more than the two-sample floor.
- Workshop 2 token checks, seed 2026: token types, sender 0.0028 → 0.0027; pairs of consecutive token types, sender
  0.0091 → 0.0090; tokens per field unchanged (0.0146 sender, 0.0103 receiver).

## Found and tested, left out

- **A sender's extra line, by kind** ([`sender_extra_line.json`](../outputs/final_round_20261203/s20/sender_extra_line.json)).
  In the file, a reference line of characters or numbers at the end of a sender's details is on every payment of that
  sender or on none: among senders with eight or more payments in a tenth of the file, 594,193 payments belong to
  senders that never have one and 156,875 to senders that always have one, and no sender in between. Its characters
  change from one payment to the next (the most common line of a sender is 20% of its payments). A line of free words
  comes on about one payment in five for most senders. The package has both kinds come and go: 305,356 payments belong
  to senders with a reference line on about a tenth of their payments. `party_text.sender_t3_split` (in the code, off)
  gives the file's pattern (590,902 never, 153,917 always), but on three seeds of the whole package our totals moved
  +0.0004, −0.0014 and +0.0009 against s19: sender digits (ORDERING_DETAILS, digits +0.0011 to +0.0032) and the letters
  of the tokens moved away from the file. Left out.
- **Words joined for every piece** (cities, streets, names): sender text 0.02112 → 0.02107, receiver text 0.01362 →
  0.01383 on a fast check; uppercase letters worse on both sides. Only company keywords kept.
- **Thinner scam groups.** In a tenth of the file, 246 romance payments come from 200 victims at 134 banks; in the
  package, 184 come from 38 victims at 29 banks, because a generated million keeps whole series. Anomaly type given the
  sending bank: Theil's U 0.339 against the file's 0.302. A quick test that kept one payment per victim and relabelled
  others at random moved the anomaly checks further from the file (sum of ten anomaly gaps 0.089 → 0.217), and changing
  series sizes in the generator shifts every later random draw. Not changed.
- **More triangles in the account network.** The receiver swap reaches 526,805 triangles against its target of 568,000
  (the file's tenths: 588,227 and 590,957), while average clustering is already above the file's (0.0058 against
  0.0052 and 0.0054). Not changed.

## Checks

- Only `output.csv` written, mode 0644; seeds 2026, 7 and 42.
- Seed 2026 twice: the same file, SHA-256 beginning `fe04515f`; 201 and 208 seconds on two cores, peak memory 1,183 MB.
- Time, routes, accounts and amounts are the same as s19's, so s19's check holds: no Swift record of the whole file
  shares its time, sender account and receiver account with a record of the seed 2026 output.
- `python scripts/build_s18_zip.py` on the root files and `model.pkl` gives the same ZIP; `scripts/make_s20_model.py`
  on s19's model gives the same model.
