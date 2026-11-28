"""T7, added after the result: do the hour shifts equal real time-zone differences, and for which season?

Outside reference used to read the result, not as data: the IANA time zone database (version 2026f,
https://www.iana.org/time-zones), the copy installed with the operating system (country to zone list in
zone.tab; offsets through Python's zoneinfo).
"""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from common import OUT, save

zones = {}
for line in Path('/usr/share/zoneinfo/zone.tab').read_text().splitlines():
    if line and not line.startswith('#'):
        cc, _, zone = line.split('\t')[:3]
        zones.setdefault(cc, []).append(zone)


def offsets(cc, when):
    return [ZoneInfo(z).utcoffset(when).total_seconds() / 3600 for z in zones.get(cc, [])]


t7 = json.loads((OUT / 't7_hour_shift_by_country.json').read_text())
dates = {'15 January 2023': datetime(2023, 1, 15, 12), '15 June 2023': datetime(2023, 6, 15, 12)}
result = {'tz_database_version': Path('/usr/share/zoneinfo/+VERSION').read_text().strip(),
          'anchor': 'the reference country (US) on New York time', 'countries': len(t7['per_country'])}
for label, when in dates.items():
    anchor = ZoneInfo('America/New_York').utcoffset(when).total_seconds() / 3600
    hit, miss, differ = 0, [], 0
    for c in t7['per_country']:
        implied = c['shift_all_months'] + anchor
        offs = offsets(c['country'], when)
        if any(abs(o - implied) <= 0.5 for o in offs):
            hit += 1
        else:
            miss.append({'country': c['country'], 'implied_utc_offset': implied, 'zone_offsets': sorted(set(offs))})
    result[label] = {'shift_equals_a_zone_of_the_country': hit, 'not_equal': miss}
# Countries whose difference from New York changes between the two dates decide the season.
changed = []
for c in t7['per_country']:
    d = {}
    for label, when in dates.items():
        anchor = ZoneInfo('America/New_York').utcoffset(when).total_seconds() / 3600
        d[label] = sorted({o - anchor for o in offsets(c['country'], when)})
    if d['15 January 2023'] != d['15 June 2023']:
        s = c['shift_all_months']
        changed.append({'country': c['country'], 'shift': s,
                        'fits_january': any(abs(x - s) <= 0.5 for x in d['15 January 2023']),
                        'fits_june': any(abs(x - s) <= 0.5 for x in d['15 June 2023'])})
result['countries_whose_difference_changes_with_the_season'] = {
    'count': len(changed), 'fit_january_only': sum(x['fits_january'] and not x['fits_june'] for x in changed),
    'fit_june_only': sum(x['fits_june'] and not x['fits_january'] for x in changed),
    'fit_both': sum(x['fits_january'] and x['fits_june'] for x in changed),
    'fit_neither': sum(not x['fits_january'] and not x['fits_june'] for x in changed), 'list': changed}
# Each country's quietest days on its own clock (offset of 15 January 2023), for countries whose zones all
# have the same January offset. Weekly profiles of unlabelled payments, all months.
import numpy as np

from common import connect

DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
january = datetime(2023, 1, 15, 12)
con = connect()
prof = {}
for sc, h, n in con.execute("SELECT sc, ((es // 3600) + 72) % 168, count(*) FROM src.pay WHERE label = '' GROUP BY 1, 2").fetchall():
    prof.setdefault(sc, np.zeros(168))[h] = n
local = {}
for c in t7['per_country']:
    offs = sorted(set(offsets(c['country'], january)))
    if len(offs) != 1 or offs[0] != int(offs[0]):
        continue
    day_totals = np.roll(prof[c['country']], int(offs[0])).reshape(7, 24).sum(axis=1)
    local[c['country']] = {'january_offset_hours': int(offs[0]), 'two_quietest_local_days': [DAYS[d] for d in sorted(np.argsort(day_totals)[:2])],
                           'share_on_saturday_and_sunday_pct': round(100 * float(day_totals[5:].sum() / day_totals.sum()), 2)}
ny = np.roll(prof['US'], -5).reshape(7, 24).sum(axis=1)
result['quietest_local_days'] = {
    'countries_with_one_whole_hour_january_offset': len(local),
    'saturday_and_sunday': sum(v['two_quietest_local_days'] == ['Sat', 'Sun'] for v in local.values()),
    'other_days': {k: v for k, v in local.items() if v['two_quietest_local_days'] != ['Sat', 'Sun']},
    'united_states_on_new_york_time': {'two_quietest_local_days': [DAYS[d] for d in sorted(np.argsort(ny)[:2])],
                                       'share_on_saturday_and_sunday_pct': round(100 * float(ny[5:].sum() / ny.sum()), 2)},
    'gulf_countries': {k: local[k] for k in ('SA', 'QA', 'BH', 'KW', 'OM', 'AE') if k in local}}
save('t7b_shift_against_time_zones', result)
