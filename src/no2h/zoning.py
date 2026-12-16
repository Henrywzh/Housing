"""P3: is the borough-level reversal a scale effect or a zoning effect?

Notebook 05 found that income deprivation's association with NO2 is near zero at LSOA and MSOA level but clearly
negative at borough level. The modifiable areal unit problem has two parts: *scale* (how many units) and *zoning*
(where the boundaries are, for a given number). Real boroughs answer only one zoning question. Here the LSOAs are
grouped at random into contiguous regions, many times, at several scales:

  random_regions  seeded region growing on the LSOA contiguity graph: k random seed LSOAs; repeatedly the region
                  with the fewest households takes a random unassigned neighbour, so regions stay contiguous and of
                  similar size (like boroughs, which have similar populations). Enclaves left over join a
                  neighbouring region.

For each random regionalisation the same OLS as notebook 05 is fitted on household-weighted region means, all in
LSOA standard deviations. If random 33-region zonings also give a strongly negative income-deprivation coefficient,
the reversal is a scale effect (any coarse grouping does it); if they centre near the LSOA value and the real
boroughs sit in the tail, it is a zoning effect of where the borough boundaries happen to run.
"""
import numpy as np
import pandas as pd

from . import equity

COLS = equity.X_VARS + equity.CONTROLS


def neighbours(d):
    from libpysal.weights import Queen, KNN, attach_islands
    w = Queen.from_dataframe(d, use_index=False, silence_warnings=True)
    if w.islands:
        w = attach_islands(w, KNN.from_dataframe(d, k=1, use_index=False))
    return [np.array(w.neighbors[i], dtype=int) for i in range(len(d))]


def random_regions(nb, hh, k, rng):
    n = len(nb)
    lab = np.full(n, -1)
    seeds = rng.choice(n, k, replace=False)
    lab[seeds] = np.arange(k)
    size = hh[seeds].astype(float).copy()
    front = [list(nb[s]) for s in seeds]
    open_ = np.ones(k, bool)
    left = n - k
    while left and open_.any():
        r = np.flatnonzero(open_)[np.argmin(size[open_])]
        f = front[r]
        picked = -1
        while f:
            j = rng.integers(len(f))
            f[j], f[-1] = f[-1], f[j]
            c = f.pop()
            if lab[c] < 0:
                picked = c
                break
        if picked < 0:
            open_[r] = False
            continue
        lab[picked] = r
        size[r] += hh[picked]
        f.extend(nb[picked])
        left -= 1
    while (lab < 0).any():                      # enclaves: join a labelled neighbour
        for i in np.flatnonzero(lab < 0):
            ln = lab[nb[i]]
            ln = ln[ln >= 0]
            if len(ln):
                lab[i] = rng.choice(ln)
    return lab


class Fitter:
    """Household-weighted aggregation and OLS, vectorised for many regionalisations."""

    def __init__(self, d, y="homes_20"):
        self.d = d
        ref = d[COLS]
        self.mu, self.sd = ref.mean(), ref.std()
        self.w = d.hh.values.astype(float)
        self.V = d[["income_dep", "private_rent", "social_rent", "minority", "rent", "centre_km"]].to_numpy(float)
        self.y = d[y].to_numpy(float)
        self.nb = neighbours(d)

    def ols(self, lab):
        k = lab.max() + 1
        W = np.bincount(lab, self.w, k)
        M = np.column_stack([np.bincount(lab, self.w * v, k) for v in self.V.T]) / W[:, None]
        yy = np.bincount(lab, self.w * self.y, k) / W
        X = pd.DataFrame(M, columns=["income_dep", "private_rent", "social_rent", "minority", "rent", "centre_km"])
        X["centre_km2"] = X.centre_km ** 2
        Z = ((X[COLS] - self.mu) / self.sd).to_numpy()
        A = np.column_stack([np.ones(k), Z])
        b = np.linalg.lstsq(A, yy, rcond=None)[0]
        return pd.Series(b[1:], index=COLS)

    def draws(self, k, n, seed=0):
        rng = np.random.default_rng(seed)
        hh = self.w
        rows = []
        for i in range(n):
            lab = random_regions(self.nb, hh, k, rng)
            rows.append({"k": k, "draw": i, "regions": lab.max() + 1, **self.ols(lab).to_dict()})
        return pd.DataFrame(rows)

    def actual(self, key):
        lab = pd.factorize(self.d[key])[0]
        return self.ols(lab)
