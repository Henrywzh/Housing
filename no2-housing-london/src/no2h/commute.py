"""Week 4: public transport time from every LSOA to Canary Wharf, arriving 08:40.

    python -m no2h.commute            # station-based times for all LSOAs (no API calls)
    python -m no2h.commute validate   # direct TfL journeys for a random sample, to check them

Two ways, because TfL's keyless quota (HTTP 429 after a few dozen requests) cannot serve
5,000 journeys:

1. **Station-based (all LSOAs).** TfL Journey Planner times to Canary Wharf (arrive 08:40, a
   Thursday) for 602 London stations, in inputs/stations_cw_tfl.csv, asked once in October 2026.
   An LSOA's time is the best over stations within 2 km of: walk (straight-line distance x 1.3
   detour, at 80 m a minute) + that station's time. Buses to a station are not modelled, so
   areas far from rail come out slow; those beyond 2 km of any station are flagged.
2. **Direct (a random sample).** The full door-to-door journey from TfL for a random sample of
   LSOAs, made slowly, to measure the station-based error.

Origin: the household-weighted centre of each LSOA (the weighted mean of its address points from
week 2), i.e. where its homes are, not the polygon's geometric centre.
Engine: TfL Journey Planner, the same one as the TfL app: walk, bus, tube, DLR, Overground,
Elizabeth line, National Rail. Asked to *arrive* by 08:40 on an ordinary Thursday; the shortest
of the journeys it returns is kept, with its number of changes and walking minutes.

No API key is needed at this volume; requests are made a few at a time and back off on 429.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd
import requests

from .paths import ADDRESSES, PROC, RAW

DEST = {"cw": ("940GZZLUCYF", "Canary Wharf")}
DATE, TIME = "20270114", "0840"           # a Thursday in term time
MODES = "tube,dlr,overground,elizabeth-line,national-rail,bus,walking"
CACHE = RAW / "tfl"
COMMUTE = PROC / "lsoa_commute.csv"
ORIGINS = PROC / "lsoa_origins.csv"


def origins():
    if ORIGINS.exists():
        return pd.read_csv(ORIGINS, index_col=0)
    p = pd.read_parquet(ADDRESSES, columns=["x", "y", "w", "LSOA21CD"])
    p = p[p.w > 0]
    g = p.groupby("LSOA21CD")
    o = pd.DataFrame({"x": g.apply(lambda d: np.average(d.x, weights=d.w)),
                      "y": g.apply(lambda d: np.average(d.y, weights=d.w))})
    ll = gpd.GeoSeries(gpd.points_from_xy(o.x, o.y), crs=27700).to_crs(4326)
    o["lat"], o["lon"] = ll.y.values.round(6), ll.x.values.round(6)
    o.to_csv(ORIGINS)
    return o


def plan(lat, lon, to):
    url = f"https://api.tfl.gov.uk/Journey/JourneyResults/{lat},{lon}/to/{to}"
    q = {"date": DATE, "time": TIME, "timeIs": "Arriving", "journeyPreference": "LeastTime", "mode": MODES}
    for wait in (0, 5, 15, 30, 60, 120, 240):
        time.sleep(wait)
        try:
            r = requests.get(url, params=q, headers={"User-Agent": "no2-housing-london (research)"}, timeout=60)
        except requests.RequestException:
            continue
        if r.status_code == 429 or r.status_code >= 500:
            continue
        if r.status_code in (300, 404):     # TfL could not resolve the point: no journey
            return {"min": None}
        r.raise_for_status()
        js = r.json().get("journeys") or []
        if not js:
            return {"min": None}
        j = min(js, key=lambda j: j["duration"])
        ride = [l for l in j["legs"] if l["mode"]["id"] != "walking"]
        return {"min": j["duration"], "changes": max(len(ride) - 1, 0),
                "walk": sum(l["duration"] for l in j["legs"] if l["mode"]["id"] == "walking"),
                "modes": "+".join(sorted({l["mode"]["id"] for l in ride})),
                "route": " > ".join((l.get("routeOptions") or [{}])[0].get("name") or l["mode"]["name"]
                                    for l in ride)}
    return None                               # still failing: left uncached, retried next run


def station_based(max_walk=2000.0, detour=1.3, speed=80.0):
    from .paths import ROOT
    st = pd.read_csv(ROOT / "inputs" / "stations_cw_tfl.csv")
    xy = gpd.GeoSeries(gpd.points_from_xy(st.lon, st.lat), crs=4326).to_crs(27700)
    sx, sy = xy.x.values, xy.y.values
    o = origins()
    d = np.hypot(o.x.values[:, None] - sx[None, :], o.y.values[:, None] - sy[None, :])
    walk = d * detour / speed
    tot = np.where(d <= max_walk, walk + st.cw_min.values[None, :], np.inf)
    best = tot.argmin(axis=1)
    far = ~np.isfinite(tot.min(axis=1))
    tot2 = walk + st.cw_min.values[None, :]          # beyond 2 km: still the best, but flagged
    best[far] = tot2[far].argmin(axis=1)
    t = o.copy()
    t["cw_min"] = tot2[np.arange(len(o)), best].round(1)
    t["cw_station"] = st.station.values[best]
    t["cw_walk_min"] = walk[np.arange(len(o)), best].round(1)
    t["cw_far"] = far
    t.to_csv(COMMUTE)
    print(f"wrote {COMMUTE.name}: {len(t):,} LSOAs; {far.sum()} more than 2 km from any station")
    return t


def validate(n=200, seed=1, pause=6.0):
    """Direct TfL journeys for a random sample of LSOAs, one at a time."""
    o = origins()
    d = CACHE / "cw"
    d.mkdir(parents=True, exist_ok=True)
    sample = o.sample(n, random_state=seed).index
    todo = [c for c in sample if not (d / f"{c}.json").exists()]
    print(f"{len(todo)} of {n} sampled LSOAs still to ask", flush=True)
    for i, code in enumerate(todo, 1):
        res = plan(o.at[code, "lat"], o.at[code, "lon"], DEST["cw"][0])
        if res is not None:
            (d / f"{code}.json").write_text(json.dumps(res))
        if i % 20 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
        time.sleep(pause)


def direct():
    rows = {f.stem: json.loads(f.read_text()) for f in (CACHE / "cw").glob("*.json")}
    return pd.DataFrame.from_dict(rows, orient="index")


def run_direct_all(key="cw", workers=3):
    o = origins()
    to, label = DEST[key]
    d = CACHE / key
    d.mkdir(parents=True, exist_ok=True)
    todo = [c for c in o.index if not (d / f"{c}.json").exists()]
    print(f"{len(o):,} LSOAs, {len(todo):,} still to ask TfL ({label}, arrive {TIME} on {DATE})", flush=True)

    def one(code):
        res = plan(o.at[code, "lat"], o.at[code, "lon"], to)
        if res is not None:
            (d / f"{code}.json").write_text(json.dumps(res))
        return res is not None

    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for ok in ex.map(one, todo):
            done += ok
            if done and done % 250 == 0:
                print(f"  {done:,}/{len(todo):,}", flush=True)
    rows = {f.stem: json.loads(f.read_text()) for f in d.glob("*.json")}
    t = pd.DataFrame.from_dict(rows, orient="index").add_prefix(f"{key}_")
    t.index.name = "LSOA21CD"
    t = o.join(t)
    t.to_csv(COMMUTE)
    print(f"wrote {COMMUTE.name}: {t[f'{key}_min'].notna().sum():,} of {len(t):,} with a journey")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["validate"]:
        validate()
    else:
        station_based()
