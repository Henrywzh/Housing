"""Do supply and demand explain which London boroughs' rents rise faster? A borough panel, 2015-2025.

Why a panel. London's rent index has ~19 independent 12-month outcomes, too few to tell supply from
coincidence. Thirty-two boroughs over ten years give ~320 borough-years, and what differs between boroughs
in the same year is mostly local supply and demand, because rates, inflation and national migration hit them
all alike. Year fixed effects remove that common part; what is left says which boroughs outgrow the rest,
not how much London rents rise in total (that is the scenario layer).

Outcome   Rent growth from December t to December t+1 (ONS PIPR, borough level), in %. Also the two-year.
Known at December t (so only what had been published by then):
  rent_yoy     the last twelve months of rent growth in the borough       (a control: persistence)
  pop_g        population growth, mid-year t-2 to t-1 (ONS estimates come out the following summer)
  pay_g        resident median pay growth (ASHE), year t-1 (published in the autumn after)
  intl_net     net international migration into the borough, year to mid t-1 (ONS MYEB3), per 1,000 residents
  int_net      net migration from the rest of the UK (internal), same year, per 1,000 residents
  ll_claims    landlord possession claims (Section 21 accelerated + other private landlord, MoJ), calendar t-1, per 1,000
               residents: a proxy for landlords ending tenancies, the "landlord exit" channel
  supply3      net additional dwellings (MHCLG LT122), average of the three fiscal years to March t-1, per 1,000 residents
  afford       rent as a share of resident pay, relative to the borough's own earlier average (can it keep rising?)
  prs          private-rented share of households, Census 2021 (static: where renting is the market)
All variables are put on the same scale within each year (z-scores), so a coefficient says "a borough one
standard deviation above the others in that year grew rents by this many points more".

Tests. (a) pooled regression with year effects, standard errors clustered by borough; (b) out of sample:
for each year from 2019, fit on earlier years only and see whether the predicted ordering of the boroughs
matches the actual one (Spearman rank correlation), against the ordering "the ones that rose most last year
keep rising". Writes data/processed/radar_rent_panel.json.
"""
import json, pathlib, sys, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
VARS = ["rent_yoy", "pop_g", "intl_net", "int_net", "pay_g", "supply3", "afford", "prs", "ll_claims"]
NAMES = {"rent_yoy": "过去一年租金涨幅（惯性）", "pop_g": "人口增长", "pay_g": "工资增长", "intl_net": "国际净迁入（占人口）", "int_net": "国内净迁入（占人口）",
         "ll_claims": "房东诉讼（占人口）", "supply3": "新增住房（三年平均）", "afford": "租金÷工资（相对自己的平均）", "prs": "私租户占比（2021 普查）"}


def lt122_london():
    """MHCLG Live Table 122 -> one row per London borough and fiscal year, labelled by the year in which it ends (to March)."""
    d = pd.read_excel(RAW / "lt122.ods", engine="odf", sheet_name="LT_122", header=None)
    hdr = [str(h) for h in d.iloc[4]]
    L = d[d[2].astype(str).str.startswith("E09")].copy(); L.columns = hdr
    L = L.rename(columns={"Current ONS code": "code"})
    yrs = [c for c in L.columns if c[:2] == "20" and "-" in c]
    long = L.melt(id_vars="code", value_vars=yrs, var_name="fy", value_name="net")
    long["net"] = pd.to_numeric(long["net"], errors="coerce")
    long["year"] = long["fy"].str[:4].astype(int) + 1
    return long[["code", "year", "net"]]


def load():
    p = pd.read_excel(RAW / "pipr-2026-09.xlsx", sheet_name="Table 1", header=2)
    p = p[p["Area code"].astype(str).str.startswith("E09")].copy()
    p["date"] = pd.to_datetime(p["Time period"])
    p["idx"] = pd.to_numeric(p["Index"], errors="coerce")
    p["rent"] = pd.to_numeric(p["Rental price"], errors="coerce")
    p = p.rename(columns={"Area code": "code", "Area name": "name"})
    dec = p[p.date.dt.month == 12].assign(year=lambda x: x.date.dt.year).set_index(["code", "year"])
    last = p.date.max()
    # outcomes
    g = np.log(dec["idx"]).groupby(level=0).diff() * 100            # Dec t-1 -> Dec t
    out = pd.DataFrame({"name": dec["name"], "rent": dec["rent"], "idx": dec["idx"], "yoy": g})
    out["fwd1"] = out.groupby(level=0)["yoy"].shift(-1)                                  # Dec t -> Dec t+1
    out["fwd2"] = (np.log(out.groupby(level=0)["idx"].shift(-2)) - np.log(out["idx"])) * 100
    # population
    pop = pd.read_csv(RAW / "lad_pop_mye.csv").rename(columns={"DATE_NAME": "year", "GEOGRAPHY_CODE": "code", "OBS_VALUE": "pop"}).set_index(["code", "year"])["pop"]
    popg = np.log(pop).groupby(level=0).diff() * 100                                      # mid t-1 -> mid t
    # pay
    pay = pd.read_csv(RAW / "ashe_resident_all.csv").rename(columns={"DATE_NAME": "year", "GEOGRAPHY_CODE": "code", "OBS_VALUE": "pay"}).set_index(["code", "year"])["pay"]
    payg = np.log(pay).groupby(level=0).diff() * 100
    # supply: fiscal year ending March of `year`; per 1,000 residents of that year
    sup = lt122_london().set_index(["code", "year"])["net"]
    sup_pc = sup / pop.reindex(sup.index) * 1000
    # migration components (ONS MYEB3), year to mid-year
    mb = pd.read_excel(RAW / "demand" / "myeb_2011_2025.xlsx", sheet_name="MYEB3", header=1)
    mb = mb[mb["ladcode23"].astype(str).str.startswith("E09")].set_index("ladcode23")
    comp = {}
    for yr in range(2012, 2026):
        comp[yr] = pd.DataFrame({"intl_net": mb[f"international_in_{yr}"] - mb[f"international_out_{yr}"], "int_net": mb[f"internal_net_{yr}"]})
    comp = pd.concat(comp, names=["year", "code"]).swaplevel().sort_index()
    popm = mb[[f"population_{y}" for y in range(2011, 2026)]]
    popm.columns = range(2011, 2026)
    popm = popm.stack().rename("pop"); popm.index.names = ["code", "year"]
    comp = comp.join(popm.groupby(level=0).shift(1).rename("pop0"), how="left")
    comp["intl_net"] = comp["intl_net"] / comp["pop0"] * 1000
    comp["int_net"] = comp["int_net"] / comp["pop0"] * 1000
    # landlord possession claims, calendar years
    mj = pd.read_csv(RAW / "demand" / "moj" / "LA CSV.csv")
    mj = mj[(mj.possession_action == "Claims") & mj.possession_type.isin(["Accelerated_Landlord", "Private_Landlord"]) & mj.la_code.astype(str).str.startswith("E09")]
    llc = mj.groupby(["la_code", "year"]).value.sum().rename("ll"); llc.index.names = ["code", "year"]
    llc = llc / pop.reindex(llc.index) * 1000
    # private-rented share, Census 2021
    t = pd.read_csv(RAW / "lsoa_tenure.csv")
    lsoa_lad = pd.read_csv(PROC / "lsoa_metrics.csv", usecols=lambda c: c in ("lsoa", "lsoa21cd", "LSOA21CD", "lad", "lad_code", "LAD22CD", "lad22cd")) if (PROC / "lsoa_metrics.csv").exists() else None
    return out, popg, payg, sup_pc, pay, t, lsoa_lad, last, comp, llc


def prs_share(t, lsoa_lad):
    """Private rented share by borough from the Census 2021 LSOA tenure table; the borough is the LSOA code's name prefix
    in the households table's lookup, so use the LSOA -> LAD lookup that the map build already holds."""
    import json as _j
    look = _j.loads((PROC / "lsoa_submarket.geojson").read_text()) if False else None
    return None


def london_annual():
    """London as a whole, one row per year: a short series (13 usable years), so only one-input fits, judged
    leave-one-out against 'rents rise as much as they did last year'. The migration column is the year to mid-year t,
    the rent growth December t -> December t+1 (so migration leads by ~6 months at the start of the window)."""
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import build_radar as br
    import experiments_rent as er
    r = er.london_rent(); r.index = pd.PeriodIndex(r.index, freq="M")
    dec = r[r.index.month == 12]
    g = (np.log(dec).diff() * 100); g.index = g.index.year                        # Dec t-1 -> Dec t, labelled t
    mb = pd.read_excel(RAW / "demand" / "myeb_2011_2025.xlsx", sheet_name="MYEB3", header=1)
    lo = mb[mb["ladcode23"].astype(str).str.startswith("E09")]
    pop = {y: float(lo[f"population_{y}"].sum()) for y in range(2011, 2026)}
    mig = {y: float((lo[f"international_in_{y}"] - lo[f"international_out_{y}"]).sum() / pop[y - 1] * 1000) for y in range(2012, 2026)}
    inn = {y: float(lo[f"international_in_{y}"].sum() / pop[y - 1] * 1000) for y in range(2012, 2026)}
    internal = {y: float(lo[f"internal_net_{y}"].sum() / pop[y - 1] * 1000) for y in range(2012, 2026)}
    sup = lt122_london().groupby("year").net.sum()
    mj = pd.read_csv(RAW / "demand" / "moj" / "LA CSV.csv")
    mj = mj[(mj.possession_action == "Claims") & mj.possession_type.isin(["Accelerated_Landlord", "Private_Landlord"]) & mj.la_code.astype(str).str.startswith("E09")]
    ll = mj.groupby("year").value.sum()
    llq = mj.groupby(["year", "quarter"]).value.sum()
    d_, L, m = br.load()
    fl = L["flat_price"].astype(float); rf = L["rent_flat"].astype(float); mo = m["mort2y75"].reindex(L.index)
    ratio_m = (br.annuity(mo) * 0.75 * fl / rf).dropna()
    ratio = ratio_m.copy(); ratio.index = pd.PeriodIndex(ratio.index, freq="M"); ratio = ratio[ratio.index.month == 12]; ratio.index = ratio.index.year
    D = pd.DataFrame({"g": g, "mig": pd.Series(mig), "ratio": ratio, "sup": {y: sup[y] / pop[y - 1] * 1000 for y in range(2012, 2026) if y in sup.index},
                      "ll": {y: ll.get(y, np.nan) / pop[y - 1] * 1000 for y in range(2012, 2026)}}).loc[2012:2025]
    for c in ("mig", "ratio", "sup", "ll"):
        D[c + "_l"] = D[c].shift(1)
    D["g_prev"] = D["g"].shift(1)
    def fit(d, cols):
        X = np.column_stack([np.ones(len(d))] + [d[c] for c in cols]); return np.linalg.lstsq(X, d["g"], rcond=None)[0]
    def loo(cols):
        d = D.dropna(subset=["g", "g_prev"] + cols); e, nv = [], []
        for t in d.index:
            tr = d.drop(t); b = fit(tr, cols)
            e.append(d.at[t, "g"] - (b[0] + sum(b[i + 1] * d.at[t, c] for i, c in enumerate(cols)))); nv.append(d.at[t, "g"] - d.at[t, "g_prev"])
        return {"n": int(len(d)), "rmse": float(np.sqrt(np.mean(np.square(e)))), "naive": float(np.sqrt(np.mean(np.square(nv)))),
                "resid": {int(t): float(x) for t, x in zip(d.index, e)}}
    models = {"国际净迁入": ["mig_l"], "买房 vs 租房（月供÷租金）": ["ratio_l"], "新增住房": ["sup_l"], "房东诉讼": ["ll_l"],
              "迁入 + 月供÷租金": ["mig_l", "ratio_l"], "迁入 + 新增住房": ["mig_l", "sup_l"], "迁入 + 房东诉讼": ["mig_l", "ll_l"]}
    A = {k: loo(v) | {"cols": v} for k, v in models.items()}
    d1 = D.dropna(subset=["g", "mig_l"]); b = fit(d1, ["mig_l"])
    d2 = d1.drop([2023, 2024, 2025]); b2 = fit(d2, ["mig_l"])
    cur_mig = mig[2025]
    now = float(b[0] + b[1] * cur_mig)
    rm = A["国际净迁入"]["rmse"]
    out = {"table": [{"year": int(y), **{k: (None if pd.isna(v) else float(v)) for k, v in row.items() if not k.endswith("_l") and k != "g_prev"}} for y, row in D.iterrows()],
           "intl_in": inn, "internal": internal, "models": A,
           "mig_fit": {"slope": float(b[1]), "intercept": float(b[0]), "corr": float(d1["mig_l"].corr(d1["g"])), "n": int(len(d1)),
                       "corr_ex_2023_25": float(d2["mig_l"].corr(d2["g"])), "slope_ex": float(b2[1]), "intercept_ex": float(b2[0]),
                       "now_mig": cur_mig, "now": now, "now_ex": float(b2[0] + b2[1] * cur_mig), "lo": now - 1.28 * rm, "hi": now + 1.28 * rm, "rmse": rm,
                       "pairs": [{"year": int(t), "mig": float(row["mig_l"]), "g": float(row["g"])} for t, row in d1.iterrows()]},
           "ratio_now": float(ratio_m.iloc[-1]), "ratio_month": ratio_m.index[-1],
           "ratio_series": [{"ym": k, "v": float(v)} for k, v in ratio_m.loc["2015-01":].items()],
           "claims_q": [{"y": int(y), "q": q, "v": int(v)} for (y, q), v in llq.items() if y >= 2015],
           "supply_now": float(sup.get(2025, np.nan)), "supply_year": 2025}
    # visa applications (Home Office monthly, from January 2022)
    v = pd.read_excel(RAW / "demand" / "visa_monthly.ods", engine="odf", sheet_name="Monthly_Vis_01", header=None, skiprows=4)
    v = v.iloc[:, :9]; v.columns = ["year", "month", "sw", "sw_dep", "hc", "hc_dep", "study", "study_dep", "seasonal"]
    v = v[pd.to_numeric(v["year"], errors="coerce").notna()].copy()
    v["ym"] = pd.to_datetime(v["year"].astype(int).astype(str) + " " + v["month"].astype(str), format="%Y %B", errors="coerce").dt.strftime("%Y-%m")
    v = v.dropna(subset=["ym"]).set_index("ym")
    for c in ("sw", "hc", "study"):
        v[c] = pd.to_numeric(v[c], errors="coerce")
    v["work"] = v["sw"] + v["hc"]
    roll = v[["work", "study"]].rolling(12).sum()
    out["visa"] = {"months": v.index.tolist(), "work": v["work"].tolist(), "study": v["study"].tolist(), "work12": [None if pd.isna(x) else float(x) for x in roll["work"]],
                   "study12": [None if pd.isna(x) else float(x) for x in roll["study"]], "last": v.index[-1]}
    return out


def main():
    out, popg, payg, sup_pc, pay, ten, _, last, comp, llc = load()
    # LSOA -> borough: the per-borough Census population files hold the LSOAs of each borough
    m = pd.concat([pd.read_csv(f, usecols=["GEOGRAPHY_CODE"]).assign(code=f.stem) for f in sorted((RAW / "nomis_pop").glob("E09*.csv")) if f.stat().st_size > 50])
    ten = ten.merge(m, on="GEOGRAPHY_CODE")
    tot = ten[ten.C2021_TENURE_9 == 0].groupby("code").OBS_VALUE.sum()
    prs = ten[ten.C2021_TENURE_9 == 1004].groupby("code").OBS_VALUE.sum() / tot        # private landlord or letting agency; other private rented
    print("tenure codes", sorted(ten.C2021_TENURE_9.unique()), "PRS share range", float(prs.min()), float(prs.max()))
    df = out.copy()
    df["pop_g"] = popg.groupby(level=0).shift(1).reindex(df.index)
    df["pay_g"] = payg.groupby(level=0).shift(1).reindex(df.index)
    df["intl_net"] = comp["intl_net"].groupby(level=0).shift(1).reindex(df.index)
    df["int_net"] = comp["int_net"].groupby(level=0).shift(1).reindex(df.index)
    df["ll_claims"] = llc.groupby(level=0).shift(1).reindex(df.index)
    df["supply3"] = sup_pc.groupby(level=0).transform(lambda s: s.rolling(3, min_periods=2).mean()).groupby(level=0).shift(1).reindex(df.index)
    df["rent_yoy"] = df["yoy"]
    ra = np.log(df["rent"] * 12) - np.log(pay.reindex(df.index))
    ra = ra.groupby(level=0).transform(lambda s: s - s.expanding(min_periods=2).mean().shift(1))
    df["afford"] = ra * 100
    df["prs"] = df.index.get_level_values(0).map(prs)
    df = df.reset_index()
    df = df[df.code != "E09000001"]
    # within-year z-scores
    def z(s):
        sd = s.std(ddof=0)
        return (s - s.mean()) / (sd if sd > 0 else 1)
    Z = df.copy()
    for c in VARS + ["fwd1", "fwd2"]:
        Z[c] = df.groupby("year")[c].transform(z)
    Z = Z[Z.year.between(2015, 2025)]
    res = {"vars": VARS, "names": NAMES, "years": [int(Z.year.min()), int(Z.year.max())]}
    # (a) pooled, clustered by borough
    def ols(d, xs, y):
        d = d.dropna(subset=xs + [y])
        X = np.column_stack([np.ones(len(d))] + [d[x].to_numpy() for x in xs]); Y = d[y].to_numpy()
        XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ Y; e = Y - X @ b
        meat = np.zeros((X.shape[1],) * 2)
        for _, ix in d.groupby("code").indices.items():
            s = X[ix].T @ e[ix]; meat += np.outer(s, s)
        V = XtXi @ meat @ XtXi
        return b, np.sqrt(np.diag(V)), len(d), 1 - (e ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
    res["pooled"] = {}
    for y in ("fwd1", "fwd2"):
        for label, xs in (("all", VARS), ("惯性", ["rent_yoy"]), ("供需", [v for v in VARS if v != "rent_yoy"]), ("供需 + 惯性", VARS)):
            sub = Z[Z.year <= (2024 if y == "fwd1" else 2023)]
            b, se, n, r2 = ols(sub, xs, y)
            res["pooled"][f"{y}|{label}"] = {"xs": xs, "b": b[1:].tolist(), "se": se[1:].tolist(), "n": n, "r2": r2}
    # (b) out of sample by year, ordering of boroughs
    from scipy.stats import spearmanr
    def fitpred(train, test, xs, y):
        tr = train.dropna(subset=xs + [y]); te = test.dropna(subset=xs)
        X = np.column_stack([np.ones(len(tr))] + [tr[x] for x in xs]); b = np.linalg.lstsq(X, tr[y], rcond=None)[0]
        return te.index, np.column_stack([np.ones(len(te))] + [te[x] for x in xs]) @ b
    rows = []
    for y, last_t in (("fwd1", 2024), ("fwd2", 2023)):
        for ty in range(2019, last_t + 1):
            train = Z[(Z.year <= ty - (1 if y == "fwd1" else 2))]            # outcomes known by December ty
            test = Z[Z.year == ty]
            if len(train.dropna(subset=VARS + [y])) < 60:
                continue
            r = {"y": y, "year": ty}
            for label, xs in (("惯性", ["rent_yoy"]), ("供需", [v for v in VARS if v != "rent_yoy"]), ("供需 + 惯性", VARS), ("只用新增住房", ["supply3"]), ("只用国际迁入", ["intl_net"]), ("只用房东诉讼", ["ll_claims"]), ("只用人口增长", ["pop_g"]), ("只用工资增长", ["pay_g"]), ("只用租金÷工资", ["afford"])):
                ix, pr = fitpred(train, test, xs, y)
                ok = test.loc[ix, y].notna()
                r[label] = float(spearmanr(pr[ok.to_numpy()], test.loc[ix, y][ok])[0])
            res.setdefault("oos", []).append(r)
    # summary of oos
    oos = pd.DataFrame(res["oos"])
    res["oos_mean"] = {y: oos[oos.y == y].drop(columns=["y", "year"]).mean().round(3).to_dict() for y in ("fwd1", "fwd2")}
    # the borough ranking now: fit on all, predict the latest origin
    now_year = int(df.year.max())
    cur = Z[Z.year == now_year]
    tr = Z[Z.year <= now_year - 1].dropna(subset=VARS + ["fwd1"])
    xs = [v for v in VARS if v != "rent_yoy"] + ["rent_yoy"]
    X = np.column_stack([np.ones(len(tr))] + [tr[x] for x in xs]); b = np.linalg.lstsq(X, tr["fwd1"], rcond=None)[0]
    cn = cur.dropna(subset=xs)
    res["now_year"] = now_year
    res["now_rank"] = sorted(({"code": r.code, "name": r["name"], "score": float(r_s)} for (_, r), r_s in zip(cn.iterrows(), np.column_stack([np.ones(len(cn))] + [cn[x] for x in xs]) @ b)), key=lambda d: -d["score"])
    res["london"] = london_annual()
    # the live check: the supply-demand reading is for the calendar year after the migration year; how far has that year got?
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import experiments_rent as er
    rr = er.london_rent()
    ly = int(rr.index.max()[:4]); base = f"{ly - 1}-12"
    mths = int(rr.index.max()[5:7])
    ytd = float((np.log(rr[rr.index.max()]) - np.log(rr[base])) * 100)
    res["live"] = {"from": base, "to": rr.index.max(), "months": mths, "ytd": ytd, "ann": ytd * 12 / mths, "year": ly}
    (PROC / "radar_rent_panel.json").write_text(json.dumps(res, ensure_ascii=False, default=float, indent=1))
    print("N borough-years", len(Z.dropna(subset=VARS + ["fwd1"])), "years", res["years"])
    for k, v in res["pooled"].items():
        print(f"{k:16s} n={v['n']:4d} R2={v['r2']:.3f} " + "  ".join(f"{x[:6]}={bb:+.2f}({s:.2f})" for x, bb, s in zip(v["xs"], v["b"], v["se"])))
    print(oos.round(2).to_string())
    print(res["oos_mean"])
    La = res["london"]
    print("London annual: now(mig)", round(La["mig_fit"]["now"], 2), "ex2023-25", round(La["mig_fit"]["now_ex"], 2), "range", round(La["mig_fit"]["lo"], 1), round(La["mig_fit"]["hi"], 1))
    for k, v in La["models"].items():
        print(f"  {k:24s} n={v['n']:2d} LOO RMSE {v['rmse']:.2f} vs naive {v['naive']:.2f}")
    print("visa last", La["visa"]["last"], La["visa"]["work12"][-1], La["visa"]["study12"][-1], La["visa"]["work12"][11], La["visa"]["study12"][11])


if __name__ == "__main__":
    main()
