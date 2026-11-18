"""Evidence and calibration for the isolated V4 route and currency experiment."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

import numpy as np


IBAN_BODY = r'[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}'


def prepare_routes(con, table='pay', *, fit_home=True):
    from synthetic_generator import CUT

    con.execute(f"""CREATE OR REPLACE TEMP VIEW visible_routes AS
        SELECT es, cur, string_split(replace(route,';...',''),';') AS nodes,
        substr(route,5,2) AS first_country
        FROM {table} WHERE label=''""")
    if fit_home:
        con.execute(f"""CREATE OR REPLACE TEMP TABLE route_home AS
            SELECT first_country AS country, cur AS home
            FROM visible_routes WHERE es<{CUT} GROUP BY first_country,cur
            QUALIFY row_number() OVER (PARTITION BY first_country ORDER BY count(*) DESC,cur)=1""")
        con.execute("""CREATE OR REPLACE TEMP TABLE route_home_map AS
            SELECT map_from_entries(list((country,home))) AS homes FROM route_home""")
    con.execute("""CREATE OR REPLACE TEMP VIEW route_currencies AS
        SELECT *, list_transform(nodes, lambda bank: map_extract_value(homes,substr(bank,5,2))) AS node_home,
        map_extract_value(homes,first_country) AS first_home
        FROM visible_routes CROSS JOIN route_home_map""")


def route_evidence(con):
    from synthetic_generator import CUT

    currency = con.execute(f"""SELECT CASE WHEN es<{CUT} THEN 'pre_july' ELSE 'july' END AS period,
        count(*) AS payments, count(first_home) AS mapped_first,
        count(*) FILTER (WHERE cur<>first_home) AS foreign_payments,
        count(*) FILTER (WHERE cur<>first_home AND list_contains(node_home,cur)) AS foreign_match,
        count(*) FILTER (WHERE cur<>first_home AND node_home[2]=cur) AS foreign_match_second,
        count(*) FILTER (WHERE cur<>first_home AND node_home[2] IS NOT NULL AND node_home[2]<>first_home) AS foreign_cross_first_step,
        count(*) FILTER (WHERE cur<>first_home AND node_home[2] IS NOT NULL) AS foreign_mapped_second
        FROM route_currencies GROUP BY 1 ORDER BY 1""").fetchall()
    hubs = con.execute(f"""WITH positional_counts AS MATERIALIZED (
        SELECT period, position, bank, count(*) AS steps FROM (
            SELECT CASE WHEN es<{CUT} THEN 'pre_july' ELSE 'july' END AS period,
            unnest(nodes) AS bank, generate_subscripts(nodes,1) AS pos, len(nodes) AS route_length,
            CASE WHEN pos=1 THEN 'first' WHEN pos=route_length THEN 'last' ELSE 'middle' END AS position
            FROM visible_routes
        ) GROUP BY ALL
    ), rank_banks AS (
        SELECT bank,sum(steps) AS appearances FROM positional_counts WHERE period='pre_july' GROUP BY bank
    ), hubs AS (
        SELECT bank FROM rank_banks
        QUALIFY row_number() OVER (ORDER BY appearances DESC,bank)<=ceil(count(*) OVER ()*.01)
    ) SELECT period,position,sum(steps),sum(steps) FILTER (WHERE hubs.bank IS NOT NULL)
        FROM positional_counts LEFT JOIN hubs USING(bank) GROUP BY 1,2 ORDER BY 1,2""").fetchall()
    names = ('period','payments','mapped_first','foreign_payments','foreign_match',
             'foreign_match_second','foreign_cross_first_step','foreign_mapped_second')
    return {'currency': [dict(zip(names,row)) for row in currency],
            'hub': [dict(zip(('period','position','steps','hub_steps'),row)) for row in hubs]}


def account_evidence(con, table, *, generated=False):
    result = {}
    for role in ('ORDERING', 'BENEFICIARY'):
        body = f"substr({role}_ACCOUNT,7)"
        source_prefix = '' if generated else f"AND starts_with({role}_ACCOUNT,'_FAKE_')"
        result[role.lower()] = dict(zip(('shaped_accounts','wrong_country','multiple_banks'),
            con.execute(f"""WITH accounts AS (
                SELECT {role}_ACCOUNT, bool_or(left({body},2)<>substr({role}_BIC8,5,2)) AS mismatch,
                count(DISTINCT {role}_BIC8)>1 AS multibank FROM {table}
                WHERE regexp_full_match({body},'{IBAN_BODY}') {source_prefix} GROUP BY 1
            ) SELECT count(*), count(*) FILTER (WHERE mismatch), count(*) FILTER (WHERE multibank)
            FROM accounts""").fetchone()))
    return result


def receiver_affiliations(model):
    roster = model['global_receiver']
    sampler = roster['sampler']
    keys = np.repeat(sampler.keys, sampler.sampler.size[:len(sampler.keys)])
    actors = sampler.sampler.values[:len(keys)].astype(np.int64)
    banks = keys // (2*len(model['residence_names']))
    multiple = np.zeros(roster['actors'], dtype=bool)
    multiple[actors[banks!=roster['bank'][actors]]] = True
    return multiple


def is_iban_template(mask, prefix):
    return bool(re.fullmatch(IBAN_BODY, prefix+mask[2:].replace('A','X').replace('9','0'))) if prefix else False


def fit_route_candidate(con, model, components=('currency','middle','accounts')):
    from synthetic_generator import CUT, grouped_alias

    if model['version'] != 3 or 'global_receiver' not in model:
        raise ValueError('V4 requires the frozen V3 actor model')
    model = dict(model)
    model['version'] = 4
    model['route_v4_components'] = list(components)
    model['route_v4_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    prepare_routes(con)
    if 'middle' in components:
        con.execute(f"""CREATE OR REPLACE TEMP TABLE v4_banks AS
            SELECT code,(row_number() OVER(ORDER BY code)-1)::INTEGER AS id FROM (
                SELECT unnest(string_split(route,';')) AS code FROM pay WHERE es<{CUT}
                UNION SELECT ob FROM pay WHERE es<{CUT} UNION SELECT bb FROM pay WHERE es<{CUT})""")
        banks=con.execute('SELECT substr(code,5,2) AS country FROM v4_banks ORDER BY id').fetchnumpy()['country']
        if not np.array_equal(banks,np.asarray(model['countries'])[model['bank_country']]):
            raise ValueError('Source bank ordering differs from the V3 fit')
        edges = con.execute(f"""SELECT a.id AS a,b.id AS b,count(*) AS n FROM visible_routes p,
            UNNEST(range(2,len(nodes))) i(pos),v4_banks a,v4_banks b
            WHERE es<{CUT} AND a.code=p.nodes[pos-1] AND b.code=p.nodes[pos] GROUP BY ALL""").df()
        fallback=edges.groupby('b').n.sum()
        model['middle_v4']=grouped_alias(edges,'a','b','n',model['nb'],(fallback.index.to_numpy(),fallback.to_numpy()))
    if 'currency' in components:
        currencies = {name: index for index,name in enumerate(model['currency_names'])}
        countries = {name: index for index,name in enumerate(model['countries'])}
        home = np.full(len(countries),-1,dtype=np.int32)
        for country,currency in con.execute('SELECT * FROM route_home').fetchall():
            home[countries[country]]=currencies[currency]
        rows = con.execute(f"""WITH foreign_routes AS (
            SELECT * FROM route_currencies WHERE es<{CUT} AND cur<>first_home
        ), by_country AS (SELECT first_country, count(*) AS total FROM foreign_routes GROUP BY 1),
        availability AS (
            SELECT first_country, c AS cur, count(*) AS available
            FROM foreign_routes,UNNEST(list_distinct(node_home)) t(c) GROUP BY ALL
        ), observed AS (
            SELECT first_country,cur,count(*) AS n,count(*) FILTER (WHERE list_contains(node_home,cur)) AS matched
            FROM foreign_routes GROUP BY ALL
        ) SELECT first_country,cur,n,matched,coalesce(available,0),total FROM observed
        JOIN by_country USING(first_country) LEFT JOIN availability USING(first_country,cur)
        ORDER BY first_country,cur""").fetchall()
        tables = {}
        for country,currency,count,matched,available,total in rows:
            base=(available+1)/(total+2)
            fitted=(matched+50*base)/(count+50)
            tables.setdefault(countries[country],[]).append((currencies[currency],count,fitted/base,(1-fitted)/(1-base)))
        model['currency_v4']={country:np.asarray(values) for country,values in tables.items()}
        model['currency_home_v4']=home
    if 'accounts' in components:
        model['receiver_multibank_v4']=receiver_affiliations(model)
        model['iban_templates_v4']=np.array([is_iban_template(mask,prefix) for mask,prefix in model['format_catalog']])
    return model


def draw_route_currency(model, first_country, path, currency, tags, seed):
    from synthetic_generator import mix64

    home=model['currency_home_v4']
    foreign=np.flatnonzero((home[first_country]>=0)&(currency!=home[first_country]))
    groups=foreign[np.argsort(first_country[foreign])]
    split=np.flatnonzero(np.diff(first_country[groups]))+1
    node_home=home[model['bank_country'][np.maximum(path,0)]]
    node_home[path<0]=-1
    uniforms=(mix64(tags+np.uint64(seed+230013))%2**32)/2**32
    for group in np.split(groups,split):
        if not len(group):
            continue
        table=model['currency_v4'].get(int(first_country[group[0]]))
        if table is None:
            continue
        options,count,on,off=table.T
        options=options.astype(np.int32)
        present=np.zeros((len(group),len(options)),dtype=bool)
        for position in range(path.shape[1]):
            present|=node_home[group,position,None]==options
        weights=np.cumsum(count*np.where(present,on,off),axis=1)
        currency[group]=options[np.sum(weights<=uniforms[group,None]*weights[:,-1,None],axis=1)]
    return currency
