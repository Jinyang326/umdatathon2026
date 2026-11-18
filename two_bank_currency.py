"""Currency selection for unlabelled two-bank payments."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from three_bank_routes import JointCounts, route_keys


SUPPORT_PRIOR = (8, 32, 128)


def bank_index(con, model):
    from synthetic_generator import CUT

    banks = con.execute(f"""SELECT code, row_number() OVER (ORDER BY code)-1 AS bank_id
        FROM (SELECT unnest(string_split(route,';')) AS code FROM pay WHERE es<{CUT}
        UNION SELECT ob FROM pay WHERE es<{CUT} UNION SELECT bb FROM pay WHERE es<{CUT})""").df()
    if not np.array_equal(banks.code.str[4:6].to_numpy(),np.asarray(model['countries'])[model['bank_country']]):
        raise ValueError('Bank ordering differs from the frozen V5 model')
    return banks


def fit_two_bank_currency(con, model, *, cutoff=None, v5_share=0.):
    from synthetic_generator import CUT

    cutoff = CUT if cutoff is None else cutoff
    if model.get('version') != 5 or not (
        model.get('three_bank_joint_currency') and model.get('three_bank_known_delays_only')
    ):
        raise ValueError('Two-bank currency refinement requires the validated V5 variant')
    if cutoff > CUT:
        raise ValueError('Two-bank currency fitting must stop before July')
    if not 0<=v5_share<=1:
        raise ValueError('V5 share must be between zero and one')
    con.register('currency_banks',bank_index(con,model))
    try:
        rows=con.execute("""SELECT origin.bank_id AS first,destination.bank_id AS last,cur,count(*) AS n
            FROM pay JOIN currency_banks origin ON origin.code=left(route,8)
            JOIN currency_banks destination ON destination.code=right(route,8)
            WHERE pc=2 AND label='' AND es<? AND len(string_split(route,';'))=2 GROUP BY ALL""",[cutoff]).df()
    finally:
        con.unregister('currency_banks')
    expected=con.execute("SELECT count(*) FROM pay WHERE pc=2 AND label='' AND es<?",[cutoff]).fetchone()[0]
    if not expected or int(rows.n.sum()) != expected:
        raise ValueError('Two-bank fit does not cover every eligible training payment')
    currency=rows.cur.map({code:index for index,code in enumerate(model['currency_names'])})
    if currency.isna().any():
        raise ValueError('Training contains a currency outside the frozen V5 model')
    currency=currency.to_numpy(dtype=np.int64)
    keys=route_keys(rows['first'].to_numpy(),rows['last'].to_numpy(),model['bank_country'],
                    model['nb'],len(model['countries']))
    tables=[JointCounts(group,currency,rows.n.to_numpy()) for group in keys]
    return {**model,'version':6,'two_bank_currency_tables':tables,
            'two_bank_currency_fit':{'rows':expected,'pairs':len(tables[0].keys),
               'cutoff_exclusive_utc_epoch':cutoff,'support_prior':list(SUPPORT_PRIOR),'v5_share':v5_share,
               'fit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}


def draw_two_bank_currency(model, first, last, baseline, tags, seed):
    from synthetic_generator import mix64

    tables=model['two_bank_currency_tables']
    keys=route_keys(first.astype(np.int64),last.astype(np.int64),model['bank_country'],
                    model['nb'],len(model['countries']))
    slots=[table.lookup(key) for table,key in zip(tables,keys)]
    support=[table.support[slot] for table,slot in zip(tables,slots)]
    first_side=support[1]>=support[2]
    side_support=np.maximum(support[1],support[2])
    seeds=mix64(tags.astype(np.uint64)+np.uint64(seed+739391))
    uniform=lambda salt: (mix64(seeds+np.uint64(salt))%2**32)/2**32
    pair_prior,side_prior,country_prior=SUPPORT_PRIOR
    levels=np.where(uniform(1)<support[3]/(support[3]+country_prior),3,-1)
    side=uniform(2)<side_support/(side_support+side_prior)
    levels[side]=np.where(first_side[side],1,2)
    levels[uniform(3)<support[0]/(support[0]+pair_prior)]=0
    v5_share=model['two_bank_currency_fit'].get('v5_share',0.)
    if v5_share:
        levels[uniform(5)<v5_share]=-1
    draw=uniform(4)
    result=baseline.copy()
    for level,table in enumerate(tables):
        take=levels==level
        result[take]=table.draw(slots[level][take],draw[take])
    return result
