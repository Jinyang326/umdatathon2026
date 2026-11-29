"""P5b: the receiver repair, second version (card P5b in reviews/final_round_test_cards_20261128.md).

P5 drew the receiver's country from addresses, but version 10 then takes the account from a roster that keys each
account by its most common country in the calibration database. Here, on top of the frozen version 10 model:
1. The receiver's country is drawn as the home country of the receiving account (its most common country in the
   calibration database, with the roster's tie order), given the sender's and the receiver's bank country.
2. The account is chosen as in version 10.
3. For payments whose drawn country is not the bank's country, the address leaves the country out for the whole
   pair of sender and receiver, with the probability that gives the file's share of payments read as going to the
   bank's country, for each pair of bank countries.
Only counts by country are stored; no account, payment or address is.
"""
import hashlib
from pathlib import Path

import numpy as np

SHRINK = 200   # payments: a pair of bank countries with fewer payments leans on the overall shares


def fit_p5b(con, model, parent_hash):
    from synthetic_generator import CUT, ConditionalAlias
    if model.get('version') != 10 or 'v10_fit' not in model:
        raise ValueError('P5b requires the version 10 parent.')
    country = {c: i for i, c in enumerate(model['countries'])}
    residence = {c: i for i, c in enumerate(model['residence_names'])}
    rows = con.execute("""
        WITH edges AS (SELECT racct, b.id AS bank, rb, rc, count(*) AS n FROM train p JOIN banks b ON p.bb = b.code
                       WHERE label = '' GROUP BY ALL),
        home AS (SELECT racct, rc AS home FROM (SELECT racct, rc, row_number() OVER (PARTITION BY racct ORDER BY n DESC, bank, rc) AS k FROM edges) WHERE k = 1)
        SELECT p.sc, p.bc, h.home, count(*) AS n, count_if(p.rc = p.bc) AS read_bank
        FROM train p JOIN home h USING (racct) WHERE p.label = '' GROUP BY ALL""").df()
    rows = rows[rows.sc.isin(list(country)) & rows.bc.isin(list(country)) & rows.home.isin(list(residence))]
    rows = rows.assign(key=rows.sc.map(country).astype(np.int64) * len(country) + rows.bc.map(country).astype(np.int64),
                       value=rows.home.map(residence).astype(np.int64), home_bank=(rows.home == rows.bc))
    tables = {int(k): (g.value.to_numpy(), g.n.to_numpy()) for k, g in rows.groupby('key')}
    overall = rows.groupby('value').n.sum()
    n_all, r_all, p_all = rows.n.sum(), rows.read_bank.sum() / rows.n.sum(), rows.n[rows.home_bank].sum() / rows.n.sum()
    blank = np.full(len(country) ** 2, max(0.0, (r_all - p_all) / (1 - p_all)))
    for k, g in rows.groupby('key'):
        n = g.n.sum()
        r = (g.read_bank.sum() + SHRINK * r_all) / (n + SHRINK)
        p = (g.n[g.home_bank].sum() + SHRINK * p_all) / (n + SHRINK)
        blank[int(k)] = min(1.0, max(0.0, (r - p) / (1 - p))) if p < 1 else 0.0
    fit = dict(parent_sha256=parent_hash, cutoff=CUT, unlabelled_payments_before_july=int(n_all),
               read_as_bank_country_share=float(r_all), home_country_is_bank_country_share=float(p_all),
               overall_blank_probability=float((r_all - p_all) / (1 - p_all)), contexts=len(tables), shrink_payments=SHRINK,
               choice_made_for='each pair of sender and receiver whose drawn country is not the bank country',
               code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return dict(model, version=12, p5b_fit=fit, p5b_blank=blank,
                p5b_residence=ConditionalAlias(tables, tables, (overall.index.to_numpy(), overall.to_numpy())))


def home_residence(model, context, u, v):
    """Receiver country for each payment: the home country of the account it goes to."""
    return model['p5b_residence'].draw_uniform(context, u, v)


def blank_addresses(model, sender, receiver, eligible, context, seed):
    """True where the receiver's address leaves the country out: one choice for each pair of sender and receiver."""
    from synthetic_generator import mix64
    h = mix64(mix64(np.asarray(sender, dtype=np.uint64) + np.uint64(seed + 1200007)) + np.asarray(receiver, dtype=np.uint64))
    return np.asarray(eligible) & ((h % 2**32) / 2**32 < model['p5b_blank'][np.asarray(context, dtype=np.int64)])
