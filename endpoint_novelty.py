"""Opt-in experiment for endpoint pairs outside the fitted routing catalogue."""
from collections import defaultdict

import numpy as np


class EndpointNovelty:
    def __init__(self, model, seed):
        params = model["endpoint_novelty"]
        self.single_share = params["singleton_payment_share"]
        self.repeat_share = params["recurring_payment_share"]
        if not (0 <= self.single_share and 0 <= self.repeat_share
                and self.single_share + self.repeat_share <= 1):
            raise ValueError("Invalid endpoint novelty shares")
        self.reuse_probability = params["reuse_probability"]
        if not 0 <= self.reuse_probability <= 1:
            raise ValueError("Invalid recurring endpoint reuse probability")
        self.rng = np.random.default_rng(np.random.SeedSequence([seed, 12]))
        self.country = model["bank_country"]
        self.country_banks = {
            country: np.flatnonzero(self.country == country)
            for country in np.unique(self.country)
        }
        # Final package: a new pair ends at a bank drawn by how much that bank receives, not at any bank of the
        # country with equal chance, which spread payments over too many receiving banks.
        self.country_weights = None
        if params.get("by_popularity"):
            received = np.bincount(model["endpoint_b"], np.asarray(model["endpoint_p"], dtype=np.float64),
                                   minlength=len(self.country))
            received += received[received > 0].min() * 0.05
            self.country_weights = {
                country: received[banks] / received[banks].sum() for country, banks in self.country_banks.items()
            }
        self.known = defaultdict(set)
        for first, last, length in zip(model["endpoint_a"], model["endpoint_b"], model["endpoint_pc"]):
            if length >= 3:
                self.known[int(first)].add(int(last))
        self.recurring = defaultdict(list)
        self.novel_seen = defaultdict(set)

    def replace(self, first, target, length):
        """Keep the initial bank, destination country and original route length."""
        weights = self.rng.random(len(first))
        eligible = (length >= 3) & (weights < self.single_share + self.repeat_share)
        for index in np.flatnonzero(eligible):
            origin, destination = int(first[index]), int(target[index])
            country = int(self.country[destination])
            pair_group = (origin, country)
            single = weights[index] < self.single_share
            returning = self.recurring[pair_group]
            if not single and returning and self.rng.random() < self.reuse_probability:
                target[index] = self.rng.choice(returning)
                continue
            banks = self.country_banks[country]
            seen = self.novel_seen[origin]
            popularity = None if self.country_weights is None else self.country_weights[country]
            for neighbour in self.rng.choice(banks, min(12, len(banks)), replace=False, p=popularity):
                neighbour = int(neighbour)
                if neighbour == origin or neighbour in self.known[origin] or neighbour in seen:
                    continue
                target[index] = neighbour
                seen.add(neighbour)
                if not single:
                    returning.append(neighbour)
                break
        return target
