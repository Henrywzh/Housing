"""Newer second-hand buildings and what their sales look like -> web/data/buildings.json.

A building is a scheme from build_schemes (a unit postcode with 15+ new-build flat sales since 2016). Price Paid registers a sale
when it legally completes, so the date of a scheme's first new-build sale is close to when the block was finished: that is the
age. Second-hand sales in the same postcode afterwards are the building's resale market. Postcodes that already sold flats
before the scheme (old stock sharing the postcode) are left out, because their resales are not the building's.

For each building:
  liquidity   resales in the last 12 and 24 months, against the flats sold new (turnover), and the date of the latest one
  price       what flats in the building resold for in the last 36 months (low / median / high, and how many fall in 250-390k). Price Paid
              has no bedrooms, so the low end stands in for a one-bed. (EPC floor areas match too few resales per building to use: 21 of 1,183.)
  the owner   flats sold new and since resold: median years held, nominal and annual change, the share resold for less than paid,
              and the change against the borough flat index over the same months (so a rising market does not hide a bad building)
  vs new      the median resale price against the median first-sale price of the same building (same flat mix, no index)
  vs old      second-hand flats sold since 2024 in the same postcode sector but outside these buildings (older stock): median and lower quartile
"""
import json, pathlib, sys
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, PROC, WEB = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "web" / "data"
END = pd.Timestamp("2026-07-31")
T12, T24, T36 = END - pd.DateOffset(months=12), END - pd.DateOffset(months=24), END - pd.DateOffset(months=36)


def med(s, n=1):
    s = pd.Series(s).dropna()
    return float(s.median()) if len(s) >= n else None


def main():
    sch = pd.read_csv(PROC / "schemes.csv")
    sch = sch[~sch.pre_existing_stock].copy()
    com = json.loads((RAW / "commute_gp_0840.json").read_text())
    stn = {s_["n"]: (com.get(f"{s_['y']:.5f},{s_['x']:.5f}") or {}).get("min") for s_ in json.loads((WEB / "stations.json").read_text())}
    sch["gp"] = [(stn.get(n) + m_ / 80.0) if stn.get(n) is not None else None for n, m_ in zip(sch.station, sch.station_m)]

    d = pd.read_csv(RAW / "london_ppd.csv", usecols=["date", "price", "postcode", "ptype", "newbuild", "paon", "saon", "street", "district", "tenure"], dtype=str)
    d = d[d.ptype == "F"].copy()
    d["price"] = d.price.astype(float); d["date"] = pd.to_datetime(d.date)
    for c in ["paon", "saon", "street", "postcode"]:
        d[c] = d[c].fillna("").str.upper().str.strip()
    d["key"] = d.postcode + "|" + d.paon + "|" + d.saon + "|" + d.street
    p = pd.read_csv(PROC / "london_panel.csv", usecols=["name", "ym", "flat_price"]).dropna()
    idx = p.assign(district=p.name.str.upper().str.replace("&", "AND")).set_index(["district", "ym"]).flat_price
    d["ym"] = d.date.dt.strftime("%Y-%m")
    d["ix"] = [idx.get((a, b), np.nan) for a, b in zip(d.district, d.ym)]
    d = d.sort_values(["key", "date"])
    g = d.groupby("key")
    d["p2"], d["d2"], d["ix2"], d["nb2"] = g.price.shift(-1), g.date.shift(-1), g.ix.shift(-1), g.newbuild.shift(-1)
    d["nth"] = g.cumcount()
    d["named"] = (d.saon != "") | (d.paon != "")
    by_pc = {k: v for k, v in d[d.postcode.isin(set(sch.postcode))].groupby("postcode")}
    # older stock by sector (all sizes, flats sold since 2024 outside the buildings)
    d["sector"] = d.postcode.str.extract(r"^(\S+\s\d)")[0]
    oo = d[(d.newbuild == "N") & (d.date >= "2024-01-01") & ~d.postcode.isin(set(sch.postcode))]
    old_all = oo.groupby("sector").price.agg(n="size", med="median", p25=lambda v: v.quantile(.25))

    def frames(s):
        """new-build sales, resales and first-sale-to-resale pairs for one block (postcode)."""
        x = by_pc[s.postcode]
        floor = s.floor
        nw = x[x.newbuild == "Y"]; nw = nw[nw.date >= "2016-01-01"]
        rs = x[(x.newbuild == "N") & (x.date >= s.first_new)]
        rs = rs[rs.price >= floor]
        # flats first sold new in this postcode and later resold
        pr = x[x.named & (x.newbuild == "Y") & (x.nth == 0) & x.p2.notna() & (x.nb2 == "N") & (x.price >= floor) & (x.p2 >= floor)].copy()
        pr["yrs"] = (pr.d2 - pr.date).dt.days / 365.25
        pr = pr[(pr.yrs >= 1) & (pr.p2 / pr.price > 0.3) & (pr.p2 / pr.price < 3)]
        pr["ret"] = (pr.p2 / pr.price - 1) * 100
        pr["ann"] = ((pr.p2 / pr.price) ** (1 / pr.yrs) - 1) * 100
        pr["ex"] = (np.log(pr.p2 / pr.price) - np.log(pr.ix2 / pr.ix)) * 100
        pr["ex_ann"] = pr.ex / pr.yrs
        sus = len(pr) >= 5 and abs(pr.ann.median()) > 12   # a postcode that mixes in an older or converted block: not this building's history
        return nw, rs, (pr.iloc[0:0] if sus else pr), bool(sus), x

    def stats(nw, rs, pr, sus, sector):
        r12, r24, r36 = rs[rs.date > T12], rs[rs.date > T24], rs[rs.date > T36]
        oa = old_all.loc[sector] if sector in old_all.index and old_all.loc[sector, "n"] >= 15 else None
        return {"n_new": int(len(nw)), "n_resale": int(len(rs)), "n12": int(len(r12)), "n24": int(len(r24)), "last_resale": rs.date.max().strftime("%Y-%m") if len(rs) else None,
                "turn12": float(len(r12) / max(len(nw), 1) * 100),
                "n36": int(len(r36)), "p36_lo": float(r36.price.min()) if len(r36) else None, "p36_p25": float(r36.price.quantile(.25)) if len(r36) >= 6 else None,
                "p36_med": med(r36.price, 3), "p36_hi": float(r36.price.max()) if len(r36) else None,
                "in_budget": int(r36.price.between(250000, 390000).sum()), "new_med": float(nw.price.median()) if len(nw) else None,
                "old_n": int(oa["n"]) if oa is not None else None, "old_med": float(oa["med"]) if oa is not None else None, "old_p25": float(oa["p25"]) if oa is not None else None,
                "pairs": int(len(pr)), "suspect": sus, "held": med(pr.yrs, 5), "ret": med(pr.ret, 5), "ann": med(pr.ann, 5), "ex_ann": med(pr.ex_ann, 5),
                "loss": float((pr.ret < 0).mean() * 100) if len(pr) >= 5 else None,
                "years": {int(y): [int(len(q)), float(q.price.median())] for y, q in rs.groupby(rs.date.dt.year) if len(q) >= 1}}

    rows, fr = [], {}
    for _, s in sch.iterrows():
        nw, rs, pr, sus, x = frames(s)
        fr[s.postcode] = (nw, rs, pr, sus)
        if len(rs) < 5:
            continue
        lab = s.label if isinstance(s.label, str) and len(s.label) > 5 and s.label.lower() not in ("flat", "plot", "hero") else \
            (x.paon.mode().iat[0].title() + " " + x.street.mode().iat[0].title()).strip()
        r = {"label": lab, "postcode": s.postcode, "district": x.district.mode().iloc[0].title().replace(" And ", " and "), "sector": s.sector,
             "station": s.station, "zone": str(s.zone), "walk_m": float(s.station_m), "gp_min": None if pd.isna(s.gp) else float(s.gp),
             "first_new": s.first_new[:7], "last_new": s.last_new[:7], "still_new": bool(pd.Timestamp(s.last_new) > T12),
             "tenure": "L" if (x.tenure == "L").mean() > .5 else "F", **stats(nw, rs, pr, sus, s.sector)}
        rows.append(r)

    # developments: the blocks of one project taken together (project_map.csv from build_projects.py)
    projs = []
    pm = PROC / "project_map.csv"
    if pm.exists():
        meta = {q["id"]: q for q in json.loads((PROC / "projects.json").read_text())}
        sch_i = sch.set_index("postcode")
        for pid, g in pd.read_csv(pm).groupby("project"):
            ps = [q for q in g.postcode if q in fr]
            nw = pd.concat([fr[q][0] for q in ps]); rs = pd.concat([fr[q][1] for q in ps]); pr = pd.concat([fr[q][2] for q in ps])
            big = sch_i.loc[ps].sort_values("n_new", ascending=False).iloc[0]
            w = sch_i.loc[ps].n_new
            gps = sch_i.loc[ps].gp
            m = meta[pid]
            st = stats(nw, rs, pr, False, big.sector)
            st.update({"id": pid, "blocks": len(ps), "station": big.station, "zone": str(big.zone), "walk_m": float(big.station_m),
                       "gp_min": float(np.average(gps.dropna(), weights=w[gps.notna()])) if gps.notna().any() else None, "sector": big.sector,
                       "district": by_pc[big.name]["district"].mode().iloc[0].title().replace(" And ", " and "), "lat": m["lat"], "lon": m["lon"],
                       "first_new": m["first"], "last_new": m["last"], "still_new": bool(pd.Timestamp(m["last"]) > T12) if m["last"] else False})
            projs.append(st)
    def rd(o):
        return round(o, 1) if isinstance(o, float) else {k: rd(v) for k, v in o.items()} if isinstance(o, dict) else [rd(v) for v in o] if isinstance(o, list) else o
    rows = [rd(r) for r in rows]
    rows.sort(key=lambda r: -r["n12"])
    projs = [rd(r) for r in projs]
    out = {"generated": pd.Timestamp.today().strftime("%Y-%m-%d"), "end": END.strftime("%Y-%m-%d"), "buildings": rows, "projects": projs}
    (WEB / "buildings.json").write_text(json.dumps(out, ensure_ascii=False))
    # developments for the map: the project description (build_projects.py) with the sales record above, and its blocks
    if projs:
        meta = {q["id"]: q for q in json.loads((PROC / "projects.json").read_text())}
        blk = {r["postcode"]: r for r in rows}
        sch_i = sch.set_index("postcode")
        pj = []
        for st in projs:
            m = meta[st["id"]]
            bl = []
            for pc in m["postcodes"]:
                q = sch_i.loc[pc]; b = blk.get(pc, {})
                bl.append({"pc": pc, "label": b.get("label") or q.label, "n": int(q.n_new), "n24": b.get("n24"), "lo": b.get("p36_lo"), "md": b.get("p36_med"), "f": q.first_new[:7]})
            bl.sort(key=lambda z: -z["n"])
            pj.append(rd({**{k: m[k] for k in ("name", "street", "dev", "dev_name", "dq", "lv_med", "lv_max", "lv_cover", "lv_low", "ap_share", "osm_names", "hv", "dev_hv", "kind") if k in m},
                          **st, "units": m["units"], "first": m["first"], "last": m["last"], "bl": bl}))
        (WEB / "projects.json").write_text(json.dumps(pj, ensure_ascii=False, separators=(",", ":")))
        print("projects.json", len(pj), (WEB / "projects.json").stat().st_size // 1000, "KB")
    df = pd.DataFrame(rows)
    print(len(df), "buildings;", int(df.n24.gt(0).sum()), "with a resale in 24m;", len(projs), "developments")
    print(df[["label", "district", "first_new", "n_new", "n12", "n36", "p36_lo", "p36_med", "in_budget", "new_med", "pairs", "ann", "ex_ann", "loss", "old_med"]].head(15).to_string())


if __name__ == "__main__":
    main()
