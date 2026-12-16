"""Week 2: NO2 for every London address point at four spatial scales.

    python -m no2h.exposure

1. s20   the LAEI 2022 value in the 20 m cell holding the address;
2. s250  the mean over a 250 m-radius disc around it (a few minutes' walk), from one
         convolution of the whole grid with a disc kernel;
3. lsoa  the mean over the address's LSOA (about 1,500 people), area-weighted, i.e. every
         20 m cell in the polygon counts once, which is what an area-level study uses;
4. msoa  the same over its MSOA (about 7,500 people).

The LSOA and MSOA tables also carry the residence-weighted mean (the household-weighted mean
of s20 over the area's address points) and the spread of s20 inside each area: the gap
between where people live and the area's average is what scale changes.

Cells above POINT_SOURCE (tunnel portals, stacks: a few dozen cells over 150 ug/m3 where
nobody lives) are dropped before any averaging.
"""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import rasterize
from scipy.signal import fftconvolve

from .paths import ADDRESSES, EXPOSURE, LAEI_NO2, LSOA, LSOA_NO2, MSOA, MSOA_NO2

POINT_SOURCE = 150.0
RADIUS = 250.0


def grid():
    with rasterio.open(LAEI_NO2) as r:
        a = r.read(1).astype("float64")
        bad = (a == r.nodata) | (a <= 0)
        n_point = int(((a > POINT_SOURCE) & ~bad).sum())
        a[bad | (a > POINT_SOURCE)] = np.nan
        return a, r.transform, n_point


def disc_mean(a, cell, radius=RADIUS):
    """Mean of the valid cells within `radius` metres of each cell."""
    k = int(radius // cell)
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    disc = ((xx * cell) ** 2 + (yy * cell) ** 2 <= radius ** 2).astype("float64")
    valid = ~np.isnan(a)
    num = fftconvolve(np.where(valid, a, 0.0), disc, mode="same")
    den = fftconvolve(valid.astype("float64"), disc, mode="same")
    out = np.where(den > 0.5, num / np.maximum(den, 1e-9), np.nan)
    out[~valid] = np.nan
    return out


def zonal_mean(a, transform, polys, key):
    """Area-weighted mean of the grid over each polygon (every cell whose centre falls in it)."""
    idx = rasterize(((g, i + 1) for i, g in enumerate(polys.geometry)), out_shape=a.shape,
                    transform=transform, fill=0, dtype="int32")
    ok = (idx > 0) & ~np.isnan(a)
    s = np.bincount(idx[ok], weights=a[ok], minlength=len(polys) + 1)
    n = np.bincount(idx[ok], minlength=len(polys) + 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = s / n
    return pd.Series(m[1:], index=polys[key].values, name="area_mean")


def sample(a, transform, x, y):
    col = np.floor((x - transform.c) / transform.a).astype(int)
    row = np.floor((y - transform.f) / transform.e).astype(int)
    ok = (row >= 0) & (row < a.shape[0]) & (col >= 0) & (col < a.shape[1])
    out = np.full(len(x), np.nan)
    out[ok] = a[row[ok], col[ok]]
    return out


def wquant(v, w, qs):
    o = np.argsort(v)
    v, w = v[o], w[o]
    c = np.cumsum(w) / w.sum()
    return [v[np.searchsorted(c, q)] for q in qs]


def area_table(pts, key, area_mean):
    g = pts.dropna(subset=["s20"]).groupby(key)
    t = pd.DataFrame({
        "area_mean": area_mean,
        "res_mean": g.apply(lambda d: np.average(d.s20, weights=d.w) if d.w.sum() > 0 else np.nan),
        "res_mean_250": g.apply(lambda d: np.average(d.s250, weights=d.w) if d.w.sum() > 0 else np.nan),
        "households": g.w.sum(),
        "points": g.size(),
    })
    q = g.apply(lambda d: pd.Series(wquant(d.s20.values, d.w.values, [0.1, 0.9]) if d.w.sum() > 0
                                    else [np.nan, np.nan], index=["res_p10", "res_p90"]))
    return t.join(q)


def run():
    a, T, n_point = grid()
    print(f"grid {a.shape[1]} x {a.shape[0]} cells of {T.a:.0f} m; {n_point} point-source cells dropped")
    a250 = disc_mean(a, T.a)
    pts = pd.read_parquet(ADDRESSES)
    x, y = pts.x.values.astype(float), pts.y.values.astype(float)
    pts["s20"] = sample(a, T, x, y)
    pts["s250"] = sample(a250, T, x, y)
    print(f"{len(pts):,} address points; {pts.s20.isna().sum():,} outside the grid or on a dropped cell")

    lsoa, msoa = gpd.read_file(LSOA), gpd.read_file(MSOA)
    lt = area_table(pts, "LSOA21CD", zonal_mean(a, T, lsoa, "LSOA21CD"))
    mt = area_table(pts, "MSOA21CD", zonal_mean(a, T, msoa, "MSOA21CD"))
    lt.index.name, mt.index.name = "LSOA21CD", "MSOA21CD"
    pts["lsoa"] = pts.LSOA21CD.map(lt.area_mean)
    pts["msoa"] = pts.MSOA21CD.map(mt.area_mean)
    pts.to_parquet(EXPOSURE, index=False)
    lt.to_csv(LSOA_NO2)
    mt.to_csv(MSOA_NO2)
    print(f"wrote {EXPOSURE.name}, {LSOA_NO2.name} ({len(lt):,}), {MSOA_NO2.name} ({len(mt):,})")


if __name__ == "__main__":
    run()
