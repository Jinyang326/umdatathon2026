import unittest

import duckdb
import numpy as np

from synthetic_generator import CUT
from v11_fidelity import MINIMUM, PSEUDO, bank_residence, fit_v11


class BankResidence(unittest.TestCase):
    def fit(self):
        parent = {'version': 10, 'v10_fit': {}, 'countries': ['AA', 'BB'], 'residence_names': ['XX', 'YY', 'ZZ'], 'nb': 3}
        with duckdb.connect() as con:
            con.execute('CREATE TABLE banks(code VARCHAR,id INT)')
            con.executemany('INSERT INTO banks VALUES (?,?)', [('B0', 0), ('B1', 1), ('B2', 2)])
            con.execute('CREATE TABLE train(sc VARCHAR,bb VARCHAR,rc VARCHAR,es BIGINT,label VARCHAR)')
            rows = [('AA', 'B1', 'YY', CUT - 5, '')] * 4000                       # a pair with a long history
            rows += [('BB', 'B2', 'ZZ', CUT - 5, '')] * (MINIMUM - 1)             # one payment short
            rows += [('AA', 'B1', 'ZZ', CUT, ''), ('AA', 'B1', 'ZZ', CUT - 5, 'CEO_SCAM')] * 50   # July and labelled rows are not used
            con.executemany('INSERT INTO train VALUES (?,?,?,?,?)', rows)
            return parent, fit_v11(con, parent, 'parent')

    def test_fit_keeps_pairs_with_enough_earlier_payments(self):
        parent, model = self.fit()
        self.assertEqual(parent['version'], 10)
        self.assertEqual(model['version'], 11)
        self.assertEqual(model['v11_fit']['pairs'], 1)
        self.assertEqual(model['v11_fit']['payments_in_these_pairs'], 4000)
        np.testing.assert_array_equal(model['v11_keys'], [0 * 3 + 1])

    def test_draw_follows_the_bank_and_leaves_other_pairs_alone(self):
        _, model = self.fit()
        n = 20000
        draw = np.arange(n, dtype=np.uint64)
        current = np.zeros(n, dtype=np.int64)
        known = bank_residence(model, np.zeros(n, dtype=np.int64), np.ones(n, dtype=np.int64), current, draw)
        share = float((known == 1).mean())
        self.assertAlmostEqual(share, 4000 / (4000 + PSEUDO), delta=0.01)
        np.testing.assert_array_equal(known, bank_residence(model, np.zeros(n, dtype=np.int64), np.ones(n, dtype=np.int64), current, draw))
        other = bank_residence(model, np.ones(n, dtype=np.int64), np.full(n, 2), current, draw)
        np.testing.assert_array_equal(other, current)

    def test_other_parent_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'V10 parent'):
            fit_v11(None, {'version': 9}, 'parent')


if __name__ == '__main__':
    unittest.main()
