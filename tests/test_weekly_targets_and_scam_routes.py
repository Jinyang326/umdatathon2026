import unittest

import numpy as np

from weekly_targets_and_scam_routes import MONDAY, WEEK, fit_scam_routes, stratified_sender_draws, week_day_weights


def toy_model():
    profile = np.ones(168) / 168
    start = MONDAY - 3600
    return {'v8_weeks': {'start': start, 'profile': profile, 'crossing_week': 8, 'crossing_target': 950_000,
                         'crossing_fraction_before_cutoff': 121 / 168, 'draw_set': [500_000, 750_000, 850_000, 1_200_000],
                         'targets': [750_000, 500_000, 500_000, 850_000, 850_000, 750_000, 850_000, 1_200_000]},
            'v8_sender_rank': np.array([2, 0, 1, 3])}


class WeekWeights(unittest.TestCase):
    def setUp(self):
        self.m = toy_model()
        self.start_day = (MONDAY - 3600 - 12 * 3600) // 86400
        self.cut_day = 1688169600 // 86400
        self.days = np.arange(self.start_day, 1690848000 // 86400)
        self.history = np.full(self.cut_day - self.start_day, 100_000)

    def test_probabilities_sum_to_one_and_nothing_after_last_week(self):
        p, info = week_day_weights(self.m, self.days, self.history, self.cut_day, 7)
        self.assertAlmostEqual(p.sum(), 1.0)
        self.assertEqual(p[-1], 0.0)                       # 31 July lies after the 13th week
        self.assertEqual(len(info['later_week_targets']), 4)
        self.assertTrue(set(info['later_week_targets']) <= {500_000, 750_000, 850_000, 1_200_000})

    def test_supplied_total_fixes_the_later_mass(self):
        total = int(self.history.sum() + 3_000_000)
        p, info = week_day_weights(self.m, self.days, self.history, self.cut_day, 7, window_total=total)
        self.assertAlmostEqual(info['july_expected'], 3_000_000, delta=1)
        self.assertAlmostEqual(p[self.days < self.cut_day].sum(), self.history.sum() / total, places=6)

    def test_file_size_gives_round_later_targets_with_the_right_sum(self):
        p, info = week_day_weights(self.m, self.days, self.history, self.cut_day, 3, rows=10_000_000)
        later = info['later_week_targets']
        self.assertEqual(sum(later), 10_000_000 - 6_250_000 - 950_000)
        self.assertTrue(all(x % 50_000 == 0 and 500_000 <= x <= 1_200_000 for x in later))
        self.assertLessEqual(max(later) - min(later), 50_000)
        self.assertEqual(info['rule'], 'equal round targets adding up to the file size')

    def test_remainder_goes_to_seeded_weeks(self):
        rows = 10_000_000 + 100_000
        _, a = week_day_weights(self.m, self.days, self.history, self.cut_day, 1, rows=rows)
        self.assertEqual(sorted(a['later_week_targets']), [700_000, 700_000, 750_000, 750_000])

    def test_small_pilot_falls_back_to_free_draws(self):
        _, info = week_day_weights(self.m, self.days, self.history, self.cut_day, 3, rows=1_000_000)
        self.assertEqual(info['file_size_used'], None)

    def test_seed_changes_only_later_targets(self):
        a, _ = week_day_weights(self.m, self.days, self.history, self.cut_day, 1)
        b, _ = week_day_weights(self.m, self.days, self.history, self.cut_day, 2)
        past = self.days < self.cut_day
        np.testing.assert_allclose(a[past] / a[past].sum(), b[past] / b[past].sum())


class ScamRoutes(unittest.TestCase):
    def test_retain_scales_by_source_over_parent_rate(self):
        import duckdb
        con = duckdb.connect()
        con.execute("""CREATE TABLE train AS SELECT * FROM (VALUES ('CEO_SCAM','Covered',0,3),('CEO_SCAM','Serial',0,3),
            ('CEO_SCAM','Serial',0,3),('CEO_SCAM','Covered',0,2)) t(label,ttype,es,pc)""")
        con.execute("""CREATE TABLE parent AS SELECT * FROM (VALUES ('CEO_SCAM','Covered',0,3),('CEO_SCAM','Covered',0,3),
            ('CEO_SCAM','Serial',0,4)) t(ANOMALY_TYPE,TRANSACTION_TYPE_CODE,EPOCH_SECONDS,PARTICIPANT_COUNT)""")
        model = {'event_routing': {'CEO_SCAM': {'retain_covered': .5}}}
        routing, detail = fit_scam_routes(con, model, 'parent')
        # Source 1 of 3 on long routes, parent 2 of 3: ratio (1.5 / 4) / (2.5 / 4) = 0.6.
        self.assertAlmostEqual(routing['CEO_SCAM']['retain_covered'], .3)
        self.assertEqual(detail['CEO_SCAM']['source_before_july'], [1, 3])
        self.assertEqual(model['event_routing']['CEO_SCAM']['retain_covered'], .5)


class SenderDraws(unittest.TestCase):
    def test_known_accounts_get_stable_draws_and_new_accounts_none(self):
        ids = np.array([0, 1, 2, 3, (1 << 29) + 5], dtype=np.uint64) + np.uint64(7 << 32)
        u = stratified_sender_draws(toy_model(), ids, 2026)
        self.assertTrue(np.isnan(u[:, 4]).all())
        self.assertTrue(((u[:, :4] >= 0) & (u[:, :4] < 1)).all())
        np.testing.assert_array_equal(u, stratified_sender_draws(toy_model(), ids, 2026))

    def test_heavy_accounts_are_spread_over_the_rate(self):
        rank = np.arange(10_000)
        m = {'v8_sender_rank': rank}
        u = stratified_sender_draws(m, np.arange(10_000, dtype=np.uint64), 7)[0]
        for k in (10, 100, 1000):
            self.assertLess(abs((u[:k] < .155).mean() - .155), 1.5 / k + .01)


if __name__ == '__main__':
    unittest.main()
