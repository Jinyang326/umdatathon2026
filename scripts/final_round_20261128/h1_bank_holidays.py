"""H1 (from W2): bank holidays in 2023 for Saudi Arabia and the United States (card in final_round_test_cards_20261128.md)."""
import datetime as dt

from common import connect, save

SHIFT = {'SA': 3, 'US': -5}                         # whole-hour shift of each country's week (T7)
TEST = {'SA': ['2023-06-25', '2023-06-26', '2023-06-27', '2023-06-28', '2023-06-29'],   # Eid al-Adha, Saudi working days
        'US': ['2023-05-29', '2023-06-19', '2023-07-04']}                                   # federal holidays
day = dt.date.fromisoformat
NOT_REFERENCE = {'SA': {day('2023-06-23') + dt.timedelta(i) for i in range(9)},            # 23 June to 1 July
                 'US': {day(d) for d in TEST['US']}}
FIRST, LAST = day('2023-04-30'), day('2023-07-31')

con = connect()
result = {'shift_hours': SHIFT}
for country, shift in SHIFT.items():
    rows = con.execute(f"""SELECT DATE '1970-01-01' + CAST((es + {shift} * 3600) // 86400 AS INTEGER) AS d,
                                  count_if(sc = ?) AS own, count_if(sc <> ?) AS other
                           FROM src.pay WHERE label = '' GROUP BY 1""", [country, country]).fetchall()
    own = {r[0]: r[1] for r in rows}
    other = {r[0]: r[2] for r in rows}
    days = []
    for d in map(day, TEST[country]):
        refs = [d + dt.timedelta(k) for k in (-14, -7, 7, 14)]
        refs = [r for r in refs if FIRST < r < LAST and r not in NOT_REFERENCE[country]]
        ratio = lambda c: round(c.get(d, 0) / (sum(c.get(r, 0) for r in refs) / len(refs)), 3)
        days.append({'local_day': d.isoformat(), 'weekday': d.strftime('%A'), 'reference_days': [r.isoformat() for r in refs],
                     'payments': own.get(d, 0), 'ratio': ratio(own), 'control_ratio': ratio(other)})
    result[country] = {'test_days': days,
                       'pass': all(x['ratio'] < 0.5 for x in days) and all(0.8 <= x['control_ratio'] <= 1.2 for x in days)}
save('h1_bank_holidays', result)
