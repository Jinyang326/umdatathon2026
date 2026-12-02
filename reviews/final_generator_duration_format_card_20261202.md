# Test card: durations written as whole seconds (2 December 2026)

## What was found
- Three uploads of package 7 failed on the leaderboard (bd5a1bce, 803142b3, 1136cd3d). The page gives no reason.
- The Swift file (10,000,000 records) writes TOTAL_DURATION as a whole number in every record ("34"); no record has a decimal point.
- Package 7 writes every duration with a decimal point ("34.0"). Every duration is a whole number (1,000,000 of 1,000,000), so only the spelling differs.
- In the judging image, Polars reads the duration as Int64 in the Swift file and as Float64 in output.csv. With that difference:
  - stacking the two files fails: `SchemaError: type Float64 is incompatible with expected type Int64`;
  - joining output.csv with the Swift file on all columns (the check that no Swift record is repeated) fails: `datatypes of join keys don't match`;
  - reading output.csv with the Swift file's column types fails: `could not parse 34.0 as dtype i64`.
- Every other column has the same column type in both files, with Polars and with pandas, and the same value shapes (digits, letters, separators) as the Swift file; BIC8_PATH only adds rare route lengths.

## Change
- main.py writes the duration as an integer (`CAST(dur AS INTEGER)`), so output.csv spells it as the Swift file does ("34").
- Nothing else changes: the same values, the same other columns, the same bytes outside the duration column.

## Checks, before the ZIP is offered
1. Unit tests pass; the export test expects whole-number durations with no decimal point.
2. In the judging image with the organisers' library list and the network off, `cd root && python main.py` as an ordinary user exits 0 and writes 1,000,000 rows.
3. Polars and pandas read output.csv with the same column type as the Swift file in all 20 columns; stacking, joining on all columns and reading with the Swift column types all succeed.
4. Apart from the duration spelling, output.csv has the same bytes as package 7 (1136cd3d) on seed 2026.
5. No output record equals a Swift record (join on all 20 columns against the whole Swift file).
6. ZIP: 0644 entries, fixed date, at most 5,000,000 bytes uncompressed.
