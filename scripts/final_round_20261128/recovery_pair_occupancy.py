"""Compare bank-pair novelty by route length in the file and the V10 seeds.

Usage: recovery_pair_occupancy.py V10_RUN_ROOT
The run root must contain run-2026, run-7 and run-42. Only counts are saved.
"""
import sys
from datetime import datetime, timezone
from math import fsum
from pathlib import Path

from common import AUG, JUL, JUN, MAY1, connect, save


def occupancy(con):
    rows = con.execute("""
        WITH pair_counts AS (
          SELECT left(route, 8) AS first, right(route, 8) AS last,
                 bool_or(es < ?) AS known,
                 count_if(es >= ? AND pc = 3) AS three,
                 count_if(es >= ? AND pc = 4) AS four,
                 count_if(es >= ? AND pc >= 5) AS five
          FROM routes WHERE pc >= 3 AND es < ? GROUP BY first, last
        ), cohorts AS (
          SELECT known, unnest(['all', '3', '4', '5+']) AS banks,
                 unnest([three + four + five, three, four, five]) AS payments
          FROM pair_counts
        )
        SELECT banks, sum(payments), count(*), count_if(NOT known),
               sum(payments) FILTER (WHERE NOT known),
               count_if(NOT known AND payments = 1)
        FROM cohorts WHERE payments > 0 GROUP BY banks ORDER BY banks
    """, [JUL, JUL, JUL, JUL, AUG]).fetchall()
    return {length: dict(zip(('payments', 'july_pairs', 'new_pairs', 'payments_on_new_pairs',
                              'new_pairs_with_one_payment'), counts)) for length, *counts in rows}


def forecast(con, start, end, *, receivers=False):
    """Project new bank pairs or bank–receiver links at a supplied payment volume."""
    if receivers:
        source = "src.pay WHERE label = '' AND bb <> ''"
        keys = "bb, racct"
    else:
        source = "routes WHERE pc >= 3"
        keys = "left(route, 8), right(route, 8)"
    rows = con.execute(f"""
        WITH counts AS (
          SELECT count_if(es < $start) AS earlier, count_if(es >= $start) AS later
          FROM {source} AND es < $end GROUP BY {keys}
        )
        SELECT earlier, count(*) AS frequency, sum(later) AS later_payments,
               count_if(later > 0) AS test_pairs, count_if(later = 1) AS test_singletons
        FROM counts GROUP BY earlier ORDER BY earlier
    """, {'start': start, 'end': end}).fetchall()
    train_n = sum(earlier * frequency for earlier, frequency, *_ in rows)
    test_n = sum(row[2] for row in rows)
    ratio = test_n / train_n
    if ratio >= 1:
        raise ValueError("Good–Toulmin projection requires a smaller test sample")
    spectrum = {earlier: frequency for earlier, frequency, *_ in rows if earlier > 0}
    _, _, _, new_pairs, singletons = rows[0]
    assert rows[0][0] == 0
    # Good–Toulmin's alternating series for new pairs. Its derivative times the
    # exposure ratio also estimates how many of those pairs occur exactly once.
    terms = {k: -frequency * (-ratio)**k for k, frequency in spectrum.items()}
    return {'history_payments': train_n, 'test_payments_supplied': test_n,
            'actual_new_pairs': new_pairs, 'actual_new_singletons': singletons,
            'linear_singleton_baseline': round(ratio * spectrum[1]),
            'estimated_new_pairs': round(fsum(terms.values())),
            'estimated_new_singletons': round(fsum(k * term for k, term in terms.items()))}


if __name__ == '__main__':
    run_root = Path(sys.argv[1])
    con = connect()
    con.execute("CREATE TEMP TABLE routes AS SELECT es, route, pc FROM src.pay")
    result = {'source': occupancy(con), 'source_projections': {
        'June 16–30': forecast(con, JUN + 15 * 86400, JUL),
        'July': forecast(con, JUL, AUG),
    }, 'source_receiver_link_projections': {
        'June 16–30': forecast(con, JUN + 15 * 86400, JUL, receivers=True),
        'July': forecast(con, JUL, AUG, receivers=True),
    }}
    week = 7 * 86400
    result['rolling_7_day_projections'] = {
        datetime.fromtimestamp(start, timezone.utc).date().isoformat(): forecast(con, start, start + week)
        for start in range(MAY1 + 21 * 86400, AUG - week + 1, week)
    }
    for seed in (2026, 7, 42):
        source = str(run_root / f'run-{seed}' / 'payments-*.parquet')
        con.execute("""
            CREATE OR REPLACE TEMP TABLE routes AS
            SELECT EPOCH_SECONDS AS es, BIC8_PATH AS route, PARTICIPANT_COUNT AS pc
            FROM read_parquet(?)
        """, [source])
        result[str(seed)] = occupancy(con)
    save('recovery_pair_occupancy', result)
