"""Where do London private rents go over the next twelve months? Same tests as the price model, on rents.

Series. The ONS Price Index of Private Rents for London, January 2015 onward, chain-linked at ONS to its
predecessor (the Index of Private Housing Rental Prices) for 2005-2014: data/raw/pipr_hist_2025-03.xlsx for the
early years, the current PIPR workbook (already in london_panel.csv) after that. Where the two overlap they are
identical, so the splice is the ONS's own, not ours. 2005-01 to the latest month: ~260 months, but a 12-month
outcome overlaps its neighbours, so ~20 independent outcomes. Rents are smoother than prices, so a model has
less to find and the sample is shorter -- both are reported, not hidden.

Target. y = log change of the London rent index over the next 12 months, in %.
Inputs (what is known at an origin s = the last rent month; lags are conservative, publication is ~1 month for
rents, ~2-3 for the house-price index and earnings, ~1 for the lenders' data):
  rmom12     rent growth over the last 12 months
  rmom3      the last 3 months, annualised (what rents are doing now, against a year ago)
  hp12       London house-price growth over 12 months, known at s-2
  awe12      average weekly earnings growth over 12 months (Great Britain), known at s-2
  cpi12      CPI inflation (annual rate, all items), known at s-1: landlords pass costs on, and rents are
             contracts that are re-priced a year at a time, so inflation a year ago still reaches rents now
  mort       2-year fixed mortgage rate, 75% LTV, known at s-1  (dearer to buy -> more renters -> rent demand up)
  mort_chg6  its change over the preceding 6 months
  rea_gap    rent against earnings, relative to its own average to date (rents cannot outrun pay for ever)
  rp_gap     rent against house prices, relative to its own average to date
Everything else follows experiments_simple.py: expanding window refitted each month, a locked holdout whose
outcomes selection never sees, selection by the one-standard-error rule, Diebold-Mariano tests, and quantile
regression for the range. Writes data/processed/radar_rent.json.
"""
import json, math, pathlib, sys, warnings
import numpy as np
import pandas as pd
from sklearn.linear_model import QuantileRegressor
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_radar as br  # noqa: E402
import experiments_simple as es  # noqa: E402

warnings.filterwarnings("ignore")
H = br.H
es.MIN_TRAIN = 36            # shorter than the price model's 60: the rent record is only 21 years
FIRST = "2010-01"
SEL_END, HOLD_START = "2017-12", "2019-01"          # same split as the price model
ALL = ["rmom12", "rmom3", "hp12", "awe12", "cpi12", "mort", "mort_chg6", "rea_gap", "rp_gap"]
HIST = br.RAW / "pipr_hist_2025-03.xlsx"
HIST_URL = ("https://www.ons.gov.uk/file?uri=/economy/inflationandpriceindices/datasets/"
            "priceindexofprivaterentsukhistoricalseries/26march2025/priceindexofprivaterentsukhistoricalseries.xlsx")


def london_rent():
    """Monthly London rent index, 2005 onward, in the PIPR base. The early part is ONS's IPHRP chain-link."""
    p = pd.read_csv(br.PROC / "london_panel.csv")
    cur = p[p.code == "E12000007"].set_index("ym").sort_index()["rent_index"].dropna()
    if not HIST.exists():                      # data/raw is not in git; the file is a fixed 2005-2025 release
        import urllib.request
        req = urllib.request.Request(HIST_URL, headers={"User-Agent": "housing-research"})
        try:
            HIST.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        except Exception as e:                 # fall back to 2015 onward rather than stop the monthly run
            print(f"  ! could not fetch the 2005-14 rent history ({e}); using 2015 onward")
    if HIST.exists():
        h = pd.read_excel(HIST, sheet_name="Table 1", header=None, skiprows=4)[[0, 13]]
        h.columns = ["d", "v"]
        h["ym"] = pd.to_datetime(h.d, errors="coerce").dt.strftime("%Y-%m")
        h = h.dropna(subset=["ym"]).set_index("ym")["v"].apply(pd.to_numeric, errors="coerce").dropna()
        early = h[h.index < cur.index[0]]
        cur = pd.concat([early, cur])
    return cur


def frame():
    d, L, m = br.load()
    r = london_rent()
    idx = pd.period_range("2005-01", r.index.max(), freq="M").strftime("%Y-%m")
    P = pd.PeriodIndex(idx, freq="M")
    lr = np.log(r.reindex(idx))
    lp = np.log(L["price_index"].reindex(idx))
    aw = np.log(m["awe"].reindex(idx))
    mo = m["mort2y75"].reindex(idx)
    cp = m["cpi"].reindex(idx)
    f = pd.DataFrame(index=idx)
    f["rmom12"] = (lr - lr.shift(12)) * 100
    f["rmom3"] = (lr - lr.shift(3)) * 400
    f["hp12"] = ((lp - lp.shift(12)) * 100).shift(2)
    f["awe12"] = ((aw - aw.shift(12)) * 100).shift(2)
    f["cpi12"] = cp.shift(1)
    f["mort"] = mo.shift(1)
    f["mort_chg6"] = (mo - mo.shift(6)).shift(1)
    g1 = pd.Series((lr - aw.shift(2)) * 100, index=idx)
    f["rea_gap"] = g1 - g1.expanding(min_periods=24).mean()
    g2 = pd.Series((lr - lp.shift(2)) * 100, index=idx)
    f["rp_gap"] = g2 - g2.expanding(min_periods=24).mean()
    f["mom12"] = f["rmom12"]             # the 'same as last year' benchmark reads this column
    f["y"] = (lr.shift(-H) - lr) * 100
    return f, r


def make_models():
    mdl = {}
    mdl["same as last year"] = dict(k=0, kind="naive")
    mdl["zero"] = dict(k=0, kind="zero")
    mdl["long-run mean"] = dict(k=0, kind="mean")
    mdl["last 3 months, annualised"] = dict(k=0, kind="naive3")
    for c in ALL:
        mdl[f"only {c}"] = dict(k=1, kind="ols", cols=[c])
    mdl["momentum (12m + 3m)"] = dict(k=2, kind="ols", cols=["rmom12", "rmom3"])
    mdl["momentum + earnings"] = dict(k=2, kind="ols", cols=["rmom12", "awe12"])
    mdl["momentum + rent/earnings gap"] = dict(k=2, kind="ols", cols=["rmom12", "rea_gap"])
    mdl["momentum + house prices"] = dict(k=2, kind="ols", cols=["rmom12", "hp12"])
    mdl["momentum + CPI"] = dict(k=2, kind="ols", cols=["rmom12", "cpi12"])
    mdl["momentum + earnings + CPI"] = dict(k=3, kind="ols", cols=["rmom12", "awe12", "cpi12"])
    mdl["momentum + earnings + mortgage"] = dict(k=3, kind="ols", cols=["rmom12", "awe12", "mort"])
    mdl["average of the 2- and 3-input models"] = dict(k=3, kind="combo", parts=[
        "momentum + earnings", "momentum + rent/earnings gap", "momentum + house prices", "momentum + CPI", "momentum + earnings + mortgage"])
    mdl["lasso (8 inputs)"] = dict(k=8, kind="lasso", cols=ALL)
    mdl["2 principal components"] = dict(k=2, kind="pca", cols=ALL)
    mdl["ridge (8 inputs)"] = dict(k=8, kind="ridge", cols=ALL)
    return mdl


def predict_all(f, models, origins, idx):
    """es.predict_all with one extra no-fit benchmark."""
    plain = {k: v for k, v in models.items() if v["kind"] != "naive3"}
    P, _ = es.predict_all(f, plain, origins, idx)
    for name, md in models.items():
        if md["kind"] == "naive3":
            P[name] = {s: float(f.at[s, "rmom3"]) for s in origins if not np.isnan(f.at[s, "rmom3"])}
    return P


def main():
    f, r = frame()
    idx = list(f.index)
    origins = [s for s in f.index if s >= FIRST and not np.isnan(f.at[s, "y"])]
    models = make_models()
    P = predict_all(f, models, origins, idx)
    pred = pd.DataFrame(P)
    common = pred.dropna().index
    y = f.loc[common, "y"]
    sel, hold = common[common <= SEL_END], common[common >= HOLD_START]
    last = r.index.max()
    res = {"series": {"from": r.index[0], "to": last, "n": int(len(r)), "source": "ONS PIPR, London, chain-linked to IPHRP before 2015",
                      "yoy_now": float(f.at[last, "rmom12"]), "mom3_now": float(f.at[last, "rmom3"])},
           "first": FIRST, "selection_end": SEL_END, "holdout_start": HOLD_START,
           "n_common": int(len(common)), "n_sel": int(len(sel)), "n_hold": int(len(hold)),
           "common_from": common[0], "common_to": common[-1]}
    # ---- inputs: correlation, VIF
    X = f[ALL].dropna()
    Zs = (X - X.mean()) / X.std()
    vif = {}
    for c in ALL:
        o = [k for k in ALL if k != c]
        A_ = np.column_stack([np.ones(len(Zs)), Zs[o]])
        b = np.linalg.lstsq(A_, Zs[c], rcond=None)[0]
        vif[c] = float(1 / (1 - (1 - ((Zs[c] - A_ @ b) ** 2).sum() / (Zs[c] ** 2).sum())))
    ev = np.linalg.eigvalsh(np.corrcoef(Zs.T))
    res["inputs"] = {"names": ALL, "corr": X.corr().round(2).values.tolist(), "vif": vif, "condition": float(ev.max() / ev.min()),
                     "n_rows": int(len(X)), "n_outcomes_independent": int(len(X) // H),
                     "corr_with_y": f[ALL + ["y"]].dropna().corr()["y"].drop("y").round(2).to_dict()}
    # does each input relate to the outcome in the same way in both halves? (origins whose outcome is known)
    fy = f[ALL + ["y"]].dropna()
    for lab, rows in (("sel", fy.index[(fy.index >= FIRST) & (fy.index <= SEL_END)]), ("hold", fy.index[fy.index >= HOLD_START])):
        res["inputs"]["corr_" + lab] = fy.loc[rows].corr()["y"].drop("y").round(2).to_dict()
    # ---- scores
    table = {}
    for name in models:
        e_all = (y - pred.loc[common, name]).to_numpy()
        e_s = (f.loc[sel, "y"] - pred.loc[sel, name]).to_numpy()
        e_h = (f.loc[hold, "y"] - pred.loc[hold, name]).to_numpy()
        n_s = (f.loc[sel, "y"] - pred.loc[sel, "same as last year"]).to_numpy()
        n_h = (f.loc[hold, "y"] - pred.loc[hold, "same as last year"]).to_numpy()
        table[name] = {"k": models[name]["k"], "rmse_all": es.rmse(e_all), "rmse_sel": es.rmse(e_s), "rmse_hold": es.rmse(e_h),
                       "hit_sel": float((np.sign(pred.loc[sel, name]) == np.sign(f.loc[sel, "y"])).mean()),
                       "hit_hold": float((np.sign(pred.loc[hold, name]) == np.sign(f.loc[hold, "y"])).mean()),
                       "dm_sel_p": es.dm(e_s, n_s)[1] if name != "same as last year" else None,
                       "dm_hold_p": es.dm(e_h, n_h)[1] if name != "same as last year" else None}
    res["models"] = table
    cand = {k: v for k, v in table.items() if k != "same as last year"}
    best = min(cand, key=lambda k: cand[k]["rmse_sel"])
    e_best = (f.loc[sel, "y"] - pred.loc[sel, best]).to_numpy()
    tol = es.lrv_se_rmse(e_best, cand[best]["rmse_sel"])
    ok = [k for k, v in cand.items() if v["rmse_sel"] <= cand[best]["rmse_sel"] + tol]
    chosen = min(ok, key=lambda k: (cand[k]["k"], cand[k]["rmse_sel"]))
    res["selection"] = {"best": best, "best_rmse": cand[best]["rmse_sel"], "one_se": tol, "within": ok, "chosen": chosen,
                        "naive_rmse_sel": table["same as last year"]["rmse_sel"]}
    # ---- quantile regression on the chosen inputs
    qcols = models[chosen].get("cols") or ["rmom3"]          # a no-fit pick (last 3 months) is read as its fitted twin, 'only rmom3'
    if models[chosen]["kind"] in ("combo", "lasso", "pca", "ridge"):
        qcols = models["momentum + earnings"]["cols"]
    res["quantile_inputs"] = qcols
    taus = [0.1, 0.25, 0.5, 0.75, 0.9]
    qrows, bu, br_ = {}, {}, {}
    for s in common:
        k0 = idx.index(s)
        tr = f.iloc[: max(k0 - H + 1, 0)].dropna(subset=qcols + ["y"])
        Xt, yt = tr[qcols].to_numpy(float), tr["y"].to_numpy(float)
        mu, sd = es.z(Xt)
        x0 = ((f.loc[s, qcols].to_numpy(float) - mu) / sd)[None, :]
        qrows[s] = np.sort([float(QuantileRegressor(quantile=t, alpha=0.0, solver="highs").fit((Xt - mu) / sd, yt).predict(x0)[0]) for t in taus])
        bu[s] = np.quantile(yt, taus)
        fn, _ = es.ols_fit(Xt, yt)
        resid = yt - np.array([fn(x) for x in Xt])
        br_[s] = np.sort(fn(f.loc[s, qcols].to_numpy(float)) + np.quantile(resid, taus))

    def pin(qm, rows):
        o = {}
        for j, t in enumerate(taus):
            e = np.array([f.at[s, "y"] - qm[s][j] for s in rows])
            o[str(t)] = float(np.mean(np.maximum(t * e, (t - 1) * e)))
        return {"pinball_mean": float(np.mean(list(o.values()))),
                "cov80": float(np.mean([qm[s][0] <= f.at[s, "y"] <= qm[s][4] for s in rows])),
                "cov50": float(np.mean([qm[s][1] <= f.at[s, "y"] <= qm[s][3] for s in rows])),
                "width80": float(np.mean([qm[s][4] - qm[s][0] for s in rows]))}
    res["quantile"] = {lab: {"quantile regression": pin(qrows, rows), "unconditional history": pin(bu, rows), "OLS + residual quantiles": pin(br_, rows)}
                       for lab, rows in (("selection", sel), ("holdout", hold))}
    # ---- the forecast now: fit on every origin whose outcome is known, read at the latest month
    tr = f.iloc[: len(f) - H].dropna(subset=qcols + ["y"])
    Xt, yt = tr[qcols].to_numpy(float), tr["y"].to_numpy(float)
    x_now = f.loc[last, qcols].to_numpy(float)
    ok_now = not np.isnan(x_now).any()
    if ok_now:
        mu, sd = es.z(Xt)
        qn = np.sort([float(QuantileRegressor(quantile=t, alpha=0.0, solver="highs").fit((Xt - mu) / sd, yt).predict(((x_now - mu) / sd)[None, :])[0]) for t in taus])
        fn, b = es.ols_fit(Xt, yt)
        res["now"] = {"origin": last, "quantile_inputs": qcols, "quantiles": dict(zip(map(str, taus), qn.tolist())),
                      "ols_point": fn(x_now), "ols_coef": dict(zip(["intercept"] + qcols, b.tolist())),
                      "input_values": dict(zip(qcols, x_now.tolist())),
                      "unconditional": dict(zip(map(str, taus), np.quantile(yt, taus).tolist())), "n_train": int(len(tr))}
    else:
        res["now"] = None
    # other readings of the same moment: the fitted linear models, each on all history
    alt = {}
    for nme in ("only rmom3", "momentum + CPI", "momentum + earnings + CPI", "only cpi12", "momentum + earnings"):
        cols = models[nme]["cols"]
        t2 = f.iloc[: len(f) - H].dropna(subset=cols + ["y"])
        xn = f.loc[last, cols].to_numpy(float)
        if not np.isnan(xn).any():
            fn2, _ = es.ols_fit(t2[cols].to_numpy(float), t2["y"].to_numpy(float))
            alt[nme] = fn2(xn)
    res["alt_now"] = alt
    res["now_inputs"] = {c: (None if np.isnan(f.at[last, c]) else float(f.at[last, c])) for c in ALL}
    res["naive_now"] = float(f.at[last, "rmom12"])
    res["record"] = [{"s": s, "y": round(float(f.at[s, "y"]), 2), "naive": round(float(pred.at[s, "same as last year"]), 2),
                      "chosen": round(float(pred.at[s, chosen]), 2), "q10": round(float(qrows[s][0]), 2),
                      "q50": round(float(qrows[s][2]), 2), "q90": round(float(qrows[s][4]), 2)} for s in common]
    # history of the series itself for the page's chart
    yo = (np.log(r) - np.log(r).shift(12)) * 100
    res["history"] = [{"ym": k, "yoy": None if np.isnan(v) else round(float(v), 2)} for k, v in yo.items()]
    (br.PROC / "radar_rent.json").write_text(json.dumps(res, ensure_ascii=False, default=float, indent=1))

    # ---- print
    print(f"rent series {res['series']['from']}..{last} (n={len(r)}), yoy now {res['series']['yoy_now']:.1f}%, last 3m annualised {res['series']['mom3_now']:.1f}%")
    print(f"inputs: {res['inputs']['n_rows']} rows, ~{res['inputs']['n_outcomes_independent']} independent outcomes; max VIF {max(vif.values()):.1f}; condition {res['inputs']['condition']:.0f}")
    print(f"corr with y: {res['inputs']['corr_with_y']}")
    print(f"common origins {common[0]}..{common[-1]} n={len(common)} (selection {len(sel)} to {SEL_END}; holdout {len(hold)} from {HOLD_START})")
    print(f"{'model':40s} k  sel RMSE  hold RMSE  hit(sel/hold)  DM p vs naive (sel/hold)")
    for n_, v in sorted(table.items(), key=lambda kv: kv[1]["rmse_sel"]):
        pp = lambda x: "  -  " if x is None else f"{x:.2f}"
        print(f"  {n_:38s} {v['k']}  {v['rmse_sel']:7.2f}  {v['rmse_hold']:8.2f}   {v['hit_sel']*100:3.0f}%/{v['hit_hold']*100:3.0f}%      {pp(v['dm_sel_p'])}/{pp(v['dm_hold_p'])}")
    print("selection:", res["selection"])
    for lab in ("selection", "holdout"):
        print(lab, {k: (round(v["pinball_mean"], 2), round(v["cov80"], 2), round(v["cov50"], 2), round(v["width80"], 1)) for k, v in res["quantile"][lab].items()})
    print("now", res["now"] and {k: round(v, 1) for k, v in res["now"]["quantiles"].items()}, "naive", round(res["naive_now"], 1))
    print("now inputs", res["now_inputs"])


if __name__ == "__main__":
    main()
