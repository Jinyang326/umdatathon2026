import unittest

import duckdb
import numpy as np

from synthetic_generator import CUT
from romance_first_payment import first_amount, fit_v10


class RomanceOpenings(unittest.TestCase):
    def test_fit_uses_one_opening_per_pair_before_july(self):
        parent = {'version': 9, 'v9_fit': {'calibration': True}}
        with duckdb.connect() as con:
            con.execute('CREATE TABLE train(sacct INT,racct INT,es BIGINT,amt DOUBLE,la DOUBLE,label VARCHAR)')
            con.executemany('INSERT INTO train VALUES (?,?,?,?,?,?)', [
                (1, 5, CUT-10, 10, 1, 'ROMANCE_SCAM'),
                (1, 5, CUT-3, 1000, 3, 'ROMANCE_SCAM'),
                (1, 6, CUT-1, 100, 2, 'ROMANCE_SCAM'),
                (2, 7, CUT, 100000, 5, 'ROMANCE_SCAM'),
                (2, 8, CUT-1, 100000, 5, '')])
            model = fit_v10(con, parent, 'parent')
        fit = model['v10_fit']
        self.assertEqual(parent['version'], 9)
        self.assertEqual(fit['series'], 2)
        np.testing.assert_allclose(fit['log10_amounts'], 1 + np.array(fit['percentiles']))
        draws = first_amount(fit, np.arange(50), 7)
        np.testing.assert_equal(draws, first_amount(fit, np.arange(50), 7))
        self.assertGreaterEqual(float(min(draws)), 10)
        self.assertLessEqual(float(max(draws)), 100)
        self.assertFalse(np.array_equal(draws, first_amount(fit, np.arange(50), 42)))

    def test_uncalibrated_parent_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'calibrated V9'):
            fit_v10(None, {'version':9}, 'parent')
