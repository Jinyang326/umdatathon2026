import unittest

import numpy as np
import duckdb

from notebook_support import exact_cdf_distance, ledger_row, fit_amounts, evaluate_amounts


class EmpiricalCDFTests(unittest.TestCase):
    def test_identical_samples_with_ties(self):
        self.assertEqual(exact_cdf_distance([.01, .01, 1, 100], [.01, .01, 1, 100]), 0)

    def test_jump_between_old_plot_grid_points(self):
        # Both samples would be indistinguishable on a grid with only 0 and 10.
        self.assertEqual(exact_cdf_distance([1, 1], [2, 2]), 1)

    def test_unequal_sample_sizes(self):
        self.assertAlmostEqual(exact_cdf_distance([0, 1], [0, 0, 1]), 1 / 6)

    def test_extreme_tails_are_included(self):
        self.assertAlmostEqual(exact_cdf_distance([.01, 1, 1e12], [.02, 1, 1e12]), 1 / 3)

    def test_rejects_missing_or_empty_samples(self):
        for a, b in [([], [1]), ([np.nan], [1]), ([1], [np.inf])]:
            with self.assertRaises(ValueError):
                exact_cdf_distance(a, b)


class LedgerTests(unittest.TestCase):
    def test_accuracy_and_coverage_have_separate_denominators(self):
        row = ledger_row("Routing", "accuracy", 1, 100, 90, numerator=90,
                         validation="later-period lookup", conditions="known pairs")
        self.assertEqual((row["value"], row["coverage"], row["excluded"]), (1, .9, 10))

    def test_invalid_counts_fail_before_export(self):
        for eligible, numerator in [(101, 90), (90, 91), (-1, 0)]:
            with self.assertRaises(ValueError):
                ledger_row("Routing", "accuracy", 1, 100, eligible, numerator=numerator,
                           validation="test", conditions="test")


class AmountPipelineTests(unittest.TestCase):
    def test_paired_rates_use_one_cohort_with_real_account_hash_type(self):
        con = duckdb.connect()
        try:
            con.execute("""CREATE TABLE pay AS
                SELECT i AS pid, i>=3200 AS july, '' AS label,
                       CASE WHEN i%3=0 THEN 'EUR' ELSE 'USD' END AS cur,
                       CASE WHEN i%2=0 THEN 'AA' ELSE 'BB' END AS sc,
                       ((i//2)%2=1) AS sb, ((i//4)%2=1) AS rb,
                       CASE WHEN i%2=0 THEN 'bank_a' ELSE 'bank_b' END AS ob,
                       md5_number(CAST(i%128 AS VARCHAR)) AS sacct,
                       19539+CAST(i>=3200 AS INTEGER) AS dy,
                       (CASE WHEN i%3=0 THEN 12000.0 ELSE 10000.0 END)*pow(3,((i//2)%2)+((i//4)%2)) AS amt,
                       log10(amt) AS la
                FROM range(6400) t(i)""")
            result = evaluate_amounts(con, fit_amounts(con))
            self.assertEqual(len(result['metrics']), 18)
            self.assertEqual(len(result['real']), 3200)
            self.assertTrue(result['metrics'].exact_cdf_gap.between(0, 1).all())
            paired = result['metrics'].query("scope != 'Full conditional reconstruction'")
            self.assertEqual(paired.n.nunique(), 1)
            self.assertGreater(paired.n.iloc[0], 0)
            self.assertEqual(paired.n.iloc[0], result['held_out_rate_population'])
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
