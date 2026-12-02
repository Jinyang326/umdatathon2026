"""The committed submission ZIP is the package the verification record describes."""
import hashlib
import json
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "submission/PEARSEN_generator.zip"
RECORD = json.loads((ROOT / "outputs/final_round_20261202/package_10/verification.json").read_text())


class SubmissionPackage(unittest.TestCase):
    def test_hash_matches_the_verification_record(self):
        self.assertEqual(hashlib.sha256(PACKAGE.read_bytes()).hexdigest(), RECORD["zip_sha256"])

    def test_size_file_count_and_entry_point(self):
        with ZipFile(PACKAGE) as archive:
            items = [item for item in archive.infolist() if not item.is_dir()]
            names = [item.filename for item in items]
            self.assertEqual(sum(item.file_size for item in items), RECORD["uncompressed_bytes"])
            self.assertLessEqual(RECORD["uncompressed_bytes"], RECORD["limit_bytes"])
            self.assertEqual(len(names), RECORD["files"])
            self.assertTrue(all("/" not in name for name in names), "every file sits in the root of the ZIP")
            self.assertIn("model.pkl", names)
            source = archive.read("main.py").decode()
            self.assertIn("def __main__(", source)
            self.assertIn("\nmain = __main__\n", source, "main() is the same entry point")
            self.assertIn('if __name__ == "__main__":\n    __main__()', source, "python main.py runs it")

    def test_code_in_the_zip_is_the_code_in_the_repository(self):
        with ZipFile(PACKAGE) as archive:
            for name in archive.namelist():
                if name.endswith(".py"):
                    self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), f"{name}: rebuild the ZIP")


if __name__ == "__main__":
    unittest.main()
