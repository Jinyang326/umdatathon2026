"""Fit the spread of first romance-series payments from pre-July labelled events."""
import hashlib
from pathlib import Path

import numpy as np

from payment_fidelity import uniforms
from synthetic_generator import CUT


def fit_v10(con, model, parent_hash):
    if model.get('version') != 9 or not model.get('v9_fit', {}).get('calibration'):
        raise ValueError('V10 requires the calibrated V9 parent.')
    first = con.execute("""
        SELECT la FROM train WHERE label='ROMANCE_SCAM' AND es < ?
        QUALIFY row_number() OVER (PARTITION BY sacct,racct ORDER BY es,amt) = 1
        ORDER BY la
    """, [CUT]).df()
    if first.empty or not np.isfinite(first.la).all():
        raise ValueError('Pre-July romance openings must have finite log amounts.')
    # Store a coarse distribution, with no amounts or account identifiers attached.
    percentiles = np.linspace(.01, .99, 21)
    fit = dict(parent_sha256=parent_hash, cutoff=CUT, series=len(first),
               percentiles=percentiles.tolist(), log10_amounts=np.quantile(first.la, percentiles).tolist(),
               code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return dict(model, version=10, v10_fit=fit)


def first_amount(fit, tag, seed):
    draw = uniforms(tag, seed, 1031207)
    return 10. ** np.interp(draw, fit['percentiles'], fit['log10_amounts'])
