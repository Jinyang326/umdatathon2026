"""The final-round reports and the Tableau audit read the 26 structural checks as the validator does.

Two checks are yes-or-no (True passes); every other check is a count of errors (0 passes). False and 1 must fail.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'final_round_20261128'))
from common import BOOLEAN_CHECKS, check_passed  # noqa: E402


class StructuralCheckTests(unittest.TestCase):
    def test_yes_or_no_checks(self):
        for name in BOOLEAN_CHECKS:
            self.assertTrue(check_passed(name, True))
            self.assertFalse(check_passed(name, False))
            self.assertFalse(check_passed(name, 1))
            self.assertFalse(check_passed(name, 0))

    def test_error_counts(self):
        self.assertTrue(check_passed('accounts_with_two_profiles', 0))
        self.assertFalse(check_passed('accounts_with_two_profiles', 1))
        self.assertFalse(check_passed('accounts_with_two_profiles', False))
        self.assertFalse(check_passed('accounts_with_two_profiles', True))

    def test_tableau_audit_reads_the_same_way(self):
        source = (Path(__file__).resolve().parents[1] / 'tableau' / 'build_audit.py').read_text()
        self.assertNotIn('v is True or v == 0', source)
        self.assertIn("('expected_row_count', 'same_21_column_schema')", source)


if __name__ == '__main__':
    unittest.main()
