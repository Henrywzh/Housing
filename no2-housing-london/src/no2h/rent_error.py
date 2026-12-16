"""How wrong is an LSOA's one-bed rent, and how much will it move by the move date? Measured, not assumed.

uncertainty.py first used an assumed rent error (5% London-wide + 5% local). This module replaces it with
four pieces, each estimated from real data:

1. Sampling. ONS gives the number of lets behind each postcode district's one-bed quartiles. With a
   lognormal fitted to the district's quartiles (sigma = log(UQ / LQ) / 1.349), the standard error of the
   log lower quartile is sigma * sqrt(0.25 * 0.75 / n) / phi(z_0.25) = 1.36 sigma / sqrt(n).
   An LSOA's rent is a postcode-weighted mix of districts (rents.py), so each draw perturbs the districts
   and re-mixes. Where every district was suppressed, rents.py used the borough figure: its error is the
   spread of districts around their borough.
2. Time. ONS Price Index of Private Rents (PIPR), one-bed, monthly by borough since January 2015. The rents
   table covers January-December 2025, the index is known to its latest month, the move is June 2027.
   The known part (latest / 2025 average) is applied per borough. The unknown months are drawn from
   history: one random past window gives every borough's change at once, so the London-wide movement and
   each borough's own movement keep their joint distribution.
3. Market. 5,496 Rightmove one-bed rent adverts seen on 11 October 2026 (from the Housing repository's
   snapshot; only the postcode-district summary is kept here, inputs/rightmove_onebed_district_*.csv).
   For districts with at least 10 adverts, log(advert LQ / ONS LQ moved to 2026 by PIPR): the mean is the
   asking premium; the variance, less both sides' sampling variance, is district error that the ONS table
   carries beyond sampling (composition, asking vs agreed rents, district growth that differs from its
   borough's).
4. Within district. An LSOA gets its districts' figure, but rents differ inside a district. Rents below
   district level are not published; flat sale prices are (Land Registry, 2023-2025). The within-district
   spread of LSOA median log flat prices, less its sampling noise, times the elasticity of district rents
   to district flat prices, gives the LSOA-level rent spread.
"""
import re

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import rents
from .fetch import get
from .paths import LSOA, PROC, RAW, ROOT

PIPR_PAGE = ("https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/"
             "priceindexofprivaterentsukmonthlypricestatistics")
PIPR_FILE = RAW / "ons" / "pipr.xlsx"
LISTINGS = ROOT / "inputs" / "rightmove_onebed_district_2026-10-11.csv"
LISTINGS_DATE = "2026-10"
PPD = RAW / "landregistry" / "ppd_london_flats_2023_2025.csv"
PPD_URL = "http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-{year}.csv"
MOVE = "2027-06"
K_LQ = np.sqrt(0.25 * 0.75) / norm.pdf(norm.ppf(0.25))      # 1.363
IQR_Z = norm.ppf(0.75) - norm.ppf(0.25)                      # 1.349


# ------------------------------------------------------------------------------------------ 1. sampling
def districts():
    """ONS 2025 one-bed quartiles by postcode district, with lognormal sigma and se(log LQ)."""
    t = rents.table("3", "district")[["one_lq", "one_med", "one_uq", "one_n"]].dropna()
    t = t[(t.one_n > 0) & (t.one_uq > t.one_lq)]
    t["sigma"] = np.log(t.one_uq / t.one_lq) / IQR_Z
    t["se_lq"] = K_LQ * t.sigma / np.sqrt(t.one_n)
    return t


def mix():
    """LSOA x district weights (postcode shares among the districts that have a figure) and the borough
    fallback, as rents.py builds the LSOA rent."""
    import geopandas as gpd
    dist = districts()
    p = rents.postcodes()
    sh = p.groupby(["LSOA21CD", "district"]).size().rename("k").reset_index()
    sh = sh[sh.district.isin(dist.index)]
    sh["k"] /= sh.groupby("LSOA21CD").k.transform("sum")
    lk = gpd.read_file(LSOA, ignore_geometry=True).set_index("LSOA21CD")
    r = pd.read_csv(rents.LSOA_RENT, index_col=0)
    fb = r.index[r.one_lq_src == "borough"]
    boro = rents.table("2", "borough").one_lq
    return {"shares": sh, "dist": dist, "fallback": pd.Series(lk.LAD22NM.reindex(fb).map(boro).values, index=fb),
            "borough_name": lk.LAD22NM, "rent": r.one_lq}


def fallback_sd(M):
    """Spread of district LQs around their borough's LQ (log), for LSOAs that got the borough figure."""
    p = rents.postcodes()
    main = p.groupby("district").LSOA21CD.agg(lambda s: s.mode().iloc[0])
    b = M["borough_name"].reindex(main.values).values
    boro = rents.table("2", "borough").one_lq
    dl = np.log(M["dist"].one_lq.reindex(main.index).values / boro.reindex(b).values)
    return float(np.nanstd(dl))


# ---------------------------------------------------------------------------------------------- 2. time
def pipr_file():
    if PIPR_FILE.exists():
        return PIPR_FILE
    import requests
    page = requests.get(PIPR_PAGE, timeout=60).text
    links = re.findall(r'href="(/file\?uri=[^"]*priceindexofprivaterents[^"]*\.xlsx)"', page)
    return get("https://www.ons.gov.uk" + links[0].replace("&amp;", "&"), dest=PIPR_FILE)


def pipr():
    """One-bed rent index, month x borough name (+ 'London' for the region)."""
    t = pd.read_excel(pipr_file(), sheet_name="Table 1", header=2)
    t = t[t["Area code"].astype(str).str.startswith("E09") | (t["Area code"] == "E12000007")]
    t["v"] = pd.to_numeric(t["Index one bed"], errors="coerce")
    w = t.pivot_table(index="Time period", columns="Area name", values="v").sort_index()
    w.index = pd.to_datetime(w.index).to_period("M")
    return w.dropna(how="all")


def growth(I):
    """Known part (latest month / 2025 average) and the number of months still to come to the move."""
    base = I.loc["2025-01":"2025-12"].mean()
    last = I.index.max()
    h = (pd.Period(MOVE, "M") - last).n
    return {"known": I.loc[last] / base, "latest": str(last), "h": h}


def windows(I, h):
    """Every past h-month log change, all boroughs at once (rows = start months)."""
    L = np.log(I)
    return (L.shift(-h) - L).dropna(how="all")


# -------------------------------------------------------------------------------------------- 3. market
def market(I):
    """Advert LQ vs ONS LQ moved to the advert month, by district (>= 10 adverts)."""
    a = pd.read_csv(LISTINGS, index_col=0)
    d = districts()
    p = rents.postcodes()
    M = mix()
    main_lsoa = p.groupby("district").LSOA21CD.agg(lambda s: s.mode().iloc[0])
    b = M["borough_name"].reindex(main_lsoa.values)
    b.index = main_lsoa.index
    b = b.replace({"City of London": "London"})
    up = (I.loc[LISTINGS_DATE] if LISTINGS_DATE in I.index else I.iloc[-1]) / I.loc["2025-01":"2025-12"].mean()
    x = a[a.n >= 10].join(d, how="inner")
    x["borough"] = b.reindex(x.index)
    x["uplift"] = x.borough.map(up)
    x["ons_now"] = x.one_lq * x.uplift
    x["r"] = np.log(x.lq / x.ons_now)
    sig_a = np.log(x.uq / x.lq) / IQR_Z
    x["se_ads"] = K_LQ * sig_a / np.sqrt(x.n)
    noise = x.se_lq ** 2 + x.se_ads ** 2
    w = 1 / noise
    premium = float(np.average(x.r, weights=w))
    tau2 = float(np.mean((x.r - premium) ** 2) - np.mean(noise))
    return {"table": x, "premium": premium, "sd_raw": float(x.r.std()), "noise_sd": float(np.sqrt(noise.mean())),
            "tau": float(np.sqrt(max(tau2, 0))), "n_districts": len(x), "n_ads": int(x.n.sum())}


# ---------------------------------------------------------------------------------------- 4. within district
def ppd():
    if not PPD.exists():
        parts = []
        pc = set(rents.postcodes().PCDS)
        for y in (2023, 2024, 2025):
            f = get(PPD_URL.format(year=y), dest=RAW / "landregistry" / f"pp-{y}.csv", timeout=900)
            t = pd.read_csv(f, header=None, usecols=[1, 2, 3, 4, 14], names=["price", "date", "postcode", "ptype", "ppd_cat"])
            parts.append(t[(t.ptype == "F") & (t.ppd_cat == "A") & t.postcode.isin(pc)][["date", "price", "postcode"]])
        pd.concat(parts).to_csv(PPD, index=False)
    return pd.read_csv(PPD)


def within_district(min_n=10):
    p = rents.postcodes().set_index("PCDS")
    f = ppd()
    f = f.join(p, on="postcode", how="inner")
    f["lp"] = np.log(f.price)
    main = f.groupby("LSOA21CD").district.agg(lambda s: s.mode().iloc[0])
    g = f.groupby("LSOA21CD").lp
    L = pd.DataFrame({"n": g.size(), "med": g.median(), "var": g.var()})
    L["district"] = main
    dmed = f.groupby("district").lp.median()
    L = L[L.n >= min_n]
    L["dev"] = L.med - L.district.map(dmed)
    se2 = (np.pi / 2) * L["var"] / L.n                      # variance of a sample median
    var_true = float(np.mean(L.dev ** 2) - np.mean(se2))
    # elasticity of district one-bed rent to district flat price
    d = districts()
    dn = f.groupby("district").size()
    e = pd.DataFrame({"rent": np.log(d.one_med), "price": dmed}).dropna()
    e = e[(d.one_n.reindex(e.index) >= 50) & (dn.reindex(e.index) >= 50)]
    b = float(np.polyfit(e.price, e.rent, 1)[0])
    return {"lsoas": len(L), "sd_price": float(np.sqrt(max(var_true, 0))), "sd_raw": float(L.dev.std()),
            "elasticity": b, "n_districts": len(e), "sd_rent": b * float(np.sqrt(max(var_true, 0))),
            "table": L, "elasticity_table": e}


# -------------------------------------------------------------------------------------- the error model
class RentModel:
    """Draws of every LSOA's one-bed lower quartile at the move date.

    rent_i = [ sum_k a_ik LQ_k exp(e_k + u_k) ] x known_b x exp(g_b) x exp(v_i)
      e_k ~ N(0, se_lq_k)     district sampling error                 (1)
      known_b, g_b            known growth to date; a past window's growth for the months left   (2)
      u_k ~ N(0, tau)         district error beyond sampling, from the adverts                  (3)
      v_i ~ N(0, sd_within)   LSOA vs its districts                                             (4)
    The asking premium of the adverts is reported, and applied only when premium=True.
    """

    def __init__(self, index, parts=("sampling", "time", "market", "within"), premium=False, seed=0):
        self.parts, self.rng = set(parts), np.random.default_rng(seed)
        M = mix()
        self.M = M
        sh = M["shares"][M["shares"].LSOA21CD.isin(index)]
        self.dist = M["dist"]
        dpos = {k: i for i, k in enumerate(self.dist.index)}
        lpos = {k: i for i, k in enumerate(index)}
        from scipy.sparse import csr_matrix
        self.A = csr_matrix((sh.k.values * self.dist.one_lq.reindex(sh.district).values,
                             (sh.LSOA21CD.map(lpos).values, sh.district.map(dpos).values)),
                            shape=(len(index), len(self.dist)))
        self.index = pd.Index(index)
        fb = M["fallback"].reindex(self.index)
        self.is_fb = fb.notna().values
        self.fb = fb.fillna(0).values
        self.sd_fb = fallback_sd(M)
        I = pipr()
        self.I = I
        G = growth(I)
        self.G = G
        bn = M["borough_name"].reindex(self.index).replace({"City of London": "London"})
        self.bcol = np.array([list(I.columns).index(b) for b in bn])
        self.known = G["known"].reindex(I.columns).values
        W = windows(I, G["h"]).dropna()
        self.W = W.values
        self.mk = market(I)
        self.wd = within_district()
        self.premium = premium

    def base(self):
        """2025 rents, as rents.py: reproduces one_lq."""
        r = np.asarray(self.A @ np.ones(self.A.shape[1])).ravel()
        return np.where(self.is_fb, self.fb, r)

    def nominal_move(self):
        """2025 rents x the known growth to date (no noise)."""
        r = self.base() * self.known[self.bcol]
        return r * (np.exp(self.mk["premium"]) if self.premium else 1)

    def draw(self):
        rng, P, nd, N = self.rng, self.parts, self.A.shape[1], len(self.index)
        e = np.zeros(nd)
        if "sampling" in P:
            e += rng.normal(0, self.dist.se_lq.values)
        if "market" in P:
            e += rng.normal(0, self.mk["tau"], nd)
        r = np.asarray(self.A @ np.exp(e)).ravel()
        fbn = 0
        if "sampling" in P or "market" in P:
            fbn = rng.normal(0, self.sd_fb, N)
        r = np.where(self.is_fb, self.fb * np.exp(fbn), r)
        r = r * self.known[self.bcol]
        if "time" in P:
            r = r * np.exp(self.W[rng.integers(len(self.W))][self.bcol])
        if "within" in P:
            r = r * np.exp(rng.normal(0, self.wd["sd_rent"], N))
        if self.premium:
            r = r * np.exp(self.mk["premium"])
        return r
