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
        rule = network.get("rule")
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

    def _within(self, total, rows, group):
        """One row per entry of `group`, drawn by weight among the rows of that group."""
        low, high = rows[group], rows[group + 1]
        value = total[low] + self.rng.random(len(group)) * (total[high] - total[low])
        return np.clip(np.searchsorted(total, value, side="right") - 1, low, high - 1)

    def unlisted_pairs(self, first, target):
        """Give a share of the payments a pair outside the stored list. Returns new first and last banks."""
        if self.share <= 0:
            return first, target
        chosen = np.flatnonzero(self.rng.random(len(first)) < self.share)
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
            candidate = self.receivers[self._within(self.received, self.country_rows, destination)]
            key = origin * self.banks + candidate
            at = np.minimum(np.searchsorted(self.keys, key), len(self.keys) - 1)
            free = (self.keys[at] != key) & (candidate != origin)
            receiver[pending[free]] = candidate[free]
            pending = pending[~free]
        placed = receiver >= 0
        first, target = first.copy(), target.copy()
        first[chosen[placed]] = sender[placed]
        target[chosen[placed]] = receiver[placed]
        return first, target
