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
           "markets": markets(bor),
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
