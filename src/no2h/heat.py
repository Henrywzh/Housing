"""Extension 2: summer heat at homes, tree canopy, and the GLA heat risk index.

    python -m no2h.heat

Physical heat: Landsat Collection 2 Level-2 surface temperature (band ST_B10, 30 m), from
Microsoft's Planetary Computer, for two clear heatwave afternoons (~11:00 UTC overpass):
  * 18 July 2022, Landsat 9: the day before London's first 40 °C;
  * 11 August 2022, Landsat 8: the August 2022 heatwave.
Cloud, cloud shadow and dilated cloud (QA_PIXEL bits 1, 3, 4) are masked; kelvin -> °C with the
published scale and offset; reprojected to British National Grid at 30 m. Land *surface*
temperature is not air temperature and not what a person feels indoors: it measures how hot roofs,
roads and ground get, which is what canopy and paving change.

Also read: GLA tree canopy 2024 (LSOA share of area under canopy) and the GLA Climate Risk Maps
(LSOA heat risk score). The GLA score mixes exposure with social vulnerability (income deprivation,
ethnicity, social housing, age), so it is a comparison, never an outcome in an equity model.
"""
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds

from .paths import BOROUGH, PROC, RAW

SCENES = {"2022-07-18": "LC09_L2SP_201024_20220718_02_T1",
          "2022-08-11": "LC08_L2SP_201024_20220811_02_T1"}
LST = {d: PROC / f"lst_{d}_30m.tif" for d in SCENES}
LST_MEAN = PROC / "lst_heatwave2022_30m.tif"
HEAT_DIR = RAW / "heat"


def london_grid(res=30.0):
    import geopandas as gpd
    xmin, ymin, xmax, ymax = gpd.read_file(BOROUGH).total_bounds
    xmin, ymin = np.floor(xmin / res) * res - res, np.floor(ymin / res) * res - res
    xmax, ymax = np.ceil(xmax / res) * res + res, np.ceil(ymax / res) * res + res
    w, h = int((xmax - xmin) / res), int((ymax - ymin) / res)
    return rasterio.transform.from_origin(xmin, ymax, res, res), (h, w), (xmin, ymin, xmax, ymax)


def scene(date):
    import planetary_computer as pc
    import pystac_client
    out = LST[date]
    if out.exists():
        return out
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                                    modifier=pc.sign_inplace)
    it = cat.get_collection("landsat-c2-l2").get_item(SCENES[date])
    T, shape, bnds = london_grid()
    with rasterio.open(it.assets["lwir11"].href) as st, rasterio.open(it.assets["qa_pixel"].href) as qa:
        b = transform_bounds("EPSG:27700", st.crs, *bnds, densify_pts=21)
        win = from_bounds(*b, st.transform).round_offsets().round_lengths()
        raw = st.read(1, window=win).astype("float64")
        q = qa.read(1, window=win)
        wt = st.window_transform(win)
        bad = (raw == 0) | (q & (1 << 1) > 0) | (q & (1 << 3) > 0) | (q & (1 << 4) > 0)
        c = np.where(bad, np.nan, raw * 0.00341802 + 149.0 - 273.15)
        dst = np.full(shape, np.nan, dtype="float32")
        reproject(c, dst, src_transform=wt, src_crs=st.crs, dst_transform=T, dst_crs="EPSG:27700",
                  resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
    prof = dict(driver="GTiff", height=shape[0], width=shape[1], count=1, dtype="float32", crs="EPSG:27700",
                transform=T, nodata=np.nan, compress="deflate", tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(out, "w", **prof) as w:
        w.write(dst, 1)
    print(f"{date}: {np.isfinite(dst).mean():.0%} of the London grid valid, "
          f"{np.nanmin(dst):.1f}–{np.nanmax(dst):.1f} °C")
    return out


def build_lst():
    for d in SCENES:
        scene(d)
    if LST_MEAN.exists():
        return LST_MEAN
    arrs = []
    for d in SCENES:
        with rasterio.open(LST[d]) as r:
            a = r.read(1)
            prof = r.profile
            # each afternoon as an anomaly from its own London mean, so the two days can be averaged
            arrs.append(a - np.nanmean(a))
    m = np.nanmean(np.stack(arrs), axis=0).astype("float32")
    with rasterio.open(LST_MEAN, "w", **prof) as w:
        w.write(m, 1)
    print(f"wrote {LST_MEAN.name}: mean of the two afternoons as anomalies from London's mean (°C)")
    return LST_MEAN


CANOPY = PROC / "canopy_2024_30m.tif"
HEAT_LSOA = PROC / "lsoa_heat.csv"


def build_canopy():
    """GLA Tree Canopy 2024 (2 km tiles of canopy polygons) -> share of each 30 m cell under canopy,
    rasterised at 10 m and averaged 3 x 3."""
    if CANOPY.exists():
        return CANOPY
    import geopandas as gpd
    from rasterio.features import rasterize
    from rasterio.windows import from_bounds as fb
    T30, shape30, (xmin, ymin, xmax, ymax) = london_grid(30.0)
    T10 = rasterio.transform.from_origin(xmin, ymax, 10.0, 10.0)
    full = np.zeros((shape30[0] * 3, shape30[1] * 3), dtype="uint8")
    files = sorted((HEAT_DIR / "Tree_Canopy_2024").glob("*.shp"))
    for i, f in enumerate(files):
        t = gpd.read_file(f)
        if t.empty:
            continue
        bx0, by0, bx1, by1 = t.total_bounds
        win = fb(bx0, by0, bx1, by1, T10).round_offsets().round_lengths()
        r0, c0 = max(int(win.row_off), 0), max(int(win.col_off), 0)
        r1 = min(int(win.row_off + win.height), full.shape[0])
        c1 = min(int(win.col_off + win.width), full.shape[1])
        if r1 <= r0 or c1 <= c0:
            continue
        wt = rasterio.transform.from_origin(xmin + c0 * 10.0, ymax - r0 * 10.0, 10.0, 10.0)
        m = rasterize(((g, 1) for g in t.geometry if g is not None), out_shape=(r1 - r0, c1 - c0),
                      transform=wt, fill=0, dtype="uint8")
        full[r0:r1, c0:c1] |= m
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(files)} tiles", flush=True)
    frac = full.reshape(shape30[0], 3, shape30[1], 3).mean(axis=(1, 3)).astype("float32")
    prof = dict(driver="GTiff", height=shape30[0], width=shape30[1], count=1, dtype="float32", crs="EPSG:27700",
                transform=T30, compress="deflate", tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(CANOPY, "w", **prof) as w:
        w.write(frac, 1)
    print(f"wrote {CANOPY.name}: London canopy share {frac.mean():.1%} of the grid (incl. outside London)")
    return CANOPY


def lsoa_heat():
    """Per LSOA: surface-temperature anomaly at homes (household-weighted, each afternoon and their mean),
    canopy share within 250 m of homes and over the LSOA, and the GLA layers for comparison."""
    import geopandas as gpd
    from rasterio.features import rasterize
    from .exposure import disc_mean, sample, zonal_mean
    from .paths import ADDRESSES, LSOA
    build_lst(); build_canopy()
    pts = pd.read_parquet(ADDRESSES, columns=["x", "y", "w", "LSOA21CD"])
    x, y = pts.x.values.astype(float), pts.y.values.astype(float)
    with rasterio.open(CANOPY) as r:
        can = r.read(1).astype("float64"); T = r.transform
    pts["canopy_250"] = sample(disc_mean(can, 30.0, 250.0), T, x, y)
    for d in SCENES:
        with rasterio.open(LST[d]) as r:
            a = r.read(1).astype("float64")
        pts[f"lst_{d}"] = sample(a - np.nanmean(a), T, x, y)
    with rasterio.open(LST_MEAN) as r:
        pts["lst"] = sample(r.read(1).astype("float64"), T, x, y)
    pts = pts[pts.w > 0].dropna()
    g = pts.groupby("LSOA21CD")
    wavg = lambda c: g.apply(lambda d: np.average(d[c], weights=d.w))
    out = pd.DataFrame({c: wavg(c) for c in ["lst", *[f"lst_{d}" for d in SCENES], "canopy_250"]})
    lsoa = gpd.read_file(LSOA)
    out["canopy_area"] = zonal_mean(can, T, lsoa, "LSOA21CD").reindex(out.index)
    # GLA layers: heat risk class (1-5, zoned polygons) and Arup's modelled summer air temperature
    gdb = HEAT_DIR / "GLA_ClimateRiskMaps.gdb"
    hr = gpd.read_file(gdb, layer="HeatRiskVect")[["gridcode", "geometry"]]
    vm = gpd.read_file(gdb, layer="VulnerabilityMetrics")
    tcol = [c for c in vm.columns if "UHeat" in c][0]
    pt = lsoa.set_index("LSOA21CD").geometry.representative_point()
    pt = gpd.GeoDataFrame(geometry=pt, crs=lsoa.crs)
    out["gla_heat_class"] = gpd.sjoin(pt, hr, predicate="within", how="left").gridcode.groupby(level=0).first()
    out["arup_t2"] = gpd.sjoin(pt, vm[[tcol, "geometry"]].to_crs(lsoa.crs), predicate="within", how="left")[tcol].groupby(level=0).first()
    out.index.name = "LSOA21CD"
    out.to_csv(HEAT_LSOA)
    print(f"wrote {HEAT_LSOA.name}: {len(out):,} LSOAs")
    return out


if __name__ == "__main__":
    lsoa_heat()
