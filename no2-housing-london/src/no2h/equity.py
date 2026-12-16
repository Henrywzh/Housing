"""Week 5 (RQ3): who lives with more NO2, and does the answer depend on the spatial scale?

Outcome: NO2 (LAEI 2022), measured four ways for each LSOA (week 2): the household-weighted mean
at homes' 20 m cells (`homes_20`), the same over 250 m discs (`homes_250`), the LSOA's area mean
(`area_lsoa`) and its MSOA's area mean (`area_msoa`).

Who lives there (all standardised, so coefficients compare):
  income_dep     IoD 2025 income deprivation rate (share of residents). Only the income domain:
                 the overall IMD contains an air-quality indicator, which would be circular.
  private_rent   % of households renting privately (Census 2021)
  social_rent    % renting from a council or housing association
  minority       % of residents not in a White ethnic group
  rent           log one-bed rent, lower quartile, 2025 (postcode district)
Control:
  centre_km      km from Charing Cross, and its square: inner London is both polluted and
                 different in who lives there, so without it every coefficient measures centrality.

Models: OLS -> Moran's I of its residuals and the LM tests -> spatial lag and spatial error
models (GMM, PySAL spreg). Repeated with each NO2 measure as the outcome, and with the data
aggregated to MSOAs and boroughs (the modifiable areal unit problem).
"""
import numpy as np
import pandas as pd
import geopandas as gpd
from libpysal.weights import Queen, KNN, attach_islands
from esda.moran import Moran
import spreg

from .paths import CENSUS, EXPOSURE, LSOA, LSOA_NO2, MSOA, MSOA_NO2, PROC, RAW
from .rents import LSOA_RENT
from .commute import ORIGINS

IOD = RAW / "iod" / "File_7_IoD2025.csv"
IOD_URL = ("https://assets.publishing.service.gov.uk/media/691ded56d140bbbaa59a2a7d/"
           "File_7_IoD2025_All_Ranks_Scores_Deciles_Population_Denominators.csv")
CHARING_CROSS = (530034, 180381)
X_VARS = ["income_dep", "private_rent", "social_rent", "minority", "rent"]
CONTROLS = ["centre_km", "centre_km2"]


def lsoa_table():
    from .fetch import get
    get(IOD_URL, dest=IOD)
    iod = pd.read_csv(IOD).set_index("LSOA code (2021)")
    ce = pd.read_csv(CENSUS, index_col=0)
    n = pd.read_csv(LSOA_NO2, index_col=0)
    r = pd.read_csv(LSOA_RENT, index_col=0)
    o = pd.read_csv(ORIGINS, index_col=0)
    g = gpd.read_file(LSOA).set_index("LSOA21CD")
    m = pd.read_csv(MSOA_NO2, index_col=0)
    d = pd.DataFrame(index=g.index)
    d["homes_20"] = n.res_mean
    d["homes_250"] = n.res_mean_250
    d["area_lsoa"] = n.area_mean
    d["area_msoa"] = g.MSOA21CD.map(m.area_mean)
    d["income_dep"] = iod["Income Score (rate)"] * 100
    d["private_rent"] = ce.private_rent_pct
    d["social_rent"] = ce.social_rent_pct
    d["minority"] = ce.minority_pct
    d["rent"] = np.log(r.one_lq)
    d["centre_km"] = np.hypot(o.x - CHARING_CROSS[0], o.y - CHARING_CROSS[1]) / 1000
    d["centre_km2"] = d.centre_km ** 2
    d["hh"] = ce.hh
    d["pop"] = ce["pop"]
    d["MSOA21CD"], d["LAD22CD"] = g.MSOA21CD, g.LAD22CD
    return gpd.GeoDataFrame(d, geometry=g.geometry, crs=g.crs).dropna()


def aggregate(d, key):
    """Household-weighted means of everything to a coarser unit; NO2 recomputed the same way."""
    num = [c for c in ["homes_20", "homes_250", "area_lsoa", "income_dep", "private_rent", "social_rent",
                       "minority", "rent", "centre_km"] if c in d]
    w = d.hh
    a = d[num].mul(w, axis=0).groupby(d[key]).sum().div(w.groupby(d[key]).sum(), axis=0)
    a["centre_km2"] = a.centre_km ** 2
    a["hh"] = w.groupby(d[key]).sum()
    geo = d[[key, "geometry"]].dissolve(key)
    return gpd.GeoDataFrame(a, geometry=geo.geometry.reindex(a.index), crs=d.crs)


def weights(g):
    try:
        w = Queen.from_dataframe(g, use_index=True, silence_warnings=True)
        if w.islands:
            w = attach_islands(w, KNN.from_dataframe(g, k=1, use_index=True))
    except Exception:
        w = KNN.from_dataframe(g, k=6, use_index=True)
    w.transform = "r"
    return w


def zscore(df, cols, ref=None):
    """Standardise; with `ref` (the LSOA table), in LSOA standard deviations at every scale, so that a
    coefficient means the same thing (µg/m³ per LSOA s.d.) whether the rows are LSOAs, MSOAs or boroughs."""
    ref = df if ref is None else ref
    return (df[cols] - ref[cols].mean()) / ref[cols].std()


def fit(g, y="homes_20", spatial=True, ref=None, lags=True):
    """OLS (White standard errors), then the spatial diagnostics and the GMM spatial error and lag models."""
    X = zscore(g, X_VARS + CONTROLS, ref)
    Y = g[[y]].values
    names = list(X.columns)
    ols = spreg.OLS(Y, X.values, name_y=y, name_x=names, robust="white")
    out = {"ols": pd.Series(ols.betas[1:, 0], index=names),
           "ols_se": pd.Series(ols.std_err[1:], index=names),
           "ols_p": pd.Series([p for _, p in ols.t_stat[1:]], index=names), "r2": ols.r2, "n": ols.n}
    if spatial:
        w = weights(g)
        res = Moran(ols.u.flatten(), w, permutations=199)
        out["moran"], out["moran_p"] = res.I, res.p_sim
        diag = spreg.OLS(Y, X.values, w=w, spat_diag=True, name_x=names)
        out["lm_error"], out["lm_lag"] = diag.rlm_error[0], diag.rlm_lag[0]   # robust LM statistics
        err = spreg.GM_Error_Het(Y, X.values, w=w, name_x=names)
        k = len(names) + 1
        out["error"] = pd.Series(err.betas[1:k, 0], index=names)
        out["error_se"] = pd.Series(err.std_err[1:k], index=names)
        out["error_p"] = pd.Series([p for _, p in err.z_stat[1:k]], index=names)
        out["lambda"] = float(err.betas[-1, 0])
        if lags:
            lag = spreg.GM_Lag(Y, X.values, w=w, name_x=names)
            out["lag"] = pd.Series(lag.betas[1:k, 0], index=names)
            out["rho"] = float(lag.betas[-1, 0])
    return out


UNITS = {"LSOA": None, "MSOA": "MSOA21CD", "borough": "LAD22CD"}


def maup(d, y="homes_20"):
    """The same two models (OLS and spatial error) at all three units, all in LSOA standard deviations,
    with 95% intervals. Separates the effect of the unit from the effect of changing model or scaling."""
    rows = []
    for unit, key in UNITS.items():
        g = d if key is None else aggregate(d, key)
        f = fit(g, y, ref=d, lags=False)
        for model in ("ols", "error"):
            b, se = f[model], f[f"{model}_se"]
            for v in X_VARS:
                rows.append({"unit": unit, "n": f["n"], "model": model, "var": v, "coef": b[v], "se": se[v],
                             "lo": b[v] - 1.96 * se[v], "hi": b[v] + 1.96 * se[v]})
    return pd.DataFrame(rows)


def own_scale_ols(d, y="homes_20"):
    """The week-5 version for comparison: each unit standardised in its own standard deviations."""
    out = {}
    for unit, key in UNITS.items():
        g = d if key is None else aggregate(d, key)
        out[unit] = fit(g, y, spatial=False)["ols"][X_VARS]
    return pd.DataFrame(out)


def borough_loo(d, y="homes_20", lsoa=True):
    """Drop one borough at a time: borough-level OLS on the other 32, and (lsoa=True) the LSOA spatial
    error model without that borough's LSOAs. Shows whether one borough drives a coefficient."""
    rows = []
    for b in sorted(d.LAD22CD.unique()):
        rest = d[d.LAD22CD != b]
        fb = fit(aggregate(rest, "LAD22CD"), y, spatial=False, ref=d)
        rows.append({"dropped": b, "unit": "borough", "model": "ols", **fb["ols"][X_VARS].to_dict()})
        if lsoa:
            fl = fit(rest, y, ref=d, lags=False)
            rows.append({"dropped": b, "unit": "LSOA", "model": "error", **fl["error"][X_VARS].to_dict()})
    return pd.DataFrame(rows)
