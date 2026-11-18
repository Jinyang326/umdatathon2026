"""Fit and sample three-bank routes from aggregate, earlier-period counts."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np


class JointCounts:
    """Sparse categorical counts with a vectorised lookup and draw."""

    def __init__(self, keys, values, counts):
        order = np.lexsort((values, keys))
        keys, values, counts = keys[order], values[order], counts[order]
        self.keys, self.first = np.unique(keys, return_index=True)
        self.cumulative = np.cumsum(counts, dtype=np.int64)
        before = np.r_[0, self.cumulative][self.first]
        self.before = np.r_[before, self.cumulative[-1] if len(counts) else 0]
        self.support = np.r_[np.diff(self.before), 0]
        self.values = values

    def lookup(self, keys):
        at = np.searchsorted(self.keys, keys)
        padded = np.r_[self.keys, -1]
        return np.where(padded[at] == keys, at, len(self.keys))

    def draw(self, at, uniform):
        threshold = self.before[at] + uniform * self.support[at]
        return self.values[np.searchsorted(self.cumulative, threshold, side='right')]


def route_keys(first, last, countries, banks, country_count):
    first_country, last_country = countries[first], countries[last]
    return (first*banks+last, first*country_count+last_country,
            first_country*banks+last, first_country*country_count+last_country)


def fit_three_bank_routes(con, model, *, joint=True, cutoff=None):
    from synthetic_generator import CUT

    cutoff = CUT if cutoff is None else cutoff
    if model.get('version') != 4 or set(model.get('route_v4_components',())) != {'middle','currency','accounts'}:
        raise ValueError('Three-bank refinement requires the complete frozen V4 model')
    if cutoff > CUT:
        raise ValueError('Three-bank fitting must stop before July')
    bank_rows = con.execute(f"""SELECT code, row_number() OVER (ORDER BY code)-1 AS bank_id
        FROM (SELECT unnest(string_split(route,';')) AS code FROM pay WHERE es<{CUT}
        UNION SELECT ob FROM pay WHERE es<{CUT} UNION SELECT bb FROM pay WHERE es<{CUT})""").df()
    countries = np.asarray(model['bank_country'], dtype=np.int64)
    if not np.array_equal(bank_rows.code.str[4:6].to_numpy(), np.asarray(model['countries'])[countries]):
        raise ValueError('Bank ordering differs from the frozen V4 model')
    currency_names = model['currency_names']
    con.register('three_bank_codes',bank_rows)
    try:
        rows = con.execute("""WITH visible AS (
            SELECT string_split(route,';') AS nodes,cur FROM pay WHERE pc=3 AND label='' AND es<?
            ) SELECT origin.bank_id AS first, destination.bank_id AS last,
            hub.bank_id AS middle, cur, count(*) AS n
            FROM visible
            JOIN three_bank_codes origin ON origin.code=nodes[1]
            JOIN three_bank_codes hub ON hub.code=nodes[2]
            JOIN three_bank_codes destination ON destination.code=nodes[3]
            WHERE len(nodes)=3 GROUP BY ALL""",[cutoff]).df()
    finally:
        con.unregister('three_bank_codes')
    expected = con.execute("SELECT count(*) FROM pay WHERE pc=3 AND label='' AND es<?",[cutoff]).fetchone()[0]
    if not expected or int(rows.n.sum()) != expected:
        raise ValueError('Three-bank fit does not cover every eligible training payment')
    currency = rows.cur.map({name:index for index,name in enumerate(currency_names)})
    if currency.isna().any():
        raise ValueError('Training contains a currency outside the frozen V4 model')
    packed = rows.middle.to_numpy()*len(currency_names)+currency.to_numpy(dtype=np.int64)
    tables = [
        JointCounts(key,packed,rows.n.to_numpy())
        for key in route_keys(rows['first'].to_numpy(),rows['last'].to_numpy(),countries,model['nb'],len(model['countries']))
    ]
    return {**model, 'version':5, 'three_bank_tables':tables, 'three_bank_joint_currency':joint,
            'three_bank_fit':{'rows':expected,'cutoff_exclusive_utc_epoch':cutoff,
                              'pairs':len(tables[0].keys),'support_prior':[8,32,128],
                              'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}


def draw_three_bank_routes(model, first, last, tags, seed):
    """Return row indices and sampled middle-bank/currency pairs; omit V4 fallbacks."""
    from synthetic_generator import mix64

    tables = model['three_bank_tables']
    keys = route_keys(first.astype(np.int64),last.astype(np.int64),model['bank_country'],
                     model['nb'],len(model['countries']))
    slots = [table.lookup(key) for table,key in zip(tables,keys)]
    support = [table.support[at] for table,at in zip(tables,slots)]
    first_side = support[1]>=support[2]
    side_support = np.maximum(support[1],support[2])
    levels = np.full(len(first),-1,dtype=np.int8)
    seeds = mix64(tags.astype(np.uint64)+np.uint64(seed+651037))
    threshold = lambda salt: (mix64(seeds+np.uint64(salt))%2**32)/2**32
    corridor = threshold(1)<support[3]/(support[3]+128)
    levels[corridor]=3
    side = threshold(2)<side_support/(side_support+32)
    levels[side]=np.where(first_side[side],1,2)
    pair = threshold(3)<support[0]/(support[0]+8)
    levels[pair]=0
    uniforms = threshold(4)
    selected=np.flatnonzero(levels>=0)
    packed=np.empty(len(selected),dtype=np.int64)
    for level,table in enumerate(tables):
        take=levels[selected]==level
        rows=selected[take]
        packed[take]=table.draw(slots[level][rows],uniforms[rows])
    count=len(model['currency_names'])
    return selected, packed//count, packed%count
