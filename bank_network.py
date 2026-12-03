"""The bank network of the final package: which first bank sends to which last bank.

A pair of first and last bank that carries at least `minimum_payments` payments in the Swift file is stored with
its number of payments and, where the file shows it, its payment type on routes of three or more banks. The pairs
below that number are not stored. A rule draws them: the first bank by how much it sends on such pairs, the
country of the last bank by the mix of that first bank's country, and the last bank by how much it receives on
such pairs in that country, never a stored partner of the first bank.

The stored pairs are packed: per first bank the number of pairs, then for each pair the step from the previous
last bank and the number of payments, one byte each. A byte of 255 points to a second table of long values.

`bank_network_version` in the model: 2 uses the stored pairs only, 3 adds the rule.
"""
from collections import defaultdict
from random import Random

import numpy as np

LONG = 255


def _short(values):
    """Whole numbers of at least 1 as one byte each, values of 255 or more in a second table."""
    values = np.asarray(values, dtype=np.int64)
    if len(values) and values.min() < 1:
        raise ValueError("Packed values start at 1")
    long = values[values >= LONG]
    return np.minimum(values, LONG).astype(np.uint8), long.astype(np.uint32 if len(long) and long.max() > 65535 else np.uint16)


def _whole(short, long):
    values = short.astype(np.int64)
    at = values == LONG
    if int(at.sum()) != len(long):
        raise ValueError("The table of long values does not match the packed bytes")
    values[at] = long
    return values


def pack(first, last, payments, type_known, covered, banks):
    """Pack pairs of bank numbers. `covered` is read only where `type_known` is true."""
    first, last, payments = (np.asarray(v, dtype=np.int64) for v in (first, last, payments))
    type_known, covered = np.asarray(type_known, dtype=bool), np.asarray(covered, dtype=bool)
    order = np.lexsort((last, first))
    first, last, payments, type_known, covered = (v[order] for v in (first, last, payments, type_known, covered))
    key = first * banks + last
    if len(key) and (first.min() < 0 or last.min() < 0 or max(first.max(), last.max()) >= banks):
        raise ValueError("Bank numbers outside the bank list")
    if np.any(np.diff(key) <= 0):
        raise ValueError("A pair is listed twice")
    per_bank = np.bincount(first, minlength=banks)
    starts = np.cumsum(per_bank) - per_bank
    previous = np.concatenate([[-1], last[:-1]]) if len(last) else last
    previous[starts[per_bank > 0]] = -1
    step, long_step = _short(last - previous)
    count, long_count = _short(payments)
    return {
        "pairs_per_bank": per_bank.astype(np.uint16 if per_bank.max(initial=0) <= 65535 else np.uint32),
        "step": step, "long_step": long_step, "payments": count, "long_payments": long_count,
        "type_known": np.packbits(type_known), "covered": np.packbits(covered[type_known]),
    }


def unpack(network, banks):
    """First bank, last bank, payments, whether the payment type is known, and the type of the known ones."""
    per_bank = network["pairs_per_bank"].astype(np.int64)
    if len(per_bank) != banks:
        raise ValueError("The bank network does not cover the bank list")
    pairs = int(per_bank.sum())
    first = np.repeat(np.arange(banks, dtype=np.int64), per_bank)
    total = np.cumsum(_whole(network["step"], network["long_step"]))
    before = np.concatenate([[0], total])[np.cumsum(per_bank) - per_bank]
    last = total - before[first] - 1
    payments = _whole(network["payments"], network["long_payments"])
    known = np.unpackbits(network["type_known"], count=pairs).astype(bool)
    covered = np.unpackbits(network["covered"], count=int(known.sum())).astype(bool)
    if not (len(last) == len(payments) == pairs) or (pairs and last.max() >= banks):
        raise ValueError("The bank network tables do not fit together")
    return first, last, payments, known, covered


class BankNetwork:
    """Expands the packed pairs into the tables the generator reads, and draws the pairs that are not stored."""

    def __init__(self, model, seed):
        if "route_rule" not in model:
            raise ValueError("The bank network gives no bank count: the model needs the route rule")
        network, banks = model["bank_network"], model["nb"]
        first, last, payments, known, covered = unpack(network, banks)
        self.banks = banks
        self.keys = first * banks + last
        expanded = dict(model)
        expanded["endpoint_a"] = first.astype(np.int32)
        expanded["endpoint_b"] = last.astype(np.int32)
        expanded["endpoint_pc"] = np.full(len(first), 2, dtype=np.uint8)
        expanded["endpoint_p"] = payments.astype(np.float64)
        expanded["pair_type_keys"] = self.keys[known]
        expanded["pair_type_values"] = covered
        self.model = expanded
        self.share = 0.0
        self.binomial_pair_draw = bool(network.get("binomial_pair_draw"))
        self.dedup_unlisted = bool(network.get("dedup_unlisted"))
        self.cluster_swap = bool(model.get("bank_clustering_swap_s16"))
        self.seed = int(seed)
        self._pre_unlisted = None
        self._pre_cursor = 0
        self.stored_payments = payments.astype(np.int64)
        self.seen_unlisted = set() if self.dedup_unlisted else None
        rule = network.get("rule")
        self.total_payments = float(payments.sum()) + (
            float(rule["payments"]) if rule is not None and model.get("bank_network_version", 0) >= 3 else 0.0
        )
        if rule is None or model.get("bank_network_version", 0) < 3:
            return
        self.rng = np.random.default_rng(np.random.SeedSequence([seed, 13]))
        self.share = float(rule["payments"]) / (float(rule["payments"]) + float(payments.sum()))
        self.sent = np.cumsum(rule["sent"], dtype=np.float64)
        self.country = np.asarray(model["bank_country"], dtype=np.int64)
        countries = len(model["countries"])
        # Country pairs of the pairs that are not stored, sorted by the first bank's country.
        self.to_country = rule["to_country"].astype(np.int64)
        self.pair_total = np.concatenate([[0.0], np.cumsum(rule["country_pair_payments"], dtype=np.float64)])
        self.pair_rows = np.searchsorted(rule["from_country"], np.arange(countries + 1))
        # Last banks ordered by country, each weighted by what it receives on pairs that are not stored.
        self.receivers = np.argsort(self.country, kind="stable")
        self.received = np.concatenate([[0.0], np.cumsum(rule["received"][self.receivers], dtype=np.float64)])
        self.country_rows = np.searchsorted(self.country[self.receivers], np.arange(countries + 1))
        self.stored_out_deg = np.bincount(first, minlength=banks)
        self.stored_in_deg = np.bincount(last, minlength=banks)
        self.disassort = network.get("disassort_unlisted")
        if self.disassort:
            deg_in = self.stored_in_deg.astype(np.float64) + 1.0
            base_r = rule["received"].astype(np.float64)
            w_hi = base_r * np.power(deg_in, float(self.disassort["beta_hi"]))
            w_lo = base_r * np.power(deg_in, -float(self.disassort["beta_lo"]))
            self.received_hi = np.concatenate([[0.0], np.cumsum(w_hi[self.receivers], dtype=np.float64)])
            self.received_lo = np.concatenate([[0.0], np.cumsum(w_lo[self.receivers], dtype=np.float64)])
            self.disassort_cut = int(self.disassort["cut_deg"])

    def _within(self, total, rows, group):
        """One row per entry of `group`, drawn by weight among the rows of that group."""
        low, high = rows[group], rows[group + 1]
        value = total[low] + self.rng.random(len(group)) * (total[high] - total[low])
        return np.clip(np.searchsorted(total, value, side="right") - 1, low, high - 1)

    def draw_route_indices(self, rows, rng):
        """Draw `rows` stored pair indices via finite-population binomial sampling (-1 marks unlisted slots)."""
        if not self.binomial_pair_draw or self.total_payments <= 0 or rows > int(self.total_payments):
            return None
        p_scale = min(float(rows) / self.total_payments, 1.0)
        counts = rng.binomial(self.stored_payments, p_scale).astype(np.int64)
        n_unlisted_pop = max(0, int(round(self.total_payments - float(self.stored_payments.sum()))))
        n_unlisted = int(rng.binomial(n_unlisted_pop, p_scale)) if (self.share > 0 and n_unlisted_pop > 0) else 0
        n_unlisted = min(n_unlisted, rows)
        target_stored = rows - n_unlisted
        diff = target_stored - int(counts.sum())
        if diff > 0:
            rem = np.maximum(self.stored_payments - counts, 0).astype(np.float64)
            probs = rem / rem.sum() if rem.sum() > 0 else self.stored_payments / float(self.stored_payments.sum())
            extra = rng.choice(len(counts), size=diff, replace=True, p=probs)
            counts += np.bincount(extra, minlength=len(counts))
        elif diff < 0:
            active = np.flatnonzero(counts > 0)
            drop_need = -diff
            while drop_need > 0 and len(active):
                take = min(drop_need, len(active))
                chosen = rng.choice(active, size=take, replace=False, p=counts[active] / float(counts[active].sum()))
                counts[chosen] -= 1
                drop_need -= take
                active = np.flatnonzero(counts > 0)
        indices = np.repeat(np.arange(len(counts), dtype=np.int32), counts)
        if n_unlisted:
            indices = np.concatenate([indices, np.full(n_unlisted, -1, dtype=np.int32)])
        perm = rng.permutation(indices)
        if self.cluster_swap and n_unlisted > 1 and self.share > 0:
            self._prepare_clustered_unlisted(perm)
        return perm

    def _prepare_clustered_unlisted(self, perm, chunk_size=100_000):
        """Draw unlisted pairs in chunk order (matching baseline degrees exactly), then apply
        degree- and reciprocity-preserving same-corridor triangle-closing swaps up to Swift's clustering target."""
        ep_a0 = int(self.model["endpoint_a"][0])
        ep_b0 = int(self.model["endpoint_b"][0])
        uu, vv, placed_all = [], [], []
        for off in range(0, len(perm), chunk_size):
            sl = perm[off:off + chunk_size]
            pos = np.flatnonzero(sl < 0)
            if not len(pos):
                continue
            f0 = np.full(len(sl), ep_a0, dtype=np.int32)
            t0 = np.full(len(sl), ep_b0, dtype=np.int32)
            f1, t1 = self._draw_unlisted_raw(f0, t0, chosen=pos)
            fu, tv = f1[pos], t1[pos]
            uu.append(fu)
            vv.append(tv)
            placed_all.append((fu != ep_a0) | (tv != ep_b0))
        if not uu:
            return
        u_un = np.concatenate(uu)
        v_un = np.concatenate(vv)
        placed = np.concatenate(placed_all)

        stored_idx = perm[perm >= 0]
        u_st = self.model["endpoint_a"][stored_idx]
        v_st = self.model["endpoint_b"][stored_idx]
        nb = self.banks
        cc = self.country
        stored_dir = set(zip(u_st.tolist(), v_st.tolist()))
        un_u = u_un.tolist()
        un_v = v_un.tolist()
        un_dir = set()
        swappable = []
        for i, (a, b, ok) in enumerate(zip(un_u, un_v, placed.tolist())):
            if ok and a != b and (a, b) not in stored_dir and (a, b) not in un_dir:
                un_dir.add((a, b))
                swappable.append(i)
        all_dir = stored_dir | un_dir
        u_mult = defaultdict(int)
        adj = [set() for _ in range(nb)]
        for a, b in all_dir:
            if a != b:
                e = (a, b) if a < b else (b, a)
                u_mult[e] += 1
                adj[a].add(b)
                adj[b].add(a)

        cur_recip = sum(1 for a, b in all_dir if a < b and (b, a) in all_dir)
        target_recip = int(round(len(all_dir) * 0.2355 / 2.0))
        target_clust = 0.4570

        def fast_avg_clust():
            deg = [len(adj[x]) for x in range(nb)]
            tri_node = [0] * nb
            for u in range(nb):
                du = deg[u]
                if du < 2:
                    continue
                fu = [v for v in adj[u] if (du, u) < (deg[v], v)]
                k = len(fu)
                for ii in range(k):
                    vi = fu[ii]
                    sv = adj[vi]
                    for jj in range(ii + 1, k):
                        vj = fu[jj]
                        if vj in sv:
                            tri_node[u] += 1
                            tri_node[vi] += 1
                            tri_node[vj] += 1
            tot = 0.0
            cnt = 0
            for u in range(nb):
                d = deg[u]
                if d >= 2:
                    tot += 2.0 * tri_node[u] / (d * (d - 1))
                    cnt += 1
                elif d == 1:
                    cnt += 1
            return tot / cnt if cnt else 0.0

        by_cor = defaultdict(list)
        for i in swappable:
            by_cor[(int(cc[un_u[i]]), int(cc[un_v[i]]))].append(i)

        def common(a, b):
            sa, sb = adj[a], adj[b]
            if len(sa) > len(sb):
                sa, sb = sb, sa
            return sum(1 for x in sa if x in sb)

        def edge_score(a, b):
            c = common(a, b)
            if c == 0:
                return 0.0
            da, db = len(adj[a]), len(adj[b])
            wa = 2.0 / (da * (da - 1)) if da >= 2 else 0.0
            wb = 2.0 / (db * (db - 1)) if db >= 2 else 0.0
            return c * (wa + wb + 0.0002)

        prng = Random(self.seed + 91231)
        cor_keys = [k for k, v in by_cor.items() if len(v) >= 2]
        accepted = 0
        stop = False
        for _ in range(2):
            if stop:
                break
            prng.shuffle(cor_keys)
            for ck in cor_keys:
                if stop:
                    break
                idxs = by_cor[ck]
                k = len(idxs)
                trials = min(k * 3, 2500)
                for _ in range(trials):
                    i = idxs[prng.randrange(k)]
                    j = idxs[prng.randrange(k)]
                    if i == j:
                        continue
                    u1, v1 = un_u[i], un_v[i]
                    u2, v2 = un_u[j], un_v[j]
                    if u1 == u2 or v1 == v2 or u1 == v2 or u2 == v1:
                        continue
                    if (u1, v2) in all_dir or (u2, v1) in all_dir:
                        continue
                    d_rec = (
                        int((v2, u1) in all_dir)
                        + int((v1, u2) in all_dir)
                        - int((v1, u1) in all_dir)
                        - int((v2, u2) in all_dir)
                    )
                    if cur_recip + d_rec < target_recip:
                        continue
                    e11 = (u1, v1) if u1 < v1 else (v1, u1)
                    e22 = (u2, v2) if u2 < v2 else (v2, u2)
                    e12 = (u1, v2) if u1 < v2 else (v2, u1)
                    e21 = (u2, v1) if u2 < v1 else (v1, u2)
                    rem1 = u_mult[e11] == 1
                    rem2 = u_mult[e22] == 1
                    add1 = u_mult[e12] == 0
                    add2 = u_mult[e21] == 0
                    if not (rem1 or rem2 or add1 or add2):
                        continue
                    before = (edge_score(u1, v1) if rem1 else 0.0) + (edge_score(u2, v2) if rem2 else 0.0)
                    after = (edge_score(u1, v2) if add1 else 0.0) + (edge_score(u2, v1) if add2 else 0.0)
                    if after > before:
                        all_dir.remove((u1, v1))
                        all_dir.remove((u2, v2))
                        all_dir.add((u1, v2))
                        all_dir.add((u2, v1))
                        un_v[i] = v2
                        un_v[j] = v1
                        cur_recip += d_rec
                        u_mult[e11] -= 1
                        if u_mult[e11] == 0:
                            adj[u1].remove(v1)
                            adj[v1].remove(u1)
                        u_mult[e22] -= 1
                        if u_mult[e22] == 0:
                            adj[u2].remove(v2)
                            adj[v2].remove(u2)
                        if u_mult[e12] == 0:
                            adj[u1].add(v2)
                            adj[v2].add(u1)
                        u_mult[e12] += 1
                        if u_mult[e21] == 0:
                            adj[u2].add(v1)
                            adj[v1].add(u2)
                        u_mult[e21] += 1
                        accepted += 1
                        if accepted >= 15000 and accepted % 2000 == 1000:
                            if fast_avg_clust() >= target_clust:
                                stop = True
                                break
        self._pre_unlisted = (np.asarray(un_u, dtype=np.int32), np.asarray(un_v, dtype=np.int32))
        self._pre_cursor = 0

    def unlisted_pairs(self, first, target, chosen=None):
        """Give a share of the payments a pair outside the stored list. Returns new first and last banks."""
        if chosen is not None and self._pre_unlisted is not None:
            chosen = np.asarray(chosen, dtype=np.int64)
            k = len(chosen)
            if not k:
                return first, target
            end = self._pre_cursor + k
            u_all, v_all = self._pre_unlisted
            if end <= len(u_all):
                first, target = first.copy(), target.copy()
                first[chosen] = u_all[self._pre_cursor:end]
                target[chosen] = v_all[self._pre_cursor:end]
                self._pre_cursor = end
                return first, target
        return self._draw_unlisted_raw(first, target, chosen)

    def _draw_unlisted_raw(self, first, target, chosen=None):
        if chosen is None:
            if self.share <= 0:
                return first, target
            chosen = np.flatnonzero(self.rng.random(len(first)) < self.share)
        else:
            chosen = np.asarray(chosen, dtype=np.int64)
        if not len(chosen):
            return first, target
        value = self.rng.random(len(chosen)) * self.sent[-1]
        sender = np.minimum(np.searchsorted(self.sent, value, side="right"), self.banks - 1)
        receiver = np.full(len(chosen), -1, dtype=np.int64)
        pending = np.arange(len(chosen))
        for _ in range(20):
            if not len(pending):
                break
            origin = sender[pending]
            destination = self.to_country[self._within(self.pair_total, self.pair_rows, self.country[origin])]
            if self.disassort:
                hi_mask = self.stored_out_deg[origin] < self.disassort_cut
                picked = np.empty(len(origin), dtype=np.int64)
                if np.any(hi_mask):
                    picked[hi_mask] = self.receivers[self._within(self.received_hi, self.country_rows, destination[hi_mask])]
                if np.any(~hi_mask):
                    picked[~hi_mask] = self.receivers[self._within(self.received_lo, self.country_rows, destination[~hi_mask])]
                candidate = picked
            else:
                candidate = self.receivers[self._within(self.received, self.country_rows, destination)]
            key = origin * self.banks + candidate
            at = np.minimum(np.searchsorted(self.keys, key), len(self.keys) - 1)
            free = (self.keys[at] != key) & (candidate != origin)
            if self.dedup_unlisted:
                free_pos = np.flatnonzero(free)
                still_pending = []
                for idx_in_p in range(len(pending)):
                    if not free[idx_in_p]:
                        still_pending.append(pending[idx_in_p])
                        continue
                    k_int = int(key[idx_in_p])
                    if k_int in self.seen_unlisted:
                        still_pending.append(pending[idx_in_p])
                    else:
                        self.seen_unlisted.add(k_int)
                        receiver[pending[idx_in_p]] = candidate[idx_in_p]
                pending = np.asarray(still_pending, dtype=np.int64)
            else:
                receiver[pending[free]] = candidate[free]
                pending = pending[~free]
        placed = receiver >= 0
        first, target = first.copy(), target.copy()
        first[chosen[placed]] = sender[placed]
        target[chosen[placed]] = receiver[placed]
        return first, target
