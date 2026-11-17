"""Rebuild the Time dashboard from the aggregate files in data/. No raw payment data is read.

The page keeps the findings and the numbers of Jinyang's Time draft (dashboard/by jinyang/time_dashboard.png) and puts them in the shared layout
of ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import csv, json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
RAW = json.loads((D / 'time_numbers.json').read_text())             # copied by script from the saved outputs of the arrival timing notebook
N = {k: v['value'] for k, v in RAW.items() if isinstance(v, dict)}
L = {r['metric']: r for r in csv.DictReader((D / 'results_ledger_time.csv').open(encoding='utf-8'))}     # the two Time rows of the results table of the final notebook
assert RAW['local_time_zones_verified'] is False                    # the page says that the moves are not checked against time zones

DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def weekdays(period):
    """Payments per day of each weekday, with the average weekend day of the same period as 1."""
    per_day = {r['weekday']: r['payments_per_day'] for r in N['payments_per_day_by_weekday'] if r['period'] == period}
    weekend = (per_day['Saturday'] + per_day['Sunday']) / 2
    return [per_day[d] / weekend for d in DAYS]


before, july = weekdays('Earlier'), weekdays('July')
W = N['weekday_against_weekend']
assert abs(sum(before[:5]) / 5 - W['before_july']) < 1e-6 and abs(sum(july[:5]) / 5 - W['july']) < 1e-6, 'the table by weekday and the ratio of the notebook disagree'
july_weeks = [w['ratio'] for w in W['by_week'] if w['period'] == 'July']; assert len(july_weeks) == 4
H = N['noon_against_midnight']; hours = N['payments_per_hour']
assert H['noon_hours_utc'] == [12, 13, 14, 15, 16, 17] and H['midnight_hours_utc'] == [0, 1, 2, 3, 4, 5], 'the wording of the two windows no longer fits'
noon = lambda key: sum(h[key] for h in hours if 12 <= h['hour_utc'] <= 17) / sum(h[key] for h in hours if h['hour_utc'] <= 5)
assert abs(noon('july_per_hour') - H['july']) < 1e-3 and abs(noon('before_july_per_hour') - H['before_july']) < 1e-3
noon_weeks = [w['ratio'] for w in H['by_week'] if w['period'] == 'July']; assert len(noon_weeks) == 4
share_of_day = lambda key: [100 * h[key] / sum(x[key] for x in hours) for h in hours]
week_pattern = N['whole_week_pattern_july_distance_points']
G = N['sender_country_groups']; assert G['groups'] == G['closer_to_own_pattern'] == 97
C = N['country_patterns_july_distance_points']; n_countries_july = RAW['country_patterns_july_distance_points']['july_payments']
assert RAW['country_patterns_july_distance_points']['reference_country'] == 'US'
weeks = N['weeks']; assert len(weeks['before_july']) == 8 and len(weeks['july']) == 4
explained, explained_one = 100 * float(L['Country hourly-profile R²']['value']), 100 * float(L['Country hourly-profile R²']['baseline'])
cells_of_day_check = int(float(L['Country hourly-profile R²']['population']))        # one cell for each sender country and hour of the day
assert cells_of_day_check % 24 == 0, 'the check on the hours of the day no longer has 24 cells for each country'
countries_of_day_check = cells_of_day_check // 24
assert 'country totals supplied' in L['Country hourly-profile R²']['conditions'], 'the check on the hours of the day no longer uses the July totals'

COUNTRY = {'US': 'United States', 'CH': 'Switzerland', 'GB': 'United Kingdom', 'FR': 'France', 'DE': 'Germany', 'SG': 'Singapore', 'CN': 'China', 'IT': 'Italy',
           'BE': 'Belgium', 'LU': 'Luxembourg'}
moves = N['moves_of_the_ten_largest_sender_countries']; us = moves[0]
assert us['sender_country'] == 'US' and us['move_in_hours_of_the_week'] == 0
earlier = {}                                                        # hours earlier than the United States -> countries
for m in moves[1:]:
    hours_earlier = 168 - m['move_in_hours_of_the_week']
    # the busiest six hours of the country, chosen before July, start that many hours before those of the United States
    assert (us['busiest_six_hours_start_utc_before_july'] - m['busiest_six_hours_start_utc_before_july']) % 24 == hours_earlier % 24 and hours_earlier < 24
    earlier.setdefault(hours_earlier, []).append(COUNTRY[m['sender_country']])


# ---------------------------------------------------------------- the three graphs
def weekday_chart(p, x0, y0, w, h):
    """Payments on each weekday against the average weekend day of the same period, before July and in July."""
    x, y = heading(p, x0, y0, w, '01  Every weekday is about three times a weekend day',
                   'Payments on each day of the week. 1 = an average weekend day of the same period.')
    legend(p, x, y + 10, [(LIGHT_B, 'Before July (8 weeks)'), (FILE, 'July (4 weeks)'), (OTHER, 'An average weekend day')])
    left, right, top, bottom = x + 26, x0 + w - 20, y + 44, y0 + h - 82
    Y = lambda v: bottom - (bottom - top) * v / 4
    for tick in (0, 1, 2, 3, 4):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, str(tick), 11, M, anchor='end')
    slot = (right - left) / 7; bar = 20
    for i, day in enumerate(DAYS):
        cx = left + slot * (i + 0.5)
        for k, (v, col) in enumerate(((before[i], LIGHT_B), (july[i], FILE))):
            bx = cx - bar - 1 + k * (bar + 2)
            p.box(bx, Y(v), bar, bottom - Y(v), col, 2)
        p.text(cx, min(Y(max(before[i], july[i])), Y(1)) - 6, f'{july[i]:.2f}', 11.5, INK, True, 'middle')      # a label never sits on the dashed line
        p.text(cx, bottom + 17, day[:3], 11.5, M, anchor='middle')
    p.line(left, Y(1), right, Y(1), OTHER, 2, [5, 4])
    caption(p, x0, y0, w, h, 'The number above each pair of bars is the July value. Only **full weeks** are counted, so every day of the week is counted equally often.', 2)


def hours_chart(p, x0, y0, w, h):
    """Share of the day's payments in each hour (UTC), before July and in July, against a day with equal hours."""
    x, y = heading(p, x0, y0, w, '02  The hours of the day repeat in July',
                   "Share of a day's payments in each hour (UTC), all sender countries together.", 1)
    legend(p, x, y + 10, [(LIGHT_B, 'Before July'), (FILE, 'July'), (OTHER, 'If every hour were equal')])
    left, right, top, bottom = x + 34, x0 + w - 24, y + 44, y0 + h - 88
    X = lambda hour: left + (right - left) * hour / 23
    Y = lambda v: bottom - (bottom - top) * v / 7
    for a, b in ((0, 5), (12, 17)):                                  # the two windows that are compared
        p.box(X(a) - 6, top, X(b) - X(a) + 12, bottom - top, BG)
    for tick in (0, 2, 4, 6):
        p.line(left, Y(tick), right, Y(tick)); p.text(left - 8, Y(tick) + 4, f'{tick}%', 11, M, anchor='end')
    p.line(left, Y(100 / 24), right, Y(100 / 24), OTHER, 2, [5, 4])
    p.poly([(X(i), Y(v)) for i, v in enumerate(share_of_day('before_july_per_hour'))], LIGHT_B, 7)             # wide and light, so it stays visible under the July line
    p.poly([(X(i), Y(v)) for i, v in enumerate(share_of_day('july_per_hour'))], FILE, 2)
    for hour in (0, 6, 12, 18, 23):
        p.text(X(hour), bottom + 17, f'{hour:02d}:00', 11, M, anchor='middle')
    p.text((X(0) + X(5)) / 2, top + 14, '00:00 to 06:00', 10.5, M, True, 'middle'); p.text((X(12) + X(17)) / 2, top + 14, '12:00 to 18:00', 10.5, M, True, 'middle')
    p.text((left + right) / 2, bottom + 34, 'Hour of the day (UTC)', 11, M, anchor='middle')
    caption(p, x0, y0, w, h, f"One pattern for the whole week, worked out before July, places {week_pattern['Earlier full weekly profile']:.2f}% of July payments in another hour "
                             f"of the week. A week with equal hours places {week_pattern['Uniform week']:.1f}%.", 2)


def countries_chart(p, x0, y0, w, h):
    """How far the July payments of the sender countries are from four patterns worked out before July, and the moves of the largest countries."""
    x, y = heading(p, x0, y0, w, '03  One shared pattern, moved for each country, fits almost as well as its own',
                   f"Share of July payments that a pattern places in another hour of the week. Lower is better. {G['groups']} sender countries.")
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Simpler patterns'), (FILE, 'Own pattern')])
    rows = [('One worldwide pattern for all countries', C['Global earlier profile'], f"{C['Global earlier profile']:.1f}%", OTHER),
            ('One shared pattern, moved inside the day only', C['Shared template / within-day shift'], f"{C['Shared template / within-day shift']:.1f}%", OTHER),
            ('One shared pattern, moved along the week', C['Shared template / whole-week shift'], f"{C['Shared template / whole-week shift']:.1f}%", RULES),
            ("Each country's own earlier pattern", C['Own earlier 168-slot profile'], f"{C['Own earlier 168-slot profile']:.1f}%", FILE)]
    yy = bars(p, x, y + 32, w - 40, rows, 24, pitch=42, bar=15)
    p.line(x, yy + 2, x0 + w - 20, yy + 2); yy += 20
    p.text(x, yy, 'THE PATTERN OF A COUNTRY AGAINST THE UNITED STATES', 10.5, M, True)
    for hours_earlier in sorted(earlier):
        yy += 18
        end = p.text(x, yy, f'{hours_earlier} hours earlier', 12, INK, True)
        p.text(end + 8, yy, ', '.join(earlier[hours_earlier]), 11.5, M, fit=x0 + w - 20 - end - 8)
    caption(p, x0, y0, w, h, f"Separate check on the 24 hours of the day, {countries_of_day_check} sender countries, each country's July total given: the moved "
                             f'pattern explains {explained:.1f}% of the differences between the hourly numbers of payments; without the move, {explained_one:.1f}%.', 3)


# ---------------------------------------------------------------- the page
dashboard(P, 'time_dashboard', 'TIME',
          'Payments follow one weekly pattern, moved by whole hours for each sender country',
          'A weekday has about 3.2 times the payments of a weekend day, and the busy hours repeat in July. The moves are not checked against time zones.',
          [dict(head='1   DAYS OF THE WEEK',
                number=f"{W['july']:.2f} times",
                rule='as many payments on an average **weekday** as on an average **weekend day** in July. Before July the number was '
                     f"{W['before_july']:.2f}, and each of the four July weeks lies between {min(july_weeks):.2f} and {max(july_weeks):.2f}.",
                tag=('holds', 'HOLDS IN JULY', 'eight full weeks before July, four full weeks in July'),
                graph=('graph_01_days_of_the_week', weekday_chart)),
           dict(head='2   HOURS OF THE DAY',
                number=f"{H['july']:.2f} times",
                rule='as many July payments between **12:00 and 18:00** as between **00:00 and 06:00** (UTC). Before July the number was '
                     f"{H['before_july']:.2f}, and the four July weeks lie between {min(noon_weeks):.2f} and {max(noon_weeks):.2f}.",
                tag=('holds', 'HOLDS IN JULY', 'the two windows were chosen from the weeks before July'),
                graph=('graph_02_hours_of_the_day', hours_chart)),
           dict(head='3   SENDER COUNTRIES',
                number=f"{G['closer_to_own_pattern']} of {G['groups']}",
                rule='sender countries are closer in July to their **own earlier pattern** than to the **worldwide pattern**, which places '
                     f"{C['Global earlier profile']:.1f}% of their payments in another hour of the week. One **shared pattern moved by whole hours** places "
                     f"{C['Shared template / whole-week shift']:.1f}%.",
                tag=('holds', 'HOLDS IN JULY', 'patterns and moves worked out before July'),
                graph=('graph_03_sender_countries', countries_chart))],
          f"All hours are in UTC, and the **moves are worked out from the payments**: they are not checked against time zones or opening hours. For {G['noon_window_does_not_lead']} of the "
          f"{G['groups']} sender countries the window from 12:00 to 18:00 is not busier than the window from 00:00 to 06:00, so the worldwide hours are not a rule for every country. "
          'The patterns give when payments arrive, not how many: the number of payments in a week is not explained.',
          '**UTC** = the world standard time. **Full weeks** = 1 May to 25 June (before July) and 3 to 30 July 2023. **Sender country** = the country of the sender\'s bank. ' + SOURCE)
