"""Every OSM building in Greater London that says something useful about itself -> data/raw/osm_buildings/buildings.parquet.

Price Paid knows a flat is a flat and nothing about the block. OSM often knows how many storeys it has, whether it is tagged as apartments,
and what it is called. The extract is Geofabrik's Greater London file (https://download.geofabrik.de/europe/united-kingdom/england/greater-london-latest.osm.pbf).
Kept: a building with a levels or height tag, a name, or building=apartments. Columns: lat, lon, area_m2, levels, height, btype, name, housename, housenumber, street, postcode, flats.
"""
import pathlib
import osmium
import pandas as pd
import shapely.wkb as wkb

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "osm_buildings" / "greater-london.osm.pbf"
OUT = ROOT / "data" / "raw" / "osm_buildings" / "buildings.parquet"
M_LAT, M_LON = 111_320.0, 111_320.0 * 0.6225   # metres per degree at 51.5N


def num(v):
    try:
        return float(str(v).split(";")[0].replace("m", "").strip())
    except Exception:
        return None


def download():
    """Geofabrik refreshes the Greater London extract daily; fetch it when missing or older than 90 days."""
    import time, urllib.request
    if SRC.exists() and time.time() - SRC.stat().st_mtime < 90 * 86400:
        return
    SRC.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve("https://download.geofabrik.de/europe/united-kingdom/england/greater-london-latest.osm.pbf", SRC)


def main():
    download()
    fac = osmium.geom.WKBFactory()
    rows = []
    fp = osmium.FileProcessor(str(SRC)).with_areas().with_filter(osmium.filter.KeyFilter("building"))
    n = 0
    for o in fp:
        if not o.is_area():
            continue
        t = o.tags
        lv, ht, nm, bt = t.get("building:levels"), t.get("height"), t.get("name"), t.get("building")
        if lv is None and ht is None and nm is None and bt != "apartments":
            continue
        try:
            g = wkb.loads(fac.create_multipolygon(o), hex=True)
        except Exception:
            continue
        c = g.centroid
        rows.append({"lat": c.y, "lon": c.x, "area_m2": g.area * M_LAT * M_LON, "levels": num(lv), "height": num(ht), "btype": bt, "name": nm,
                     "housename": t.get("addr:housename"), "housenumber": t.get("addr:housenumber"), "street": t.get("addr:street"),
                     "postcode": t.get("addr:postcode"), "flats": t.get("building:flats"), "min_level": t.get("building:min_level")})
        n += 1
        if n % 100000 == 0:
            print(n, flush=True)
    df = pd.DataFrame(rows)
    df.to_parquet(OUT)
    print(len(df), "buildings;", int(df.levels.notna().sum()), "with levels;", int(df.name.notna().sum()), "named")


if __name__ == "__main__":
    main()
