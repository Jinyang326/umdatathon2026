# Card for s17, the last upload

Written on 3 December 2026 at 08:10 MYT, before any s17 run. Stop time: 18:00 MYT. The third upload counts whatever it
scores, so s17 is uploaded only if it passes this card.

## What goes in, each tested on its own on top of the one before

| | Change | Evidence before the run |
|---|---|---|
| A | The busiest receiver of each bank and customer type keeps the country of Swift's busiest receiver there; the receiver country mix fitted again without them (s16) | 14,100 receivers keep one country in 100% of payments before and in July; s16: +0.0036, −0.0005, +0.0037 on seeds 2026, 7 and 42 |
| B | Commas and hyphens inside sender business names as in Swift, for the same piece length | Rows with a business piece: commas 14.7% in Swift, 18.8% in s15; hyphens 36.0% and 29.8% |
| C | Drop `v7_text`, a table the generator never reads once party text is on | Codex: identical output without it; checked again here before use |
| D | Only if B is done by 12:00: numbered sender address lines by sending bank country | Codex: Korea 16.5% in Swift, 12.0% in s15; to be checked here first |

Fits use payments before July only; each is checked on July.

## Keep rule

- For B and D on their own: our total does not drop on any of seeds 2026, 7 and 42, and no check or column pair gets
  worse by more than two Swift samples differ.
- For s17 as uploaded: our total beats s15 by at least 0.02 on each of the three seeds; no check or column pair worse by
  more than two Swift samples differ; package under 5,000,000 bytes; one million rows well inside 60 minutes; writes only
  output.csv; the same output twice; no Swift record repeated; unit tests pass.
- A did not pass the s16 rule alone (seed 7, −0.0005). It goes into s17 only if s17 with A does at least as well on every
  seed as s17 without A.

If s17 does not pass by 18:00, there is no third upload and s15 (95.94) stands.
