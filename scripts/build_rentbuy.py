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
