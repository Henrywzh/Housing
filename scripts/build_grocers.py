"""Supermarkets for the map: Waitrose and M&S in every format, plus the big chains' full-size stores.

Reads the OSM shops already fetched into data/raw/osm/shops.json and writes
web/data/grocers.json as [[lat, lon, chain, name], ...].

Waitrose, M&S, Co-op, Tesco and Sainsbury's appear in every format (Little Waitrose,
M&S Simply Food, Co-op Food, Tesco Express, Sainsbury's Local). Asda, Morrisons,
Aldi and Lidl keep only their full-size stores (OSM shop=supermarket), so their
petrol-forecourt and "Daily" shops stay off.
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
PREMIUM = {"W", "M", "WF"}
# Co-op: OSM tags its London stores shop=supermarket or shop=convenience more or less at random
# (same format, same size), so every Co-op food store is kept.
ALL_FORMATS = PREMIUM | {"C", "T", "S"}  # Tesco Express and Sainsbury's Local included too
SMALL = ("express", "local", "petrol", "cafe", "café", "news", "outlet", "closed")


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
        if key in ALL_FORMATS:
            # An M&S clothing store, a cafe or a petrol forecourt is not a food shop.
            if r.kind not in ("supermarket", "convenience", "department_store", "greengrocer"):
                continue
            if any(x in lab for x in ("cafe", "café", "outlet", "closed", "petrol")):
                continue
        else:
            if r.kind != "supermarket" or any(s in lab for s in SMALL):
                continue
        rows.append([round(r.lat, 5), round(r.lon, 5), key, r.name or r.brand or ""])
    OUT.write_text(json.dumps(rows, separators=(",", ":"), ensure_ascii=False))
    by = pd.Series([r[2] for r in rows]).value_counts().to_dict()
    print(f"grocers.json: {len(rows)} stores {by}")


if __name__ == "__main__":
    main()
