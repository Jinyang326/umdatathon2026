"""T6 (gap 6): other-currency payments and the banks on their route, against chance."""
from common import TESTS, connect, save

con = connect()
con.execute("""CREATE TEMP TABLE u AS
    SELECT row_number() OVER () AS id, es, cur, list_filter(str_split(route, ';'), t -> t <> '...') AS banks
    FROM src.pay WHERE label = ''""")
result = {}
for name, (start, end) in TESTS.items():
    # Home currency of a country: the most common currency of earlier payments whose first bank is there (R021).
    con.execute("""CREATE OR REPLACE TEMP TABLE home AS SELECT fc, arg_max(cur, n) AS hcur FROM (
        SELECT substr(banks[1], 5, 2) AS fc, cur, count(*) AS n FROM u WHERE es < ? GROUP BY 1, 2) GROUP BY fc""", [start])
    con.execute("""CREATE OR REPLACE TEMP TABLE t AS
        SELECT u.id, u.cur, h.fc, h.hcur, len(u.banks) AS nb, u.banks, (u.cur <> h.hcur) AS foreign_cur
        FROM u JOIN home h ON h.fc = substr(u.banks[1], 5, 2) WHERE u.es >= ? AND u.es < ?""", [start, end])
    # Home currencies of the countries of the banks on each route.
    con.execute("""CREATE OR REPLACE TEMP TABLE pz AS SELECT DISTINCT x.id, h.hcur AS zcur
        FROM (SELECT id, unnest(banks) AS bank FROM t) x JOIN home h ON h.fc = substr(x.bank, 5, 2)""")
    n_all, n_foreign = con.execute("SELECT count(*), count_if(foreign_cur) FROM t").fetchone()
    matched = con.execute("""SELECT count(*) FROM t WHERE foreign_cur
        AND EXISTS (SELECT 1 FROM pz WHERE pz.id = t.id AND pz.zcur = t.cur)""").fetchone()[0]
    # Chance: a random payment of the same first-bank country and number of banks lends its route.
    chance = con.execute("""
        WITH size AS (SELECT fc, nb, count(*) AS n FROM t GROUP BY 1, 2),
             hit AS (SELECT t.fc, t.nb, pz.zcur, count(*) AS k FROM pz JOIN t USING (id) GROUP BY 1, 2, 3)
        SELECT sum(coalesce(hit.k, 0) / size.n) FROM t JOIN size USING (fc, nb)
        LEFT JOIN hit ON hit.fc = t.fc AND hit.nb = t.nb AND hit.zcur = t.cur WHERE t.foreign_cur""").fetchone()[0]
    # Second step: does passing a bank of another currency zone tell which payments get another currency?
    step2 = con.execute("""
        WITH other AS (SELECT DISTINCT t.id FROM t JOIN pz USING (id) WHERE pz.zcur <> t.hcur)
        SELECT count_if(o.id IS NOT NULL), count_if(o.id IS NOT NULL AND t.foreign_cur),
               count_if(o.id IS NULL), count_if(o.id IS NULL AND t.foreign_cur)
        FROM t LEFT JOIN other o USING (id)""").fetchone()
    top = con.execute("SELECT cur, count(*) FROM t WHERE foreign_cur GROUP BY 1 ORDER BY 2 DESC LIMIT 3").fetchall()
    # Reported after the pass mark was met: which bank on the route carries the payment's currency.
    where = con.execute("""
        WITH z AS (SELECT t.id, t.cur, t.hcur, hl.hcur AS last_cur,
                          list_transform(t.banks[2:-2], b -> substr(b, 5, 2)) AS mid
                   FROM t JOIN home hl ON hl.fc = substr(t.banks[-1], 5, 2) WHERE t.foreign_cur),
             m AS (SELECT DISTINCT z.id FROM (SELECT id, cur, unnest(mid) AS c FROM z) z JOIN home h ON h.fc = z.c AND h.hcur = z.cur)
        SELECT count_if(z.cur = z.last_cur), count_if(z.cur <> z.last_cur AND m.id IS NOT NULL),
               count_if(z.cur <> z.last_cur AND m.id IS NULL)
        FROM z LEFT JOIN m USING (id)""").fetchone()
    rest = con.execute("""
        SELECT t.cur, count(*) FROM t WHERE t.foreign_cur
          AND NOT EXISTS (SELECT 1 FROM pz WHERE pz.id = t.id AND pz.zcur = t.cur) GROUP BY 1 ORDER BY 2 DESC LIMIT 4""").fetchall()
    last_diff = con.execute("""SELECT count(*), count_if(t.cur = hl.hcur), count_if(t.cur = t.hcur)
        FROM t JOIN home hl ON hl.fc = substr(t.banks[-1], 5, 2) WHERE hl.hcur <> t.hcur""").fetchone()
    result[name] = {
        'payments_with_mapped_first_bank': n_all, 'other_currency_payments': n_foreign,
        'other_currency_share_pct': round(100 * n_foreign / n_all, 3),
        'pass_a_bank_of_that_currency': matched, 'share_pct': round(100 * matched / n_foreign, 2),
        'chance_share_pct': round(100 * chance / n_foreign, 2),
        'difference_points': round(100 * (matched - chance) / n_foreign, 2),
        'route_passes_another_zone': {'payments': step2[0], 'other_currency': step2[1], 'pct': round(100 * step2[1] / step2[0], 2)},
        'route_stays_in_home_zone': {'payments': step2[2], 'other_currency': step2[3], 'pct': round(100 * step2[3] / step2[2], 2)},
        'largest_other_currencies': [[c, n] for c, n in top],
        'currency_is_home_currency_of': {'last_bank_country': where[0], 'a_middle_bank_country_only': where[1],
                                         'no_bank_on_the_route': where[2]},
        'largest_currencies_when_no_bank_matches': [[c, n] for c, n in rest],
        'last_bank_in_another_zone': {'payments': last_diff[0], 'in_last_bank_currency': last_diff[1],
                                      'in_first_bank_currency': last_diff[2]},
    }
save('t6_currency_against_chance', result)
