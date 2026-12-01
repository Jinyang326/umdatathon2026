# Test card: party-text spelling with Unidecode (1 December 2026)

Written before the run.

## Finding that starts it
The organisers' library list of 1 December 2026 adds Unidecode 1.4.0 to the judging image.
In the Swift file (10,000,000 rows, both party-text columns), names spelled the Unidecode way appear and
the AnyAscii spellings of the same names never do:
IULIIA 61 against YULIYA 0; IAROSLAV 836 against YAROSLAV 0; NATAL'IA 138 against NATAL'YA 0;
ATHENA 691 against ATHINA 0; TIAN ZHONG 42,423 against TIANZHONG 0.
Package 4 output (1,000,000 rows, seed 7) has the AnyAscii spellings only: YULIYA 19, YAROSLAV 202,
NATAL'YA 22, ATHINA 18, and none of the Unidecode ones.

## Change
`plain_upper` in `party_text.py` spells every character with Unidecode instead of AnyAscii.
Unidecode already leaves a space after each Chinese syllable, so the hand-made space for Chinese
characters goes. No table changes; the model file is unchanged.

## Pass rule
1. In the output, the Unidecode spellings appear and the AnyAscii ones do not (same five names).
2. Party text and account text on our scale no worse than the base by more than 0.02 points on seed 7.
3. Every other group unchanged within 0.01 points.
4. Run time within 10% of the base; no output row equal to a Swift row.

## Base
Package 5b (`1d079750`) on seed 7.
