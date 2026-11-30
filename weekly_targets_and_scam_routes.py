"""Weekly round-number targets and scam routes, fitted on payments before July.

Four components, each fitted only on payments before 1 July 2023 and tested alone. The
release uses ``weeks`` and ``scam_routes``; ``top_receivers`` and ``layouts`` were tested
and rejected (reviews/payment_fidelity_v8_20261118.md).

* ``weeks``: R022. Each week (Sunday 23:00 to Sunday 23:00 UTC, the boundary that
  fits best before July) holds a round number of payments, a multiple of 50,000,
  and the 13 targets add up to the file size. Earlier days keep their observed
  counts. The week that crosses 1 July gets the target implied by its days before
  July; the later weeks share what the file size leaves in equal round targets.
  Nothing after the last whole week is generated.
* ``scam_routes``: scam payments on routes of three or more banks are rarely Covered
  (source before July: CEO scams 6 of 251, account replacement 3 of 150, romance 3 of
  658). V7 still makes more. The share of Covered draws a scam keeps is refitted
  against the V7 simulation before July.
* ``top_receivers`` (rejected): the ten busiest receiver accounts carry 2.03% of earlier
  payments in the source but 1.57% in the V7 simulation. Within each group the busiest
  account's share already matches, so raising it does not close the gap; the gap comes
  from the sizes of the groups.
* ``layouts`` (rejected): a few very active senders decide most of the seed-to-seed spread
  in the sender layout shares. A low-discrepancy sequence over the account's activity rank
  replaces the independent hash for their structured and IBAN draws. It did not narrow the
  spread, which the busiest senders set at about half a percentage point.
"""
import hashlib
from pathlib import Path

import numpy as np

from synthetic_generator import CUT, generated_files

WEEK = 7 * 86400
MONDAY = 1682899200                       # 2023-05-01 00:00 UTC, the first Monday of the file
STEP = 50_000
COMPONENTS = ('weeks', 'top_receivers', 'layouts', 'scam_routes')
PHI = 0.6180339887498949                  # golden-ratio sequence for the structured draw
PSI = 0.4142135623730951                  # sqrt(2) - 1, for the IBAN presentation draw


def fit_weeks(con, cutoff=CUT):
    e = con.execute("SELECT es FROM pay WHERE es<?", [cutoff]).fetchnumpy()['es'].astype(np.int64)
    best = None
    for h in range(-24, 25):
        start = MONDAY + h * 3600
        complete = int((cutoff - start) // WEEK)
        k = np.clip(np.floor((e - start) / WEEK).astype(np.int64), 0, None)
        n = np.bincount(k, minlength=complete + 1)[:complete]
        dev = np.abs(n - np.round(n / STEP) * STEP)
        score = (float(dev.max()), float(dev.mean()))
        if best is None or score < best[0]:
            best = (score, h, n)
    (_, h, n) = best
    start = MONDAY + h * 3600
    complete = len(n)
    targets = (np.round(n / STEP) * STEP).astype(np.int64)
    # Hour-of-week profile from the whole weeks after the first (the first week also holds the payments before its boundary).
    k = np.floor((e - start) / WEEK).astype(np.int64)
    inside = (k >= 1) & (k < complete)
    how = ((e[inside] - start) % WEEK) // 3600
    profile = np.zeros(168)
    for week in range(1, complete):
        sel = k[inside] == week
        profile += np.bincount(how[sel], minlength=168) / sel.sum()
    profile /= profile.sum()
    # The week that crosses the cutoff: its target follows from the part already observed.
    hours_before = int((cutoff - (start + complete * WEEK)) // 3600)
    observed = int(((e >= start + complete * WEEK) & (e < cutoff)).sum())
    fraction = float(profile[:hours_before].sum())
    crossing = int(round(observed / fraction / STEP) * STEP)
    return {'boundary_hours_from_monday': h, 'start': int(start), 'complete_weeks': complete,
            'targets': targets.tolist(), 'week_counts': n.tolist(), 'profile': profile,
            'crossing_week': complete, 'crossing_target': crossing, 'crossing_observed': observed,
            'crossing_hours_before_cutoff': hours_before, 'crossing_fraction_before_cutoff': fraction,
            'largest_distance_before_cutoff': best[0][0], 'mean_distance_before_cutoff': best[0][1],
            'draw_set': targets.tolist() + [crossing], 'step': STEP}


def later_targets(w, n, total, rng):
    """Round targets for the weeks after the crossing week.

    R022: the 13 weekly targets add up to the file size. With a total, the later weeks share what the
    earlier targets leave in equal multiples of 50,000; a remainder of 50,000 goes to weeks chosen by the
    seed. Which round total a week gets follows no order we found, so the equal split is the choice with
    the least expected error. A uniform draw among the round combinations was tried first: it made the
    July daily distance worse on two of three seeds. Without a total, the later weeks are drawn from the
    earlier targets.
    """
    earlier = np.asarray(w['draw_set'], dtype=np.int64)
    if total is None:
        return rng.choice(earlier, n, replace=True).astype(float), 'drawn from earlier targets'
    units = int(round((total - sum(w['targets']) - w['crossing_target']) / STEP))
    base, extra = divmod(max(units, 0), n)
    x = np.full(n, base * STEP, dtype=np.int64)
    x[rng.permutation(n)[:extra]] += STEP
    if units < 0 or x.min() < earlier.min() or x.max() > earlier.max():
        return rng.choice(earlier, n, replace=True).astype(float), 'drawn from earlier targets (total out of range)'
    return x.astype(float), 'equal round targets adding up to the file size'


def week_day_weights(model, days, history, cutoff_day, seed, window_total=None, rows=None):
    """Day probabilities: observed counts before the cutoff, weekly round targets after it."""
    w = model['v8_weeks']
    start, profile, crossing = w['start'], w['profile'], w['crossing_week']
    past = days < cutoff_day
    if len(history) != past.sum():
        raise ValueError('Calendar window does not match the fitted daily counts')
    end = int(days[-1] + 1) * 86400
    weeks = int((end - start) // WEEK)                     # whole weeks that start inside the window
    rng = np.random.default_rng(np.random.SeedSequence([seed, 880021]))
    july_crossing = w['crossing_target'] * (1 - w['crossing_fraction_before_cutoff'])
    total = window_total if window_total is not None else rows
    if total is not None and total <= history.sum() + july_crossing:
        total = None                                       # a pilot smaller than the earlier file: no file-size rule
    later, rule = later_targets(w, max(0, weeks - crossing - 1), total, rng)
    targets = np.zeros(weeks + 1)
    targets[crossing] = w['crossing_target']
    targets[crossing + 1:weeks] = later
    hours = np.arange(int(cutoff_day) * 86400, end, 3600)
    k = np.floor((hours - start) / WEEK).astype(np.int64)
    mass = np.where(k <= weeks - 1, targets[np.clip(k, 0, weeks)] * profile[((hours - start) % WEEK) // 3600], 0.)
    future = np.bincount((hours // 86400 - cutoff_day).astype(np.int64), weights=mass, minlength=int((~past).sum()))
    if total is not None:
        future *= (total - history.sum()) / future.sum()     # the file size fixes the later mass exactly
    weights = np.r_[history.astype(float), future]
    info = {'later_week_targets': targets[crossing + 1:weeks].round().astype(int).tolist(), 'crossing_target': int(w['crossing_target']),
            'rule': rule, 'file_size_used': total, 'july_expected': float(future.sum()), 'earlier_observed': int(history.sum()),
            'expected_july_share_pct': float(100 * future.sum() / weights.sum()), 'window_total_supplied': window_total}
    return weights / weights.sum(), info


def fit_top_receivers(con, model, parent_table):
    """Raise the redirect to the ten busiest receivers until each one's share of its own group matches the earlier source.

    A group is a receiving bank, a customer type and a receiver country. In the source each busiest receiver
    takes a fixed share of its group; in the V7 simulation the group's largest account takes less. The sim
    accounts are anonymous, so a busiest receiver is the largest account of its group there.
    """
    from supported_fidelity import bank_index
    from synthetic_generator import PaymentGenerator
    table, top, p_old = model['top_receiver_transfer']
    roster = model['global_receiver']
    n_res = len(model['residence_names'])
    source_banks = bank_index(con, model)
    source_index = dict(zip(source_banks.code, source_banks.bank_id))
    run = model['_v8_parent_run']
    aliases = PaymentGenerator(model, run['seed'], run['rows']).codes
    sim_index = {code: i for i, code in enumerate(aliases)}
    residences = {code: i for i, code in enumerate(model['residence_names'])}
    sampler = roster['sampler']
    keys = np.repeat(sampler.keys, sampler.sampler.size[:len(sampler.keys)])
    actors = sampler.sampler.values[:len(keys)]
    home = {}                                                   # busiest actor -> its group key (its largest sampler weight)
    for a in top:
        k = keys[actors == a]
        if len(k):
            home[int(a)] = int(np.bincount(k).argmax()) if k.max() < 50_000_000 else int(k[0])
    wanted = {}
    for a, k in home.items():
        wanted.setdefault(k, []).append(int(roster['frequency'][a]))
    def groups(query, index):
        rows = con.execute(f"""WITH earlier AS MATERIALIZED ({query}),
            acc AS (SELECT bb,rb,rc,a,count(*) AS n FROM earlier GROUP BY ALL),
            ranked AS (SELECT *,row_number() OVER(PARTITION BY bb,rb,rc ORDER BY n DESC,a) AS pos FROM acc)
            SELECT bb,rb,rc,sum(n),list(n ORDER BY pos) FILTER(WHERE pos<=3) FROM ranked GROUP BY ALL""").fetchall()
        return {(index[bank] * 2 + int(business)) * n_res + residences[res]: (int(n), [int(x) for x in largest])
                for bank, business, res, n, largest in rows if bank in index and res in residences}
    source = groups("SELECT racct AS a,bb,rb,rc FROM train WHERE label=''", source_index)
    sim = groups(f"""SELECT BENEFICIARY_ACCOUNT AS a,BENEFICIARY_BIC8 AS bb,BENEFICIARY_TYPE='B' AS rb,
                 regexp_extract(BENEFICIARY_TOKENS,'<country_code:([A-Z]{{2}})>',1) AS rc
                 FROM {parent_table} WHERE ANOMALY_TYPE='' AND EPOCH_SECONDS<{CUT}""", sim_index)
    p_new = p_old.copy()
    detail = []
    position = {int(k): i for i, k in enumerate(table.keys)}
    for key, freqs in wanted.items():
        if key not in position or key not in source or key not in sim:
            detail.append({'context': key, 'skipped': True}); continue
        ns, top_source = source[key]; nb, largest = sim[key]
        want = sum(top_source[:len(freqs)]) / ns               # the same measure on both sides: the group's largest accounts
        have = sum(largest[:len(freqs)]) / nb
        add = max(0., want - have) / max(1 - have, 1e-12)
        i = position[key]
        p_new[i] = min(1., 1 - (1 - p_old[i]) * (1 - add))
        detail.append({'context': key, 'busiest': len(freqs), 'source_share': want, 'v7_share': have,
                       'source_payments': ns, 'v7_payments': nb, 'old': float(p_old[i]), 'new': float(p_new[i])})
    return (table, top, np.clip(p_new, 0, 1)), detail


def fit_scam_routes(con, model, parent_table):
    routing = {k: dict(v) for k, v in model['event_routing'].items()}
    detail = {}
    for label, row in routing.items():
        s, a = con.execute("SELECT count(*) FILTER(WHERE ttype='Covered'),count(*) FROM train WHERE label=? AND es<? AND pc>=3", [label, CUT]).fetchone()
        b, n = con.execute(f"""SELECT count(*) FILTER(WHERE TRANSACTION_TYPE_CODE='Covered'),count(*) FROM {parent_table}
            WHERE ANOMALY_TYPE=? AND EPOCH_SECONDS<? AND PARTICIPANT_COUNT>=3""", [label, CUT]).fetchone()
        # Posterior means, as in V7, so that a sparse label keeps a nonzero chance.
        ratio = ((s + .5) / (a + 1)) / ((b + .5) / (n + 1))
        new = float(min(1., row['retain_covered'] * ratio))
        detail[label] = {'source_before_july': [int(s), int(a)], 'v7_before_july': [int(b), int(n)],
                         'old_retain': row['retain_covered'], 'new_retain': new}
        row['retain_covered'] = new
    return routing, detail


def sender_ranks(model):
    frequency = np.asarray(model['global_sender']['frequency'])
    order = np.argsort(-frequency, kind='stable')
    rank = np.empty(len(order), dtype=np.int64)
    rank[order] = np.arange(len(order))
    return rank


def stratified_sender_draws(model, ids, seed):
    """Low-discrepancy structured and IBAN draws for known sender actors; NaN where an account is new."""
    rank = model['v8_sender_rank']
    local = (np.asarray(ids, dtype=np.uint64) % np.uint64(2 ** 31)).astype(np.int64)
    known = local < len(rank)
    u = np.full((2, len(ids)), np.nan)
    r = rank[local[known]] + 1
    shift = np.random.default_rng(np.random.SeedSequence([seed, 880031])).random(2)
    u[0, known] = (r * PHI + shift[0]) % 1
    u[1, known] = (r * PSI + shift[1]) % 1
    return u


def fit_v8(con, model, baseline_dir, parent_hash, components=COMPONENTS):
    components = tuple(components)
    if model.get('version') != 7 or 'city_layout_fit' not in model or 'v8_fit' in model:
        raise ValueError('V8 refines the final frozen V7 model')
    if not components or any(c not in COMPONENTS for c in components):
        raise ValueError(f'Choose components from {COMPONENTS}')
    files, run = generated_files(baseline_dir)
    if (run['model_sha256'] != parent_hash or run['calibration_source_sha256'] != model['source_sha256']
            or run.get('window_total_supplied') is not None):
        raise ValueError('Expected an unconditional run of the frozen V7 parent')
    con.register('v8_parent', con.read_parquet(files))
    out = dict(model)
    info = {'parent_sha256': parent_hash, 'cutoff': CUT, 'components': list(components), 'calibration_run_seed': run['seed'],
            'calibration_run_rows': run['rows'], 'fit_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if 'weeks' in components:
        out['v8_weeks'] = fit_weeks(con)
        info['weeks'] = {k: v for k, v in out['v8_weeks'].items() if k != 'profile'}
    if 'top_receivers' in components:
        out['_v8_parent_run'] = run
        out['top_receiver_transfer'], info['top_receivers'] = fit_top_receivers(con, out, 'v8_parent')
        del out['_v8_parent_run']
    if 'scam_routes' in components:
        out['event_routing'], info['scam_routes'] = fit_scam_routes(con, model, 'v8_parent')
    if 'layouts' in components:
        out['v8_sender_rank'] = sender_ranks(model)
        info['layouts'] = {'sender_actors': int(len(out['v8_sender_rank'])), 'sequence': 'golden ratio over activity rank'}
    out['version'] = 8
    out['v8_fit'] = info
    return out
