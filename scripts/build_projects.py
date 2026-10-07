"""Development-level universe -> data/processed/projects.json and project_map.csv.

A postcode that sold 15+ new-build flats since 2016 (build_schemes.py) is a block, not a development: Embassy Gardens is 35 of them, Kidbrooke Village 29.
Here the blocks are joined into developments (postcodes within 180 m of each other whose first new-build sales fall within 3 years), and each
development is described from independent sources:

  size        flats sold new since 2016, number of blocks, years of sale
  name        the street sets written out in build_developments.py, else a developer's own page nearby, else a HomeViews match, else the main street
  developer   the developers' own sites (data/raw/developers.json, barratt.json, scheme_developers.json): a page of theirs within 150 m of a block
  storeys     OpenStreetMap: apartments or 4+ storey buildings within 70 m of each block (levels tag where it is there; the share of blocks that have one)
  reviews     HomeViews resident ratings, matched by outcode and name (data/raw/homeviews/developments.json)
"""
import json, math, pathlib, re, sys
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
M, K = 111_320.0, 69_300.0
LINK_M, LINK_YEARS = 180, 3


def clusters(s):
    xy = np.c_[s.lon * K, s.lat * M]
    fd = pd.to_datetime(s.first_new)
    fy = (fd.dt.year + fd.dt.month / 12).to_numpy()
    par = list(range(len(s)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for i, j in cKDTree(xy).query_pairs(LINK_M):
        if abs(fy[i] - fy[j]) <= LINK_YEARS:
            par[f(i)] = f(j)
    return [f(i) for i in range(len(s))]


def named_streets():
    """street -> development name, from the sets in build_developments.py (hand-written, checked against Price Paid)."""
    try:
        import build_developments as bd
        return {st: nm for nm, sts in bd.DEVELOPMENTS.items() for st in sts}
    except Exception as e:
        print("  no street sets:", e)
        return {}


def dev_points():
    pts = []
    bj = RAW / "barratt.json"
    if bj.exists():
        pts += [("barratt", d["name"], d["lat"], d["lon"], d.get("status")) for d in json.loads(bj.read_text())["developments"] if d.get("lat")]
    dj = RAW / "developers.json"
    names = {"barratt": "Barratt London"}
    if dj.exists():
        o = json.loads(dj.read_text()); names.update(o["developers"])
        pts += [(d["dev"], d["name"], d["lat"], d["lon"], d.get("status")) for d in o["developments"] + o.get("past", []) if d.get("lat") is not None and not d.get("approx")]
    manual = {}
    mj = RAW / "scheme_developers.json"
    if mj.exists():
        m = json.loads(mj.read_text()); names.update(m.get("developers", {})); manual = m["schemes"]
    return pts, names, manual


def osm_levels(s):
    """per scheme postcode: tallest apartments / 4+ storey building within 70 m and the footprint of apartment buildings there."""
    b = pd.read_parquet(RAW / "osm_buildings" / "buildings.parquet")
    b = b[b.btype.isin(["apartments", "residential", "yes", "dormitory"]) | b.levels.notna()].reset_index(drop=True)
    tb = cKDTree(np.c_[b.lon * K, b.lat * M])
    out = []
    for x, y in zip(s.lon * K, s.lat * M):
        c = b.iloc[tb.query_ball_point([x, y], 70)]
        ap = c[(c.btype == "apartments") | (c.levels >= 4)]
        lv = ap.levels.dropna()
        out.append({"lv_max": float(lv.max()) if len(lv) else None, "lv_n": int(len(lv)), "ap_n": int(len(ap)), "ap_area": float(ap.area_m2.sum()),
                    "osm_names": [n for n in ap.name.dropna().unique()[:6]]})
    return out


GENERIC = {"the", "house", "court", "apartments", "apartment", "building", "tower", "point", "lodge", "heights", "at", "and", "of", "by", "new", "london", "road", "street", "way",
           "avenue", "lane", "close", "place", "square", "gardens", "park", "village", "quarter", "quarters", "wharf", "east", "west", "north", "south", "residences", "view", "views", "walk", "mews"}


def toks(t, drop_generic=True):
    w = set(re.findall(r"[a-z]{3,}", (t or "").lower()))
    return {x for x in w if x not in GENERIC} if drop_generic else w


HA = ("l&q", "notting hill", "peabody", "southern housing", "sovereign", "clarion", "metropolitan thames", "a2dominion", "optivo", "hyde", "catalyst", "london borough", "council",
      "origin housing", "network homes", "swan housing", "one housing", "genesis", "riverside", "orbit", "places for people", "guinness")
BTR = ("greystar", "uncle", "realstar", "get living", "vertus", "fizzy", "quintain", "tc living", "tricon", "essential living", "packaged living", "grainger", "moda", "ucl", "student")


def dev_kind(name):
    """'ha' a housing association (mostly affordable and social homes), 'btr' a build-to-rent landlord, 'sale' everything else."""
    t = (name or "").lower()
    if any(k in t for k in HA):
        return "ha"
    if any(k in t for k in BTR):
        return "btr"
    return "sale" if t else None


def match_homeviews(projects, hv, geo=None):
    """The HomeViews development whose name best matches a project's own names (street, blocks, developer's page, OpenStreetMap names) in the same outcode.
    Needs a distinctive word in common (the generic ones -- house, court, quarter ... -- do not count), or the whole HomeViews name is one of the project's words."""
    by_out = {}
    for p in projects:
        for pc in p["postcodes"]:
            by_out.setdefault(pc.split(" ")[0], set()).add(p["id"])
    pid = {p["id"]: p for p in projects}
    best = {}
    for h in hv:
        g = (geo or {}).get(h["slug"])
        if g:
            # placed on the map: the development whose blocks come nearest, within 200 m, or within 500 m when the names share a distinctive word
            name = re.sub(r",\s*[A-Z]{1,2}\d[A-Z\d]?\s*$", "", h["name"]).strip()
            ht = toks(name)
            for p in projects:
                d = min(math.hypot((la - g["lat"]) * M, (lo - g["lon"]) * K) for la, lo in p["_pts"])
                if d > 500:
                    continue
                pt = toks(" ".join([p["name"] or "", p["dev_name"] or "", p["street"]] + p["streets"] + p["labels"] + p["osm_names"]))
                share = bool(ht & pt)
                if d > 200 and not share:
                    continue   # a development 200-500 m away counts only when its name shares a distinctive word with this one
                score = 1.0 - d / 500 + (2.0 if share else 0) + 0.002 * (h.get("reviews") or 0)
                if p["id"] not in best or score > best[p["id"]][0]:
                    best[p["id"]] = (score, h)
    for h in hv:
        if (geo or {}).get(h["slug"]):
            continue
        name = re.sub(r",\s*[A-Z]{1,2}\d[A-Z\d]?\s*$", "", h["name"]).strip()
        ht = toks(name)
        if not ht:
            continue
        for i in by_out.get(h["outcode"], ()):
            p = pid[i]
            pt = toks(" ".join([p["name"] or "", p["dev_name"] or "", p["street"]] + p["streets"] + p["labels"] + p["osm_names"]))
            common = ht & pt
            if not common:
                continue
            score = len(common) / len(ht | pt) + (0.3 if (p["name"] and toks(p["name"]) and toks(p["name"]) <= ht | pt and toks(p["name"]) & ht) else 0) + 0.002 * (h.get("reviews") or 0)
            if i not in best or score > best[i][0]:
                best[i] = (score, h)
    return best


def main():
    s = pd.read_csv(PROC / "schemes.csv")
    s = s[~s.pre_existing_stock].reset_index(drop=True)
    s["cl"] = clusters(s)
    ol = osm_levels(s)
    s["lv_max"], s["lv_n"], s["ap_n"], s["ap_area"] = [o["lv_max"] for o in ol], [o["lv_n"] for o in ol], [o["ap_n"] for o in ol], [o["ap_area"] for o in ol]
    s["osm_names"] = [o["osm_names"] for o in ol]
    streets = named_streets()
    pts, dnames, manual = dev_points()
    hv = []
    hp = RAW / "homeviews" / "developments.json"
    if hp.exists():
        hv = json.loads(hp.read_text())["developments"]
    out, pm = [], []
    for cl, g in s.groupby("cl"):
        lat, lon = float(np.average(g.lat, weights=g.n_new)), float(np.average(g.lon, weights=g.n_new))
        st = g.street.str.upper().value_counts()
        nm = next((streets[x] for x in st.index if x in streets), None)
        # the developer: manual list first, then a page of theirs within 150 m of any block (the nearest wins)
        dev, dev_nm, dq = None, None, 0
        for r in g.itertuples():
            if r.postcode in manual:
                dev, dev_nm, dq = manual[r.postcode]["dev"], manual[r.postcode].get("name"), 3; break
        if dq == 0 and pts:
            best = min(((math.hypot((r.lat - la) * M, (r.lon - lo) * K), k, n) for r in g.itertuples() for k, n, la, lo, _ in pts), default=None)
            if best and best[0] <= 150:
                dev, dev_nm, dq = best[1], best[2], 2
        name = nm or dev_nm or None
        lv = g.lv_max.dropna()
        pid = f"P{len(out) + 1:04d}"
        out.append({"id": pid, "name": name, "street": st.index[0].title(), "streets": [x.title() for x in st.index[:5]], "lat": lat, "lon": lon,
                    "blocks": int(len(g)), "units": int(g.n_new.sum()), "first": g.first_new.min()[:7], "last": g.last_new.max()[:7],
                    "labels": list(g.sort_values("n_new", ascending=False).label.head(6)), "postcodes": list(g.postcode),
                    "dev": dev, "dev_name": dev_nm, "dq": dq,
                    "lv_med": float(lv.median()) if len(lv) else None, "lv_max": float(lv.max()) if len(lv) else None, "lv_cover": float(len(lv) / len(g)),
                    "lv_low": float((lv <= 4).mean()) if len(lv) else None, "ap_share": float((g.ap_n > 0).mean()), "osm_names": sorted({n for x in g.osm_names for n in x})[:8],
                    "borough": None, "_pts": [[float(a), float(b)] for a, b in zip(g.lat, g.lon)]})
        pm += [(p, pid) for p in g.postcode]
    gp = RAW / "homeviews" / "geocode.json"
    geo = {k: v for k, v in json.loads(gp.read_text()).items() if v} if gp.exists() else {}
    if hv:
        best = match_homeviews(out, hv, geo)
        for p in out:
            h = best.get(p["id"])
            if h:
                h = h[1]
                p["hv"] = {k: h.get(k) for k in ("slug", "name", "developer", "rating", "reviews", "management", "facilities", "value", "design", "location", "experience", "homes", "crumbs")}
                p["hv"]["desc"] = (h.get("desc") or "")[:400]
                p["name"] = p["name"] or re.sub(r",\s*[A-Z]{1,2}\d[A-Z\d]?\s*$", "", h["name"]).strip()
                p["dev_hv"] = h.get("developer")
            p["kind"] = dev_kind(p.get("dev_hv") or p["dev_name"] or (dnames.get(p["dev"]) if p["dev"] else None))
        print("  HomeViews matched", sum(1 for p in out if p.get("hv")), "of", len(out), "developments;", len({p["hv"]["slug"] for p in out if p.get("hv")}), "of", len(hv), "HomeViews pages used")
    for p in out:
        p.pop("_pts", None)
    (PROC / "projects.json").write_text(json.dumps(out, ensure_ascii=False))
    pd.DataFrame(pm, columns=["postcode", "project"]).to_csv(PROC / "project_map.csv", index=False)
    df = pd.DataFrame(out)
    print(len(df), "developments from", len(s), "blocks;", int((df.units >= 100).sum()), "with 100+ flats sold new;", int(df.name.notna().sum()), "named;",
          int((df.dq >= 2).sum()), "with a developer;", int(df.lv_med.notna().sum()), "with storeys from OSM")
    print(df.sort_values("units", ascending=False).head(12)[["id", "name", "street", "blocks", "units", "first", "dev", "lv_med", "lv_cover"]].to_string())
    w = df[df.postcodes.apply(lambda p: "W3 8YS" in p)]
    print(w[["id", "name", "street", "blocks", "units", "first", "dev", "lv_med", "lv_max", "lv_cover", "labels", "osm_names"]].to_string())


if __name__ == "__main__":
    main()
