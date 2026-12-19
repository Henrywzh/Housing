"""Supermarkets for the map: Waitrose and M&S in every format, plus the big chains' full-size stores.

Reads the OSM shops already fetched into data/raw/osm/shops.json and writes
web/data/grocers.json as [[lat, lon, chain, name], ...].

Every chain appears in every food format: Little Waitrose, M&S Simply Food, Co-op Food,
Tesco Express, Sainsbury's Local, Asda Express, Morrisons Daily. (Aldi and Lidl have no
small format in London.) Cafes, petrol forecourts, outlets and non-food stores stay off.
"""
import json
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "osm" / "shops.json"
OUT = ROOT / "web" / "data" / "grocers.json"

# (key, substrings matched against brand|name, lower case). Order matters: first match wins.
CHAINS = [
    ("W", ("waitrose",)),
    ("M", ("marks & spencer", "m&s")),
    ("WF", ("whole foods",)),
    ("T", ("tesco",)),
    ("S", ("sainsbury",)),
    ("A", ("asda",)),
    ("MO", ("morrisons",)),
    ("AL", ("aldi",)),
    ("L", ("lidl",)),
    ("C", ("co-op", "co-operative", "cooperative")),
]
NOT_FOOD = ("cafe", "café", "outlet", "closed", "petrol", "living", "bakery")

def chain_of(lab):
    for key, subs in CHAINS:
        if any(s in lab for s in subs):
            return key
    return None


def main():
    d = pd.DataFrame(json.loads(RAW.read_text()))
    rows = []
    for r in d.itertuples():
        lab = f"{r.brand or ''}|{r.name or ''}".lower()
        key = chain_of(lab)
        if key is None:
            continue
        # An M&S clothing store, Asda Living, a cafe or a petrol forecourt is not a food shop.
        if r.kind not in ("supermarket", "convenience", "department_store", "greengrocer"):
            continue
        if any(x in lab for x in NOT_FOOD):
            continue
        rows.append([round(r.lat, 5), round(r.lon, 5), key, r.name or r.brand or ""])
    OUT.write_text(json.dumps(rows, separators=(",", ":"), ensure_ascii=False))
    by = pd.Series([r[2] for r in rows]).value_counts().to_dict()
    print(f"grocers.json: {len(rows)} stores {by}")


if __name__ == "__main__":
    main()
