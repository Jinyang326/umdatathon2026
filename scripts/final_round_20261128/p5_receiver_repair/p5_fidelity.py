"""P5: the receiver is chosen before its address shows a country.

Card P5 in reviews/final_round_test_cards_20261128.md (written before this code). T9 found that the calibration
database fills an address without a country with the bank's country, and that version 10 was fitted on that
field: it sends 19.06% of payments to receivers who live in their bank's country and gives them accounts of their
own. In the file those payments go to the same accounts as the others; only the address leaves the country out.

Here, on top of the frozen version 10 model:
1. The receiver's country is drawn from the file's addresses that show a country (before July, unlabelled
   payments), given the sender's bank country and the receiver's bank country.
2. The receiver account is then chosen as in version 10, without regard to the address.
3. Afterwards the address leaves the country out with the file's share. The choice is made once for each pair of
   sender and receiver, because the file keeps it for the pair (T9: 0.26% of pairs with 5 to 20 payments show
   both forms, against 6.19% if it were drawn for every payment).
Only counts by country are stored; no account, payment or address is.
"""
import hashlib
from pathlib import Path

import numpy as np

SHOWN = ("coalesce(nullif(regexp_extract(BENEFICIARY_TOKENS, '<country_code:([A-Z]{2})>', 1), ''), "
         "nullif(regexp_extract(BENEFICIARY_TOKENS, '<city:([A-Z]{2}):', 1), ''), '')")


def fit_p5(con, model, parent_hash, source_csv):
    from synthetic_generator import CUT, ConditionalAlias, sql_literal
    if model.get('version') != 10 or 'v10_fit' not in model:
        raise ValueError('P5 requires the version 10 parent.')
    country = {c: i for i, c in enumerate(model['countries'])}
    residence = {c: i for i, c in enumerate(model['residence_names'])}
    rows = con.execute(f"""SELECT substr(ORDERING_BIC8, 5, 2) AS sc, substr(BENEFICIARY_BIC8, 5, 2) AS bc, {SHOWN} AS shown, count(*) AS n
        FROM read_csv({sql_literal(Path(source_csv))}, header=true, all_varchar=true)
        WHERE coalesce(ANOMALY_TYPE, '') = '' AND EPOCH_SECONDS::BIGINT < {CUT} GROUP BY ALL""").df()
    payments = int(rows.n.sum())
    blank = int(rows.n[rows.shown == ''].sum())
    shown = rows[(rows.shown != '') & rows.sc.isin(list(country)) & rows.bc.isin(list(country)) & rows.shown.isin(list(residence))]
    shown = shown.assign(key=shown.sc.map(country).astype(np.int64) * len(country) + shown.bc.map(country).astype(np.int64),
                         value=shown.shown.map(residence).astype(np.int64))
    tables = {int(k): (g.value.to_numpy(), g.n.to_numpy()) for k, g in shown.groupby('key')}
    overall = shown.groupby('value').n.sum()
    same = int(shown.n[shown.shown == shown.bc].sum())
    fit = dict(parent_sha256=parent_hash, cutoff=CUT, unlabelled_payments_before_july=payments,
               addresses_without_a_country=blank, blank_share=blank / payments,
               addresses_with_a_country_used=int(shown.n.sum()), bank_country_share_of_shown=same / int(shown.n.sum()),
               contexts=len(tables), choice_made_for='each pair of sender and receiver',
               code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return dict(model, version=12, p5_fit=fit, p5_blank=blank / payments,
                p5_residence=ConditionalAlias(tables, tables, (overall.index.to_numpy(), overall.to_numpy())))


def shown_residence(model, context, u, v):
    """Receiver country for each payment, from addresses that show a country."""
    return model['p5_residence'].draw_uniform(context, u, v)


def blank_addresses(model, sender, receiver, ordinary, seed):
    """True where the receiver's address leaves the country out: one choice for each pair of sender and receiver."""
    from synthetic_generator import mix64
    h = mix64(mix64(np.asarray(sender, dtype=np.uint64) + np.uint64(seed + 1200007)) + np.asarray(receiver, dtype=np.uint64))
    return np.asarray(ordinary) & ((h % 2**32) / 2**32 < model['p5_blank'])
