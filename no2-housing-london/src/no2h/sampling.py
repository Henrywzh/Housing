"""P1: is the land-use regression's high exposure at homes caused by where the monitors are?

Week 3 found that the LUR validates as well as LAEI at the 80 monitors yet puts 34% of households above
25 µg/m³ against LAEI's 15%, and blamed preferential sampling (most monitors are roadside). That was an
explanation, not a test. This module tests it two ways.

1. Change the training sample, keep everything else (always the same lasso LUR, same 18 features):
     A  down-weight roadside monitors by a factor (1, 0.5, 0.25, 0.1, 0 = background only);
     B  randomly drop roadside monitors (keep 46, 30, 20, 10, 0 of 46; 50 draws each);
     C  importance weights: weight each monitor by (share of homes) / (share of monitors) in its band of
        distance to a major road (0-25, 25-50, 50-100, 100-200, 200+ m), so the training sample has the
        homes' distribution on the variable the network over-samples;
     D  add the boroughs' 1,901 diffusion tubes to the training set (with and without C's weights).
   If the bias is sampling, the share above 25 should fall towards LAEI's as the sample comes to look like
   the homes, while the error at the monitors moves little.

2. Test against data the models never saw: the diffusion tubes (tubes.py). The tubes are even more
   roadside than the monitors, so the raw error mostly measures roads. The *home-weighted* error re-weights
   the tubes to the homes' distribution in the same distance bands: the closest open-data estimate of how
   wrong each model is where people live. LAEI is scored the same way (not independent: the GLA verifies
   LAEI against monitoring, possibly including tubes).

Homes are a household-weighted random sample of 300,000 address points (week 2), so shares are
household shares.
"""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio

from . import features, models, tubes
from .paths import EXPOSURE, LAEI_NO2, SITES

BANDS = [0, 25, 50, 100, 200, np.inf]
BAND_NAMES = ["0-25 m", "25-50 m", "50-100 m", "100-200 m", "200 m +"]


def band(d):
    return np.digitize(d, BANDS[1:-1])


def band_weights(d_sample, d_target, w_target=None):
    """Importance weights that give `d_sample` the distribution of `d_target` over the distance bands."""
    k = len(BANDS) - 1
    bs, bt = band(d_sample), band(d_target)
    ps = np.bincount(bs, minlength=k) / len(bs)
    pt = np.bincount(bt, weights=w_target, minlength=k)
    pt = pt / pt.sum()
    ratio = np.where(ps > 0, pt / np.where(ps > 0, ps, 1), 0)
    w = ratio[bs]
    return w / w.mean()


def load(n_homes=300_000, seed=0):
    F, T = features.load()
    s = gpd.read_file(SITES)
    s = s[s.kept].reset_index(drop=True)
    t = tubes.load()
    p = pd.read_parquet(EXPOSURE, columns=["x", "y", "w", "s20", "LSOA21CD"])
    rng = np.random.default_rng(seed)
    h = p.iloc[rng.choice(len(p), n_homes, p=(p.w / p.w.sum()).values)].reset_index(drop=True)
    Fs = features.at(F, T, s.geometry.x, s.geometry.y)
    Ft = features.at(F, T, t.x, t.y)
    Fh = features.at(F, T, h.x, h.y)
    with rasterio.open(LAEI_NO2) as r:
        s["laei"] = [v[0] for v in r.sample(zip(s.geometry.x, s.geometry.y))]
        t["laei"] = [v[0] for v in r.sample(zip(t.x, t.y))]
    s["dist_major"], t["dist_major"], h["dist_major"] = Fs.dist_major.values, Ft.dist_major.values, Fh.dist_major.values
    t["w_home"] = band_weights(t.dist_major, h.dist_major)
    return {"sites": s, "Xs": models.design(Fs), "tubes": t, "Xt": models.design(Ft),
            "homes": h, "Xh": models.design(Fh)}


def tube_scores(pred, t):
    e = pred - t.no2.values
    bg = (t.site_type == "background").values
    w = t.w_home.values
    return {"tube_rmse": np.sqrt(np.mean(e ** 2)), "tube_bias": e.mean(),
            "tube_bg_rmse": np.sqrt(np.mean(e[bg] ** 2)), "tube_bg_bias": e[bg].mean(),
            "tube_home_rmse": np.sqrt(np.average(e ** 2, weights=w)), "tube_home_bias": np.average(e, weights=w)}


def home_scores(pred):
    return {"home_mean": pred.mean(), "above_20": (pred > 20).mean(), "above_25": (pred > 25).mean(),
            "above_30": (pred > 30).mean()}


def spatial_cv(X, y, w, xy, is_bg, repeats=3, k=8):
    """Leave-one-cluster-out RMSE at the monitors (all, background), training with weights."""
    e_all, e_bg = [], []
    for r, tr, te in models.folds_spatial(xy, repeats, k):
        ww = None if w is None else w[tr]
        if ww is not None and ww.sum() == 0:
            continue
        p = models.fit_lur(X.iloc[tr], y[tr], ww).predict(X.iloc[te])
        e_all.append(p - y[te]); e_bg.append((p - y[te])[is_bg[te]])
    e_all, e_bg = np.concatenate(e_all), np.concatenate(e_bg)
    return {"cv_rmse": np.sqrt(np.mean(e_all ** 2)), "cv_bg_rmse": np.sqrt(np.mean(e_bg ** 2))}


def run_one(D, keep=None, w=None, with_tubes=False, tube_w=None, cv=True):
    """Fit the LUR on monitors[keep] (weights w), optionally plus tubes, and score it everywhere."""
    s, Xs, t, Xt = D["sites"], D["Xs"], D["tubes"], D["Xt"]
    keep = np.arange(len(s)) if keep is None else np.asarray(keep)
    X, y = Xs.iloc[keep], s.no2.values[keep]
    ww = None if w is None else np.asarray(w)[keep]
    if with_tubes:
        X = pd.concat([X, Xt], ignore_index=True)
        y = np.r_[y, t.no2.values]
        wt = np.ones(len(t)) if tube_w is None else tube_w
        ww = np.r_[np.ones(len(keep)) if ww is None else ww, wt]
    m = models.fit_lur(X, y, ww)
    out = {"n_train": len(y)}
    out.update(tube_scores(m.predict(Xt), t))
    out.update(home_scores(m.predict(D["Xh"])))
    if cv and not with_tubes:
        xy = np.c_[s.geometry.x, s.geometry.y][keep]
        out.update(spatial_cv(Xs.iloc[keep].reset_index(drop=True), s.no2.values[keep], ww, xy,
                              (s.site_type.values[keep] == "background")))
    return out, m


def experiments(D, draws=50, seed=0):
    s, h = D["sites"], D["homes"]
    road = (s.site_type == "roadside").values
    rows = []
    # A: roadside down-weighting
    for f in (1.0, 0.5, 0.25, 0.1, 0.0):
        w = np.where(road, f, 1.0)
        keep = np.where(w > 0)[0]
        r, _ = run_one(D, keep=keep, w=w)
        rows.append({"experiment": "A roadside weight", "setting": f, **r})
    # B: drop roadside monitors at random
    rng = np.random.default_rng(seed)
    ridx, oidx = np.where(road)[0], np.where(~road)[0]
    for k in (46, 30, 20, 10, 0):
        for j in range(1 if k == 46 else draws):
            keep = np.r_[oidx, rng.choice(ridx, k, replace=False)]
            r, _ = run_one(D, keep=keep, cv=False)
            rows.append({"experiment": "B roadside kept", "setting": k, "draw": j, **r})
    # C: importance weights to the homes' road-distance distribution
    wc = band_weights(s.dist_major, h.dist_major)
    r, _ = run_one(D, w=wc)
    rows.append({"experiment": "C home-weighted", "setting": 1, **r})
    # D: monitors + tubes, unweighted and home-weighted
    r, _ = run_one(D, with_tubes=True)
    rows.append({"experiment": "D + tubes", "setting": 0, **r})
    wd = band_weights(np.r_[s.dist_major, D["tubes"].dist_major], h.dist_major)
    r, _ = run_one(D, w=np.r_[wd[:len(s)]], with_tubes=True, tube_w=wd[len(s):])
    rows.append({"experiment": "D + tubes, home-weighted", "setting": 1, **r})
    return pd.DataFrame(rows)


def laei_reference(D):
    out = tube_scores(D["tubes"].laei.values, D["tubes"])
    out.update(home_scores(D["homes"].s20.values))
    e = D["sites"].laei - D["sites"].no2
    out["cv_rmse"] = float(np.sqrt((e ** 2).mean()))
    out["cv_bg_rmse"] = float(np.sqrt((e[D["sites"].site_type == "background"] ** 2).mean()))
    return out


def tube_cv(D, w_home=False, k=20, repeats=3):
    """Spatial CV on monitors + tubes together: the honest error of model D, scored on held-out tubes."""
    s, t = D["sites"], D["tubes"]
    X = pd.concat([D["Xs"], D["Xt"]], ignore_index=True)
    y = np.r_[s.no2.values, t.no2.values]
    xy = np.r_[np.c_[s.geometry.x, s.geometry.y], np.c_[t.x, t.y]]
    is_tube = np.r_[np.zeros(len(s), bool), np.ones(len(t), bool)]
    w = band_weights(np.r_[s.dist_major, t.dist_major], D["homes"].dist_major) if w_home else None
    pred = np.full((repeats, len(y)), np.nan)
    for r, tr, te in models.folds_spatial(xy, repeats, k):
        pred[r, te] = models.fit_lur(X.iloc[tr], y[tr], None if w is None else w[tr]).predict(X.iloc[te])
    pt = np.nanmean(pred, axis=0)[is_tube]
    return tube_scores(pt, t)
