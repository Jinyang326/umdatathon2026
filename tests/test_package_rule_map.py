"""The committed rule register describes the committed submission ZIP."""
import hashlib
import io
import json
import pickle
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "submission/PEARSEN_generator.zip"
REGISTER = json.loads((ROOT / "business_rule_map/package_rules.json").read_text())


class PackageRuleMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(PACKAGE) as archive:
            model = pickle.load(io.BytesIO(archive.read("model.pkl")))
        cls.tables = set(model) | {f"{k}.{inner}" for k, v in model.items() if isinstance(v, dict) for inner in v if isinstance(inner, str)}

    def test_register_was_built_from_this_zip(self):
        self.assertEqual(REGISTER["package"]["sha256"], hashlib.sha256(PACKAGE.read_bytes()).hexdigest(),
                         "run business_rule_map/package_map.py after changing the ZIP")

    def test_marks_agree_with_the_tables_in_the_model(self):
        for entry in REGISTER["entries"]:
            present = [table in self.tables for table in entry["tables"]]
            if entry["status"] == "on":
                self.assertTrue(all(present), entry["short"])
            elif entry["status"] == "replaced":
                self.assertTrue(all(table in self.tables for table in entry["replaced_by"]), entry["short"])
            else:
                missing = entry["evidence"]["tables_not_in_the_model"]
                self.assertEqual(sorted(missing), sorted(t for t, here in zip(entry["tables"], present) if not here), entry["short"])
                self.assertTrue(missing or entry["evidence"]["functions_not_reached"] or entry["evidence"].get("zero_in_the_model"),
                                entry["short"])

    def test_every_step_and_every_numbered_rule_is_in_the_register(self):
        self.assertEqual(sorted({entry["step"] for entry in REGISTER["entries"]}), list(range(1, 14)))
        rules = {entry["rule"] for entry in REGISTER["entries"] if entry["rule"]}
        expected = {f"R{n:03d}" for n in range(1, 23)} - {"R021"}  # R021 is a check, not a rule
        self.assertEqual(rules, expected)
        shown = {step for block in REGISTER["blocks"] for step in block["steps"]}
        self.assertEqual(shown, set(range(1, 14)))


if __name__ == "__main__":
    unittest.main()
