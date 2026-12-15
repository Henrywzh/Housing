"""Week 4 (RQ2): what a renter on a given budget can reach, and what an air-quality condition removes.

One row per LSOA (`table()`):
  cw_min       public-transport minutes to Canary Wharf, arriving 08:40 (station-based, commute.py)
  one_lq       2025 one-bed rent, lower quartile of its postcode districts (rents.py)
  one_med      the same, median (sensitivity)
  no2_homes    household-weighted LAEI 2022 NO2 at its homes (exposure.py, week 2)
  hh, private_rent   households and privately renting households (Census 2021)

A budget B "reaches" an LSOA when its one-bed lower quartile is <= B: at least a quarter of the
one-beds let there in 2025 were within budget. Budgets are London's own one-bed quartiles
(£1,350 / £1,550 / £1,850, same ONS table), not round numbers. Results are counted in LSOAs and
in privately renting households, the people this choice is about.
"""
import numpy as np
import pandas as pd

from .commute import COMMUTE
from .paths import CENSUS, LSOA_NO2
from .rents import LSOA_RENT

BUDGETS = (1350, 1550, 1850)        # London one-bed LQ / median / UQ, ONS 2025
COMMUTES = (30, 45, 60)
AIR = (None, 25, 20)                # no condition; NO2 <= 25; NO2 <= 20 (WHO interim target 3)


def table():
    c = pd.read_csv(COMMUTE, index_col=0)
    r = pd.read_csv(LSOA_RENT, index_col=0)
    n = pd.read_csv(LSOA_NO2, index_col=0)
    ce = pd.read_csv(CENSUS, index_col=0)
    d = (c[["cw_min", "cw_station", "cw_far"]]
         .join(r[["one_lq", "one_med", "one_lq_src"]])
         .join(n[["res_mean", "area_mean"]].rename(columns={"res_mean": "no2_homes", "area_mean": "no2_area"}))
         .join(ce[["hh", "private_rent", "private_rent_pct"]]))
    return d.dropna(subset=["one_lq", "cw_min", "no2_homes"])


def choice_sets(d, rent="one_lq", no2="no2_homes"):
    rows = []
    for T in COMMUTES:
        for B in BUDGETS:
            base = (d.cw_min <= T) & (d[rent] <= B)
            for a in AIR:
                m = base if a is None else base & (d[no2] <= a)
                rows.append({"commute": T, "budget": B, "air": "none" if a is None else f"<= {a}",
                             "lsoas": int(m.sum()), "renters": int(d.private_rent[m].sum())})
    t = pd.DataFrame(rows)
    full = t[t.air == "none"].set_index(["commute", "budget"]).renters
    t["kept"] = t.apply(lambda x: x.renters / full[(x.commute, x.budget)] if full[(x.commute, x.budget)] else np.nan, axis=1)
    return t
