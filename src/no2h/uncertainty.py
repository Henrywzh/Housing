"""P2: which neighbourhoods still qualify when the inputs are uncertain?

A Monte Carlo over the four inputs of the choice, each perturbed by an error estimated in this project:

  commute   station-based minutes + a residual resampled from the 200 random LSOAs checked against
            direct TfL journeys (week 4: mean +2.8 min slow, MAE 4.0), drawn independently per LSOA.
  NO2       LAEI at homes + a spatially correlated error field. Its covariance is estimated from the
            diffusion tubes: for pairs of tubes, the mean product of their LAEI errors (tube minus LAEI,
            weighted to the homes' road-distance distribution, sampling.py) by separation. Pairs closer
            than 250 m are left out (often the same street). An exponential covariance s2 * exp(-h / r) is
            fitted to the rest; the remainder of the error variance (the nugget) is street-scale detail and
            tube measurement error, which an LSOA's household mean does not carry, so it is not simulated.
            The field is drawn at LSOA centroids (Cholesky). The error is centred: the tubes' mean
            difference from LAEI is reported, not imposed, because tube bias adjustment is itself uncertain.
  rent      measured (rent_error.RentModel): ONS district sampling error, known borough growth to date and
            a past window's growth for the months to the move (PIPR), district error beyond sampling (adverts)
            and LSOA-within-district spread (Land Registry flat prices x rent elasticity).
            The first version assumed 5% London-wide + 5% local; that is kept as rent_sd for comparison.
  heat      one of the two heatwave afternoons, at random, each with its own "hottest quarter" cut.

Output: for each LSOA, the probability that it meets a scenario (budget, commute limit, NO2 cap, heat);
the "robust" set is the LSOAs that qualify in at least 80% of draws.
"""
import numpy as np
import pandas as pd

from . import commute, sampling, tradeoff
from .heat import HEAT_LSOA, SCENES
from .paths import LSOA


def commute_residuals():
    o = commute.origins()
    sample = o.sample(200, random_state=1).index          # the same random sample as week 4
    dr = commute.direct()
    sb = pd.read_csv(commute.COMMUTE, index_col=0).cw_min
    j = dr.loc[dr.index.intersection(sample), "min"]
    return (j - sb.reindex(j.index)).dropna().values      # direct minus station-based


LAGS = [250, 500, 1000, 2000, 4000, 8000, 16000]


def no2_error(D, pred=None):
    """Covariance of a surface's error by separation, from tube pairs; exponential fit.
    pred: the surface at the tubes (default LAEI; for a fitted model, out-of-fold predictions)."""
    from scipy.optimize import curve_fit
    t = D["tubes"]
    w = t.w_home.values
    e = t.no2.values - (t.laei.values if pred is None else np.asarray(pred))
    bias = np.average(e, weights=w)
    e = e - bias
    x, y = t.x.values, t.y.values
    iu = np.triu_indices(len(t), 1)
    h = np.hypot(x[:, None] - x[None], y[:, None] - y[None])[iu]
    prod = (e[:, None] * e[None])[iu]
    ww = np.sqrt(w[:, None] * w[None])[iu]
    rows = []
    for lo, hi in zip([50] + LAGS[:-1], LAGS):
        m = (h > lo) & (h <= hi)
        rows.append({"lo": lo, "hi": hi, "mid": np.sqrt(lo * hi), "pairs": int(m.sum()),
                     "cov": np.average(prod[m], weights=ww[m])})
    cov = pd.DataFrame(rows)
    f = cov[cov.lo >= 250]
    (s2, r), _ = curve_fit(lambda hh, s2, r: s2 * np.exp(-hh / r), f["mid"], f["cov"], p0=(12, 1500),
                           sigma=1 / np.sqrt(f.pairs), bounds=([0, 50], [100, 50000]))
    total = np.average(e ** 2, weights=w)
    return {"bias": bias, "var_total": total, "sill": s2, "range": r, "nugget": total - s2,
            "sd_field": np.sqrt(s2), "cov": cov}


def field_factor(d, err):
    """Cholesky factor of the error covariance between LSOA centroids."""
    o = commute.origins().reindex(d.index)
    xy = o[["x", "y"]].to_numpy(float)
    h = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
    C = err["sill"] * np.exp(-h / err["range"]) + 1e-6 * np.eye(len(xy))
    return np.linalg.cholesky(C)


def table():
    d = tradeoff.table()
    h = pd.read_csv(HEAT_LSOA, index_col=0)
    for s in SCENES:
        d[f"lst_{s}"] = h[f"lst_{s}"].reindex(d.index)
    return d


class Draws:
    """Random versions of the four inputs, one LSOA table per draw."""

    def __init__(self, d, cres, L, seed=0, rent_sd=(0.05, 0.05), sources=("commute", "no2", "rent", "heat"),
                 rent_model=None):
        self.d, self.cres, self.L, self.rent_sd, self.sources = d, cres, L, rent_sd, set(sources)
        self.rm = rent_model
        self.rng = np.random.default_rng(seed)
        self.days = [f"lst_{s}" for s in SCENES]
        self.cuts = {c: tradeoff.hot_cut(d.assign(lst=d[c])) for c in self.days}
        self.cut_mean = tradeoff.hot_cut(d)

    def draw(self):
        d, rng, N, src = self.d, self.rng, len(self.d), self.sources
        cw = d.cw_min.values + (rng.choice(self.cres, N) if "commute" in src else 0)
        no2 = d.no2_homes.values + (self.L @ rng.standard_normal(N) if "no2" in src else 0)
        rent = d.one_lq.values
        if self.rm is not None:
            rent = self.rm.draw() if "rent" in src else self.rm.nominal_move()
        elif "rent" in src:
            rent = rent * np.exp(rng.normal(0, self.rent_sd[0]) + rng.normal(0, self.rent_sd[1], N))
        if "heat" in src:
            day = self.days[rng.integers(2)]
            lst, cut = d[day].values, self.cuts[day]
        else:
            lst, cut = d.lst.values, self.cut_mean
        return pd.DataFrame({"one_lq": rent, "cw_min": cw, "no2_homes": no2, "lst": lst, "hot": lst >= cut},
                            index=d.index)


def qualifies(x, B, T, cap, heat):
    m = (x.one_lq.values <= B) & (x.cw_min.values <= T)
    if cap is not None:
        m &= x.no2_homes.values <= cap
    if heat:
        m &= ~x.hot.values
    return m


def simulate(d, cres, L, scenarios, n=1000, seed=0, rent_sd=(0.05, 0.05), sources=("commute", "no2", "rent", "heat"),
             rent_model=None):
    """scenarios: dict name -> (budget, commute, NO2 cap or None, heat True/False); L from field_factor().
    Returns P(qualify) per LSOA."""
    g = Draws(d, cres, L, seed, rent_sd, sources, rent_model)
    hits = {k: np.zeros(len(d)) for k in scenarios}
    for _ in range(n):
        x = g.draw()
        for k, sc in scenarios.items():
            hits[k] += qualifies(x, *sc)
    return pd.DataFrame({k: v / n for k, v in hits.items()}, index=d.index)


def pareto_probability(d, cres, L, n=200, seed=0, objs=("one_lq", "cw_min", "no2_homes"), rent_model=None):
    """Share of draws in which each LSOA is non-dominated."""
    g = Draws(d, cres, L, seed, rent_model=rent_model)
    hits = np.zeros(len(d))
    for _ in range(n):
        hits += tradeoff.pareto(g.draw(), list(objs)).values
    return pd.Series(hits / n, index=d.index)


def nominal(d, scenarios):
    x = d.assign(hot=d.lst.values >= tradeoff.hot_cut(d))
    return pd.DataFrame({k: qualifies(x, *sc) for k, sc in scenarios.items()}, index=d.index)
