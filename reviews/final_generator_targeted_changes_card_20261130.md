# Test card: account numbers, route rule and currency (30 November 2026, written before any run)

Baseline: the submitted package (`submission/PEARSEN_generator.zip`, SHA-256 beginning `7a9fa966`), seeds 2026, 7
and 42, run on the Mac outside a container (Faker 40.54.0; the judging image has 40.63.0, which changes party
text in about 827 of one million payments). Every candidate runs on the same machine with the same seeds.

Measures, on one million payments per seed:
- `scripts/score_like_leaderboard.py`: 70 Jensen-Shannon features in five families, Theil's U on 182 column
  pairs, against a Swift sample of the same size, with two Swift samples as the floor.
- `scripts/score_targeted.py` (new): the checks the organisers named at the second workshop and the local
  scorer lacked: kind and layout of account numbers, length of the other account formats, zeros in the account,
  payments per account and payment share by account rank, the same for sending, receiving and middle banks, bank
  count, token types and pairs of consecutive token types in party text, and Theil's U of the bank count given
  the sending bank, of the middle bank given the first bank and given the currency, of the currency given the
  sending bank and of the receiving bank given the sending bank. Reference: every tenth payment of the Swift
  file (rows 3, 13, ...); floor: a second, disjoint tenth (rows 7, 17, ...).

Rules for every card:
- One change per run. A change is kept only if it passes its own rule on all three seeds and no family of
  either scorer gets worse by more than 0.003 in mean distance, the Theil's U mean gap does not grow by more
  than 0.0005, no record equals a Swift record, one million rows take under 10 minutes and the package stays
  under 5,000,000 bytes.
- The result is recorded whether the change is kept or not.

## Card A1: IBAN body as in the file

Finding (whole Swift file, `outputs/final_round_20261130/submitted/account_formats.json`): every IBAN account
(5,442,631 sender and 5,405,035 beneficiary payments) is the country, two check digits, the first four characters
of that party's bank code, eight zeros and six digits; within a bank the six digits are not a running number.
The package writes the same share of IBANs, all of 28 characters, but none in this layout.

Change: for IBAN accounts the national number becomes the bank's four digits, eight zeros and six digits taken
from a hash of the account's identity, so a recurring account keeps its number; the check digits stay as drawn.
The account written inside the party text is the same string, as before. Switched on by a model flag.

Pass: on every seed, the distance of "account kind" falls below 0.01 for both roles, and "zeros in the account"
falls for both roles; the IBAN share, payments per account and payment share by account rank move by less than
0.002; the check digits still pass the MOD 97-10 test in about 1% of IBANs.

## Card A2: lengths of the other account formats

Finding: among accounts that are not IBANs the mix of lengths differs (beneficiary, Swift then package: 23
characters 9.3% and 13.6%; 15: 8.8% and 12.3%; 26: 7.0% and 10.7%; 16: 8.3% and 6.3%).

Change: written as an addendum to this card after finding which part of the format draw causes the mix (the
weighting of formats by accounts or by payments, the country used, or the formats left out of the 5 MB model),
before the run.

Pass: the distance of "length of other account formats" falls on every seed for both roles.

## Card B: route rule

Findings (whole Swift file; `claude` project note of 30 November on the route rule): each bank count is 0.368 of
the one before, from 2 to 10 banks; the bank count does not depend on the first bank; the middle bank does not
depend on the first bank, the last bank, the currency or the countries beyond what the same measure gives on
shuffled data; middle banks are in a third country in 89% of payments; a bank's middle traffic follows its
traffic as first and last bank. The package uses 749 middle banks on three-bank routes against 4,424 in the file,
sends 98.3% of that traffic through 50 banks against 40.0%, and ties the bank count to the first bank (Theil's U
0.0601 against 0.0162).

Checks on the file before the change: whether the bank count depends on the end pair or its two countries beyond
the shuffled value; whether the same bank can stand twice in a row or a middle bank equals an end bank; whether
middle banks at the second and third place of four-bank routes follow the same weights; routes with hidden parts.
If the bank count depends on the end pair, the change keeps that part and reports it here before the run.

Change: the end pair is drawn as now; the bank count is two plus further banks, each added with probability q;
each middle bank is drawn on its own from one weight per bank. q and the weights are fitted on the whole file.
The next-bank and middle-bank tables leave the model.

Pass: on every seed, "payments per bank, middle" and "payment share by bank rank, middle" fall by at least half
of their distance to the floor; distinct middle banks rise toward the file; the gap of Theil's U of the bank count
given the sending bank falls; the bank count distribution does not get worse by more than 0.002; graph shape,
CURRENCY_CONVERSION_COUNT, TRANSACTION_TYPE_CODE and TOTAL_DURATION do not get worse by more than 0.003; the
model gets smaller.

## Card C: currency given the sending bank

Finding: Theil's U of CURRENCY_CODE given ORDERING_BIC8 is 0.8229 in the file and 0.8907 to 0.8913 in the
package (gap 0.068; 0.0013 between two Swift samples), the largest of the 182 gaps on every seed.

Change: written as an addendum after finding which table ties the currency to the bank, before the run.

Pass: the gap falls by at least half on every seed and the currency distribution does not get worse by more
than 0.002.

## Addendum A2 (written before the A2 run)

Cause found (whole Swift file): the account format is a property of the bank. Every bank writes all its accounts
either as IBANs (4,294 banks) or in another format (4,392 banks); no bank has both. A non-IBAN bank uses one
masked format, the same for its senders and its receivers (99.95% of banks); senders are on the bank's main
format in 99.996% of payments, receivers in 98.3% (465 banks have a second receiver format, 0.84% of those
payments). An account keeps its format. The file uses 550 masked formats, exactly the 550 the model's catalogue
holds. The 5 MB model draws the format by role, customer type and the country of the bank, so within a country
the lengths spread wrongly (United States: length distance 0.38).

Change: one catalogue position per bank (the IBAN template of the bank's country, or the bank's main masked
format), and for receivers at banks with a second format that format with the bank's share of accounts, fixed
per account. Banks without a fitted format keep the current draw. Run on top of A1.

Pass: on every seed "length of other account formats" falls by at least half for both roles, "account kind"
does not get worse, and the IBAN share stays within 0.01 of the file.

## Addendum B2 (written after run B, before runs B2a and B2b)

Run B passed its own checks but failed the general rule: graph shape got worse by 0.0028 to 0.0040 (limit
0.003) and TOTAL_DURATION by about 0.03. Two causes, each with its own fix:
- The new-pair step fires on payments with three or more banks. With the bank count drawn on its own, it now
  fires on a different set of payments (37% of every pair, not the payments drawn from catalogue entries of
  three or more banks), and receiving banks per sending bank got worse (0.0958 to 0.1167).
  B2a: the new-pair step keeps its eligibility from the catalogue entry that was drawn; the bank count is redrawn
  after it.
- The duration curves were fitted on the durations the old route draw produced. With middle banks spread as in the
  file, the durations before calibration change. B2b: B2a with the duration curves fitted again, the same way as
  run E of the refinement card (four runs without the calibration, seeds 11 to 14, then
  `scripts/fit_duration_calibration.py`, calibration database
  `Datathon-generation-20261116/calibration/source_profiles.duckdb`).

Pass for B2b: the pass rule of card B, and the general rule.

## Addendum C (written before the C run)

Cause found (whole Swift file, unlabelled payments whose route is shown in full): the currency is the home
currency of one bank on the route. Share of payments whose currency is the home currency of the first bank, else
of the last bank, else of a middle bank, else of no bank on the route: two banks 94.74%, 3.84%, none, 1.43%; three
banks 92.13%, 3.75%, 3.00%, 1.12%; four banks 90.22%, 3.70%, 5.21%, 0.87%; five or more 88.14%, 3.69%, 7.51%, 0.66%.
The 5 MB model draws the currency from a table by the country of the first bank and moves foreign draws to
currencies on the route, so two-bank payments get about 6% foreign currencies against 1.5% in the file.

Change: each country's home currency is the currency most used when the route starts there. For each payment one
source is drawn (first bank, last bank, a middle bank, or one list of currencies for all countries) with shares
fitted for 0, 1, 2 and 3 or more middle banks by expectation-maximisation, since one currency can be the home
currency of several banks on a route. The draw uses hashes of the payment, so every other column's draws stay as
they were. Run on top of the best of A2 and B2b that pass.

Pass: on every seed the gap of Theil's U of CURRENCY_CODE given ORDERING_BIC8 falls by at least half, the
CURRENCY_CODE distribution does not get worse by more than 0.002, and the general rule holds.

## Addendum B3 (written after runs B2a and B2b, before run B3)

B2b passes every check of card B and the general rule except one: TRANSACTION_TYPE_CODE got worse by 0.0032 to
0.0039 (limit 0.003; base 0.0029 to 0.0032, B2b 0.0064 to 0.0068). With the bank count drawn on its own, more end
pairs have three or more banks but no stored payment type, and they take one share of Covered for all banks.

Finding (whole Swift file, payments with three or more banks): every bank pair keeps one payment type (all 322,631
pairs seen twice or more); the first bank removes 37.6% of the type's uncertainty (0.3% on shuffled data) and the
bank count none; 30% of sending banks have no Covered pair. Share of Covered pairs by the first bank's share of
Covered payments: none 0.0%, under 5% 1.5%, 5 to 20% 3.3%, 20 to 50% 16.4%, 50% or more 26.7%.

Change: a pair without a stored type is Covered with its first bank's share of Covered pairs (fitted on the whole
file), fixed per pair as before. Run on top of B2b.

Pass: TRANSACTION_TYPE_CODE within 0.003 of the base on every seed, the gap of Theil's U of TRANSACTION_TYPE_CODE
given ORDERING_BIC8 does not grow, and the general rule.

## Addendum A3 (written before the A3 run)

Finding (whole Swift file, 2,801,821 distinct accounts): the digits of an account are one six-digit number,
right-aligned and padded with zeros on the left. Among the other formats with seven or more digit places, every
account has only zeros beyond its last six digits (1,107,458 accounts); 47% of their digits are zeros against 10% in
the package. The IBAN check digits take 97 values (02 to 98); the package draws 100.

Change: the digits of every non-IBAN account become the account's six-digit number (the same hash as the IBAN
number), right-aligned with leading zeros; letters are drawn per account; the IBAN check digits are drawn from 02
to 98. Run on top of B3 with A1 and A2.

Pass: "zeros in the account" falls by at least half for both roles on every seed, the account text family does not
get worse, and the general rule.

## Addendum A3b (written after run A3, before the package runs)

A3 passed its card: "zeros in the account" fell from 0.346 to 0.083 (sender) and from 0.351 to 0.063 (beneficiary),
the account text family did not move, the general rule held. Its reading of the check digits was wrong: in the file
they take the values 00 to 96 (97, 98 and 99 never occur; each of the others in 1.00% to 1.07% of distinct
accounts), not 02 to 98. A3b draws them from 00 to 96. The runs of the package candidate (A1, A2, A3b, B, B2a,
B2b, B3; C left out) in the judging image on seeds 2026, 7 and 42 are A3b's test, against run A3 on the same
rules: the account checks must stay within 0.002 of A3.
