"""T8 (gap 8): do durations or completion times bunch at slow bank pairs?"""
from common import AUG, JUL, JUN, MAY16, connect, save

con = connect()
con.execute("""CREATE TEMP TABLE two AS SELECT es, left(route, 8) AS f, right(route, 8) AS l, dur::BIGINT AS dur
    FROM src.pay WHERE label = '' AND pc = 2""")
# May has no earlier month in the file: its history is the days before 16 May and its test is 16 to 31 May.
windows = {'May (16 to 31)': (MAY16, JUN), 'June': (JUN, JUL), 'July': (JUL, AUG)}
result = {}
for name, (start, end) in windows.items():
    con.execute(f"""CREATE OR REPLACE TEMP TABLE hist AS SELECT f, l, median(dur) AS med FROM two
        WHERE es < {start} GROUP BY ALL HAVING count(*) >= 5""")
    rows = con.execute(f"""
        SELECT h.med >= 100 AS slow, count(*) AS n,
               avg((t.dur % 60 = 0)::INT) AS whole_minutes,
               avg(((t.es + t.dur) % 300 < 60)::INT) AS after_five_minute_mark,
               avg(((t.es + t.dur) % 60 = 0)::INT) AS ends_on_a_whole_minute,
               avg(((t.es + t.dur) % 3600 < 60)::INT) AS first_minute_of_the_hour,
               median(abs(t.dur - h.med)) AS typical_error_seconds,
               median(abs(t.dur - h.med) / h.med) AS typical_error_share,
               median(t.dur) AS median_duration
        FROM two t JOIN hist h USING (f, l) WHERE t.es >= {start} AND t.es < {end} GROUP BY 1 ORDER BY 1""").fetchall()
    out = {}
    for slow, n, m1, m2, m3, m4, err, rel, med in rows:
        out['slow pairs' if slow else 'fast pairs'] = {
            'payments': n, 'median_duration_seconds': med,
            'M1_whole_minute_durations_pct': round(100 * m1, 3), 'M1_times_chance': round(m1 * 60, 2),
            'M2_ends_in_first_minute_after_a_five_minute_mark_pct': round(100 * m2, 3), 'M2_times_chance': round(m2 * 5, 3),
            'ends_exactly_on_a_whole_minute_pct': round(100 * m3, 3), 'ends_in_first_minute_of_an_hour_pct': round(100 * m4, 3),
            'typical_error_of_earlier_median_seconds': err, 'typical_error_as_share_of_median_pct': round(100 * rel, 1)}
    result[name] = out
# Reported with the test: where in the last digits the long durations fall (all unlabelled two-bank payments of 100 seconds or more).
last = con.execute("SELECT dur % 10, count(*) FROM two WHERE dur >= 100 GROUP BY 1 ORDER BY 1").fetchall()
total = sum(n for _, n in last)
result['last_digit_of_durations_of_100_seconds_or_more_pct'] = {str(int(d)): round(100 * n / total, 2) for d, n in last}
sec = con.execute("SELECT (es + dur) % 60 AS s, count(*) FROM two WHERE dur >= 100 GROUP BY 1").fetchall()
result['completion_second_of_the_minute_long_durations'] = {'lowest_pct': round(100 * min(n for _, n in sec) / total, 3),
                                                            'highest_pct': round(100 * max(n for _, n in sec) / total, 3), 'even_pct': round(100 / 60, 3)}
save('t8_duration_bunching', result)
