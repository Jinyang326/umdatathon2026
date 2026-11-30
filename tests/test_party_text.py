"""The final package writes party text in the Swift file's format: uppercase, cut every 35 characters, tokens with lengths."""
import csv
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import write_csv
from party_text import PartyText, compile_layout, locales_for, plain_upper
from scripts.fit_party_text import build_table
from synthetic_generator import mix64
from test_synthetic_generator import toy_model

BUSINESS = "/<iban:22>\n<line_break:35><business:7> <company_keyword:3> <chr:9999> <street:12> <post_code:US:5> <city:US:9> <country_code:US>"
CONSUMER = "/<chr:999>\n1/<first_name:4> <last_name:5>\n2/<chr:99> <street:10> <post_code:GB:7>\n3/<country_code:GB>/<city:GB:6>"
EXTRAS = "/<separator:/><iban:22>\n<business:5> <country_name:CN:en-gb>\n<finance_word:bank> <stop_word:of> <other_word:4>\n<numerical:0>"
NO_ACCOUNT = "<first_name:4> <last_name:5> <chr:99> <street:10> <city:GB:6> <country_code:GB>\n<numerical:4>"
TOKEN = re.compile(r"<([a-z_]+)(?::([^>]*))?>")


def table():
    rows = [(BUSINESS, "B", "X\nY", CONSUMER, "C", "X\nY")] * 5 + [(EXTRAS, "B", "X\nFISH", NO_ACCOUNT, "C", "X\nY")] * 3
    rows += [(CONSUMER, "C", "X\nY", BUSINESS, "B", "X\nY")] * 4
    return build_table(rows, 50)[0]


def written_length(line):
    """Length of the text a TOKENS line stands for (every token here carries its own length)."""
    total, position = 0, 0
    for match in TOKEN.finditer(line):
        total += match.start() - position
        kind, param = match.group(1), match.group(2) or ""
        position = match.end()
        if kind == "line_break":
            continue
        if kind in ("chr", "separator"):
            total += len(param)
        elif kind == "country_code":
            total += 2
        elif kind in ("finance_word", "stop_word"):
            total += len(param)
        elif kind == "country_name":
            return None
        else:
            total += int(param.split(":")[-1])
    return total + len(line) - position


class PartyTextTests(unittest.TestCase):
    def render(self, role, business, country="US", rows=400, record_shift=0):
        writer = PartyText(table(), 5)
        accounts = np.array(["_FAKE_US12000100000000123456"] * rows, dtype=object)
        ids = mix64(np.arange(rows, dtype=np.uint64) + np.uint64(11))
        tags = mix64(np.arange(rows, dtype=np.uint64) + np.uint64(900 + record_shift))
        return writer.render(role, np.full(rows, business), [country] * rows, accounts, ["/<iban:22>"] * rows, ids, tags)

    def test_text_is_uppercase_cut_at_35_and_matches_its_tokens(self):
        for role, business, country in ((0, True, "US"), (1, False, "GB"), (1, True, "CN"), (0, False, "SA")):
            details, tokens = self.render(role, business, country)
            for text, tags in zip(details, tokens):
                self.assertEqual(text, text.upper())
                self.assertTrue(text.isascii() and tags.isascii())
                lines, tag_lines = text.split("\n"), tags.split("\n")
                self.assertTrue(all(len(line) <= 35 for line in lines[1:]), text)
                if tag_lines[0].startswith("/"):
                    self.assertIn(lines[0], ("/US12000100000000123456", "//US12000100000000123456"))
                    self.assertEqual(lines[0].startswith("//"), "<separator:/>" in tag_lines[0])
                    lines, tag_lines = lines[1:], tag_lines[1:]
                cursor = 0
                for tag_line in tag_lines:
                    expected = written_length(tag_line)
                    numbered = re.match(r"(?:<line_break:\d+>)*(\d/)", tag_line)
                    width = 33 if numbered else 35
                    if expected is None:
                        cursor += tag_line.count("<line_break:") + 1  # a country name: only the number of lines is known
                        continue
                    content = expected - (2 if numbered else 0)
                    if content == 0 and not numbered:
                        continue  # <numerical:0> has no line of text
                    pieces = max(1, -(-content // width))
                    self.assertEqual("<line_break:" in tag_line, content > width, tag_line)
                    block = lines[cursor:cursor + pieces]; cursor += pieces
                    self.assertEqual(sum(len(line) - (2 if numbered else 0) for line in block), content, (text, tags))
                self.assertEqual(cursor, len(lines), (text, tags))

    def test_consumers_carry_person_names_and_businesses_business_names(self):
        _, consumer = self.render(1, False, "GB")
        _, business = self.render(0, True, "US")
        self.assertTrue(any("<first_name:" in tags and "<last_name:" in tags for tags in consumer))
        self.assertFalse(any("<business:" in tags for tags in consumer))
        self.assertTrue(any("<business:" in tags and "<company_keyword:" in tags for tags in business))
        self.assertFalse(any("<first_name:" in tags for tags in business))

    def test_a_sender_keeps_its_text_and_a_receiver_keeps_its_name(self):
        self.assertEqual(self.render(0, True), self.render(0, True, record_shift=7))
        first, _ = self.render(1, False, "GB")
        second, _ = self.render(1, False, "GB", record_shift=7)
        self.assertNotEqual(first, second)

    def test_layout_bytes_round_trip_and_helpers(self):
        built = table()
        prefix, lines = compile_layout(built["groups"][(1, False)]["layouts"].split(b"\x00")[0], built["codes"])
        self.assertIn(prefix, "ASN")
        self.assertTrue(all(isinstance(step, (str, tuple)) for _, steps in lines for step in steps))
        self.assertEqual(plain_upper("北京市"), "BEI JING SHI ")
        self.assertEqual(locales_for("CH"), ("de_CH", "fr_CH", "it_CH"))
        self.assertEqual(locales_for("ZZ"), ("en_GB",))

    def test_text_pools_do_not_change_from_one_python_process_to_the_next(self):
        import os
        import subprocess
        root = Path(__file__).resolve().parents[1]
        code = ("import hashlib, party_text; pool = party_text.build_pool('it_IT', 7); "
                "print(hashlib.sha256('|'.join(pool['city'] + pool['business']).encode()).hexdigest())")
        digests = set()
        for hash_seed in ("1", "2"):
            result = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, check=True,
                                    env={**os.environ, "PYTHONHASHSEED": hash_seed})
            digests.add(result.stdout.strip())
        self.assertEqual(len(digests), 1)

    def test_package_output_uses_the_new_text(self):
        model = toy_model()
        model["label_rates"] = {}
        model["party_text"] = table()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.csv"
            write_csv(model, path, rows=600, chunk_size=600, seed=3)
            with path.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 600)
        for row in rows:
            for role in ("ORDERING", "BENEFICIARY"):
                self.assertEqual(row[f"{role}_DETAILS"], row[f"{role}_DETAILS"].upper())
                self.assertIn("<", row[f"{role}_TOKENS"])
                if row[f"{role}_TOKENS"].startswith("/"):
                    self.assertTrue(row[f"{role}_DETAILS"].lstrip("/").startswith(row[f"{role}_ACCOUNT"][6:]))


if __name__ == "__main__":
    unittest.main()
