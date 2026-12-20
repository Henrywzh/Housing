"""Does police.uk's location anonymisation move crime hotspots? A Monte Carlo on the snap points.

police.uk does not publish where a crime happened. Each record is moved to the nearest point on a
master list of anonymous map points (the middle of a street, a park, a station, a shopping centre),
and a point must cover at least eight postal addresses or none at all. Everything built on the
published coordinates -- hotspot maps, "x% of places hold half of the crime" -- is built on the
snap points, not on the places crimes happened.

The true locations are unknowable, so this module asks how far the conclusions could move under
locations that are consistent with the published data:

  * every address (OS Open UPRN) is assigned to its nearest snap point: that point's catchment;
  * each crime at a snap point is put back at a random address in the catchment;
  * points with no address in their catchment (parks, stations) keep their crimes where they are;
  * repeat; recompute the hotspots and the concentration each time; compare with the snapped map.

That is the inverse of the nearest-point rule police.uk applies, under the simplest assumption
(every address in a catchment equally likely). It is an upper bound on how much a crime can move,
because crimes in the street itself (robbery, street violence) really were near the street's
centre. Points that never had a crime in the 36 months are not in the data, so their addresses fall
to the next point: catchments are slightly too large.

Source: data.police.uk street-level crime, Metropolitan Police and City of London Police,
August 2023 to July 2026 (the bulk archive, https://data.police.uk/data/archive/).
"""
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy import ndimage
from scipy.spatial import cKDTree

from .paths import ADDRESSES, LSOA, RAW

STREET = RAW / "crime" / "street"
X0, Y0, X1, Y1 = 503000, 155000, 563000, 201000      # Greater London bounding box, BNG metres
TYPES = {"all": None, "burglary": "Burglary", "violence": "Violence and sexual offences",
         "robbery": "Robbery", "vehicle": "Vehicle crime", "shoplifting": "Shoplifting",
         "asb": "Anti-social behaviour"}


def load(months=None):
    """Street-level records in London: month, type, snap point id, x, y (BNG)."""
    import geopandas as gpd
    london = set(gpd.read_file(LSOA, ignore_geometry=True).LSOA21CD)
    parts = []
    for f in sorted(STREET.glob("*-street.csv")):
        m = f.name[:7]
        if months is not None and m not in months:
            continue
        d = pd.read_csv(f, usecols=["Month", "Longitude", "Latitude", "LSOA code", "Crime type"])
        parts.append(d[d["LSOA code"].isin(london) & d.Longitude.notna()])
    d = pd.concat(parts, ignore_index=True)
    tr = Transformer.from_crs(4326, 27700, always_xy=True)
    x, y = tr.transform(d.Longitude.values, d.Latitude.values)
    d = pd.DataFrame({"month": d.Month.values, "type": d["Crime type"].values, "x": np.round(x, 1), "y": np.round(y, 1)})
    d["pt"] = d.groupby(["x", "y"], sort=False).ngroup().values
    return d


def points(d):
    """One row per snap point: x, y."""
    return d.groupby("pt")[["x", "y"]].first().sort_index()


def catchments(P, max_d=None):
    """Assign every London address to its nearest snap point. Returns (order, start, size, ax, ay):
    the addresses of point p are ax[order[start[p]:start[p]+size[p]]]."""
    a = pd.read_parquet(ADDRESSES, columns=["x", "y"]).drop_duplicates()
    ax, ay = a.x.values, a.y.values
    dist, nn = cKDTree(np.c_[P.x.values, P.y.values]).query(np.c_[ax, ay])
    if max_d is not None:
        nn = np.where(dist <= max_d, nn, -1)
    keep = nn >= 0
    ax, ay, nn = ax[keep], ay[keep], nn[keep]
    order = np.argsort(nn, kind="stable")
    size = np.bincount(nn, minlength=len(P))
    start = np.r_[0, np.cumsum(size)[:-1]]
    return order, start, size, ax, ay


def relocate(n, P, cat, rng):
    """n[p] crimes at each snap point p -> coordinates after putting each at a random address in p's catchment."""
    order, start, size, ax, ay = cat
    has = (size > 0) & (n > 0)
    p = np.repeat(np.flatnonzero(has), n[has])
    k = start[p] + (rng.random(len(p)) * size[p]).astype(np.int64)
    x, y = ax[order[k]], ay[order[k]]
    stay = (size == 0) & (n > 0)
    ps = np.flatnonzero(stay)
    return (np.r_[x, np.repeat(P.x.values[ps], n[ps])], np.r_[y, np.repeat(P.y.values[ps], n[ps])])


def snapped(n, P):
    return np.repeat(P.x.values, n), np.repeat(P.y.values, n)


# ---------------------------------------------------------------- grids and hotspots
def grid(x, y, cell):
    nx, ny = int(np.ceil((X1 - X0) / cell)), int(np.ceil((Y1 - Y0) / cell))
    i = np.clip(((x - X0) // cell).astype(int), 0, nx - 1)
    j = np.clip(((y - Y0) // cell).astype(int), 0, ny - 1)
    return np.bincount(j * nx + i, minlength=nx * ny).reshape(ny, nx).astype(float)


def mask(cell):
    """Cells with at least one address: the study area (no hotspots in the Thames or Richmond Park)."""
    a = pd.read_parquet(ADDRESSES, columns=["x", "y"])
    return grid(a.x.values, a.y.values, cell) > 0


def kde_hot(G, M, cell, bw, top=0.01):
    """Gaussian kernel density on the grid (bandwidth bw metres); hotspot = top share of study-area cells."""
    K = ndimage.gaussian_filter(G, sigma=bw / cell, mode="constant")
    thr = np.quantile(K[M], 1 - top)
    return (K >= thr) & M


def gi_star(G, M, z=3.09):
    """Getis-Ord Gi* with a 3x3 binary window including the cell itself; hotspot = Gi* above z."""
    x = np.where(M, G, 0.0)
    n = M.sum()
    xbar = x[M].mean()
    S = np.sqrt((x[M] ** 2).mean() - xbar ** 2)
    W = ndimage.convolve(M.astype(float), np.ones((3, 3)), mode="constant")
    sw = ndimage.convolve(x, np.ones((3, 3)), mode="constant")
    den = S * np.sqrt((n * W - W ** 2) / (n - 1))
    g = np.where(M & (den > 0), (sw - xbar * W) / np.where(den > 0, den, 1), 0)
    return (g > z) & M


def jaccard(a, b):
    u = (a | b).sum()
    return (a & b).sum() / u if u else np.nan


def concentration(G, M, share=0.5):
    """Share of study-area cells that together hold `share` of the crime (fewest cells first)."""
    v = np.sort(G[M])[::-1]
    c = np.cumsum(v)
    if c[-1] == 0:
        return np.nan
    return (np.searchsorted(c, share * c[-1]) + 1) / M.sum()
