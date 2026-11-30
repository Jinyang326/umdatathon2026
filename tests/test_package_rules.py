"""Rules found in the Swift file on 30 November 2026 hold in the output of the submitted package.

Runs 30,000 rows from the ZIP in a separate process and checks the output, not the code, so the test fails if
the model and the code in the ZIP stop applying a rule.
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "submission/PEARSEN_generator.zip"
IBAN = re.compile(r"^_FAKE_[A-Z]{2}[0-9]{2}")
RUN = """
import json, pickle, sys
from pathlib import Path
import main
model = pickle.load(open('model.pkl', 'rb'))
main.write_csv(model, Path('sample.csv').resolve(), rows=30000, seed=2026)
json.dump({'tables': sorted(model)}, open('facts.json', 'w'))
"""


def mask(account):
    return re.sub(r"[A-Za-z]", "A", re.sub(r"[0-9]", "9", account[6:]))


class PackageRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        with ZipFile(PACKAGE) as archive:
            archive.extractall(cls.folder.name)
        subprocess.run([sys.executable, "-c", RUN], cwd=cls.folder.name, check=True, capture_output=True)
        with open(Path(cls.folder.name) / "sample.csv", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.facts = json.loads((Path(cls.folder.name) / "facts.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_iban_body_is_the_bank_digits_eight_zeros_and_six_digits(self):
        self.assertIn("iban_bank_body", self.facts["tables"])
        checked = 0
        for row in self.rows:
            for account, bank in (("ORDERING_ACCOUNT", "ORDERING_BIC8"), ("BENEFICIARY_ACCOUNT", "BENEFICIARY_BIC8")):
                value = row[account]
                if IBAN.match(value):
                    checked += 1
                    self.assertEqual(len(value), 28, value[:8])
                    self.assertEqual(value[10:14], row[bank][:4])
                    self.assertEqual(value[14:22], "00000000")
                    self.assertTrue(value[22:].isdigit())
        self.assertGreater(checked, 10000)

    def test_each_bank_writes_its_accounts_in_one_format(self):
        self.assertIn("bank_format", self.facts["tables"])
        kinds, masks = defaultdict(set), defaultdict(set)
        for row in self.rows:
            for account, bank in (("ORDERING_ACCOUNT", "ORDERING_BIC8"), ("BENEFICIARY_ACCOUNT", "BENEFICIARY_BIC8")):
                kinds[row[bank]].add(bool(IBAN.match(row[account])))
            if not IBAN.match(row["ORDERING_ACCOUNT"]):
                masks[row["ORDERING_BIC8"]].add(mask(row["ORDERING_ACCOUNT"]))
        mixed = sum(len(k) > 1 for k in kinds.values())
        self.assertLessEqual(mixed, len(kinds) * 0.005, "a bank writes both IBANs and other formats")
        self.assertLessEqual(sum(len(m) > 1 for m in masks.values()), len(masks) * 0.005, "a bank's senders use several formats")

    def test_bank_count_follows_one_probability(self):
        self.assertIn("route_rule", self.facts["tables"])
        counts = Counter(int(row["PARTICIPANT_COUNT"]) for row in self.rows)
        self.assertAlmostEqual(counts[2] / len(self.rows), 0.632, delta=0.015)
        self.assertAlmostEqual(counts[3] / counts[2], 0.368, delta=0.02)
        self.assertAlmostEqual(counts[4] / counts[3], 0.368, delta=0.04)

    def test_middle_banks_spread_over_many_banks(self):
        middle = Counter(bank for row in self.rows for bank in row["BIC8_PATH"].split(";")[1:-1] if bank != "...")
        top = sum(count for _, count in middle.most_common(50))
        # In the Swift file the 50 busiest middle banks carry 40% of middle-bank traffic.
        self.assertLess(top / sum(middle.values()), 0.55)

    def test_each_bank_pair_keeps_one_payment_type(self):
        self.assertIn("covered_pair_share", self.facts["tables"])
        types = defaultdict(set)
        for row in self.rows:
            route = row["BIC8_PATH"].split(";")
            if int(row["PARTICIPANT_COUNT"]) >= 3 and row["ANOMALY_TYPE"] == "":
                types[(route[0], route[-1])].add(row["TRANSACTION_TYPE_CODE"])
            elif int(row["PARTICIPANT_COUNT"]) == 2:
                self.assertEqual(row["TRANSACTION_TYPE_CODE"], "Direct")
        self.assertGreater(len(types), 1000)
        self.assertEqual(sum(len(t) > 1 for t in types.values()), 0, "a bank pair with two payment types")

if __name__ == "__main__":
    unittest.main()
