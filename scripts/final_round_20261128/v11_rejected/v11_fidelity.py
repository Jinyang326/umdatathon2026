"""V11: draw the receiver's country for the beneficiary's bank itself.

Version 10 draws the receiver's country of residence from the sender's country and the country of the
beneficiary's bank. The final-round test T1 measured that a bank's busiest receivers get a larger share of the
bank's payments than version 10 gives them (card V11 in reviews/final_round_test_cards_20261128.md). Here a
sender country and a bank with enough earlier payments get their own shares of receiver countries.
"""
import hashlib
from pathlib import Path

import numpy as np

MINIMUM = 20   # payments before July that a (sender country, bank) pair needs to get its own shares
PSEUDO = 10    # weight of the version 10 draw, counted in payments


def fit_v11(con, model, parent_hash):
    from synthetic_generator import CUT, ConditionalAlias
    if model.get('version') != 10 or 'v10_fit' not in model:
        raise ValueError('V11 requires the V10 parent.')
    country = {c: i for i, c in enumerate(model['countries'])}
    residence = {c: i for i, c in enumerate(model['residence_names'])}
    rows = con.execute("""
        SELECT p.sc, b.id AS bank, p.rc, count(*) AS n FROM train p JOIN banks b ON p.bb = b.code
        WHERE p.label = '' AND p.es < ? GROUP BY ALL ORDER BY ALL
    """, [CUT]).df()
    rows = rows[rows.sc.isin(list(country)) & rows.rc.isin(list(residence))]
    rows = rows.assign(key=rows.sc.map(country).astype(np.int64) * model['nb'] + rows.bank.astype(np.int64),
                       value=rows.rc.map(residence).astype(np.int64))
    total = rows.groupby('key').n.sum()
    kept = total[total >= MINIMUM].sort_index()
    if kept.empty:
        raise ValueError('No sender country and bank has enough payments before July.')
    rows = rows[rows.key.isin(kept.index)]
    # Only counts of (sender country, bank, receiver country) are stored; no account or payment is.
    tables = {int(k): (g.value.to_numpy(), g.n.to_numpy()) for k, g in rows.groupby('key')}
    overall = rows.groupby('value').n.sum()
    fit = dict(parent_sha256=parent_hash, cutoff=CUT, minimum=MINIMUM, pseudo=PSEUDO, pairs=int(len(kept)), cells=int(len(rows)),
               payments_in_these_pairs=int(kept.sum()), payments=int(total.sum()),
               code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return dict(model, version=11, v11_fit=fit,
                v11_residence=ConditionalAlias(tables, tables, (overall.index.to_numpy(), overall.to_numpy())),
                v11_keys=kept.index.to_numpy(dtype=np.int64), v11_counts=kept.to_numpy(dtype=np.int64))


def bank_residence(model, sender_country, bank, current, draw):
    """Receiver country for each payment: with probability n / (n + PSEUDO) from the earlier payments of the
    payment's sender country to its bank (n of them), otherwise the version 10 draw given in `current`."""
    from synthetic_generator import mix64
    keys = np.asarray(sender_country, dtype=np.int64) * model['nb'] + np.asarray(bank, dtype=np.int64)
    at = np.minimum(np.searchsorted(model['v11_keys'], keys), len(model['v11_keys']) - 1)
    known = model['v11_keys'][at] == keys
    n = np.where(known, model['v11_counts'][at], 0)
    h = mix64(np.asarray(draw, dtype=np.uint64) + np.uint64(1100017))
    use = known & ((h % 2**32) / 2**32 < n / (n + PSEUDO))
    out = np.array(current, copy=True)
    if use.any():
        a = mix64(h[use] + np.uint64(1100029)); b = mix64(a)
        out[use] = model['v11_residence'].draw_uniform(keys[use], (a % 2**32) / 2**32, (b % 2**32) / 2**32)
    return out
