# Test card: package 6, the teammate's account and party-text changes merged with package 5 (1 December 2026)

Written after the first seed-7 runs in the cloud (stated here so the order is clear) and before the checks on the Mac.

## Source of the teammate's changes
`PEARSEN_generator_pkg4_s3.zip` (SHA-256 e364ec81..., 4,535,664 bytes, 16 files), built on package 4.
Three files differ from package 4: `synthetic_generator.py` (receiver structure: a busiest receiver per bank and
customer type, a shifted power-law tail and a repeat anchor keyed on the sender; sender structure: a size-biased
lognormal per bank and customer type), `generation_refinements.py` (six-digit account serial numbers drawn within the
range seen for the bank's country), `party_text.py` (third token line, masks by context, plain wrap, larger pools).
His model adds `receiver_structure`, `sender_structure`, `country_serial_lo`, `country_serial_hi` and their fit records,
and replaces `party_text`, `slots`, `iban_presentation_fallback`.

## Variants (cloud, seed 7, our scale)
| Variant | Contents | Total | Theil's U mean gap |
|---|---|---|---|
| tm | his package as sent | 93.408 | 0.00112 |
| m6 | his package with package 5's code, hour tables and romance victims | 93.403 | 0.00123 |
| m6u | m6 with the Unidecode spelling | 93.397 | 0.00123 |
| m6h | his package with package 5's code and hour tables, no romance victims | not run | |
| m6hu | m6h with the Unidecode spelling | 93.398 | 0.00105 |

Package 5's 6,000 layouts are left out: they would replace his party-text tables.
On seed 7 the romance-victim rule raised anomaly type given ORDERING_BIC8 from 0.0016 to 0.0589 and lowered anomaly
type given currency from 0.0453 to 0.0175.

## Checks on the Mac (tm, m6h, m6hu, m6u)
1. Judging image with Unidecode 1.4.0 added (organisers' list of 1 December 2026), network off: seeds 2026, 7, 42 and
   the two other ways of calling `main.py`; time under 60 minutes; 20 columns.
2. No output record equal to a Swift record on the three seeds.
3. Our scale on the three seeds, Theil's U mean gap, targeted checks, network measures, rule checks.

## Choice
The variant with the highest mean total over the three seeds, unless its Theil's U mean gap is worse than another
variant's by more than 0.0002; then the other one. Unidecode is kept only if it costs under 0.02 points.
