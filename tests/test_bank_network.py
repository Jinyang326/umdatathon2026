"""The packed bank network gives back the pairs it was built from, and the rule draws only pairs outside it."""
import unittest

import numpy as np

from bank_network import BankNetwork, pack, unpack


def example(banks=600, pairs=20_000, seed=3):
    rng = np.random.default_rng(seed)
    key = rng.choice(banks * banks, pairs, replace=False)
    first, last = key // banks, key % banks
    payments = np.where(rng.random(pairs) < 0.02, rng.integers(255, 90_000, pairs), rng.integers(2, 40, pairs))
    known = rng.random(pairs) < 0.6
    covered = rng.random(pairs) < 0.1
    return first, last, payments, known, covered


class Packing(unittest.TestCase):
    def test_round_trip(self):
        first, last, payments, known, covered = example()
        first[:3], last[:3] = 0, (0, 1, 599)  # a bank whose first partner is bank 0, and a long step
        key, at = np.unique(first * 600 + last, return_index=True)
        first, last, payments, known, covered = (v[at] for v in (first, last, payments, known, covered))
        got = unpack(pack(first, last, payments, known, covered, 600), 600)
        np.testing.assert_array_equal(got[0] * 600 + got[1], key)
        np.testing.assert_array_equal(got[2], payments)
        np.testing.assert_array_equal(got[3], known)
        np.testing.assert_array_equal(got[4], covered[known])

    def test_one_byte_per_value_with_a_table_for_long_values(self):
        packed = pack([0, 0, 2], [5, 400, 2], [2, 70_000, 254], [True, False, True], [True, True, False], 500)
        self.assertEqual(packed["step"].tolist(), [6, 255, 3])
        self.assertEqual(packed["long_step"].tolist(), [395])
        self.assertEqual(packed["payments"].tolist(), [2, 255, 254])
        self.assertEqual(packed["long_payments"].tolist(), [70_000])
        self.assertEqual(packed["pairs_per_bank"][:3].tolist(), [2, 0, 1])

    def test_a_pair_listed_twice_is_refused(self):
        with self.assertRaises(ValueError):
            pack([1, 1], [2, 2], [3, 4], [True, True], [False, False], 10)

    def test_no_pairs(self):
        got = unpack(pack([], [], [], [], [], 4), 4)
        self.assertEqual([len(v) for v in got], [0, 0, 0, 0, 0])


class Rule(unittest.TestCase):
    def model(self, version):
        banks, countries = 600, 12
        first, last, payments, known, covered = example(banks)
        country = np.arange(banks) % countries
        network = pack(first, last, payments, known, covered, banks)
        rng = np.random.default_rng(5)
        rows = np.array([(a, b) for a in range(countries) for b in range(countries) if (a + b) % 3], dtype=np.uint8)
        network["rule"] = {
            "payments": int(payments.sum() // 9), "sent": rng.integers(0, 50, banks).astype(np.uint16),
            "received": rng.integers(1, 50, banks).astype(np.uint16), "from_country": rows[:, 0],
            "to_country": rows[:, 1], "country_pair_payments": rng.integers(1, 99, len(rows)).astype(np.uint32),
        }
        return {"nb": banks, "bank_network": network, "bank_network_version": version, "route_rule": {},
                "bank_country": country.astype(np.int32), "countries": [f"C{i}" for i in range(countries)]}, network

    def test_tables_for_the_generator(self):
        model, _ = self.model(2)
        first, last, payments, known, covered = example(600)
        net = BankNetwork(model, 1)
        order = np.lexsort((last, first))
        np.testing.assert_array_equal(net.model["endpoint_a"], first[order])
        np.testing.assert_array_equal(net.model["endpoint_b"], last[order])
        np.testing.assert_array_equal(net.model["endpoint_p"], payments[order])
        self.assertEqual(len(net.model["pair_type_keys"]), int(known.sum()))
        self.assertTrue(np.all(np.diff(net.model["pair_type_keys"]) > 0))
        self.assertNotIn("endpoint_a", model)

    def test_version_2_draws_no_pair_outside_the_list(self):
        model, _ = self.model(2)
        net = BankNetwork(model, 1)
        first, target = np.arange(1000) % 600, np.arange(1000)[::-1] % 600
        got = net.unlisted_pairs(first, target)
        self.assertIs(got[0], first)
        self.assertIs(got[1], target)

    def test_version_3_draws_pairs_outside_the_list_by_the_rule(self):
        model, network = self.model(3)
        net = BankNetwork(model, 1)
        n = 200_000
        first, target = np.zeros(n, dtype=np.int32), np.zeros(n, dtype=np.int32)
        new_first, new_target = net.unlisted_pairs(first, target)
        changed = (new_first != first) | (new_target != target)
        self.assertAlmostEqual(changed.mean(), net.share, delta=0.01)
        self.assertAlmostEqual(net.share, 0.1, delta=0.005)
        key = new_first[changed].astype(np.int64) * 600 + new_target[changed]
        self.assertFalse(np.isin(key, net.keys).any(), "a drawn pair is never a stored pair")
        self.assertTrue(np.all(new_first[changed] != new_target[changed]))
        rule = network["rule"]
        self.assertTrue(np.all(rule["sent"][new_first[changed]] > 0), "only banks that send on such pairs")
        allowed = set(zip(rule["from_country"].tolist(), rule["to_country"].tolist()))
        country = model["bank_country"]
        drawn = set(zip(country[new_first[changed]].tolist(), country[new_target[changed]].tolist()))
        self.assertLessEqual(drawn, allowed, "only country pairs of the table")
        # first banks follow their weights
        share = np.bincount(new_first[changed], minlength=600) / changed.sum()
        expected = rule["sent"] / rule["sent"].sum()
        self.assertLess(np.abs(share - expected).max(), 0.003)

    def test_same_seed_same_pairs(self):
        model, _ = self.model(3)
        first, target = np.zeros(5000, dtype=np.int32), np.ones(5000, dtype=np.int32)
        one = BankNetwork(model, 9).unlisted_pairs(first, target)
        two = BankNetwork(model, 9).unlisted_pairs(first, target)
        other = BankNetwork(model, 10).unlisted_pairs(first, target)
        np.testing.assert_array_equal(one[0], two[0])
        np.testing.assert_array_equal(one[1], two[1])
        self.assertFalse(np.array_equal(one[1], other[1]))

    def test_needs_the_route_rule(self):
        model, _ = self.model(3)
        del model["route_rule"]
        with self.assertRaises(ValueError):
            BankNetwork(model, 1)


if __name__ == "__main__":
    unittest.main()
