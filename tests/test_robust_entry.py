"""The package runs where Unidecode is missing and when main.py is loaded by its path."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import party_text  # noqa: E402


class RobustEntry(unittest.TestCase):
    def test_spelling_falls_back_to_anyascii(self):
        saved = party_text.unidecode
        try:
            party_text.unidecode = None
            self.assertEqual(party_text.plain_upper("Ярослав 田中"), "YAROSLAV TIAN ZHONG ")
        finally:
            party_text.unidecode = saved
        if saved is not None:
            self.assertEqual(party_text.plain_upper("Ярослав"), "IAROSLAV")

    def test_main_loaded_by_path_finds_its_modules(self):
        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(ROOT / "submission" / "PEARSEN_generator.zip") as archive:
                archive.extractall(folder)
            code = ("import importlib.util; s = importlib.util.spec_from_file_location('m', %r); "
                    "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); print(callable(m.__main__))"
                    % str(Path(folder) / "main.py"))
            result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True,
                                    cwd=tempfile.gettempdir(), timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr[-500:])
            self.assertEqual(result.stdout.strip(), "True")


    def test_zip_entries_are_readable_by_everyone(self):
        with zipfile.ZipFile(ROOT / "submission" / "PEARSEN_generator.zip") as archive:
            modes = {(item.external_attr >> 16) & 0o777 for item in archive.infolist()}
        self.assertEqual(modes, {0o644})

    def test_run_writes_only_output_csv_with_normal_permissions(self):
        """The judging sandbox allows output.csv and nothing else: no temporary file, no __pycache__."""
        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(ROOT / "submission" / "PEARSEN_generator.zip") as archive:
                archive.extractall(folder)
            before = set(Path(folder).iterdir())
            code = ("import os, sys; sys.path.insert(0, os.getcwd()); import pickle, main; from pathlib import Path; os.umask(0o022); "
                    "main.write_csv(pickle.load(open('model.pkl', 'rb')), Path('output.csv').resolve(), rows=2000, chunk_size=1000)")
            # -B: importing main.py here would cache its bytecode; Python skips that silently where it cannot write.
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, cwd=folder, timeout=600)
            self.assertEqual(result.returncode, 0, result.stderr[-500:])
            added = set(Path(folder).iterdir()) - before
            self.assertEqual({path.name for path in added}, {"output.csv"})
            self.assertEqual((Path(folder) / "output.csv").stat().st_mode & 0o777, 0o644)
            with open(Path(folder) / "output.csv", encoding="utf-8") as stream:
                self.assertEqual(sum(1 for _ in stream) > 2000, True)

if __name__ == "__main__":
    unittest.main()
