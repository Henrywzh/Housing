"""Week 1: download the open data and put it in one coordinate system.

    python -m no2h.fetch all          # or: boundaries | census | monitoring | laei | oa | addresses

Every download is cached under data/raw/, so a rerun only fetches what is missing.
Sources (all open, all free):

* Boundaries and lookups: ONS Open Geography Portal (ArcGIS services).
  LSOA 2021 boundaries (full resolution, clipped to the coastline); OA -> LSOA -> MSOA -> borough lookup.
* Census 2021: Nomis API. TS001 population, TS054 tenure, TS021 ethnic group, by LSOA.
* Monitoring: DEFRA's openair files. AURN (national network) and the locally managed
  networks (LMAM), which include London Air / LAQN. 2022 annual means and data capture.
  The London Air API (api.erg.ic.ac.uk) is the primary source for LAQN, but did not
  respond when this was written; DEFRA republishes the same sites.
* LAEI 2022: London Datastore. Modelled 2022 annual mean NO2 on a 20 m grid (ASCII grid).
* Output areas 2021 (generalised boundaries) and Census households by OA (TS041, Nomis).
* OS Open UPRN: every addressable location in Great Britain (620 MB zip), filtered to London.
"""
import io
import json
import sys
import time
import urllib.parse
import zipfile

import geopandas as gpd
import pandas as pd
import pyreadr
import rasterio
import requests
from rasterio.crs import CRS as RCRS

from .paths import ADDRESSES, BOROUGH, CENSUS, CRS, LAEI_NO2, LSOA, MSOA, OA, RAW, SITES

UA = {"User-Agent": "no2-housing-london/0.1 (research project)"}
ARC = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
LOOKUP = f"{ARC}/OA_LSOA_MSOA_EW_DEC_2021_LU_v3/FeatureServer/0/query"
LSOA_BFE = f"{ARC}/LSOA_2021_EW_BFE_V10_RUC/FeatureServer/3/query"
NOMIS = "https://www.nomisweb.co.uk/api/v01/dataset/{ds}.data.csv"
DEFRA = {
    "aurn_meta": "https://uk-air.defra.gov.uk/openair/R_data/AURN_metadata.RData",
    "aurn_2022": "https://uk-air.defra.gov.uk/openair/R_data/summary_annual_AURN_2022.rds",
    "lmam_meta": "https://uk-air.defra.gov.uk/openair/LMAM/R_data/LMAM_metadata.RData",
    "lmam_2022": "https://uk-air.defra.gov.uk/openair/LMAM/R_data/summary_annual_LMAM_2022.rds",
}
OA_BGC = f"{ARC}/OA_2021_EW_BGC_V2_RUC/FeatureServer/0/query"
UPRN_ZIP = "https://api.os.uk/downloads/v1/products/OpenUPRN/downloads?area=GB&format=CSV&redirect"
LAEI_ZIP = "https://data.london.gov.uk/download/2lg5g/d44/LAEI2022-Concentrations-Data-ASCII.zip"
MIN_CAPTURE = 0.75   # a site-year with less than 75% valid hours is not an annual mean


def get(url, dest=None, params=None, tries=5, timeout=180, post=False):
    """GET (or POST, for long ArcGIS queries) with retries; with dest, cache to that file."""
    if dest is not None and dest.exists() and dest.stat().st_size > 0:
        return dest
    for k in range(tries):
        try:
            if post:
                r = requests.post(url, data=params, headers=UA, timeout=timeout)
            else:
                r = requests.get(url, params=params, headers=UA, timeout=timeout, stream=dest is not None)
            r.raise_for_status()
            if dest is None:
                return r
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(dest.suffix + ".part")
            with open(tmp, "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
            tmp.replace(dest)
            return dest
        except Exception as e:
            print(f"  retry {k + 1}/{tries}: {type(e).__name__} {str(e)[:120]}", flush=True)
            if k == tries - 1:
                raise
            time.sleep(5 * (k + 1))


def arcgis_all(url, params):
    """Page through an ArcGIS feature query (1,000-2,000 rows a page)."""
    out, offset = [], 0
    while True:
        p = {**params, "f": "json", "resultOffset": offset, "resultRecordCount": 2000}
        js = get(url, params=p).json()
        feats = js.get("features", [])
        out += feats
        if not js.get("exceededTransferLimit") and len(feats) < 2000:
            return out
        offset += len(feats)


# ---------------------------------------------------------------- boundaries
def boundaries():
    if LSOA.exists():
        print("have", LSOA.name)
        return
    print("lookup: OA -> LSOA -> MSOA -> borough (London only)")
    rows = arcgis_all(LOOKUP, {"where": "LAD22CD LIKE 'E09%'",
                               "outFields": "LSOA21CD,MSOA21CD,MSOA21NM,LAD22CD,LAD22NM",
                               "returnGeometry": "false"})
    lk = pd.DataFrame([r["attributes"] for r in rows]).drop_duplicates("LSOA21CD")
    print(f"  {len(lk):,} London LSOAs in {lk.MSOA21CD.nunique():,} MSOAs, {lk.LAD22CD.nunique()} boroughs")

    print("LSOA 2021 boundaries (full resolution, clipped to the coastline)")
    feats = []
    codes = sorted(lk.LSOA21CD)
    for i in range(0, len(codes), 200):        # ask by code, 200 at a time
        where = "LSOA21CD IN ('" + "','".join(codes[i:i + 200]) + "')"
        js = get(LSOA_BFE, post=True, params={"where": where, "outFields": "LSOA21CD", "outSR": 27700,
                                              "f": "geojson"}).json()
        feats += js["features"]
    g = gpd.GeoDataFrame.from_features(feats, crs=CRS).merge(lk, on="LSOA21CD")
    missing = set(codes) - set(g.LSOA21CD)
    if missing:
        print(f"  warning: {len(missing)} LSOAs without a boundary")
    g.to_file(LSOA, driver="GPKG")
    g.dissolve("MSOA21CD", as_index=False)[["MSOA21CD", "MSOA21NM", "LAD22CD", "LAD22NM", "geometry"]] \
        .to_file(MSOA, driver="GPKG")
    g.dissolve("LAD22CD", as_index=False)[["LAD22CD", "LAD22NM", "geometry"]].to_file(BOROUGH, driver="GPKG")
    print(f"  wrote {LSOA.name}, {MSOA.name}, {BOROUGH.name}")


# ---------------------------------------------------------------- census
# Nomis dataset, dimension, categories, column names. Asked borough by borough:
# Nomis caps a response at 25,000 rows.
CENSUS_TABLES = [
    ("NM_2021_1", "c2021_restype_3", {0: "pop"}),
    ("NM_2072_1", "c2021_tenure_9", {0: "hh", 1001: "owned", 1002: "shared_own",
                                      1003: "social_rent", 1004: "private_rent"}),
    ("NM_2041_1", "c2021_eth_20", {0: "eth_all", 1001: "asian", 1002: "black", 1003: "mixed",
                                    1004: "white", 1005: "other"}),
]


def census():
    if CENSUS.exists():
        print("have", CENSUS.name)
        return
    if not LSOA.exists():
        boundaries()
    lk = gpd.read_file(LSOA, ignore_geometry=True)
    lads = sorted(lk.LAD22CD.unique())
    wide = None
    for ds, dim, cats in CENSUS_TABLES:
        parts = []
        for lad in lads:
            f = RAW / "nomis" / f"{ds}_{lad}.csv"
            q = {dim: ",".join(map(str, cats)), "measures": 20100, "select": f"geography_code,{dim},obs_value"}
            get(NOMIS.format(ds=ds), dest=f, params={"geography": f"{lad}TYPE151", **q})
            if f.stat().st_size == 0:
                # The City of London answers an empty set to the borough query:
                # ask for its LSOAs by code instead.
                f.unlink()
                codes = ",".join(lk.loc[lk.LAD22CD == lad, "LSOA21CD"])
                get(NOMIS.format(ds=ds), dest=f, params={"geography": codes, **q})
            parts.append(pd.read_csv(f))
        t = pd.concat(parts)
        t = t.pivot_table(index="GEOGRAPHY_CODE", columns=dim.upper(), values="OBS_VALUE", aggfunc="sum")
        t = t.rename(columns=cats)
        print(f"  {ds}: {len(t):,} LSOAs")
        wide = t if wide is None else wide.join(t, how="outer")
    wide.index.name = "LSOA21CD"
    wide["private_rent_pct"] = 100 * wide.private_rent / wide.hh
    wide["social_rent_pct"] = 100 * wide.social_rent / wide.hh
    wide["minority_pct"] = 100 * (1 - wide.white / wide.eth_all)
    wide.to_csv(CENSUS)
    print("  wrote", CENSUS.name)


# ---------------------------------------------------------------- monitoring
def monitoring():
    if SITES.exists():
        print("have", SITES.name)
        return
    if not LSOA.exists():
        boundaries()
    f = {k: get(u, dest=RAW / "defra" / u.rsplit("/", 1)[1]) for k, u in DEFRA.items()}
    meta = pd.concat([
        pyreadr.read_r(f["aurn_meta"])["AURN_metadata"].assign(network="AURN", provider="DEFRA AURN"),
        pyreadr.read_r(f["lmam_meta"])["metadata"].assign(network="LMAM"),
    ])
    meta = meta[meta.parameter == "NO2"].drop_duplicates(["site_id", "network"])
    ann = pd.concat([
        pyreadr.read_r(f["aurn_2022"])[None].assign(network="AURN"),
        pyreadr.read_r(f["lmam_2022"])[None].assign(network="LMAM"),
    ])[["code", "site", "network", "NO2.mean", "NO2.capture"]]
    s = ann.merge(meta[["site_id", "network", "site_name", "location_type", "latitude", "longitude", "provider"]],
                  left_on=["code", "network"], right_on=["site_id", "network"])
    s = s.rename(columns={"NO2.mean": "no2", "NO2.capture": "capture"}).dropna(subset=["no2"])
    g = gpd.GeoDataFrame(s, geometry=gpd.points_from_xy(s.longitude, s.latitude), crs="EPSG:4326").to_crs(CRS)
    london = gpd.read_file(BOROUGH).union_all()
    g = g[g.within(london)]
    # a site in both networks counts once, the national (AURN) record first
    g = g.sort_values("network").drop_duplicates("code")
    g["kept"] = g.capture >= MIN_CAPTURE
    # roadside = within a few metres of a road (DEFRA "Urban Traffic", "Kerbside", "Roadside");
    # background = away from any single source; the model's errors differ most between these two
    lt = g.location_type.fillna("").str.lower()
    g["site_type"] = "unknown"
    g.loc[lt.str.contains("traffic|kerb|road"), "site_type"] = "roadside"
    g.loc[lt.str.contains("background"), "site_type"] = "background"
    g.loc[lt.str.contains("industrial"), "site_type"] = "industrial"
    # DEFRA's metadata has no type for some London Air sites; the boroughs' annual status
    # reports do (inputs/site_types_manual.csv, with the source of each)
    from .paths import ROOT
    man = pd.read_csv(ROOT / "inputs" / "site_types_manual.csv").set_index("code").site_type
    hit = g.code.isin(man.index) & (g.site_type == "unknown")
    g.loc[hit, "site_type"] = g.loc[hit, "code"].map(man)
    g[["code", "site_name", "network", "provider", "location_type", "site_type", "no2", "capture", "kept", "geometry"]] \
        .to_file(SITES, driver="GPKG")
    print(f"  {len(g)} London NO2 sites in 2022, {g.kept.sum()} with >= {MIN_CAPTURE:.0%} capture")
    print("  by type:", g[g.kept].site_type.value_counts().to_dict())


# ---------------------------------------------------------------- LAEI
def laei():
    if LAEI_NO2.exists():
        print("have", LAEI_NO2.name)
        return
    z = get(LAEI_ZIP, dest=RAW / "laei2022" / "LAEI2022-Concentrations-Data-ASCII.zip", timeout=900)
    with zipfile.ZipFile(z) as zf:
        name = next(n for n in zf.namelist() if n.endswith("_NO2.asc"))
        prj = name[:-4] + ".prj"
        for n in (name, prj):
            if n in zf.namelist():
                zf.extract(n, RAW / "laei2022")
    src = RAW / "laei2022" / name
    with rasterio.open(src) as r:
        prof = r.profile.copy()
        prof.update(driver="GTiff", compress="deflate", predictor=3, tiled=True,
                    blockxsize=256, blockysize=256, crs=RCRS.from_epsg(27700))
        with rasterio.open(LAEI_NO2, "w", **prof) as w:
            w.write(r.read(1), 1)
        print(f"  {name}: {r.width} x {r.height} cells of {r.res[0]:.0f} m, nodata={r.nodata}")
    print("  wrote", LAEI_NO2.name)


# ---------------------------------------------------------------- output areas and address points
def oa():
    """Output areas (about 125 households each) with their Census 2021 household count (TS041)."""
    if OA.exists():
        print("have", OA.name)
        return
    rows = arcgis_all(LOOKUP, {"where": "LAD22CD LIKE 'E09%'",
                               "outFields": "OA21CD,LSOA21CD,MSOA21CD,LAD22CD", "returnGeometry": "false"})
    lk = pd.DataFrame([r["attributes"] for r in rows]).drop_duplicates("OA21CD")
    print(f"  {len(lk):,} London output areas")
    feats, codes = [], sorted(lk.OA21CD)
    for i in range(0, len(codes), 400):
        where = "OA21CD IN ('" + "','".join(codes[i:i + 400]) + "')"
        feats += get(OA_BGC, post=True, params={"where": where, "outFields": "OA21CD", "outSR": 27700,
                                                "f": "geojson"}).json()["features"]
    g = gpd.GeoDataFrame.from_features(feats, crs=CRS).merge(lk, on="OA21CD")
    parts = []
    q = {"c2021_hh_1": 0, "measures": 20100, "select": "geography_code,obs_value"}
    for lad in sorted(lk.LAD22CD.unique()):
        f = RAW / "nomis" / f"NM_2059_1_oa_{lad}.csv"
        get(NOMIS.format(ds="NM_2059_1"), dest=f, params={"geography": f"{lad}TYPE150", **q})
        if f.stat().st_size == 0:          # City of London: ask by code
            f.unlink()
            get(NOMIS.format(ds="NM_2059_1"), dest=f,
                params={"geography": ",".join(lk.loc[lk.LAD22CD == lad, "OA21CD"]), **q})
        parts.append(pd.read_csv(f))
    hh = pd.concat(parts).rename(columns={"GEOGRAPHY_CODE": "OA21CD", "OBS_VALUE": "hh"})
    g = g.merge(hh, on="OA21CD", how="left")
    g.to_file(OA, driver="GPKG")
    print(f"  wrote {OA.name}: {len(g):,} OAs, {int(g.hh.sum()):,} households")


def addresses():
    """Every OS Open UPRN point in London, tagged with its OA, LSOA and MSOA.

    OS Open UPRN has no address class, so offices, shops and street furniture are in it too.
    Each point gets weight = households in its OA / points in its OA: summed over an OA the
    weights equal its households, so a weighted statistic counts homes, approximately. Points
    in OAs that are mostly offices (the City, the West End) carry little weight each."""
    if ADDRESSES.exists():
        print("have", ADDRESSES.name)
        return
    if not OA.exists():
        oa()
    z = get(UPRN_ZIP, dest=RAW / "os" / "osopenuprn_csv.zip", timeout=3600)
    oas = gpd.read_file(OA)
    xmin, ymin, xmax, ymax = oas.total_bounds
    keep = []
    with zipfile.ZipFile(z) as zf:
        name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(name) as fh:
            for chunk in pd.read_csv(fh, chunksize=2_000_000,
                                     usecols=["UPRN", "X_COORDINATE", "Y_COORDINATE"]):
                c = chunk[chunk.X_COORDINATE.between(xmin, xmax) & chunk.Y_COORDINATE.between(ymin, ymax)]
                keep.append(c)
    pts = pd.concat(keep)
    print(f"  {len(pts):,} UPRNs in London's bounding box")
    g = gpd.GeoDataFrame(pts, geometry=gpd.points_from_xy(pts.X_COORDINATE, pts.Y_COORDINATE), crs=CRS)
    g = gpd.sjoin(g, oas[["OA21CD", "LSOA21CD", "MSOA21CD", "LAD22CD", "hh", "geometry"]],
                  predicate="within", how="inner").drop(columns="index_right")
    n = g.groupby("OA21CD").UPRN.transform("size")
    g["w"] = g.hh / n
    out = pd.DataFrame(g.drop(columns="geometry")).rename(columns={"X_COORDINATE": "x", "Y_COORDINATE": "y"})
    out.to_parquet(ADDRESSES, index=False)
    print(f"  wrote {ADDRESSES.name}: {len(out):,} points in {out.OA21CD.nunique():,} OAs; "
          f"weights sum to {out.w.sum():,.0f} households")


STEPS = {"boundaries": boundaries, "census": census, "monitoring": monitoring, "laei": laei,
         "oa": oa, "addresses": addresses}


def main(argv):
    todo = list(STEPS) if not argv or argv == ["all"] else argv
    for k in todo:
        print(f"== {k}")
        STEPS[k]()


if __name__ == "__main__":
    main(sys.argv[1:])
