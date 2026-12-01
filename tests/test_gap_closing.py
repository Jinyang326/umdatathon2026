"""Final round, package 4: piece lengths from the file and short account masks written as they stand."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from party_text import PartyText
from generation_refinements import serial_pattern
from test_party_text import table


class PieceLengthTests(unittest.TestCase):
    def test_a_piece_takes_the_value_of_the_nearest_length(self):
        base = table()
        base["piece_lengths"] = {(1, True, "business"): bytes([3] * 64 + [12] * 64)}
        writer = PartyText(base, 2026)
        pool = {"business": ["AB", "ABCD", "ABCDEFGHIJKL", "ABCDEFGHIJKLMNO"]}
        short = writer.sized(1, True, "business", pool, "business", pool["business"], 5)
        long = writer.sized(1, True, "business", pool, "business", pool["business"], 64 + 5)
        self.assertIn(short, ("AB", "ABCD"))          # nearest to 3 characters
        self.assertEqual(long, "ABCDEFGHIJKL")         # exactly 12 characters
        self.assertIsNone(writer.sized(0, True, "business", pool, "business", pool["business"], 5))

    def test_without_the_table_the_writer_is_unchanged(self):
        writer = PartyText(table(), 2026)
        self.assertEqual(writer.piece_lengths, {})


class ShortMaskTests(unittest.TestCase):
    def test_a_short_mask_keeps_its_length(self):
        ids = np.arange(1000, 1010, dtype=np.uint64)
        written = serial_pattern("99A9", ids, 0, 2026)
        self.assertTrue(all(len(value) == 4 and value[2].isalpha() and value[:2].isdigit() for value in written))


if __name__ == "__main__":
    unittest.main()
