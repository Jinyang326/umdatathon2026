"""P1: which payments on a route through another currency zone get another currency (card in final_round_test_cards_20261128.md)."""
from common import TESTS, connect, save

con = connect()
con.execute("""CREATE TEMP TABLE u AS
    SELECT row_number() OVER () AS id, es, hr, sb, rb, pc, cur, list_filter(str_split(route, ';'), t -> t <> '...') AS banks
    FROM src.pay WHERE label = ''""")
FEATURES = {'sender type': "CASE WHEN sb THEN 'business' ELSE 'individual' END",
            'receiver type': "CASE WHEN rb THEN 'business' ELSE 'individual' END",
            'number of banks': "CASE WHEN nb >= 5 THEN '5 or more' ELSE nb::VARCHAR END",
            "last bank's currency differs from the first bank's": "CASE WHEN lcur <> hcur THEN 'differs' ELSE 'same' END",
            "first bank's country": "fc",
            'hour of the day (UTC)': "CASE hr // 6 WHEN 0 THEN '00 to 06' WHEN 1 THEN '06 to 12' WHEN 2 THEN '12 to 18' ELSE '18 to 24' END"}
result = {}
for name, (start, end) in TESTS.items():
    con.execute("""CREATE OR REPLACE TEMP TABLE home AS SELECT fc, arg_max(cur, n) AS hcur FROM (
        SELECT substr(banks[1], 5, 2) AS fc, cur, count(*) AS n FROM u WHERE es < ? GROUP BY 1, 2) GROUP BY fc""", [start])
    con.execute("""CREATE OR REPLACE TEMP TABLE t AS
        SELECT u.id, u.cur, u.hr, u.sb, u.rb, h.fc, h.hcur, hl.hcur AS lcur, len(u.banks) AS nb, u.banks, (u.cur <> h.hcur) AS foreign_cur
        FROM u JOIN home h ON h.fc = substr(u.banks[1], 5, 2) LEFT JOIN home hl ON hl.fc = substr(u.banks[-1], 5, 2)
        WHERE u.es >= ? AND u.es < ?""", [start, end])
    con.execute("""CREATE OR REPLACE TEMP TABLE other AS SELECT DISTINCT t.id FROM t
        JOIN (SELECT id, unnest(banks) AS bank FROM t) x USING (id) JOIN home h ON h.fc = substr(x.bank, 5, 2) WHERE h.hcur <> t.hcur""")
    con.execute("CREATE OR REPLACE TEMP TABLE z AS SELECT t.* FROM t JOIN other USING (id)")
    n, k = con.execute("SELECT count(*), count_if(foreign_cur) FROM z").fetchone()
    month = {'payments': n, 'in_another_currency_pct': round(100 * k / n, 3), 'features': {}}
    top20 = [r[0] for r in con.execute("SELECT fc FROM z GROUP BY fc ORDER BY count(*) DESC LIMIT 20").fetchall()]
    for feature, expr in FEATURES.items():
        rows = con.execute(f"SELECT {expr} AS level, count(*), count_if(foreign_cur) FROM z GROUP BY 1 ORDER BY 1").fetchall()
        if feature == "first bank's country":
            rows = [r for r in rows if r[0] in top20]
        month['features'][feature] = {str(lv): {'payments': c, 'pct': round(100 * f / c, 3)} for lv, c, f in rows}
    result[name] = month

verdict = {}
for feature in FEATURES:
    jun, jul = result['June']['features'][feature], result['July']['features'][feature]
    levels = [lv for lv in jun if lv in jul and jun[lv]['payments'] >= 1000 and jul[lv]['payments'] >= 1000]
    best = None
    for a in levels:
        for b in levels:
            dj, dl = jun[a]['pct'] - jun[b]['pct'], jul[a]['pct'] - jul[b]['pct']
            if dj > 0 and dl > 0 and (best is None or min(dj, dl) > best[2]):
                best = (a, b, round(min(dj, dl), 3))
    verdict[feature] = {'largest_consistent_gap_points': best[2] if best else 0, 'levels': best[:2] if best else None,
                        'passes': bool(best and best[2] >= 5)}
result['verdict'] = verdict
result['pass'] = any(v['passes'] for v in verdict.values())
save('p1_currency_choice', result)
