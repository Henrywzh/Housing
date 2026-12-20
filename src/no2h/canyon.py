"""Wind direction x street canyons on monthly diffusion-tube data: the pre-registered test.

The design, sample, variables, model and decision rules are fixed in prereg/13_wind_canyon.md,
committed before this module was run. In short: for roadside tubes, does a month with more hours
downwind of the road raise NO2 on open roads and lower it in street canyons (the leeward-side
vortex), holding the tube and the month fixed?

Pieces:
  tubes_monthly(year)  GLA diffusion-tube workbook -> one row per tube point and month (raw values)
  road_geometry(pts)   nearest LAEI major link: distance, flow, azimuth road -> tube, road bearing
  wind()               ERA5 hourly 10 m wind at central London, 2021-2024 (Open-Meteo archive)
  lidar(x, y)          Environment Agency 1 m DSM and DTM around a point (WCS), cached
  buildings(pts)       OSM building footprints within 60 m of the points (Geofabrik extract)
  height_width(...)    the H/W of the street at each tube, from transects
  panel(...)           tube x month rows with D (share of hours downwind)
  fit(...)             two-way fixed effects OLS by alternating projections
  boot(...)            block bootstrap over spatial clusters of tubes
"""
import json
import re
import time

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
import shapely
from shapely.geometry import LineString, Point

from .paths import CRS, PROC, RAW, SITES

YEARS = (2021, 2022, 2023, 2024)
TUBE_URL = {
    2021: "e9c21fe2-9b0b-4765-8877-8e019a40b0b9/Diffusion%20tube%20data%202021.xlsx",
    2022: "65a231b1-9179-42dd-b435-9ea879172815/London%20-%20Diffusion%20Tube%20Data%20-%202022.xlsx",
    2023: "699d46dd-bce4-4d06-a8cc-ee1880862008/DT_data_2023%20(4).xlsx",
    2024: "q5g/DT%20Data%202024%20-%20Updated.xlsx",
}
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
LAEI_MAJOR = RAW / "laei2022" / "LAEI2022-major-roads-flows-and-speeds.gpkg"
WIND = RAW / "wind" / "era5_london_2021_2024.json"
LIDAR = RAW / "lidar"
PBF = RAW / "osm" / "greater-london.osm.pbf"
PBF_URL = "https://download.geofabrik.de/europe/united-kingdom/england/greater-london-latest.osm.pbf"
BLDG = PROC / "osm_buildings_tubes.gpkg"
CANYON = PROC / "canyon_tubes.csv"
WCS = {"dsm": ("lidar-composite-digital-surface-model-first-return-dsm-1m",
               "df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb__Lidar_Composite_Elevation_FZ_DSM_1m"),
       "dtm": ("lidar-composite-digital-terrain-model-dtm-1m",
               "13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m")}
HALF = 60          # LiDAR window half-width, m
COLOC_M = 50.0


# ---------------------------------------------------------------- tubes
def _col(cols, *pat):
    for c in cols:
        if all(re.search(p, c, re.I) for p in pat):
            return c
    return None


def _num(v):
    try:
        x = float(str(v).replace("*", "").strip())
        return x if x > 0 else np.nan
    except ValueError:
        return np.nan


def tubes_monthly(year):
    """One row per tube point and month: raw monthly NO2 (ug/m3), as the boroughs report it."""
    from .fetch import get
    f = RAW / "tubes" / f"tubes_{year}.xlsx"
    get("https://data.london.gov.uk/download/e66gp/" + TUBE_URL[year], dest=f)
    x = pd.ExcelFile(f)
    rows = []
    for sh in x.sheet_names:
        d = pd.read_excel(x, sh, header=0)
        d.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in d.columns]
        cx, cy = _col(d.columns, r"^X \(m\)"), _col(d.columns, r"^Y \(m\)")
        if cx is None or cy is None:
            continue
        mcols = []
        for m in MONTHS:
            c = next((c for c in d.columns if c.lower().startswith(m)), None)
            mcols.append(c)
        if any(c is None for c in mcols):
            continue
        base = pd.DataFrame({"x": d[cx].map(_num), "y": d[cy].map(_num),
                             "type_raw": d[_col(d.columns, "Site Type")].astype(str)})
        for k, c in enumerate(mcols, 1):
            rows.append(base.assign(month=k, no2=d[c].map(_num)))
    t = pd.concat(rows, ignore_index=True)
    t = t[t.no2.notna() & t.x.between(500000, 565000) & t.y.between(150000, 205000)]
    t["x"], t["y"] = t.x.round(0), t.y.round(0)
    t = t.groupby(["x", "y", "month"], as_index=False).agg(no2=("no2", "mean"), type_raw=("type_raw", "first"))
    t["year"] = year
    # drop co-location studies at the automatic monitors
    s = gpd.read_file(SITES)
    s = s[s.kept] if "kept" in s else s
    pts = t[["x", "y"]].drop_duplicates()
    dm = np.hypot(pts.x.values[:, None] - s.geometry.x.values[None], pts.y.values[:, None] - s.geometry.y.values[None]).min(1)
    keep = pts[dm > COLOC_M]
    t = t.merge(keep, on=["x", "y"])
    n = t.groupby(["x", "y"]).month.transform("size")
    return t[n >= 6].reset_index(drop=True)


# ---------------------------------------------------------------- roads
def road_geometry(pts):
    """pts: DataFrame with x, y. Adds link, d_road, flow, az (road -> tube, deg from north), qx, qy, bearing."""
    mj = gpd.read_file(LAEI_MAJOR).to_crs(CRS)
    mj["flow"] = mj.filter(like="AADF.").fillna(0).sum(axis=1)
    P = gpd.GeoSeries(gpd.points_from_xy(pts.x, pts.y), crs=CRS)
    idx, dist = mj.sindex.nearest(P, return_distance=True, return_all=False)
    out = pts.copy()
    out["link"], out["d_road"] = idx[1], dist
    out["flow"] = mj.flow.values[out.link]
    az, qx, qy, br = [], [], [], []
    for p, g in zip(P, mj.geometry.values[out.link]):
        s = g.project(p)
        q = g.interpolate(s)
        a, b = g.interpolate(max(s - 5, 0)), g.interpolate(min(s + 5, g.length))
        az.append(np.degrees(np.arctan2(p.x - q.x, p.y - q.y)) % 360)
        br.append(np.degrees(np.arctan2(b.x - a.x, b.y - a.y)) % 180)
        qx.append(q.x); qy.append(q.y)
    out["az"], out["qx"], out["qy"], out["bearing"] = az, qx, qy, br
    return out


# ---------------------------------------------------------------- wind
def wind():
    """Hourly ERA5 10 m wind at central London, 2021-2024: time, speed (m/s), direction it blows FROM (deg)."""
    if not WIND.exists():
        WIND.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=120, params={
            "latitude": 51.5074, "longitude": -0.1278, "start_date": "2021-01-01", "end_date": "2024-12-31",
            "hourly": "wind_speed_10m,wind_direction_10m", "wind_speed_unit": "ms", "timezone": "UTC"})
        r.raise_for_status()
        WIND.write_text(json.dumps(r.json()["hourly"]))
    h = json.loads(WIND.read_text())
    w = pd.DataFrame({"time": pd.to_datetime(h["time"]), "u": h["wind_speed_10m"], "from": h["wind_direction_10m"]}).dropna()
    w["to"] = (w["from"] + 180) % 360
    w["year"], w["month"] = w.time.dt.year, w.time.dt.month
    return w


def downwind(az, w):
    """Per tube (az) and year-month: D = share of hours (U >= 0.5) with the wind blowing from the road
    towards the tube; Dw = mean of max(cos, 0) / max(U, 0.5) (line-source scaling, R1)."""
    w = w[w.u >= 0.5]
    out = []
    for (y, m), g in w.groupby(["year", "month"]):
        c = np.cos(np.radians(np.asarray(az)[:, None] - g.to.values[None]))
        out.append(pd.DataFrame({"i": np.arange(len(az)), "year": y, "month": m, "D": (c > 0).mean(1),
                                 "Dw": (np.maximum(c, 0) / np.maximum(g.u.values, 0.5)[None]).mean(1)}))
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------- LiDAR
def _wcs(kind, x, y, half=HALF, name=None):
    LIDAR.mkdir(parents=True, exist_ok=True)
    f = LIDAR / (name or f"{kind}_{int(x)}_{int(y)}.tif")
    if f.exists() and f.stat().st_size > 1000:
        return f
    svc, cov = WCS[kind]
    url = (f"https://environment.data.gov.uk/spatialdata/{svc}/wcs?service=WCS&version=2.0.1&request=GetCoverage"
           f"&CoverageId={cov}&format=image/tiff&subset=E({int(x - half)},{int(x + half)})&subset=N({int(y - half)},{int(y + half)})")
    # The service rate-limits (HTTP 429) without saying how hard: one request at a time, backing off when told to.
    wait = 5
    for _ in range(8):
        try:
            r = requests.get(url, timeout=90)
            if r.ok and r.content[:2] in (b"II", b"MM"):
                f.write_bytes(r.content)
                time.sleep(0.3)
                return f
            if r.status_code != 429:
                return None
        except requests.RequestException:
            pass
        time.sleep(wait)
        wait = min(wait * 2, 120)
    return None


def lidar_all(pts):
    """Fetch DSM and DTM windows centred on each (qx, qy), rounded to 1 m, one at a time. Returns the number fetched."""
    jobs = [(k, round(x), round(y)) for x, y in zip(pts.qx, pts.qy) for k in ("dsm", "dtm")]
    return sum(_wcs(*a) is not None for a in jobs)


def lidar_tiles(pts, T=1000):
    """Fewer requests: fetch 1 km tiles (plus a HALF-metre margin), cut each point's window out of them
    with the same file name _wcs would use, and delete the tile."""
    from rasterio.windows import from_bounds
    pts = pts.assign(px=pts.qx.round().astype(int), py=pts.qy.round().astype(int))
    pts["tile"] = list(zip(pts.px // T, pts.py // T))
    done = 0
    for (tx, ty), g in pts.groupby("tile"):
        need = [k for k in ("dsm", "dtm") if not all((LIDAR / f"{k}_{x}_{y}.tif").exists() for x, y in zip(g.px, g.py))]
        for k in need:
            x0, y0 = tx * T - HALF, ty * T - HALF
            f = _wcs(k, x0 + HALF + T / 2, y0 + HALF + T / 2, half=T / 2 + HALF, name=f"tile_{k}_{tx}_{ty}.tif")
            if f is None:
                continue
            with rasterio.open(f) as src:
                prof = src.profile
                for x, y in zip(g.px, g.py):
                    w = from_bounds(x - HALF, y - HALF, x + HALF, y + HALF, src.transform).round_offsets().round_lengths()
                    a = src.read(1, window=w)
                    prof.update(width=a.shape[1], height=a.shape[0], transform=src.window_transform(w))
                    with rasterio.open(LIDAR / f"{k}_{x}_{y}.tif", "w", **prof) as dst:
                        dst.write(a, 1)
            f.unlink()
        done += 1
    return done


def ndsm(x, y):
    """Height above ground (m) on the 1 m grid around (x, y), with its transform; None if missing."""
    a, b = _wcs("dsm", round(x), round(y)), _wcs("dtm", round(x), round(y))
    if a is None or b is None:
        return None, None
    with rasterio.open(a) as A, rasterio.open(b) as B:
        h = A.read(1).astype(float) - B.read(1).astype(float)
        nod = (A.read(1) < -1e3) | (B.read(1) < -1e3)
        h[nod] = np.nan
        return h, A.transform


# ---------------------------------------------------------------- OSM buildings
def buildings(pts):
    """OSM building footprints within HALF m of any (qx, qy). Cached."""
    if BLDG.exists():
        return gpd.read_file(BLDG)
    from .fetch import get
    get(PBF_URL, dest=PBF)
    import pyogrio
    import os
    os.environ.setdefault("OSM_MAX_TMPFILE_SIZE", "1024")
    g = pyogrio.read_dataframe(PBF, layer="multipolygons", columns=["building"], where="building IS NOT NULL")
    g = g.set_crs(4326).to_crs(CRS)
    area = gpd.GeoSeries(gpd.points_from_xy(pts.qx, pts.qy), crs=CRS).buffer(HALF + 5).union_all()
    g = g[g.intersects(area)].reset_index(drop=True)
    g[["building", "geometry"]].to_file(BLDG)
    return g


# ---------------------------------------------------------------- H/W
def height_width(pts, bldg, reach=40.0, offsets=(-15, -10, -5, 0, 5, 10, 15)):
    """Street height/width ratio at each tube from 7 perpendicular transects (prereg definition)."""
    sidx = bldg.sindex
    out = []
    for r in pts.itertuples():
        h, tr = ndsm(r.qx, r.qy)
        if h is None:
            out.append(dict(hw=np.nan, W=np.nan, H=np.nan, hA=np.nan, hB=np.nan, n_side=np.nan)); continue
        near = bldg.iloc[sidx.query(Point(r.qx, r.qy).buffer(HALF))]
        # median LiDAR height inside each nearby footprint
        heights = {}
        for j, geom in zip(near.index, near.geometry):
            minx, miny, maxx, maxy = geom.bounds
            c0, r0 = ~tr * (minx, maxy)
            c1, r1 = ~tr * (maxx, miny)
            c0, r0, c1, r1 = max(int(c0), 0), max(int(r0), 0), min(int(np.ceil(c1)), h.shape[1]), min(int(np.ceil(r1)), h.shape[0])
            if c1 <= c0 or r1 <= r0:
                continue
            cc, rr = np.meshgrid(np.arange(c0, c1) + .5, np.arange(r0, r1) + .5)
            X, Y = tr * (cc, rr)
            inside = shapely.contains_xy(geom, X, Y)
            v = h[r0:r1, c0:c1][inside]
            v = v[np.isfinite(v)]
            if len(v) >= 3:
                heights[j] = float(np.median(v))
        b = np.radians(r.bearing)
        along = np.array([np.sin(b), np.cos(b)])
        perp = np.array([along[1], -along[0]])
        res = []
        for o in offsets:
            c = np.array([r.qx, r.qy]) + o * along
            sides = []
            for sgn in (1, -1):
                ray = LineString([c, c + sgn * reach * perp])
                best = (reach, 0.0)
                for j, geom in zip(near.index, near.geometry):
                    if j not in heights or not geom.intersects(ray):
                        continue
                    seg = geom.intersection(ray)
                    d = Point(c).distance(seg)
                    if d < best[0]:
                        best = (d, heights[j])
                sides.append(best)
            (dA, hA), (dB, hB) = sides
            W = max(dA + dB, 4.0)
            res.append(((hA + hB) / 2 / W, W, (hA + hB) / 2, hA, hB, (dA < reach) + (dB < reach)))
        a = np.array(res)
        out.append(dict(hw=min(np.median(a[:, 0]), 2.0), W=np.median(a[:, 1]), H=np.median(a[:, 2]),
                        hA=np.median(a[:, 3]), hB=np.median(a[:, 4]), n_side=np.median(a[:, 5])))
    return pd.concat([pts.reset_index(drop=True), pd.DataFrame(out)], axis=1)


# ---------------------------------------------------------------- model
def demean2(cols, g1, g2, tol=1e-10, it=500):
    """Remove two sets of fixed effects from each column by alternating projections."""
    X = np.column_stack(cols).astype(float)
    g1, g2 = pd.factorize(g1)[0], pd.factorize(g2)[0]
    n1, n2 = g1.max() + 1, g2.max() + 1
    c1, c2 = np.bincount(g1, minlength=n1), np.bincount(g2, minlength=n2)
    for _ in range(it):
        X0 = X.copy()
        for g, n, c in ((g1, n1, c1), (g2, n2, c2)):
            m = np.vstack([np.bincount(g, X[:, k], minlength=n) for k in range(X.shape[1])]).T / c[:, None]
            X = X - m[g]
        if np.abs(X - X0).max() < tol:
            break
    return X


def fit(df, terms, y="lny", fe1="ty", fe2="ym"):
    """OLS of y on terms after removing fe1 and fe2. Returns coefficients as a Series."""
    Z = demean2([df[y].values] + [df[t].values for t in terms], df[fe1].values, df[fe2].values)
    b = np.linalg.lstsq(Z[:, 1:], Z[:, 0], rcond=None)[0]
    return pd.Series(b, index=terms)


def clusters(pts, k=40, seed=0):
    from sklearn.cluster import KMeans
    return KMeans(k, n_init=10, random_state=seed).fit_predict(pts[["x", "y"]].values)


def boot(df, fn, cl_col="cl", n=2000, seed=0):
    """Block bootstrap: resample clusters with replacement, refit fn(df) -> Series. Returns DataFrame of draws."""
    rng = np.random.default_rng(seed)
    groups = {c: g for c, g in df.groupby(cl_col)}
    keys = np.array(list(groups))
    draws = []
    for b in range(n):
        pick = rng.choice(keys, len(keys))
        parts = []
        for k, c in enumerate(pick):
            g = groups[c].copy()
            g["ty"] = g["ty"].astype(str) + f"_{k}"     # a cluster drawn twice is two sets of tubes
            parts.append(g)
        draws.append(fn(pd.concat(parts, ignore_index=True)))
    return pd.DataFrame(draws)


def summarise(est, draws):
    """Point estimate, 90% percentile interval and the one-sided bootstrap shares."""
    return pd.DataFrame({"est": est, "lo90": draws.quantile(.05), "hi90": draws.quantile(.95),
                         "P(<=0)": (draws <= 0).mean(), "P(>=0)": (draws >= 0).mean()})
