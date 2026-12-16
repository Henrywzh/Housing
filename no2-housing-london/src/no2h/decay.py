"""NO2 as a function of the distance from every road segment: a road-decay model fitted to monitors + tubes.

Why. The diffusion tubes are mostly fixed to lamp posts 1-2 m from a kerb; homes are set back. NO2 falls
fast in the first tens of metres from a road, so neither the tubes nor a buffer-sum LUR say directly what
a home 15 m back breathes. Here distance enters explicitly, segment by segment.

Roads, all of them:
  major   LAEI 2022 links (A, B, motorways and the busier unclassified roads), each with its annual average
          daily flow; points every 2.5 m, each carrying flow x 2.5 m (vehicle-metres a day). A second
          weight carries heavy vehicles (HGVs, buses, coaches) only.
  minor   OS Open Roads minor, local and local-access roads that LAEI does not cover (residential streets;
          private and service roads left out). LAEI gives minor-road traffic only per 1 km cell (vehicle-km a
          year), so each cell's daily total is spread evenly over its minor-road length (capped at the 99th
          percentile, for cells with almost no minor road); points every 5 m.

For a receptor (monitor, tube or home), H[c, b] = traffic of class c at distance band b (0-5, 5-10, ...,
200-300 m). The model is
    NO2 = a + background(x) + sum_c sum_b beta[c, b] * H[c, b]
with beta >= 0 and non-increasing in distance (a source never matters more further away): the decay curve is
estimated from the data, not assumed. background = the LUR's position and built-up features (log distance to
the centre and to Heathrow, addresses within 100 and 500 m, minor-road density), which carry the
London-wide gradient that a 300 m kernel cannot see.

The constraint is imposed by writing beta[c, b] = sum_{j >= b} delta[c, j], delta >= 0, and fitting by
bounded least squares (scipy lsq_linear). A one-parameter exponential, beta[c, b] = A_c exp(-d_b / lambda),
is fitted alongside to summarise the curve by a decay length.
"""
import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from scipy.optimize import lsq_linear
from scipy.spatial import cKDTree

from . import models, sampling
from .fetch import get
from .paths import BOROUGH, PROC, RAW

OPENROADS = RAW / "os" / "openroads" / "oproad_gb_shp.zip"
OPENROADS_URL = ("https://api.os.uk/downloads/v1/products/OpenRoads/downloads?area=GB&format="
                 "ESRI%C2%AE+Shapefile&redirect")
LAEI_MAJOR = RAW / "laei2022" / "LAEI2022-major-roads-flows-and-speeds.gpkg"
LAEI_MINOR = RAW / "laei2022" / "LAEI2022-minor-roads-flows-and-speeds.gpkg"
POINTS = PROC / "road_points.parquet"
HOMES_H = PROC / "decay_hist_homes.npy"
EDGES = np.array([0, 5, 10, 15, 20, 30, 40, 60, 80, 100, 150, 200, 300], float)
MID = np.r_[2.5, 7.5, 12.5, 17.5, 25, 35, 50, 70, 90, 125, 175, 250]
R = EDGES[-1]
CLASSES = ["all", "heavy", "minor"]
BACKGROUND = ["dist_centre", "dist_heathrow", "addr_100", "addr_500", "minor_vkm"]
UNIT = 1e5                      # vehicle-metres a day per unit of H
MINOR_FUNCTIONS = ["Minor Road", "Local Road", "Local Access Road"]   # not private or service roads
COVERED_M = 12                  # an OS link within this of a LAEI link is the same road


def _points(geoms, step):
    """Points every `step` m along each geometry; returns (x, y, owner index)."""
    xs, ys, own = [], [], []
    for i, g in enumerate(geoms):
        for line in getattr(g, "geoms", [g]):
            n = max(int(round(line.length / step)), 1)
            d = (np.arange(n) + 0.5) * line.length / n
            pts = shapely.get_coordinates(shapely.line_interpolate_point(line, d))
            xs.append(pts[:, 0]); ys.append(pts[:, 1]); own.append(np.full(n, i))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(own)


def build_points():
    area = gpd.read_file(BOROUGH).to_crs(27700).union_all().buffer(R + 100)
    # major: LAEI links with flows
    mj = gpd.read_file(LAEI_MAJOR).to_crs(27700)
    mj = mj[mj.intersects(area)].reset_index(drop=True)
    aadf = mj.filter(like="AADF.").fillna(0)
    heavy = aadf[["AADF.hgvs.rigid", "AADF.hgvs.articulated", "AADF.tfl.buses", "AADF.non.tfl.buses",
                  "AADF.coaches"]].sum(axis=1).values
    total = aadf.sum(axis=1).values
    x, y, o = _points(mj.geometry, 2.5)
    step = np.array([g.length for g in mj.geometry])[o] / np.bincount(o, minlength=len(mj))[o]
    P1 = pd.DataFrame({"x": x, "y": y, "all": total[o] * step / UNIT, "heavy": heavy[o] * step / UNIT, "minor": 0.0})
    # minor: OS Open Roads not covered by LAEI
    get(OPENROADS_URL, dest=OPENROADS, timeout=3600)
    xmin, ymin, xmax, ymax = area.bounds
    os_ = pd.concat([gpd.read_file(f"zip://{OPENROADS}!data/{t}_RoadLink.shp", bbox=(xmin, ymin, xmax, ymax))
                     for t in ("TQ", "TL")], ignore_index=True)
    os_ = os_[os_.intersects(area) & os_.function.isin(MINOR_FUNCTIONS)].reset_index(drop=True)
    mid = os_.geometry.interpolate(0.5, normalized=True)
    _, dist = mj.sindex.nearest(mid, return_distance=True, return_all=False)
    near = np.full(len(os_), np.inf)
    near[_[0]] = dist
    os_ = os_[near > COVERED_M].reset_index(drop=True)
    x, y, o = _points(os_.geometry, 5.0)
    seg = np.array([g.length for g in os_.geometry])[o] / np.bincount(o, minlength=len(os_))[o]
    # spread LAEI minor-road vehicle-km over the minor-road length in each 1 km cell
    mn = gpd.read_file(LAEI_MINOR, ignore_geometry=True)
    vkm = mn.filter(like="vkm.").fillna(0).sum(axis=1).values / 365      # LAEI minor-road vkm are annual
    key = lambda e, n: (np.floor(e / 1000).astype(int) * 10000 + np.floor(n / 1000).astype(int))
    cell_vkm = pd.Series(vkm, index=key(mn.easting.values, mn.northing.values)).groupby(level=0).sum()
    k = key(x, y)
    length_km = pd.Series(seg / 1000).groupby(k).sum()
    flow = (cell_vkm.reindex(k).values / length_km.reindex(k).values)    # vehicles a day per minor link
    flow = np.nan_to_num(flow)
    flow = np.minimum(flow, np.quantile(flow[flow > 0], 0.99))          # cells with almost no OS minor length
    P2 = pd.DataFrame({"x": x, "y": y, "all": 0.0, "heavy": 0.0, "minor": flow * seg / UNIT})
    P = pd.concat([P1, P2], ignore_index=True).astype("float32")
    P.to_parquet(POINTS)
    info = {"major_km": float(mj.length.sum() / 1e3), "minor_km": float(os_.length.sum() / 1e3),
            "points": len(P), "minor_flow_median": float(np.median(flow[flow > 0]))}
    return P, info


def points():
    return pd.read_parquet(POINTS) if POINTS.exists() else build_points()[0]


def histograms(x, y, P=None, chunk=4000):
    """H[i, c, b]: traffic of class c within distance band b of receptor i (units of 1e5 vehicle-m/day)."""
    P = points() if P is None else P
    tree = _tree(P)
    W = P[CLASSES].to_numpy(float)
    nb = len(EDGES) - 1
    H = np.zeros((len(x), len(CLASSES), nb))
    near = np.full(len(x), np.inf)
    for i0 in range(0, len(x), chunk):
        xy = np.c_[x[i0:i0 + chunk], y[i0:i0 + chunk]]
        M = cKDTree(xy).sparse_distance_matrix(tree, R, output_type="coo_matrix")
        b = np.clip(np.searchsorted(EDGES, M.data, side="right") - 1, 0, nb - 1)
        key = M.row * nb + b
        for c in range(len(CLASSES)):
            H[i0:i0 + len(xy), c] = np.bincount(key, weights=W[M.col, c], minlength=len(xy) * nb).reshape(-1, nb)
        dn = pd.Series(M.data).groupby(M.row).min()
        near[i0 + dn.index.values] = dn.values
    return H, near


# ------------------------------------------------------------------------------------------------ model
def _background(X):
    return X[BACKGROUND].to_numpy(float)


class Decay:
    """Monotone non-parametric decay (default) or exponential with a given decay length."""

    def __init__(self, lam=None):
        self.lam = lam

    def _design(self, H, B):
        n = len(H)
        if self.lam is None:
            Z = np.cumsum(H, axis=2).reshape(n, -1)          # delta parametrisation: cumulative bands
        else:
            Z = (H * np.exp(-MID / self.lam)).sum(axis=2)     # one amplitude per class
        Bs = (B - self.mu) / self.sd
        return np.c_[np.ones(n), Bs, Z]

    def fit(self, H, B, y):
        self.mu, self.sd = B.mean(0), B.std(0)
        A = self._design(H, B)
        nb = 1 + B.shape[1]
        lo = np.r_[np.full(nb, -np.inf), np.zeros(A.shape[1] - nb)]
        self.coef = lsq_linear(A, y, bounds=(lo, np.full(A.shape[1], np.inf))).x
        self.nb = nb
        return self

    def predict(self, H, B):
        return self._design(H, B) @ self.coef

    def road_part(self, H):
        """The roads' contribution alone (µg/m³)."""
        n = len(H)
        Z = np.cumsum(H, axis=2).reshape(n, -1) if self.lam is None else (H * np.exp(-MID / self.lam)).sum(axis=2)
        return Z @ self.coef[self.nb:]

    def curve(self):
        """beta[c, b]: µg/m³ per 1e5 vehicle-m/day at each distance band."""
        d = self.coef[self.nb:]
        if self.lam is None:
            D = d.reshape(len(CLASSES), -1)
            return pd.DataFrame(np.flip(np.cumsum(np.flip(D, 1), 1), 1).T, index=MID, columns=CLASSES)
        return pd.DataFrame(np.outer(np.exp(-MID / self.lam), d), index=MID, columns=CLASSES)


def receptors(D):
    """Histograms at monitors, tubes and homes (homes cached: the slow part)."""
    s, t, h = D["sites"], D["tubes"], D["homes"]
    Hs, ns = histograms(s.geometry.x.values, s.geometry.y.values)
    Ht, nt = histograms(t.x.values, t.y.values)
    if HOMES_H.exists():
        z = np.load(HOMES_H, allow_pickle=True).item()
        Hh, nh = z["H"], z["near"]
    else:
        Hh, nh = histograms(h.x.values, h.y.values)
        np.save(HOMES_H, {"H": Hh, "near": nh})
    return {"Hs": Hs, "Ht": Ht, "Hh": Hh, "near_s": ns, "near_t": nt, "near_h": nh}


def training(D, R_):
    s, t = D["sites"], D["tubes"]
    H = np.r_[R_["Hs"], R_["Ht"]]
    B = np.r_[_background(D["Xs"]), _background(D["Xt"])]
    y = np.r_[s.no2.values, t.no2.values]
    xy = np.r_[np.c_[s.geometry.x, s.geometry.y], np.c_[t.x, t.y]]
    is_tube = np.r_[np.zeros(len(s), bool), np.ones(len(t), bool)]
    X = pd.concat([D["Xs"], D["Xt"]], ignore_index=True)
    return H, B, y, xy, is_tube, X


def cv(D, R_, k=20, repeats=3, lams=(None,)):
    """Spatial CV on monitors + tubes (as sampling.tube_cv): decay model(s) and the 18-feature LUR, same folds."""
    H, B, y, xy, is_tube, X = training(D, R_)
    names = ["LUR (monitors + tubes)"] + [("decay, monotone" if l is None else f"decay, exp {l:g} m") for l in lams]
    pred = {n: np.full((repeats, len(y)), np.nan) for n in names}
    for r, tr, te in models.folds_spatial(xy, repeats, k):
        pred[names[0]][r, te] = models.fit_lur(X.iloc[tr], y[tr]).predict(X.iloc[te])
        for n, l in zip(names[1:], lams):
            pred[n][r, te] = Decay(l).fit(H[tr], B[tr], y[tr]).predict(H[te], B[te])
    rows = []
    for n in names:
        p = np.nanmean(pred[n], axis=0)
        sc = sampling.tube_scores(p[is_tube], D["tubes"])
        e = p[~is_tube] - y[~is_tube]
        rows.append({"model": n, "monitor_rmse": float(np.sqrt(np.mean(e ** 2))), **sc})
    return pd.DataFrame(rows).set_index("model"), pred


def best_lambda(D, R_, grid=(5, 10, 15, 20, 30, 40, 60, 80, 120, 200), k=20, repeats=1):
    """Decay length of the exponential form, chosen by spatial CV."""
    H, B, y, xy, is_tube, X = training(D, R_)
    out = {}
    for l in grid:
        p = np.full(len(y), np.nan)
        for r, tr, te in models.folds_spatial(xy, repeats, k):
            p[te] = Decay(l).fit(H[tr], B[tr], y[tr]).predict(H[te], B[te])
        out[l] = float(np.sqrt(np.mean((p - y) ** 2)))
    return pd.Series(out, name="cv_rmse")


_TREE = {}


def _tree(P):
    """KD-tree of the road points, kept for the last points table (held, so its id cannot be reused)."""
    k = id(P)
    if k not in _TREE:
        _TREE.clear()
        _TREE[k] = (P, cKDTree(np.c_[P.x, P.y]))
    return _TREE[k][1]


def road_profile(m, aadt=20_000, heavy_share=0.05, xs=(2, 5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200)):
    """Increment (µg/m³) at perpendicular distance x from a straight road with the given flow."""
    s = np.arange(-R - 50, R + 50, 2.5) + 1.25
    P = pd.DataFrame({"x": np.zeros_like(s), "y": s, "all": aadt * 2.5 / UNIT,
                      "heavy": aadt * heavy_share * 2.5 / UNIT, "minor": 0.0})
    H, _ = histograms(np.array(xs, float), np.zeros(len(xs)), P)
    return pd.Series(m.road_part(H), index=list(xs))


def predict_addresses(m, chunk=250_000):
    """The model at every address point (household weights as in week 2), and the nearest road."""
    from . import features
    from .paths import EXPOSURE
    F, T = features.load()
    p = pd.read_parquet(EXPOSURE, columns=["x", "y", "w", "LSOA21CD", "s20"])
    P = points()
    out, near = np.empty(len(p)), np.empty(len(p))
    for i0 in range(0, len(p), chunk):
        q = p.iloc[i0:i0 + chunk]
        H, nr = histograms(q.x.values, q.y.values, P)
        B = _background(models.design(features.at(F, T, q.x.values, q.y.values)))
        out[i0:i0 + len(q)], near[i0:i0 + len(q)] = m.predict(H, B), nr
    p["no2_decay"], p["near_road"] = out, near
    return p
