"""T7 (gap 7): hour shift and quietest days for each sender-bank country."""
from collections import Counter

import numpy as np

from common import JUL, JUN, connect, save

DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
con = connect()
# Hour of the week in UTC: 0 is Monday 00:00 (1 January 1970 was a Thursday).
rows = con.execute(f"""SELECT sc, CASE WHEN es < {JUN} THEN 0 WHEN es < {JUL} THEN 1 ELSE 2 END AS m,
    ((es // 3600) + 72) % 168 AS h, count(*) FROM src.pay WHERE label = '' GROUP BY 1, 2, 3""").fetchall()
prof = {}
for sc, m, h, n in rows:
    prof.setdefault(sc, np.zeros((3, 168)))[m, h] = n
keep = sorted((c for c, p in prof.items() if p[:2].sum() >= 5000 and p[2].sum() >= 1000), key=lambda c: -prof[c].sum())
ref = keep[0]


def best_shift(p, q):
    """Hours to move profile p later so that it best matches q (correlation over the 168-hour week)."""
    cors = [np.corrcoef(np.roll(p, s), q)[0, 1] for s in range(168)]
    s = int(np.argmax(cors))
    return (s if s < 84 else s - 168), float(max(cors))


def quiet_days(p):
    return sorted(int(d) for d in np.argsort(p.reshape(7, 24).sum(axis=1))[:2])


def day_busier(p):
    by_hour = p.reshape(7, 24).sum(axis=0)
    return bool(by_hour[12:18].sum() > by_hour[0:6].sum())


def gap(a, b):
    return min((a - b) % 168, (b - a) % 168)


countries, stable = [], 0
not_busier_before = not_busier_after = 0
for c in keep:
    shifts, cors, quiet = [], [], []
    for m in range(3):
        s, r = best_shift(prof[c][m], prof[ref][m])
        shifts.append(s); cors.append(round(r, 3))
        quiet.append(quiet_days(np.roll(prof[c][m], s)))
    ok = gap(shifts[0], shifts[1]) <= 1 and gap(shifts[0], shifts[2]) <= 1 and quiet[0] == quiet[1] == quiet[2]
    stable += ok
    allp = prof[c].sum(axis=0)
    s_all, _ = best_shift(allp, prof[ref].sum(axis=0))
    not_busier_before += not day_busier(allp)
    not_busier_after += not day_busier(np.roll(allp, s_all))
    countries.append({
        'country': c, 'payments': int(allp.sum()), 'shift_hours_may_june_july': shifts, 'match_may_june_july': cors,
        'shift_all_months': s_all,
        'quietest_days_after_shift': [[DAYS[d] for d in q] for q in quiet],
        'stable': bool(ok)})
ref_hours = prof[ref].sum(axis=0).reshape(7, 24)
result = {
    'reference_country': ref, 'countries': len(keep), 'stable_countries': int(stable),
    'stable_pct': round(100 * stable / len(keep), 1),
    'reference_quietest_days_utc': [DAYS[d] for d in quiet_days(prof[ref].sum(axis=0))],
    'reference_busiest_hour_utc': int(ref_hours.sum(axis=0).argmax()),
    'reference_share_on_two_quietest_days_pct': round(100 * np.sort(ref_hours.sum(axis=1))[:2].sum() / ref_hours.sum(), 2),
    'afternoon_not_busier_than_night': {'before_shift': int(not_busier_before), 'after_shift': int(not_busier_after)},
    'shift_hours_count': dict(sorted(Counter(c['shift_all_months'] for c in countries).items())),
    'quietest_days_after_shift_count': dict(Counter('-'.join(c['quietest_days_after_shift'][2]) for c in countries).most_common()),
    'lowest_match': min(min(c['match_may_june_july']) for c in countries),
    'per_country': countries,
}
save('t7_hour_shift_by_country', result)
