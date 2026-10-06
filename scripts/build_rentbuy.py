"""Data behind the buy-versus-rent page -> web/data/rentbuy.json.

  boroughs   latest flat price and the ONS rents (flat, one-bed) per borough, to give the calculator a starting point
  london     monthly London flat price (UK HPI, from 1995) and rent index (ONS, from 2005) for the historical-window test
  newbuild   what a flat that is sold first as a new build loses against a flat that is not, at its first resale,
             from Price Paid (own repeat-sales pairs; see newbuild_penalty)
  rates      the latest mortgage, gilt, Bank Rate, swap-forward and inflation readings
  sdlt       the Stamp Duty rates the page applies, stated once so they can be checked
"""
import json, pathlib, sys
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, PROC, WEB = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "web" / "data"
sys.path.insert(0, str(pathlib.Path(__file__).parent))


def newbuild_penalty(start_year=2010):
    """Repeat sales of the same flat (same postcode, building number, flat and street). Compare the first resale of a flat that
    was first sold as a new build with the resale of a flat that already was second-hand, both against the borough's own
    flat price index over the same months. The gap between the two medians is what a new build gives up, per hold length."""
    d = pd.read_csv(RAW / "london_ppd.csv", usecols=["date", "price", "postcode", "ptype", "newbuild", "paon", "saon", "street", "district"], dtype=str)
    d = d[d.ptype == "F"].copy()
    d["price"] = d.price.astype(float); d["date"] = pd.to_datetime(d.date)
    for c in ["paon", "saon", "street", "postcode"]:
        d[c] = d[c].fillna("").str.upper().str.strip()
    d = d[(d.saon != "") | (d.paon != "")]
    d["key"] = d.postcode + "|" + d.paon + "|" + d.saon + "|" + d.street
    d = d.sort_values(["key", "date"])
    d["n"] = d.groupby("key").cumcount()
    p = pd.read_csv(PROC / "london_panel.csv", usecols=["name", "ym", "flat_price"]).dropna()
    p["district"] = p.name.str.upper().str.replace("&", "AND")
    idx = p.set_index(["district", "ym"]).flat_price
    d["ym"] = d.date.dt.strftime("%Y-%m")
    d["ix"] = [idx.get((a, b), np.nan) for a, b in zip(d.district, d.ym)]
    g = d.groupby("key")
    d["p2"], d["d2"], d["ix2"], d["nb2"] = g.price.shift(-1), g.date.shift(-1), g.ix.shift(-1), g.newbuild.shift(-1)
    x = d.dropna(subset=["p2", "ix", "ix2"]).copy()
    x["yrs"] = (x.d2 - x.date).dt.days / 365.25
    x["ex"] = (np.log(x.p2 / x.price) - np.log(x.ix2 / x.ix)) * 100
    x = x[(x.yrs >= 1) & (x.yrs < 10.5) & (x.p2 / x.price > 0.3) & (x.p2 / x.price < 3) & (x.nb2 == "N") & (x.date.dt.year >= start_year)]
    x["grp"] = np.where((x.newbuild == "Y") & (x.n == 0), "new", np.where(x.newbuild == "N", "resale", "other"))
    x = x[x.grp != "other"]
    x["b"] = x.yrs.round().astype(int).clip(1, 10)
    rng = np.random.default_rng(1)
    rows = []
    for b, s in x.groupby("b"):
        a, c = s[s.grp == "new"].ex.to_numpy(), s[s.grp == "resale"].ex.to_numpy()
        if len(a) < 200 or len(c) < 200:
            continue
        gap = float(np.median(a) - np.median(c))
        bs = [np.median(rng.choice(a, len(a))) - np.median(rng.choice(c, len(c))) for _ in range(200)]
        rows.append({"years": int(b), "new_median": float(np.median(a)), "resale_median": float(np.median(c)), "gap": gap,
                     "gap_lo": float(np.percentile(bs, 5)), "gap_hi": float(np.percentile(bs, 95)), "n_new": int(len(a)), "n_resale": int(len(c))})
    return {"from": start_year, "pairs_new": int((x.grp == "new").sum()), "pairs_resale": int((x.grp == "resale").sum()), "rows": rows}


def markets(boroughs):
    """Where one-bed-sized flats sell, from Price Paid matched to EPC floor areas (the new-build developments the map already tracks):
    33-58 sq m, sold since 2024. 'existing' here is a resale of a flat in one of those developments, i.e. a recent second-hand flat."""
    d = pd.read_parquet(PROC / "ppd_epc_psf.parquet")
    d = d[(d.date >= "2024-01-01") & d.area_sqm.between(33, 58) & ~d.shared_ownership_likely.fillna(False)]
    sch = pd.read_csv(PROC / "schemes.csv", usecols=["lat", "lon", "sector", "station", "zone", "station_m"])
    com = json.loads((RAW / "commute_gp_0840.json").read_text())
    stn = {s_["n"]: (com.get(f"{s_['y']:.5f},{s_['x']:.5f}") or {}).get("min") for s_ in json.loads((WEB / "stations.json").read_text())}
    # door to Green Park by 08:40 = the station's TfL time + the walk to it (80 m a minute)
    sch["gp"] = [(stn.get(n) + m_ / 80.0) if stn.get(n) is not None else None for n, m_ in zip(sch.station, sch.station_m)]
    sec2mk = d.drop_duplicates("sector").set_index("sector")["market"]
    sch["market"] = sch.sector.map(sec2mk)
    sch = sch.dropna(subset=["market", "gp"])
    rent1 = {b["name"].upper().replace("&", "AND"): b["rent1"] for b in boroughs}
    allx = pd.read_parquet(PROC / "ppd_epc_psf.parquet")
    allx = allx[allx.area_sqm.between(33, 58) & ~allx.shared_ownership_likely.fillna(False) & (allx.build == "existing")].copy()
    allx["y"] = pd.to_datetime(allx.date).dt.year
    out = []
    for mk, g in d.groupby("market"):
        ex, nw = g[g.build == "existing"], g[g.build == "new"]
        if len(g) < 12:
            continue
        sm = sch[sch.market == mk]
        dist = g.district.mode().iloc[0]
        a, b = allx[(allx.market == mk) & allx.y.between(2016, 2018)].psf, allx[(allx.market == mk) & allx.y.between(2025, 2026)].psf
        out.append({"psf_early": float(a.median()) if len(a) >= 10 else None, "psf_late": float(b.median()) if len(b) >= 10 else None, "psf_n": [int(len(a)), int(len(b))],
                    "market": mk, "district": dist.title().replace(" And ", " and "), "rent1_ons": rent1.get(dist),
                    "ex_n": int(len(ex)), "ex_price": float(ex.price.median()) if len(ex) else None, "ex_p25": float(ex.price.quantile(.25)) if len(ex) >= 8 else None, "ex_p75": float(ex.price.quantile(.75)) if len(ex) >= 8 else None,
                    "ex_sqft": float(ex.sqft.median()) if len(ex) else None, "new_n": int(len(nw)), "new_price": float(nw.price.median()) if len(nw) else None, "new_sqft": float(nw.sqft.median()) if len(nw) else None,
                    "gp_min": float(sm.gp.median()) if len(sm) else None, "zone": str(sm.zone.mode().iloc[0]) if len(sm) and sm.zone.notna().any() else None, "station": sm.station.mode().iloc[0] if len(sm) else None})
    return sorted(out, key=lambda m: (m["ex_price"] is None, m["ex_price"] or 0))


# Plots that the developers list at a price the buyer in this brief cannot use. Hand-checked on the developer's own page; add to this
# when one is found, with where it was read.
PLOT_FLAGS = {
    ("Eastman Village", "Florence Apartments"): "Discount Market Sale: 80% of market value, eligible buyers only (barratthomes.co.uk, read 2026-10-06). Not open-market; income and local-connection tests apply and resale is capped at the same discount.",
}


# What the developers' own pages say (read 2026-10-06). Pages mostly omit tenure, lease length, service charge and ground rent:
# those are listed as unknown, not guessed. Developments not in this list have not been read.
DEV_NOTES = {
    "Eastman Village": "Harrow & Wealdstone 站步行 10 分钟（官网）。Florence 的 £271–280k 是 Discount Market Sale（80% 市值，限合格买家）；开放市场一居室：£340k（Robertson，1 楼）、£350k（Barton，2 楼）、£355k（J4，2 楼）。官网没有服务费、租期、面积。",
    "Hendon Waterside": "Hendon 站步行 5 分钟（官网）。Magnolia 1 楼 £350k；Orchid 2 楼 £385k，标注可入住。官网没有租期、服务费、地租。",
    "Streatham Common Junction": "Streatham Common 站步行 2 分钟（官网）。Harrison Court 1 楼 £350k，预计 2027 Q4 / 2028 Q1 交付；3 楼 £370k，预订费 £99。官网没有租期、服务费。",
    "Lightmakers": "Lower Sydenham 站步行 11 分钟（官网）。一居室 £350–362k，2027 年秋季可入住；其中一套标「£17,650 首付补贴」。",
    "Sterling Place": "Motspur Park 站步行 10 分钟，到 Waterloo 24 分钟（官网）。一居室 £375k（3 楼）、£380k（5 楼）。官网没有交付日期、服务费。",
    "Raynes Place": "Raynes Park 站步行 2 分钟，到 Waterloo 27 分钟（官网）。官网写「2027 年推出」，没有价格；£275k 的起价来自汇总，可能是 studio 或共有产权，必须向开发商确认。",
}


# Gross yields that developers' agents advertise to investors. Marketing figures: read them as the top of the plausible range.
# name -> (yield %, who said it, when, link). Only two were found; the other developers' pages give none.
DEV_YIELD = {
    "Eastman Village": (6.0, "Benham & Reeves：「6% 毛收益率租金保证，12 个月，自竣工起」（中介自己出的保证，不是独立估值；另一处旧资料写一居室租金最高 £1,300/月、收益率最高 6.7%，两者对不上）", "页面标注 2026-10", "https://www.benhams.com/new-homes/eastman-village-london/"),
    "Hendon Waterside": (6.4, "Benham & Reeves 与 Foxtons 的预估一居室收益率（Barratt 官网注明：基于至少两份独立估值，不保证）", "2023-11", "https://www.barratthomes.co.uk/new-homes/dev000147-hendon-waterside/"),
}


def station_areas(boroughs, named):
    """Resale prices of flats in buildings that were first sold new in 2013 or later (at most ~13 years old), by nearest station.
    Price Paid has no floor area, so the lower quartile of all flats in those buildings stands in for a one-bed.
    'ann' is the median yearly price change of the same flat between two resales (2016 onward to 2023 onward): it needs repeat sales, so it is often missing."""
    s = pd.read_csv(PROC / "schemes.csv"); s = s[s.first_new >= "2013"]
    st = s.groupby("postcode").agg(station=("station", "first"), zone=("zone", "first"), m=("station_m", "median"))
    d = pd.read_csv(RAW / "london_ppd.csv", usecols=["date", "price", "postcode", "ptype", "newbuild", "paon", "saon", "street", "district"], dtype=str)
    d = d[(d.ptype == "F") & d.postcode.isin(st.index)].copy()
    d["price"] = d.price.astype(float); d["date"] = pd.to_datetime(d.date)
    for c in ["paon", "saon", "street", "postcode"]:
        d[c] = d[c].fillna("").str.upper().str.strip()
    d["key"] = d.postcode + "|" + d.paon + "|" + d.saon + "|" + d.street
    d = d.sort_values(["key", "date"])
    for c in ("station", "zone", "m"):
        d[c] = d.postcode.map(st[c])
    g = d.groupby("key"); d["p2"], d["d2"], d["nb2"] = g.price.shift(-1), g.date.shift(-1), g.newbuild.shift(-1)
    pr = d.dropna(subset=["p2"]); pr = pr[(pr.newbuild == "N") & (pr.nb2 == "N") & (pr.date >= "2016-01-01") & (pr.d2 >= "2023-01-01")]
    pr = pr.assign(yrs=(pr.d2 - pr.date).dt.days / 365.25); pr = pr[(pr.yrs >= 2.5) & (pr.p2 / pr.price > 0.4) & (pr.p2 / pr.price < 2.5)]
    pr["ann"] = ((pr.p2 / pr.price) ** (1 / pr.yrs) - 1) * 100
    rec = d[(d.date >= "2024-01-01") & (d.newbuild == "N")]
    com = json.loads((RAW / "commute_gp_0840.json").read_text())
    stn = {s_["n"]: (com.get(f"{s_['y']:.5f},{s_['x']:.5f}") or {}).get("min") for s_ in json.loads((WEB / "stations.json").read_text())}
    rent1 = {b["name"].upper().replace("&", "AND"): b["rent1"] for b in boroughs}
    out = []
    for sname, x in rec.groupby("station"):
        n = len(x)
        if n < 25 and sname not in named:
            continue
        pp = pr[pr.station == sname]
        dist = x.district.mode().iloc[0]
        gp = stn.get(sname)
        out.append({"station": sname, "zone": str(x.zone.mode().iloc[0]), "district": dist.title().replace(" And ", " and "), "rent1_ons": rent1.get(dist),
                    "buildings": int(x.postcode.nunique()), "n": int(n), "p25": float(x.price.quantile(.25)), "med": float(x.price.median()), "p75": float(x.price.quantile(.75)),
                    "walk_m": float(x.m.median()), "gp_min": (gp + x.m.median() / 80.0) if gp is not None else None,
                    "ann": float(pp.ann.median()) if len(pp) >= 15 else None, "pairs": int(len(pp))})
    return sorted(out, key=lambda a: a["p25"])


def older_stock(boroughs):
    """The named areas whose flats are mostly older conversions: all flats sold since 2024 by postcode sector. Size, age and lease length are not in Price Paid."""
    d = pd.read_csv(RAW / "london_ppd.csv", usecols=["date", "price", "postcode", "ptype", "newbuild", "district"], dtype=str)
    d = d[(d.ptype == "F") & (d.date >= "2024-01-01")].copy(); d["price"] = d.price.astype(float)
    d["sector"] = d.postcode.str.rsplit(" ", n=1).str[0] + " " + d.postcode.str.rsplit(" ", n=1).str[1].str[0]
    rent1 = {b["name"].upper().replace("&", "AND"): b["rent1"] for b in boroughs}
    com = json.loads((RAW / "commute_gp_0840.json").read_text())
    stn = {s_["n"]: (com.get(f"{s_['y']:.5f},{s_['x']:.5f}") or {}).get("min") for s_ in json.loads((WEB / "stations.json").read_text())}
    areas = [("Raynes Park", ["SW20 8", "SW20 0", "SW20 9"], "Raynes Park"), ("Streatham（Common / Hill）", ["SW16 1", "SW16 2", "SW16 5", "SW16 6"], "Streatham Common"),
             ("Harrow-on-the-Hill 周边", ["HA1 1", "HA1 2", "HA1 3"], "Harrow-on-the-Hill"), ("Harrow & Wealdstone 周边", ["HA1 4", "HA3 5", "HA3 7"], "Harrow & Wealdstone"),
             ("Hendon / Colindale（老房）", ["NW4 1", "NW4 2", "NW4 3", "NW9 4", "NW9 6", "NW9 7"], "Hendon"), ("Kidbrooke / Blackheath 边缘", ["SE3 8", "SE9 4", "SE9 6"], "Kidbrooke")]
    out = []
    for name, secs, stname in areas:
        x = d[d.sector.isin(secs)]
        if not len(x):
            continue
        dist = x.district.mode().iloc[0]
        gp = stn.get(stname)
        out.append({"name": name, "sectors": secs, "district": dist.title().replace(" And ", " and "), "rent1_ons": rent1.get(dist), "n": int(len(x)), "newshare": float((x.newbuild == "Y").mean()),
                    "p25": float(x.price.quantile(.25)), "med": float(x.price.median()), "p75": float(x.price.quantile(.75)), "station": stname, "gp_min": (gp + 8) if gp is not None else None})
    return out


def live_developments(boroughs):
    """What the developers are selling now (fetched 2026-10-01): the cheapest one-bed plots where the developer lists plots (Barratt), otherwise the 'from' price on the site."""
    from shapely.geometry import Point, shape
    lad = [(f["properties"]["LAD24NM"], shape(f["geometry"])) for f in json.loads((RAW / "london_lad.geojson").read_text())["features"]]
    rent1 = {b["name"].lower(): b["rent1"] for b in boroughs}
    dv = json.loads((WEB / "devs.json").read_text())
    out = []
    for x in dv["developments"]:
        if not x.get("from"):
            continue
        pt = Point(x["lon"], x["lat"]); name = next((n for n, g in lad if g.contains(pt)), None)
        ones = []
        for p_ in x.get("plots", []):
            if p_.get("beds") in (0, 1) and p_.get("price"):
                flag = PLOT_FLAGS.get((x["name"], p_.get("bld")))
                ones.append({"bld": p_.get("bld"), "beds": p_["beds"], "price": p_["price"], "floor": p_.get("floor"), "flag": flag})
        out.append({"name": x["name"], "dev": x["dev"], "url": x["url"], "from": x["from"], "summary": x.get("summary"), "ready": x.get("ready"), "borough": name, "rent1_ons": rent1.get((name or "").lower()),
                    "gp_min": (x.get("gp") or {}).get("min"), "changes": (x.get("gp") or {}).get("changes"), "plots": ones, "has_plots": bool(x.get("plots")),
                    "nu": [n_[0] if isinstance(n_, list) else n_ for n_ in (x.get("nu") or [])], "fetched": dv["fetched"], "note": DEV_NOTES.get(x["name"]), "mkt_yield": DEV_YIELD.get(x["name"]),
                    "sup": {k: (x.get("sup") or {}).get(k) for k in ("r", "n3", "n3p", "hh")}})
    return sorted(out, key=lambda a: a["from"])


def main():
    p = pd.read_csv(PROC / "london_panel.csv")
    last = p.dropna(subset=["rent1", "flat_price"]).groupby("code").tail(1)
    bor = []
    for _, r in last.iterrows():
        if not str(r.code).startswith("E09"):
            continue
        fp = p[(p.code == r.code) & p.flat_price.notna()].set_index("ym").flat_price
        ten = fp.loc[:r.ym]
        bor.append({"code": r.code, "name": r["name"], "ym": r.ym, "flat_price": float(r.flat_price), "rent_flat": float(r.rent_flat), "rent1": float(r.rent1),
                    "yield_flat": float(r.rent_flat * 12 / r.flat_price * 100),
                    "flat_10y": float((ten.iloc[-1] / ten.loc[f"{int(r.ym[:4]) - 10}{r.ym[4:]}"] - 1) * 100) if f"{int(r.ym[:4]) - 10}{r.ym[4:]}" in ten.index else None})
    bor.sort(key=lambda b: b["name"])
    L = p[p.code == "E12000007"].set_index("ym").sort_index()
    flat = L.flat_price.dropna()
    import experiments_rent as er
    rent = er.london_rent()
    m = pd.read_csv(PROC / "macro_monthly.csv", index_col=0)
    mm = m.dropna(subset=["mort5y75"]).iloc[-1]
    ois = json.loads((PROC / "ois_path.json").read_text())
    out = {"generated": pd.Timestamp.today().strftime("%Y-%m-%d"),
           "boroughs": bor,
           "london": {"flat_from": flat.index[0], "flat": [round(float(v)) for v in flat], "rent_from": rent.index[0], "rent": [round(float(v), 3) for v in rent],
                      "flat_to": flat.index[-1], "rent_to": rent.index[-1]},
           "newbuild": newbuild_penalty(),
           "rent_beta": float(np.polyfit(np.log([q["flat_price"] for q in bor]), np.log([q["rent1"] for q in bor]), 1)[0]),
           "markets": markets(bor),
           "areas": station_areas(bor, {"Harrow & Wealdstone", "Raynes Park", "Streatham Common", "Hendon"}),
           "older": older_stock(bor),
           "devs": live_developments(bor),
           "market_rent": {"rightmove_london_q2_2026": 2791, "rightmove_inner": 3299, "rightmove_outer": 2418, "ons_london_2026_08": float(L.rent.dropna().iloc[-1]), "rightmove_yield_london": 6.0, "btl_2y_fixed": 5.55},
           "rates": {"month": mm.name, "mort2y75": float(mm.mort2y75), "mort2y90": float(mm.mort2y90), "mort5y75": float(mm.mort5y75), "gilt5y": float(mm.gilt5y), "bank_rate": float(mm.bank_rate),
                     "cpi": float(m.cpi.dropna().iloc[-1]), "cpi_month": m.cpi.dropna().index[-1], "ois_path": ois.get("path", [])[:12], "ois_asof": ois.get("asof")},
           "sdlt": {"bands": [[125000, 0.0], [250000, 0.02], [925000, 0.05], [1500000, 0.10], [1e12, 0.12]], "ftb": {"nil_to": 300000, "rate": 0.05, "cap": 500000},
                    "additional": 0.05, "nonres": 0.02}}
    (WEB / "rentbuy.json").write_text(json.dumps(out, ensure_ascii=False))
    nb = out["newbuild"]
    print("boroughs", len(bor), "flat series", out["london"]["flat_from"], out["london"]["flat_to"], "rent series", out["london"]["rent_from"], out["london"]["rent_to"])
    print("new-build pairs", nb["pairs_new"], "resale", nb["pairs_resale"])
    for r in nb["rows"]:
        print(f"  {r['years']:2d}y  new {r['new_median']:+5.1f}  resale {r['resale_median']:+5.1f}  gap {r['gap']:+5.1f}  [{r['gap_lo']:+.1f},{r['gap_hi']:+.1f}]  n={r['n_new']}/{r['n_resale']}")
    print(out["rates"])


if __name__ == "__main__":
    main()
