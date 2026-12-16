"""Week 4: 2025 private rents for every LSOA, from ONS's postcode-district table.

    python -m no2h.rents

Source: ONS ad hoc 3264, "Private rental market in London: January to December 2025" (Valuation
Office Agency rent officers' sample): count, mean and quartiles of monthly rents by postcode
district (and by borough) and bedroom category. Not comparable with ONS's official statistics;
it is the finest open geography of London rents by bedroom count.

To LSOAs: every London postcode (OS Code-Point Open, the open postcode centroids) is placed in its
LSOA by location. An LSOA's rent is the average of its postcode districts' figures, weighted by how
many of its postcodes fall in each.
Where a district's figure is suppressed (too few lets), the borough figure is used, and that is
flagged (`*_src`).
"""
import re

import numpy as np
import pandas as pd

from .fetch import get
from .paths import PROC, RAW

XLSX = "https://www.ons.gov.uk/file?uri=/economy/inflationandpriceindices/adhocs/3264privaterentalmarketinlondonjanuary2025todecember2025/londonrentalstatsaccessibleq42025.xlsx"
CODEPOINT = "https://api.os.uk/downloads/v1/products/CodePointOpen/downloads?area=GB&format=CSV&redirect"
POSTCODES = RAW / "ons" / "postcodes_london.csv"
LSOA_RENT = PROC / "lsoa_rent_2025.csv"
BEDS = {"Studio": "studio", "One Bedroom": "one"}
STATS = {"Lower quartile": "lq", "Median": "med", "Mean": "mean", "Upper quartile": "uq", "Count of rents": "n"}


def table(sheet, key):
    f = get(XLSX, dest=RAW / "ons" / "londonrentalstats_2025.xlsx")
    t = pd.read_excel(f, sheet_name=sheet, header=2)
    t = t[t["Bedroom Category"].isin(BEDS)].rename(columns={t.columns[0]: key})
    out = {}
    for b, bl in BEDS.items():
        s = t[t["Bedroom Category"] == b].set_index(key)
        for c, cl in STATS.items():
            out[f"{bl}_{cl}"] = pd.to_numeric(s[c].astype(str).str.replace(",", ""), errors="coerce")
    return pd.DataFrame(out)


def postcodes():
    """London postcodes (OS Code-Point Open) placed in their LSOA by location."""
    if POSTCODES.exists():
        return pd.read_csv(POSTCODES)
    import zipfile
    import geopandas as gpd
    from .paths import LSOA
    z = get(CODEPOINT, dest=RAW / "ons" / "codepo_gb.zip", timeout=900)
    cols = ["PC", "PQ", "EA", "NO", "CY", "RH", "LH", "CC", "DC", "WC"]
    parts = []
    with zipfile.ZipFile(z) as zf:
        for area in ("br", "cr", "da", "e", "ec", "en", "ha", "ig", "kt", "n", "nw", "rm", "se", "sm",
                     "sw", "tw", "ub", "w", "wc"):
            with zf.open(f"Data/CSV/{area}.csv") as fh:
                parts.append(pd.read_csv(fh, header=None, names=cols))
    c = pd.concat(parts)
    c = c[c.DC.astype(str).str.startswith("E09") & (c.EA > 0)]
    g = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.EA, c.NO), crs=27700)
    lsoa = gpd.read_file(LSOA)[["LSOA21CD", "geometry"]]
    g = gpd.sjoin(g, lsoa, predicate="within", how="inner")
    p = pd.DataFrame({"PCDS": g.PC.values, "LSOA21CD": g.LSOA21CD.values})
    p["district"] = p.PCDS.str.split(" ").str[0]
    p.to_csv(POSTCODES, index=False)
    return p


def run():
    dist = table("3", "district")
    boro = table("2", "borough")
    p = postcodes()
    print(f"{len(p):,} postcodes in London, {p.district.nunique()} districts; "
          f"ONS rents for {len(dist)} districts")
    share = p.groupby(["LSOA21CD", "district"]).size().rename("k").reset_index()
    share["k"] /= share.groupby("LSOA21CD").k.transform("sum")
    # each LSOA's borough, for the fallback (ONS names; NSPL gives codes)
    from .paths import LSOA
    import geopandas as gpd
    lk = gpd.read_file(LSOA, ignore_geometry=True).set_index("LSOA21CD").LAD22NM
    out = []
    for col in [f"{b}_{s}" for b in BEDS.values() for s in ("lq", "med", "mean")]:
        v = share.district.map(dist[col])
        ok = v.notna()
        w = share.k.where(ok, 0)
        num = (v.fillna(0) * w).groupby(share.LSOA21CD).sum()
        den = w.groupby(share.LSOA21CD).sum()
        s = num / den.replace(0, np.nan)
        src = pd.Series(np.where(s.notna(), "district", ""), index=s.index)
        fb = s.isna()
        s[fb] = lk.reindex(s.index[fb]).map(boro[col]).values
        src[fb & s.notna()] = "borough"
        out += [s.rename(col), src.rename(col + "_src")]
    r = pd.concat(out, axis=1)
    r.index.name = "LSOA21CD"
    r.to_csv(LSOA_RENT)
    print(f"wrote {LSOA_RENT.name}: {len(r):,} LSOAs; one-bed lower quartile from district for "
          f"{(r.one_lq_src == 'district').mean():.0%}, borough {(r.one_lq_src == 'borough').mean():.0%}")
    return r


if __name__ == "__main__":
    run()
