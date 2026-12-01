"""Fit the twelve numbers of account reuse (`sender_popularity`, `receiver_popularity`) on the seven account checks.

    python scripts/fit_account_reuse.py PACKAGE_DIR CACHE_DIR OUTPUT_MODEL.pkl [--seed 7] [--rounds 3]

PACKAGE_DIR holds the package code and its model.pkl; CACHE_DIR is the cache of scripts/score_like_leaderboard.py
(the reference histograms of a Swift sample). The script runs the package once for the seed and keeps, for every
payment, the bank and customer type of both parties. It then redraws the account slots of unlabelled payments with
the package's own formula (`PaymentGenerator.popular_slots`) and compares seven checks with the Swift sample:
payments per sender account, payments per receiver account, receivers per sender account, senders per receiver
account, payments per sender and receiver pair, receiver accounts per receiving bank and the busiest receiver's share.
Labelled payments keep their accounts. The search is differential evolution, one side at a time (receivers, senders,
receivers again); each step keeps the other side's numbers. A redraw takes about half a second, so the fit takes
about half an hour. Only the fitted numbers and the distances are printed; the model stays on the team's computer.

With --source SWIFT.parquet the fit also uses the share of payments by account rank (rank 1, 2 to 3, 4 to 7, ...)
of sender and receiver accounts, on rows 3, 13, 23, ... of the file, and two more numbers per side: qs and ss move
the share of regulars and the steepness of their ranks with the size of the bank (`popular_slots`).
"""
import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution
from scipy.spatial.distance import jensenshannon

CHECKS = ["payments per sender account", "payments per receiver account", "receivers per sender account",
          "senders per receiver account", "payments per sender and receiver pair", "receiver accounts per receiving bank",
          "share of a bank's payments to its busiest receiver"]
BOUNDS = [(0.2, 0.95), (0.1, 2.5), (np.log(0.01), np.log(20)), (0.0, 1.0), (0.0, 1.0), (0.0, 3.0)]
SLOPES = [(-0.15, 0.15), (-0.3, 0.3)]


def ranked_shares(source):
    """Payments by band of account rank (rank 1, 2 to 3, ...), sender and receiver, on every tenth row of the file."""
    import duckdb
    out = {}
    with duckdb.connect() as con:
        con.execute(f"CREATE TEMP TABLE s AS SELECT ORDERING_ACCOUNT sa, BENEFICIARY_ACCOUNT ra, row_number() OVER () - 1 rn FROM read_parquet('{source}')")
        for name, column in (("sender", "sa"), ("receiver", "ra")):
            out[name] = {str(k): float(v) for k, v in con.execute(f"""WITH x AS (SELECT {column} k, count(*) n FROM s WHERE rn % 10 = 3 GROUP BY 1),
                r AS (SELECT n, row_number() OVER (ORDER BY n DESC) rk FROM x) SELECT CAST(floor(log2(rk)) AS INTEGER), sum(n) FROM r GROUP BY 1""").fetchall()}
    return out


def ranked_hist(ids):
    counts = np.sort(np.bincount(pd.factorize(ids)[0]))[::-1]
    band = np.floor(np.log2(np.arange(1, len(counts) + 1))).astype(int)
    return {str(int(b)): float(counts[band == b].sum()) for b in np.unique(band)}


def js(a, b):
    keys = sorted(set(a) | set(b), key=str)
    return float(jensenshannon(np.array([a.get(k, 0) for k in keys], float), np.array([b.get(k, 0) for k in keys], float), base=2))


def log2_hist(counts):
    values, number = np.unique(np.floor(np.log2(counts)).astype(int), return_counts=True)
    return {float(v): int(n) for v, n in zip(values, number)}


def checks(senders, receivers, banks):
    """The seven checks, written as scripts/score_like_leaderboard.py writes them, on integer account ids."""
    s = pd.factorize(senders)[0]; r = pd.factorize(receivers)[0]; b = pd.factorize(banks)[0]
    width = np.int64(r.max() + 1)
    pair = pd.factorize(s.astype(np.int64) * width + r)[0]
    first = np.unique(pair, return_index=True)[1]
    out = {"payments per sender account": log2_hist(np.bincount(s)), "payments per receiver account": log2_hist(np.bincount(r)),
           "payments per sender and receiver pair": log2_hist(np.bincount(pair)),
           "receivers per sender account": log2_hist(np.bincount(s[first])), "senders per receiver account": log2_hist(np.bincount(r[first]))}
    bank_receiver = pd.factorize(b.astype(np.int64) * width + r)[0]
    ids, index = np.unique(bank_receiver, return_index=True)
    out["receiver accounts per receiving bank"] = log2_hist(np.bincount(b[index]))
    size = np.bincount(bank_receiver)[ids]; bank = b[index]
    total = np.bincount(bank, weights=size); top = np.zeros(len(total)); np.maximum.at(top, bank, size)
    shares = {}
    for value, weight in zip(np.floor(top[total > 0] / total[total > 0] * 20), total[total > 0]):
        shares[float(value)] = shares.get(float(value), 0) + int(weight)
    out["share of a bank's payments to its busiest receiver"] = shares
    return out


def capture(package, seed, rows=1_000_000):
    sys.path.insert(0, str(package))
    import synthetic_generator as generator_module
    model = pickle.loads((package / "model.pkl").read_bytes())
    calls = []
    original = generator_module.PaymentGenerator.account_ids

    def account_ids(self, banks, business, role, offset=0):
        out = original(self, banks, business, role, offset)
        calls.append((role, banks.copy(), business.copy(), out.copy()))
        return out
    generator_module.PaymentGenerator.account_ids = account_ids
    generator = generator_module.PaymentGenerator(model, seed, rows)
    labels = []
    for offset in range(0, rows, 100_000):
        frame = generator.chunk(min(100_000, rows - offset), offset)
        labels.append(frame["label"].to_numpy())
        # the written account text identifies an account; labelled payments keep theirs
        calls.append(("text", frame["sacc"].to_numpy(), frame["racc"].to_numpy(), None))
    generator_module.PaymentGenerator.account_ids = original
    return model, calls, np.concatenate(labels), generator_module.mix64


class Redraw:
    def __init__(self, model, calls, labels, mix64, seed):
        self.unlabelled = labels == ""
        side = {0: [c for c in calls if c[0] == 0], 1: [c for c in calls if c[0] == 1]}
        self.banks = {r: np.concatenate([c[1] for c in side[r]]).astype(np.int64) for r in (0, 1)}
        self.business = {r: np.concatenate([c[2] for c in side[r]]).astype(bool) for r in (0, 1)}
        text = [c for c in calls if c[0] == "text"]
        written = {0: np.concatenate([c[1] for c in text]), 1: np.concatenate([c[2] for c in text])}
        self.kept = {r: pd.factorize(written[r])[0].astype(np.int64) + (1 << 60) for r in (0, 1)}
        slots = np.ones((2, model["nb"], 2), dtype=np.int64)
        for (role, bank, business), count in model["slots"].items():
            slots[int(role == "receiver"), bank, int(business)] = max(count, 1)
        self.capacity = {r: slots[r, self.banks[r], self.business[r].astype(int)].astype(np.float64) for r in (0, 1)}
        self.hash = {}
        for r in (0, 1):
            key = self.banks[r].astype(np.uint64) * np.uint64(2) + self.business[r].astype(np.uint64)
            h1, h2, h3 = ((mix64(key + np.uint64(seed + salt)) % np.uint64(2**32)).astype(np.float64) / 2**32 for salt in (50021, 50033, 50047))
            self.hash[r] = (h1, np.sqrt(-2 * np.log(np.maximum(h2, 1e-12))) * np.cos(2 * np.pi * h3))
        rng = np.random.default_rng(12345)
        self.draws = {r: (rng.random(len(labels)), rng.random(len(labels)), rng.random(len(labels))) for r in (0, 1)}

    def ids(self, r, p):
        """PaymentGenerator.popular_slots, with fixed draws so that the search sees a smooth surface."""
        c = self.capacity[r]; h1, normal = self.hash[r]; u, v, w = self.draws[r]
        size = np.log(np.maximum(c, 1)) - 5
        s = np.clip(p["s"] + p["d"] * (2 * h1 - 1) + p.get("ss", 0.0) * size, 0.05, None)
        s = np.where(np.abs(s - 1) < 1e-6, 1.000001, s)
        k = np.clip(np.ceil(p["kappa"] * np.exp(p["sigma"] * normal) * c ** p["g"]), 1, c)
        rank = np.clip(np.floor((((k + 1) ** (1 - s) - 1) * v + 1) ** (1 / (1 - s))), 1, k) - 1
        q = np.clip(p["q"] + p.get("qs", 0.0) * size, 0.02, 0.98)
        slot = np.where(u < q, rank, k + np.floor(c * w)).astype(np.int64)
        return np.where(self.unlabelled, (self.banks[r] * 2 + self.business[r]) * (1 << 31) + slot, self.kept[r])

    def distances(self, reference, sender, receiver, ranked=None):
        senders, receivers = self.ids(0, sender), self.ids(1, receiver)
        found = checks(senders, receivers, self.banks[1])
        out = {name: js(reference[name], found[name]) for name in CHECKS}
        if ranked:
            out["payment share by account rank, sender"] = js(ranked["sender"], ranked_hist(senders))
            out["payment share by account rank, receiver"] = js(ranked["receiver"], ranked_hist(receivers))
        return out


def as_numbers(x):
    out = {"q": float(x[0]), "s": float(x[1]), "kappa": float(np.exp(x[2])), "g": float(x[3]), "d": float(x[4]), "sigma": float(x[5])}
    if len(x) > 6:
        out["qs"], out["ss"] = float(x[6]), float(x[7])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path); parser.add_argument("cache", type=Path); parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=7); parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--source", type=Path, help="Swift Parquet file: add the ranked shares and the two size numbers")
    parser.add_argument("--sides", default="receiver,sender,receiver", help="order of the rounds, for example sender")
    args = parser.parse_args()
    reference = pickle.loads((args.cache / "reference-2026.pkl").read_bytes())["histograms"]
    ranked = ranked_shares(args.source) if args.source else None
    bounds = BOUNDS + (SLOPES if ranked else [])
    model, calls, labels, mix64 = capture(args.package, args.seed)
    redraw = Redraw(model, calls, labels, mix64, args.seed)
    numbers = {"sender": dict(model["sender_popularity"]), "receiver": dict(model["receiver_popularity"])}
    start = redraw.distances(reference, numbers["sender"], numbers["receiver"], ranked)
    print("start", round(float(np.mean(list(start.values()))), 5), flush=True)
    began = time.time()
    for side in args.sides.split(",")[:args.rounds]:
        def objective(x):
            trial = dict(numbers); trial[side] = as_numbers(x)
            return float(np.mean(list(redraw.distances(reference, trial["sender"], trial["receiver"], ranked).values())))
        p = numbers[side]
        x0 = [min(max(p["q"], .2), .95), p["s"], np.log(p["kappa"]), p["g"], p["d"], p["sigma"]]
        if ranked:
            x0 += [p.get("qs", 0.0), p.get("ss", 0.0)]
        result = differential_evolution(objective, bounds, popsize=10 if ranked else 12, maxiter=12 if ranked else 14, seed=args.seed,
                                        x0=x0, tol=1e-7, polish=False, updating="immediate")
        numbers[side] = as_numbers(result.x)
        print(f"{side}: mean {result.fun:.5f}, {time.time() - began:.0f} s, {json.dumps({k: round(v, 4) for k, v in numbers[side].items()})}", flush=True)
    end = redraw.distances(reference, numbers["sender"], numbers["receiver"], ranked)
    model["sender_popularity"], model["receiver_popularity"] = numbers["sender"], numbers["receiver"]
    model["account_reuse_fit"] = {"script": "scripts/fit_account_reuse.py", "seed": args.seed, "checks": CHECKS,
                                  "mean_before": float(np.mean(list(start.values()))), "mean_after": float(np.mean(list(end.values())))}
    with args.output.open("xb") as stream:
        pickle.dump(model, stream, protocol=5)
    print(json.dumps({"before": start, "after": end, "numbers": numbers}, indent=1))


if __name__ == "__main__":
    main()
