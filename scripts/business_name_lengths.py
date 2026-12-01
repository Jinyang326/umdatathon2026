"""Lengths of business names in sender texts of the Swift file, as 128 values, beside the table in `party_text.py`.

    python scripts/business_name_lengths.py SWIFT.parquet

`party_text.BUSINESS_LENGTH_QUANTILES` is Jinyang's table (branch `jinyang/sender-company-length-candidate`): the
generator draws a sender's business name to one of its 128 lengths and keeps the first name whenever the new one
would change the number of lines or the cuts. The definition behind the table was not recorded. This script gives
the closest rebuild found: every business piece of ORDERING_TOKENS in the whole file, sorted, the value at the
start of each of 128 equal parts. It prints both tables and how many values agree.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == "__main__":
    import duckdb
    from party_text import BUSINESS_LENGTH_QUANTILES
    lengths = duckdb.connect().execute(f"""
        SELECT CAST(unnest(regexp_extract_all(ORDERING_TOKENS, '<business:(\\d+)>', 1)) AS INTEGER) AS n
        FROM read_parquet('{sys.argv[1]}') WHERE ORDERING_TOKENS LIKE '%<business:%'""").fetchnumpy()["n"]
    ordered = np.sort(lengths)
    ours = ordered[(np.arange(128) / 128 * len(ordered)).astype(int)]
    table = np.array(BUSINESS_LENGTH_QUANTILES)
    print("names:", len(ordered))
    print("rebuilt:", ours.tolist())
    print("in party_text.py:", table.tolist())
    print("equal:", int((ours == table).sum()), "of 128; largest difference", int(np.abs(ours - table).max()))
