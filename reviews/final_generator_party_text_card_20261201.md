# Test card: party text (1 December 2026, written before any run)

Baseline: the bank network candidate (version 3 with balanced weights and the duration calibration fitted again;
[bank network card](final_generator_bank_network_card_20261201.md)), seeds 2026, 7 and 42, one million payments
each, on the Mac outside a container. One change per run, same measures and rules as on that card.

## Findings (Swift file)

Samples of 300,000 to 400,000 payments, both parties; package figures from the submitted package, seed 2026.

| Fact | Swift | Package |
|---|---:|---:|
| Mean characters of DETAILS, consumer senders | 66.4 | 65.9 |
| Mean characters of DETAILS, business senders | 66.1 | 70.7 |
| Sender texts with no line break in TOKENS | 53.5% | 34.4% |
| Body lines of exactly 34 characters | 5.4% | 0.9% |
| Body lines of exactly 35 characters | 24.6% | 34.0% |
| Texts whose body is one short code | 4.3% of senders | 4.3% (same layouts) |
| Body is one bank code: senders, receivers | 3.37%, 3.17% | not written on purpose |
| That bank code is the party's own bank column | 13,466 of 13,466 and 12,669 of 12,669 | - |
| Mean length of a business name | 11.4 | 15.8 |

How the file cuts a long line (texts with one line in TOKENS, 800,000 texts):
- 191,594 texts have one line break in TOKENS and two lines in DETAILS; the first line has 35 characters in
  210,232 of the 213,054 marked cuts, 34 in 2,448 and 33 in 374.
- 88,850 texts have two lines in DETAILS and no line break in TOKENS. Their first line has 34 characters in
  45,139 texts and 35 in 44,146.
- No line of a cut text starts with a space; 261 end with one.

Reading: the text is cut every 35 characters (33 after a numbered prefix). The spaces at the cut are dropped.
TOKENS carries `<line_break>` only when the cut falls inside a piece (a name, a street); a cut between two pieces
leaves no mark. The package marks every cut and keeps the spaces.

Business names differ by country (United States: a name of four words, "X, Y AND Z", in 10.4% of business names
in the file and 24.3% in the package; China: median length 4 against 33). This needs a study by country and is
not part of this card.

## Card T1: cut lines as the file cuts them

Change: a long line is cut every 35 characters (33 after a numbered prefix), each part loses its outer spaces,
and TOKENS gets `<line_break>` only for a cut inside a piece. Switched on by a table entry.

First measure: share of sender texts with no line break in TOKENS (Swift 53.5%; package 34.4%).

Pass on every seed: the first measure rises; body lines of 34 characters rise toward 5.4%; the mean distance of
the 28 party-text checks falls; "pairs of consecutive token types" and "tokens per field" of the targeted
scorer do not get worse by more than the floor; no other family moves by more than the floor.

## Card T2: a party written as its own bank code

Change: when the layout drawn for a text is one short code, the code is the bank code of the party's own bank
column with the share found in the file (by role, and by whether the text has an account line); otherwise a code
from the mask list, as now. The weight of the bank-code masks in the mask list is reduced by the share of their
uses that are bank-code texts. Fitted on the whole file.

First measure: share of texts whose body equals the party's bank column (Swift 3.37% of senders and 3.17% of
receivers; package: by chance only).

Pass on every seed: the first measure is within 0.3 percentage points of the Swift sample for both roles; the
party-text family does not get worse.

## Decision

T1 and T2 are run together as one candidate, then each alone if the candidate fails. A kept candidate is added
to the bank network candidate for the next package.
