"""Week 3: land-use-regression features as rasters on the LAEI 20 m grid.

    python -m no2h.features

Every feature is a 20 m raster aligned with the LAEI grid, so the same code gives the
features at the monitoring sites (to train) and everywhere else (to map a prediction).

Traffic (LAEI 2022 major-road links, annual average daily flow by vehicle type):
  traffic_{r}  vehicle-metres per day on major roads within r metres (r = 50, 100, 250, 500),
               i.e. sum of AADF x road length inside the disc
  hgv_{r}      the same for heavy goods vehicles; bus_{r} for buses and coaches
  dist_major   distance to the nearest link carrying >= 10,000 vehicles a day (m)
  minor_vkm    vehicle-km per km2 per day on minor roads (LAEI 1 km cells)
Built-up:
  addr_{r}     address points (OS Open UPRN) within r metres (r = 100, 500)
Position (London-wide gradients a buffer cannot see):
  dist_centre  distance to Charing Cross (m); dist_heathrow  distance to Heathrow (m)

Deliberately NOT a feature: the LAEI concentration itself. The models are compared with LAEI,
so feeding it in would be leakage. (LAEI's traffic inputs are used; that is stated in the report.)
"""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt
from scipy.signal import fftconvolve

from .paths import ADDRESSES, LAEI_NO2, PROC, RAW

FEATURES = PROC / "features_20m.npz"
ROADS = RAW / "laei2022" / "LAEI2022-major-roads-flows-and-speeds.gpkg"
MINOR = RAW / "laei2022" / "LAEI2022-minor-roads-flows-and-speeds.gpkg"
CHARING_CROSS = (530034, 180381)
HEATHROW = (507600, 176000)
RADII_TRAFFIC = (50, 100, 250, 500)
RADII_ADDR = (100, 500)


def disc(radius, cell):
    k = int(radius // cell)
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return ((xx * cell) ** 2 + (yy * cell) ** 2 <= radius ** 2).astype("float32")


def disc_sum(a, radius, cell):
    return np.maximum(fftconvolve(a, disc(radius, cell), mode="same"), 0).astype("float32")


def line_load(roads, weight, shape, T, step=5.0):
    """Sum of weight x length per cell: points every `step` m along each link, each carrying
    weight x step."""
    out = np.zeros(shape, dtype="float64")
    for geom, w in zip(roads.geometry, weight):
        if not w or geom is None:
            continue
        for line in getattr(geom, "geoms", [geom]):
            n = max(int(line.length // step), 1)
            d = (np.arange(n) + 0.5) * line.length / n
            xy = np.array([line.interpolate(v).coords[0] for v in d])
            col = ((xy[:, 0] - T.c) / T.a).astype(int)
            row = ((xy[:, 1] - T.f) / T.e).astype(int)
            ok = (row >= 0) & (row < shape[0]) & (col >= 0) & (col < shape[1])
            np.add.at(out, (row[ok], col[ok]), w * line.length / n)
    return out.astype("float32")


def build():
    with rasterio.open(LAEI_NO2) as r:
        shape, T, cell = (r.height, r.width), r.transform, r.res[0]
    print(f"grid {shape[1]} x {shape[0]}, {cell:.0f} m")
    roads = gpd.read_file(ROADS).to_crs(27700)
    a = roads.filter(like="AADF.").fillna(0)
    total = a.sum(axis=1).values
    hgv = (a["AADF.hgvs.rigid"] + a["AADF.hgvs.articulated"]).values
    bus = (a["AADF.tfl.buses"] + a["AADF.non.tfl.buses"] + a["AADF.coaches"]).values
    print(f"{len(roads):,} major-road links; densifying")
    F = {}
    load_all = line_load(roads, total, shape, T)
    load_hgv = line_load(roads, hgv, shape, T)
    load_bus = line_load(roads, bus, shape, T)
    for r_ in RADII_TRAFFIC:
        F[f"traffic_{r_}"] = disc_sum(load_all, r_, cell)
        F[f"hgv_{r_}"] = disc_sum(load_hgv, r_, cell)
        F[f"bus_{r_}"] = disc_sum(load_bus, r_, cell)
    busy = rasterize(((g, 1) for g, t in zip(roads.geometry, total) if t >= 10_000),
                     out_shape=shape, transform=T, fill=0, dtype="uint8", all_touched=True)
    F["dist_major"] = (distance_transform_edt(busy == 0) * cell).astype("float32")

    minor = gpd.read_file(MINOR).to_crs(27700)
    vkm = minor.filter(like="vkm.").fillna(0).sum(axis=1) / minor["area.km2"]
    F["minor_vkm"] = rasterize(((g, v) for g, v in zip(minor.geometry, vkm)), out_shape=shape,
                               transform=T, fill=0, dtype="float32")

    pts = pd.read_parquet(ADDRESSES, columns=["x", "y"])
    col = ((pts.x.values - T.c) / T.a).astype(int)
    row = ((pts.y.values - T.f) / T.e).astype(int)
    ok = (row >= 0) & (row < shape[0]) & (col >= 0) & (col < shape[1])
    cnt = np.zeros(shape, dtype="float32")
    np.add.at(cnt, (row[ok], col[ok]), 1)
    for r_ in RADII_ADDR:
        F[f"addr_{r_}"] = disc_sum(cnt, r_, cell)

    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    X = T.c + (xx + 0.5) * T.a
    Y = T.f + (yy + 0.5) * T.e
    F["dist_centre"] = np.hypot(X - CHARING_CROSS[0], Y - CHARING_CROSS[1]).astype("float32")
    F["dist_heathrow"] = np.hypot(X - HEATHROW[0], Y - HEATHROW[1]).astype("float32")
    np.savez_compressed(FEATURES, transform=np.array(T)[:6], **F)
    print(f"wrote {FEATURES.name}: {len(F)} features")


def load():
    z = np.load(FEATURES)
    T = rasterio.Affine(*z["transform"])
    return {k: z[k] for k in z.files if k != "transform"}, T


def at(F, T, x, y):
    """Feature table at points (British National Grid metres)."""
    col = np.clip(((np.asarray(x) - T.c) / T.a).astype(int), 0, None)
    row = np.clip(((np.asarray(y) - T.f) / T.e).astype(int), 0, None)
    return pd.DataFrame({k: v[row, col] for k, v in F.items()})


if __name__ == "__main__":
    build()
