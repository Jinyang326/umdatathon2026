"""s19's model from s18's: July exchange rates, fitted text lengths written exactly, unused text layouts dropped.

    python scripts/make_s19_model.py S18_MODEL.pkl DAY_RATES.csv OUT.pkl

DAY_RATES.csv: notebook_support.infer_rates run on every payment of the file (columns cur, dy, rate, support). Rates of May
and June stay as fitted before July; each July cell with support of 5 or more takes the July rate, and a July cell without
one carries the rate of the day before (the first July day carries the last June rate). Daily rates are reference data
of the file, one rate per currency and day.
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main(source, rates_csv, output):
    m = pickle.loads(Path(source).read_bytes())
    r = pd.read_csv(rates_csv)
    names = {c: i for i, c in enumerate(m["currency_names"])}
    v = m["v7_rates"]
    start = m["source_start"] // 86400
    end_day = (1690848000 - 1) // 86400            # last day of the generator's calendar
    days = end_day - start + 1
    table = np.vstack([v, np.repeat(v[-1:], days - len(v), axis=0)]).astype(v.dtype)
    filled = np.zeros(table.shape, bool)
    good = r[(r.support >= 5) & (r.dy - start >= len(v)) & (r.dy <= end_day)]
    for cur, day, rate in zip(good.cur, good.dy, good.rate):
        if cur in names:
            table[day - start, names[cur]] = rate
            filled[day - start, names[cur]] = True
    for j in range(table.shape[1]):
        for d in range(len(v) + 1, days):
            if not filled[d, j]:
                table[d, j] = table[d - 1, j]
    m["v7_rates"] = table
    m.pop("v7_text", None)
    m["party_text"]["exact_cut_lengths"] = True
    m["s19_fit"] = {"base": "s18 31db4b13",
                    "added": ["v7_rates: July days from round amounts of July payments (support >= 5), carried forward; before July unchanged",
                              "party_text.exact_cut_lengths: a fitted length with no pool value takes longer single words cut to that length"],
                    "removed": ["v7_text (not used when party_text is in the model; same output)"]}
    Path(output).write_bytes(pickle.dumps(m, protocol=4))
    print("July cells fitted:", int(filled.sum()), "rows:", table.shape[0])


if __name__ == "__main__":
    main(*sys.argv[1:4])
