"""Regression checks for the competition output and route experiment."""
import csv
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import duckdb
import numpy as np

from endpoint_novelty import EndpointNovelty
from main import OUTPUT_COLUMNS, final_select, write_csv
from scripts.evaluate_final_generator import evaluate, theil
from synthetic_generator import PaymentGenerator, rendered_select
from test_synthetic_generator import toy_model


class FinalCsvTests(unittest.TestCase):
    def test_packed_hours_produce_same_timestamps_as_research_hours(self):
        model = toy_model()
        model["label_rates"] = {}
        model["hour"].values = np.full_like(model["hour"].values, 23, dtype=np.int32)
        rows = 1200
        expected = PaymentGenerator(model, 42, rows).chunk(rows, 0)["es"]
        model["hour"].values = model["hour"].values.astype(np.uint16)
        actual = PaymentGenerator(model, 42, rows).chunk(rows, 0)["es"]
        np.testing.assert_array_equal(actual, expected)
        self.assertTrue(((actual // 3600) % 24 == 23).all())

    def test_csv_renderer_matches_research_for_both_party_layouts(self):
        for variable in (False, True):
            with self.subTest(variable_layout=variable), tempfile.TemporaryDirectory() as tmp:
                model = toy_model()
                if variable:
                    # Exercise every combination of street and city flags without a fitted text model.
                    model["v7_text"] = {}
                original_chunk = PaymentGenerator.chunk

                def chunk(generator, n, offset):
                    frame = original_chunk(generator, n, offset)
                    if variable:
                        for side in "sr":
                            frame[f"{side}street_present"] = np.arange(n) % 2 == 0
                            frame[f"{side}city_present"] = np.arange(n) % 3 == 0
                    return frame

                with (patch.object(PaymentGenerator, "chunk", chunk),
                      patch("payment_fidelity.party_layout")):
                    path = Path(tmp) / "output.csv"
                    write_csv(model, path, rows=1500, chunk_size=1500, seed=7)
                    frame = PaymentGenerator(model, 7, 1500).chunk(1500, 0)
                with path.open(newline="") as stream:
                    reader = csv.reader(stream)
                    self.assertEqual(next(reader), list(OUTPUT_COLUMNS))
                    actual = sorted(reader)
                with duckdb.connect() as connection:
                    connection.register("chunk_frame", frame)
                    expected = connection.execute(
                        f"SELECT {', '.join(OUTPUT_COLUMNS)} FROM ({final_select(variable, 'BIGINT')})"
                    ).fetchall()
                self.assertEqual(actual, sorted([str(value) for value in row] for row in expected))
                result = evaluate(path, path, 7, exact_overlap=True)
                self.assertEqual(result["source_record_overlaps"], 1500)
                self.assertLess(max(result["generated_fidelity"]["jensen_shannon"].values()), 1e-7)

    def test_swift_bank_codes_daily_volumes_and_duration_format(self):
        model = toy_model()
        model["label_rates"] = {}
        countries = np.asarray(model["countries"], dtype=object)[model["bank_country"]]
        model["bank_codes"] = [f"{index:04d}{country}X0" for index, country in enumerate(countries)]
        days = (1690848000 - 1) // 86400 - model["source_start"] // 86400 + 1
        model["day_counts"] = np.zeros(days, dtype=np.uint32)
        model["day_counts"][10] = 5
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.csv"
            write_csv(model, path, rows=1200, chunk_size=1200, seed=3)
            with path.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
        codes = set(model["bank_codes"])
        self.assertTrue(all(row["ORDERING_BIC8"] in codes and row["BENEFICIARY_BIC8"] in codes for row in rows))
        self.assertTrue(all(set(row["BIC8_PATH"].split(";")) <= codes | {"..."} for row in rows))
        self.assertEqual({int(row["EPOCH_SECONDS"]) // 86400 for row in rows}, {model["source_start"] // 86400 + 10})
        self.assertTrue(all(row["TOTAL_DURATION"].isdigit() for row in rows))  # whole seconds, as in the Swift file
        model["day_counts"] = model["day_counts"][:-1]
        with self.assertRaises(ValueError):
            PaymentGenerator(model, 3, 10)

    def test_receivers_are_a_few_regulars_and_many_one_off_accounts(self):
        model = toy_model()
        model["label_rates"] = {}
        rows = 4000
        plain = PaymentGenerator(model, 8, rows).chunk(rows, 0)
        model["receiver_popularity"] = {"q": 0.6, "s": 0.9, "kappa": 0.5, "g": 0.5, "d": 0.8, "sigma": 2.0}
        skewed = PaymentGenerator(model, 8, rows).chunk(rows, 0)

        def busiest_share(frame):
            counts = frame.groupby(["bb", "racc"]).size()
            return float((counts.groupby(level=0).max().sum()) / len(frame))

        self.assertGreater(busiest_share(skewed), busiest_share(plain))
        self.assertEqual(len(skewed), rows)
        again = PaymentGenerator(model, 8, rows).chunk(rows, 0)
        self.assertTrue((again["racc"] == skewed["racc"]).all())

    def test_durations_are_calibrated_without_two_bank_currency_tables(self):
        model = toy_model()
        self.assertNotIn("two_bank_currency_tables", model)
        rows = 4000
        plain = PaymentGenerator(model, 5, rows).chunk(rows, 0)
        line = np.array([1.0, 10_000_000.0])
        model["v7_fit"] = {"cutoff": 0}
        model["v7_duration"] = {length: (line, 2 * line) for length in range(2, 7)}  # every duration doubles
        refined = PaymentGenerator(model, 5, rows).chunk(rows, 0)
        labelled = (plain["label"] != "").to_numpy()
        self.assertTrue(labelled.any() and (~labelled).any())
        # the calibration acts before the duration is rounded to whole seconds, so a doubled duration may differ by one
        np.testing.assert_allclose(refined["dur"][~labelled], 2 * plain["dur"][~labelled], atol=1, rtol=0)
        np.testing.assert_array_equal(refined["dur"][labelled], plain["dur"][labelled])
        for column in ("es", "route", "amt", "label", "sacc", "racc"):
            self.assertTrue((refined[column] == plain[column]).all(), column)
        model["calibrate_labelled_durations"] = True
        everyone = PaymentGenerator(model, 5, rows).chunk(rows, 0)
        np.testing.assert_allclose(everyone["dur"], 2 * plain["dur"], atol=1, rtol=0)
        groups = everyone[everyone["label"] == "DUPLICATE_PAYMENT"].groupby(["sacc", "racc", "amt"])["dur"].nunique()
        self.assertTrue((groups == 1).all(), "payments of one duplicate group keep one duration")

    def test_theil_u_preserves_direction(self):
        u_x_given_y, u_y_given_x = theil([("A", "a", 5), ("A", "b", 5), ("B", "c", 10)])
        self.assertAlmostEqual(u_x_given_y, 1)
        self.assertAlmostEqual(u_y_given_x, 2 / 3)


class EndpointNoveltyTests(unittest.TestCase):
    def test_new_endpoints_preserve_origin_corridor_and_direct_routes(self):
        model = toy_model()
        model["bank_country"] = np.array([0, 0, 1, 1, 1, 1, 1])
        model["endpoint_novelty"] = dict(singleton_payment_share=1, recurring_payment_share=0,
                                        reuse_probability=0)
        first = np.full(10, 1)
        target = np.full(10, 2)
        length = np.array([2, 2] + [3] * 8)
        candidate = EndpointNovelty(model, 42)
        changed = candidate.replace(first, target.copy(), length)
        np.testing.assert_array_equal(changed[:2], target[:2])
        np.testing.assert_array_equal(model["bank_country"][changed], model["bank_country"][target])
        replacements = changed[changed != target]
        self.assertEqual(len(replacements), 4)
        self.assertEqual(len(set(replacements)), 4)
        np.testing.assert_array_equal(candidate.replace(first, target.copy(), length), target)

    def test_new_endpoints_by_popularity_prefer_banks_that_receive_more(self):
        model = toy_model()
        model["bank_country"] = np.array([0, 0, 1, 1, 1, 1, 1])
        model["nb"] = 7
        model["endpoint_a"] = np.array([0, 0, 0]); model["endpoint_b"] = np.array([2, 3, 4])
        model["endpoint_pc"] = np.array([2, 2, 2]); model["endpoint_p"] = np.array([1.0, 1.0, 998.0])
        model["slots"] = {("receiver", 4, False): 500, ("receiver", 2, True): 1, ("sender", 0, True): 3}
        model["endpoint_novelty"] = dict(singleton_payment_share=1, recurring_payment_share=0,
                                        reuse_probability=0, by_popularity=True)
        picks = []
        for seed in range(300):
            changed = EndpointNovelty(model, seed).replace(np.array([1]), np.array([2]), np.array([3]))
            picks.append(int(changed[0]))
        self.assertGreater(picks.count(4), 250)
        self.assertTrue(set(picks) <= {2, 3, 4, 5, 6})
