"""Hot months and violent crime: the pre-registered test in prereg/15_heat_violence.md.

  temperature()        ERA5 daily max temperature and precipitation, central London, 1991-2026 (Open-Meteo)
  monthly_anomaly(d)   month mean of daily max (and rain total) minus the 1991-2020 mean of that calendar month
  counts()             police.uk records -> LSOA x month x crime type counts, London, Aug 2023 - Jul 2026
  h1(y, anom)          log London total on calendar-month effects + trend + anomaly; Newey-West (3 lags)
  ppml2(Y, X)          Poisson with row (LSOA) and column (month) fixed effects and one regressor
  boot_months(...)     bootstrap over the year-months
"""
import json

import numpy as np
import pandas as pd
import requests

from .paths import LSOA, RAW

TEMP = RAW / "weather" / "era5_london_daily_1991_2026.json"
STREET = RAW / "crime" / "street"
TYPES = ["Violence and sexual offences", "Public order", "Anti-social behaviour", "Robbery",
         "Burglary", "Vehicle crime", "Shoplifting"]


def temperature():
    if not TEMP.exists():
        TEMP.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=180, params={
            "latitude": 51.5074, "longitude": -0.1278, "start_date": "1991-01-01", "end_date": "2026-07-31",
            "daily": "temperature_2m_max,precipitation_sum", "timezone": "Europe/London"})
        r.raise_for_status()
        TEMP.write_text(json.dumps(r.json()["daily"]))
    d = json.loads(TEMP.read_text())
    return pd.DataFrame({"date": pd.to_datetime(d["time"]), "tmax": d["temperature_2m_max"], "rain": d["precipitation_sum"]})


def monthly_anomaly(d):
    m = d.assign(ym=d.date.dt.to_period("M")).groupby("ym").agg(tmax=("tmax", "mean"), rain=("rain", "sum"), n=("tmax", "count"))
    m["month"] = m.index.month
    base = m[(m.index.year >= 1991) & (m.index.year <= 2020)].groupby("month")[["tmax", "rain"]].mean()
    m["anom"] = m.tmax - m.month.map(base.tmax)
    m["rain_anom"] = m.rain - m.month.map(base.rain)
    m.index = m.index.astype(str)
    return m


def counts():
    import geopandas as gpd
    london = sorted(gpd.read_file(LSOA, ignore_geometry=True).LSOA21CD)
    parts = []
    for f in sorted(STREET.glob("*-street.csv")):
        d = pd.read_csv(f, usecols=["Month", "LSOA code", "Crime type"])
        parts.append(d[d["LSOA code"].isin(set(london))])
    d = pd.concat(parts, ignore_index=True)
    c = d.groupby(["Crime type", "LSOA code", "Month"]).size().rename("n").reset_index()
    return c.rename(columns={"Crime type": "type", "LSOA code": "lsoa", "Month": "ym"}), london


def wide(c, typ, lsoas, months):
    """LSOA x month count matrix for one crime type (zeros filled)."""
    q = c[c.type == typ].pivot_table(index="lsoa", columns="ym", values="n", aggfunc="sum")
    return q.reindex(index=lsoas, columns=months).fillna(0).values


# ---------------------------------------------------------------- H1
def newey_west(X, e, lags=3):
    n = len(e)
    XtX_inv = np.linalg.inv(X.T @ X)
    u = X * e[:, None]
    S = u.T @ u
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1)
        G = u[l:].T @ u[:-l]
        S += w * (G + G.T)
    return XtX_inv @ S @ XtX_inv


def h1(logy, anom, month, extra=None, lags=3):
    """OLS of log y on calendar-month dummies, linear trend, anomaly (+ extra columns). Returns dict for the anomaly
    (and any extra) with estimate, NW s.e., one-sided p, % per unit."""
    from scipy import stats
    n = len(logy)
    M = pd.get_dummies(pd.Categorical(month, categories=sorted(set(month))), drop_first=True).values.astype(float)
    cols = [np.ones(n), np.arange(n, dtype=float), np.asarray(anom, float)]
    names = ["const", "trend", "anom"]
    for k, v in (extra or {}).items():
        cols.append(np.asarray(v, float)); names.append(k)
    X = np.column_stack(cols + [M])
    b = np.linalg.lstsq(X, logy, rcond=None)[0]
    e = logy - X @ b
    V = newey_west(X, e, lags)
    df = n - X.shape[1]
    out = {}
    for j, k in enumerate(names):
        if k in ("const", "trend"):
            continue
        se = np.sqrt(V[j, j])
        t = b[j] / se
        out[k] = {"b": b[j], "se": se, "t": t, "p_one_sided": 1 - stats.t.cdf(t, df), "pct": 100 * (np.exp(b[j]) - 1),
                  "lo90": 100 * (np.exp(b[j] - stats.t.ppf(.95, df) * se) - 1), "hi90": 100 * (np.exp(b[j] + stats.t.ppf(.95, df) * se) - 1)}
    out["_n"], out["_df"], out["_resid_sd"] = n, df, e.std(ddof=X.shape[1])
    return out


# ---------------------------------------------------------------- H2
def ppml2(Y, X, tol=1e-9, it=2000):
    """Poisson MLE with row and column fixed effects and one regressor X (same shape as Y), by coordinate ascent.
    Rows with no events are dropped (their fixed effect is -inf and carries no information)."""
    keep = Y.sum(1) > 0
    Y, X = Y[keep], X[keep]
    b, a, g = 0.0, np.log(Y.mean(1) + 1e-12), np.zeros(Y.shape[1])
    for _ in range(it):
        e = np.exp(g[None] + b * X)
        a = np.log(Y.sum(1) / e.sum(1))
        e = np.exp(a[:, None] + b * X)
        g = np.log(Y.sum(0) / e.sum(0))
        mu = np.exp(a[:, None] + g[None] + b * X)
        step = (X * (Y - mu)).sum() / (X * X * mu).sum()
        b += step
        if abs(step) < tol:
            break
    return b


def boot_months(Y, X, n=1000, seed=0):
    rng = np.random.default_rng(seed)
    T = Y.shape[1]
    return np.array([ppml2(Y[:, idx], X[:, idx]) for idx in (rng.integers(0, T, T) for _ in range(n))])
