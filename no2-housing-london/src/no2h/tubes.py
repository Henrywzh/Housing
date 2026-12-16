"""P1: the boroughs' NO2 diffusion tubes, 2022, as an independent test set for the monitor-trained models.

Source: GLA, "Air Quality Monitoring - Diffusion Tube Results", London Datastore (dataset e66gp),
file "London - Diffusion Tube Data - 2022" (one sheet per borough, as reported in the boroughs'
Annual Status Reports). Used: the "annualised and bias adjusted" annual mean, which is what the
boroughs report against the objective.

Cleaning:
  * keep tubes with a bias-adjusted annual mean and >= 25% valid data in 2022 (shorter records
    were annualised by the borough; the 75% rule of the monitors would drop most new sites);
  * average tubes at the same point (triplicates);
  * drop tubes within 50 m of one of the 80 automatic monitors: those are co-location studies, the
    same air as a training site, so they would not test anything.

Site types collapse to the monitors' scheme: kerbside and roadside -> roadside; urban background,
suburban and urban centre -> background; anything else (industrial, "other") -> other.
Bexley reported no tubes in 2022.
"""
import re

import numpy as np
import pandas as pd
import geopandas as gpd

from .paths import CRS, RAW, PROC, SITES

URL = ("https://data.london.gov.uk/download/e66gp/65a231b1-9179-42dd-b435-9ea879172815/"
       "London%20-%20Diffusion%20Tube%20Data%20-%202022.xlsx")
RAW_FILE = RAW / "tubes" / "tubes_2022.xlsx"
TUBES = PROC / "tubes_2022.gpkg"
COLOC_M = 50.0


def _type(s):
    s = re.sub(r"\s+", " ", str(s)).strip().lower()
    if "kerb" in s or "road" in s:
        return "roadside"
    if "background" in s or "urbanbg" in s or "suburban" in s or "urban centre" in s or "residential" in s:
        return "background"
    return "other"


def _num(v):
    try:
        return float(str(v).replace("*", "").strip())
    except ValueError:
        return np.nan


def build():
    from .fetch import get
    get(URL, dest=RAW_FILE)
    x = pd.ExcelFile(RAW_FILE)
    rows = []
    for sh in x.sheet_names[1:]:
        d = pd.read_excel(x, sh, header=0)
        d.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in d.columns]
        if "X (m)" not in d:
            continue
        d = pd.DataFrame({
            "borough": re.sub(r"^(LB|RB|Corporation)\s+", "", sh),
            "tube_id": d["Site ID"].astype(str).str.strip(),
            "name": d["Site Name"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip(),
            "x": d["X (m)"].map(_num), "y": d["Y (m)"].map(_num),
            "type_raw": d["Site Type"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip(),
            "capture": d["Valid data capture 2022 %"].map(_num),
            "no2": d["Annual mean – annualised and bias adjusted"].map(_num)})
        rows.append(d)
    t = pd.concat(rows, ignore_index=True)
    n0 = len(t)
    t = t[t.no2.notna() & t.x.between(500000, 565000) & t.y.between(150000, 205000)
          & (t.capture.isna() | (t.capture >= 25))]
    n1 = len(t)
    t["site_type"] = t.type_raw.map(_type)
    # triplicates: same point, average
    t["xr"], t["yr"] = t.x.round(0), t.y.round(0)
    t = (t.groupby(["xr", "yr"], as_index=False)
          .agg(borough=("borough", "first"), tube_id=("tube_id", "first"), name=("name", "first"),
               type_raw=("type_raw", "first"), site_type=("site_type", "first"),
               capture=("capture", "max"), no2=("no2", "mean"), n_tubes=("no2", "size"))
          .rename(columns={"xr": "x", "yr": "y"}))
    n2 = len(t)
    s = gpd.read_file(SITES)
    s = s[s.kept]
    d = np.hypot(t.x.values[:, None] - s.geometry.x.values[None], t.y.values[:, None] - s.geometry.y.values[None])
    t["dist_monitor"] = d.min(axis=1)
    t = t[t.dist_monitor > COLOC_M].reset_index(drop=True)
    g = gpd.GeoDataFrame(t, geometry=gpd.points_from_xy(t.x, t.y), crs=CRS)
    g.to_file(TUBES)
    print(f"{n0} tube rows -> {n1} with a 2022 bias-adjusted mean -> {n2} points -> "
          f"{len(g)} more than {COLOC_M:.0f} m from a monitor; {g.site_type.value_counts().to_dict()}")
    return g


def load():
    return gpd.read_file(TUBES) if TUBES.exists() else build()


if __name__ == "__main__":
    build()
