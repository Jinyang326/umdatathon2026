# Test card: closing the gaps package 3 leaves (1 December 2026)

Package 3 (`707027cd`) stands at 92.33, 92.30 and 92.26 on our scale (seeds 2026, 7 and 42); two Swift samples
score 94.32. Three changes are tested, each behind one switch in the model, so a package can carry any of them.

## G1. Short account masks written as they stand (`account_mask_as_written`)

- Fact: masks whose capacity is below the package's minimum are widened to nine digits before the account is
  written. Non-IBAN accounts of 12 to 14 characters are 10.1% of sender accounts in the file and 6.4% in package 3;
  accounts of 15 characters 9.2% against 12.9%.
- Change: with the switch on, the account is written in its own mask (six-digit number, right-aligned; letters per
  account). Accounts in a short format then share their text, as in the file.
- Pass: the account text checks (characters, digits) fall on all three seeds; no other family rises by more than
  0.002 in mean distance.

## G2. Sender and receiver numbers fitted on the seven account checks (`sender_popularity`, `receiver_popularity`)

- Fact: the twelve numbers in package 3 come from a teammate's package; their fit script is not in the repository.
  The package writes 315,721 receiver accounts in a million payments, a Swift sample 414,240.
- Change: refit the twelve numbers by minimising the mean Jensen-Shannon distance of the seven account checks
  (payments per sender account, payments per receiver account, receivers per sender account, senders per receiver
  account, payments per sender and receiver pair, receiver accounts per receiving bank, busiest receiver's share).
  The fit redraws the slots of unlabelled payments of one run (seed 7) with the package's own formula; labelled
  payments keep their accounts. Script: `scripts/fit_account_reuse.py`.
- Pass: the graph-shape family falls on all three seeds, including seeds 2026 and 42, which the fit did not see.

## G3. More party text layouts (`party_text` groups)

- Fact: the package keeps the 1,200 most common layouts per role and customer type, fitted on 600,000 payments.
  They cover 83% to 90% of texts; the rest are rarer and longer (texts of five lines: 2.9% of sender texts in
  package 3, 4.7% in the file).
- Change: refit the layouts on more payments and keep more of them, as far as the 5,000,000-byte limit allows;
  the other entries of the party text table (masks, word lists, the two text rules) stay as they are.
- Pass: the party-text family falls on all three seeds.

## For every candidate package

- At most 5,000,000 bytes uncompressed; one million rows in the judging image in well under 60 minutes, network off.
- No generated record equal to a Swift record on all 20 fields (seeds 2026, 7 and 42).
- Total on our scale above package 3 on all three seeds. A change that fails its own pass line is left out.
- Scores in this card's results are on our scale, not the leaderboard's.

## Addendum: three changes added during the work

Written after their first run on seed 7; the pass lines below were checked on seeds 2026 and 42 afterwards.

- G4. Piece lengths from the file (`party_text["piece_lengths"]`): business names, company keywords and free words
  take the file's lengths per side and customer type. Pass: the party-text family falls on all three seeds.
- G5. Hidden parts repeat (`hidden_repeat_share`): a hidden place hides a further bank again with the file's share
  (0.0502). Pass: BIC8_PATH characters falls on all three seeds; CONTINUITY_QFLAG and PARTICIPANT_COUNT unchanged.
- G6. The missing customer bank drawn on its own (`missing_customer_bank_weights`), the hour with the first bank.
  Pass: the share of the home currency of the first bank's country stays at the file's 93.4%, the share by the
  country of ORDERING_BIC8 moves to the file's 89.5%, and Theil's U of the currency given ORDERING_BIC8 falls.

Results: [package 4](final_generator_package_4_20261201.md).
