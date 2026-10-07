"""Place the HomeViews developments on the map -> data/raw/homeviews/geocode.json.

HomeViews gives a development a name and an outcode, not a position. OpenStreetMap's Nominatim knows most of the named estates ("Royal Wharf", "Colindale Gardens"),
as neighbourhoods, housing areas or streets. One query per development, 1.1 s apart (the service allows one a second), results cached; a hit counts only if it
lies within 4 km of the middle of the development's outcode (taken from the postcode file), so a same-named street across London is not accepted.
"""
import json, os, pathlib, re, time, urllib.parse, urllib.request
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = RAW / "homeviews" / "geocode.json"
# Nominatim asks for a contact: set NOMINATIM_CONTACT rather than writing one into the code.
UA = "housing-research personal project" + (f" ({os.environ['NOMINATIM_CONTACT']})" if os.environ.get("NOMINATIM_CONTACT") else "")
M, K = 111_320.0, 69_300.0


def main():
    hv = json.loads((RAW / "homeviews" / "developments.json").read_text())["developments"]
    pc = pd.read_csv(RAW / "postcodes.csv", usecols=["postcode", "lat", "lon"]).dropna()
    pc["out"] = pc.postcode.str.split(" ").str[0]
    cen = pc.groupby("out")[["lat", "lon"]].median()
    cache = json.loads(OUT.read_text()) if OUT.exists() else {}
    # only the outcodes where a development of new-build flats has been sold, those with residents' reviews first
    proj = ROOT / "data" / "processed" / "projects.json"
    outs = {pc.split(" ")[0] for q in json.loads(proj.read_text()) for pc in q["postcodes"]} if proj.exists() else None
    todo = [h for h in hv if h["slug"] not in cache and (outs is None or h["outcode"] in outs)]
    todo.sort(key=lambda h: -(h.get("reviews") or 0))
    print(len(todo), "to place of", len(hv), flush=True)
    for i, h in enumerate(todo):
        name = re.sub(r",\s*[A-Z]{1,2}\d[A-Z\d]?\s*$", "", h["name"]).strip()
        c = cen.loc[h["outcode"]] if h["outcode"] in cen.index else None
        res = None
        for q in (f"{name}, {h['outcode']}, London",):
            url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 5, "countrycodes": "gb", "viewbox": "-0.55,51.75,0.35,51.25", "bounded": 1})
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                    js = json.loads(r.read())
            except Exception as e:
                js = []
            time.sleep(1.1)
            for r_ in js:
                la, lo = float(r_["lat"]), float(r_["lon"])
                if c is None or np.hypot((la - c.lat) * M, (lo - c.lon) * K) < 4000:
                    res = {"lat": la, "lon": lo, "type": r_.get("type"), "q": q, "found": r_["display_name"][:80]}
                    break
            if res:
                break
        cache[h["slug"]] = res
        if (i + 1) % 50 == 0:
            OUT.write_text(json.dumps(cache)); print(i + 1, "done;", sum(1 for v in cache.values() if v), "placed", flush=True)
    OUT.write_text(json.dumps(cache))
    print(sum(1 for v in cache.values() if v), "of", len(cache), "placed")


if __name__ == "__main__":
    main()
