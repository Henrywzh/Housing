"""Street-level crime for the map: what kind, which month, and where (to police.uk's anonymised points).

data.police.uk publishes each crime with a month (no day or time), a category, and a location that is
already anonymised: it is moved to the nearest of a fixed set of "snap points" (the middle of a street, a
station, a park, a shopping centre), each covering at least eight postal addresses or none. So "On or near
High Street" is the most exact position that exists in the open data; this script keeps it.

Output, split into ~1 km tiles so the browser loads only what is near the place being looked at:

    web/data/crime/meta.json        months, categories, tile size, tiles present
    web/data/crime/<i>_<j>.json     {"p": [[lon*1e5, lat*1e5, name index], ...], "s": [location names],
                                     "r": [point, month, category, count, point, month, ...]}

No rates, ranks or scores: counts only, as the user asked for.
"""
import json, pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "crime" / "street"
OUT = ROOT / "web" / "data" / "crime"
LON0, LAT0, DLON, DLAT = -0.6, 51.25, 0.0144, 0.009          # ~1 km x 1 km tiles

CATS = ["Violence and sexual offences", "Robbery", "Possession of weapons", "Burglary", "Vehicle crime",
        "Bicycle theft", "Theft from the person", "Other theft", "Criminal damage and arson", "Drugs",
        "Public order", "Anti-social behaviour", "Shoplifting", "Other crime"]


def main():
    files = sorted(SRC.glob("*-street.csv"))
    d = pd.concat([pd.read_csv(f, usecols=["Month", "Longitude", "Latitude", "Location", "LSOA name", "Crime type"],
                               dtype=str) for f in files], ignore_index=True)
    n0 = len(d)
    d = d.dropna(subset=["Longitude", "Latitude"])
    lad = json.loads((ROOT / "data" / "raw" / "london_lad.geojson").read_text())
    boroughs = {f["properties"]["LAD24NM"] for f in lad["features"]}
    d = d[d["LSOA name"].str.replace(r"\s+\d{3}[A-Z]$", "", regex=True).isin(boroughs)]
    d = d[d["Crime type"].isin(CATS)]
    months = sorted(d.Month.unique())
    print(f"{n0:,} records, {len(d):,} kept (London, with a location), {len(months)} months {months[0]}..{months[-1]}")

    d["lon"] = (d.Longitude.astype(float) * 1e5).round().astype(int)
    d["lat"] = (d.Latitude.astype(float) * 1e5).round().astype(int)
    d["Location"] = d.Location.fillna("").str.replace(r"^On or near\s+", "", regex=True)
    d["m"] = d.Month.map({m: i for i, m in enumerate(months)})
    d["c"] = d["Crime type"].map({c: i for i, c in enumerate(CATS)})
    d["ti"] = ((d.lon / 1e5 - LON0) // DLON).astype(int)
    d["tj"] = ((d.lat / 1e5 - LAT0) // DLAT).astype(int)

    g = d.groupby(["ti", "tj", "lon", "lat", "Location", "m", "c"]).size().rename("n").reset_index()
    print(f"{g[['lon', 'lat', 'Location']].drop_duplicates().shape[0]:,} location points, {len(g):,} point-month-category rows")

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*_*.json"):
        f.unlink()
    tiles, sizes = [], []
    for (ti, tj), q in g.groupby(["ti", "tj"]):
        pts = q[["lon", "lat", "Location"]].drop_duplicates().reset_index(drop=True)
        names = sorted(pts.Location.unique())
        nidx = {s: i for i, s in enumerate(names)}
        pidx = {(a, b, s): i for i, (a, b, s) in enumerate(zip(pts.lon, pts.lat, pts.Location))}
        r = np.c_[[pidx[k] for k in zip(q.lon, q.lat, q.Location)], q.m, q.c, q.n].ravel().tolist()
        body = {"p": [[int(a), int(b), nidx[s]] for a, b, s in zip(pts.lon, pts.lat, pts.Location)], "s": names, "r": r}
        txt = json.dumps(body, separators=(",", ":"), ensure_ascii=False)
        (OUT / f"{ti}_{tj}.json").write_text(txt)
        tiles.append(f"{ti}_{tj}"); sizes.append(len(txt))
    meta = {"months": months, "cats": CATS, "lon0": LON0, "lat0": LAT0, "dlon": DLON, "dlat": DLAT, "tiles": tiles,
            "source": "data.police.uk street-level crime, Metropolitan and City of London Police"}
    (OUT / "meta.json").write_text(json.dumps(meta, separators=(",", ":")))
    print(f"{len(tiles)} tiles, {sum(sizes) / 1e6:.1f} MB, largest {max(sizes) / 1e3:.0f} kB, median {np.median(sizes) / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
