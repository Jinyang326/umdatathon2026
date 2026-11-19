"""Measure previous-payee coverage and simple choices for known senders without lookahead."""
import argparse
import datetime as dt
import json
from pathlib import Path

import duckdb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    query = Path(__file__).with_suffix('.sql').read_text()
    data = {}
    with duckdb.connect(config={'threads':4,'memory_limit':'3GB'}) as con:
        db = str(args.work/'source_profiles.duckdb').replace("'","''")
        con.execute(f"ATTACH '{db}' AS src (READ_ONLY)")
        for month,start,end in [('june','2023-06-01','2023-07-01'),('july','2023-07-01','2023-08-01')]:
            stamp = lambda d: int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())
            result = con.execute(query,dict(cut=stamp(start),end=stamp(end)))
            data[month] = dict(zip([x[0] for x in result.description],result.fetchone(),strict=True))
    args.output.parent.mkdir(exist_ok=True,parents=True)
    data['source_sha256'] = json.loads((args.work/'source_identity.json').read_text())['sha256']
    args.output.write_text(json.dumps(data,indent=2)+'\n')
    print(data)


if __name__ == '__main__':
    main()
