"""Week 3 (RQ1): predict 2022 annual mean NO2 at unmonitored places from the monitors.

Six methods, simplest first:

  nearest   the value of the nearest monitor
  idw       inverse-distance weighting of all training monitors (power 2)
  kriging   ordinary kriging (PyKrige, exponential variogram fitted to the training monitors)
  lur       land-use regression: lasso on the standardised features, its penalty chosen by
            an inner 5-fold CV inside each training set (so the test fold never chooses it)
  forest    random forest on the same features
  rk        regression kriging: the LUR prediction plus kriging of the LUR residuals

Each is scored two ways on the same 80 monitors:

  random    repeated 5-fold CV with random folds: neighbouring monitors land on both sides of a
            split, so the test is easy
  spatial   leave-one-cluster-out: monitors grouped into k spatial clusters (k-means on the
            coordinates), each cluster held out in turn; repeated over cluster seeds. This is the
            honest test for a map: it asks how well the model does where it has no monitor nearby.

LAEI's own value in each monitor's 20 m cell is reported alongside as a reference (not a fair
contest: LAEI was checked against these monitors when it was built).
"""
import warnings

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LassoCV
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

LOG = ["traffic_50", "traffic_100", "traffic_250", "traffic_500", "hgv_50", "hgv_100", "hgv_250",
       "hgv_500", "bus_50", "bus_100", "bus_250", "bus_500", "minor_vkm", "addr_100", "addr_500",
       "dist_major", "dist_centre", "dist_heathrow"]


def design(F):
    """Log-transform: traffic loads and distances span orders of magnitude."""
    X = pd.DataFrame({k: np.log1p(F[k].astype(float)) for k in LOG})
    return X


# ------------------------------------------------------------------ the six methods
def nearest(xy_tr, y_tr, xy_te, **_):
    d = np.hypot(xy_te[:, None, 0] - xy_tr[None, :, 0], xy_te[:, None, 1] - xy_tr[None, :, 1])
    return y_tr[d.argmin(axis=1)]


def idw(xy_tr, y_tr, xy_te, power=2, **_):
    d = np.hypot(xy_te[:, None, 0] - xy_tr[None, :, 0], xy_te[:, None, 1] - xy_tr[None, :, 1])
    w = 1 / np.maximum(d, 1.0) ** power
    return (w * y_tr).sum(axis=1) / w.sum(axis=1)


def krige(xy_tr, y_tr, xy_te, **_):
    from pykrige.ok import OrdinaryKriging
    ok = OrdinaryKriging(xy_tr[:, 0], xy_tr[:, 1], y_tr, variogram_model="exponential",
                         enable_plotting=False, verbose=False)
    z, _ = ok.execute("points", xy_te[:, 0], xy_te[:, 1])
    return np.asarray(z)


def lur_model():
    return make_pipeline(StandardScaler(), LassoCV(cv=5, alphas=50, max_iter=20000))


def fit_lur(X, y, w=None):
    """LUR, optionally with sample weights (the sampling-bias experiments, notebook 07)."""
    m = lur_model()
    if w is None:
        return m.fit(X, y)
    w = np.asarray(w, float) / np.mean(w)
    return m.fit(X, y, standardscaler__sample_weight=w, lassocv__sample_weight=w)


def lur(X_tr, y_tr, X_te, w_tr=None, **_):
    return fit_lur(X_tr, y_tr, w_tr).predict(X_te)


def forest(X_tr, y_tr, X_te, seed=0, w_tr=None, **_):
    m = RandomForestRegressor(n_estimators=500, min_samples_leaf=3, max_features=0.5, random_state=seed)
    return m.fit(X_tr, y_tr, sample_weight=w_tr).predict(X_te)


def rk(X_tr, y_tr, X_te, xy_tr, xy_te, **_):
    m = lur_model().fit(X_tr, y_tr)
    res = y_tr - m.predict(X_tr)
    try:
        return m.predict(X_te) + krige(xy_tr, res, xy_te)
    except Exception:              # a variogram that will not fit on a small fold: LUR alone
        return m.predict(X_te)


def residual_variograms(sites, X, scheme, repeats=10):
    """Why regression kriging adds nothing: the variogram PyKrige fits to the LUR residuals in each
    training fold. A partial sill near zero (pure nugget), or a range shorter than the spacing between
    monitors, leaves kriging nothing to interpolate, so RK returns the LUR prediction."""
    from pykrige.ok import OrdinaryKriging
    xy = np.c_[sites.geometry.x, sites.geometry.y]
    y = sites.no2.values
    gen = folds_random(len(y), repeats) if scheme == "random" else folds_spatial(xy, repeats)
    d = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
    np.fill_diagonal(d, np.inf)
    spacing = np.median(d.min(axis=1))
    rows = []
    for r, tr, te in gen:
        m = lur_model().fit(X.iloc[tr], y[tr])
        res = y[tr] - m.predict(X.iloc[tr])
        ok = OrdinaryKriging(xy[tr, 0], xy[tr, 1], res, variogram_model="exponential",
                             enable_plotting=False, verbose=False)
        psill, rng, nugget = ok.variogram_model_parameters
        z, _ = ok.execute("points", xy[te, 0], xy[te, 1])
        rows.append({"repeat": r, "psill": psill, "range": rng, "nugget": nugget,
                     "structured": psill / (psill + nugget), "adj_sd": float(np.std(z))})
    out = pd.DataFrame(rows)
    out["no_structure"] = (out.structured < 0.05) | (out.range < spacing)
    out.attrs["spacing"] = spacing
    return out


METHODS = {"nearest": nearest, "idw": idw, "kriging": krige, "lur": lur, "forest": forest, "rk": rk}


# ------------------------------------------------------------------ cross-validation
def folds_random(n, repeats=10, k=5):
    for r in range(repeats):
        for tr, te in KFold(k, shuffle=True, random_state=r).split(np.arange(n)):
            yield r, tr, te


def folds_spatial(xy, repeats=10, k=8):
    for r in range(repeats):
        lab = KMeans(k, n_init=10, random_state=r).fit_predict(xy)
        for c in range(k):
            te = np.where(lab == c)[0]
            tr = np.where(lab != c)[0]
            yield r, tr, te


def cross_validate(sites, X, scheme, repeats=10):
    """Out-of-fold predictions for every method, for every repeat."""
    xy = np.c_[sites.geometry.x, sites.geometry.y]
    y = sites.no2.values
    gen = folds_random(len(y), repeats) if scheme == "random" else folds_spatial(xy, repeats)
    rows = []
    for r, tr, te in gen:
        kw = dict(xy_tr=xy[tr], y_tr=y[tr], xy_te=xy[te], X_tr=X.iloc[tr], X_te=X.iloc[te], seed=r)
        for name, f in METHODS.items():
            try:
                p = f(**kw)
            except Exception:
                p = np.full(len(te), np.nan)
            rows.append(pd.DataFrame({"repeat": r, "method": name, "site": te, "pred": p}))
    out = pd.concat(rows)
    out["obs"] = y[out.site]
    out["scheme"] = scheme
    return out


def scores(cv, by=None):
    def s(d):
        e = d.pred - d.obs
        return pd.Series({"RMSE": np.sqrt((e ** 2).mean()), "MAE": e.abs().mean(), "bias": e.mean(),
                          "R2": 1 - (e ** 2).sum() / ((d.obs - d.obs.mean()) ** 2).sum()})
    keys = ["scheme", "method"] + ([by] if by else [])
    # score each repeat, then average over repeats (and give the spread)
    per = cv.dropna(subset=["pred"]).groupby(keys + ["repeat"]).apply(s).reset_index()
    agg = per.groupby(keys)[["RMSE", "MAE", "bias", "R2"]].agg(["mean", "std"])
    return per, agg
