"""Regression checks for the competition output and route experiment."""
import csv
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import duckdb
import numpy as np

from endpoint_novelty import EndpointNovelty
from main import OUTPUT_COLUMNS, write_csv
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
                        f"SELECT {', '.join(OUTPUT_COLUMNS)} FROM ({rendered_select(variable)})"
                    ).fetchall()
                self.assertEqual(actual, sorted([str(value) for value in row] for row in expected))
                result = evaluate(path, path, 7, exact_overlap=True)
                self.assertEqual(result["source_record_overlaps"], 1500)
                self.assertLess(max(result["generated_fidelity"]["jensen_shannon"].values()), 1e-7)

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
