"""Shared settings for the final-round tests (cards: reviews/final_round_test_cards_20261128.md).

The tests read a local DuckDB database built from the payment file (not in Git) and save aggregate results only.
Set PEARSEN_DB to its path if it is not on the Backup drive.
"""
import json
import os
from pathlib import Path

import duckdb

DB = os.environ.get('PEARSEN_DB', '/Volumes/Backup/Datathon-generation-20261116/calibration/source_profiles.duckdb')
OUT = Path(__file__).resolve().parents[2] / 'outputs' / 'final_round_20261128'
MAY1, MAY16, JUN, JUL, AUG = 1682899200, 1684195200, 1685577600, 1688169600, 1690848000   # 00:00 UTC
TESTS = {'June': (JUN, JUL), 'July': (JUL, AUG)}   # test month: (start, end); history is everything before start


# The validator (synthetic_generator.py) treats these two structural checks as yes-or-no; every other check is a
# count of errors that must be 0. False and 1 must both fail, so a yes-or-no value is never compared with a count.
BOOLEAN_CHECKS = ('expected_row_count', 'same_21_column_schema')
STRUCTURAL_CHECKS = 26


def check_passed(name, value):
    if name in BOOLEAN_CHECKS:
        return value is True
    return not isinstance(value, bool) and value == 0


def connect():
    con = duckdb.connect(config={'threads': 8, 'memory_limit': '8GB', 'temp_directory': '/tmp/pearsen_duck_tmp'})
    con.execute(f"ATTACH '{DB}' AS src (READ_ONLY)")
    return con


def save(name, result):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{name}.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=1)[:6000], flush=True)
