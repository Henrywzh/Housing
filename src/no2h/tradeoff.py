"""P1: rent, commute, NO2 and heat as a multi-objective choice.

One row per LSOA (choice.table() plus heat.lsoa_heat()): one-bed lower-quartile rent 2025, minutes to
Canary Wharf, LAEI 2022 NO2 at homes, surface-temperature anomaly at homes on the 2022 heatwave
afternoons. All four are "less is better".

  pareto()          LSOAs that no other LSOA beats on every objective at once (non-dominated).
  coverage_grid()   privately renting households in LSOAs within budget B and commute T, for a grid of
                    B and T, under an air (and heat) condition: the whole trade-off surface, not three points.
  exchange()        at a reference point (B0, T0): how much more coverage +ΔT minutes buys, and the budget
                    increase that would buy the same coverage at T0 (none, if no budget can).
  commute_needed()  the commute at which LSOAs meeting budget and air condition first hold N renting
                    households: "how much longer a commute does cleaner air cost?"

Coverage counts privately renting households (Census 2021) in qualifying LSOAs, a proxy for how much of the
rental market a renter can choose from, not a count of vacant flats. Years differ (2021 households, 2022 air
and heat, 2025 rents, 2027 timetable), so this is a scenario built on recent data, not a forecast.
"""
import numpy as np
import pandas as pd

from . import choice
from .heat import HEAT_LSOA

OBJ = ["one_lq", "cw_min", "no2_homes", "lst"]
LABEL = {"one_lq": "rent", "cw_min": "commute", "no2_homes": "NO₂", "lst": "surface heat"}


def table():
    d = choice.table().join(pd.read_csv(HEAT_LSOA, index_col=0)[["lst"]])
    return d.dropna(subset=OBJ)


def hot_cut(d, q=0.75):
    """Surface-heat threshold: the household-weighted q-quantile of LSOAs (the 'hottest quarter')."""
    o = np.argsort(d.lst.values)
    cw = np.cumsum(d.hh.values[o]) / d.hh.sum()
    return float(d.lst.values[o][np.searchsorted(cw, q)])


def pareto(d, objs=OBJ):
    """Boolean mask of non-dominated rows (minimise every objective)."""
    v = d[objs].to_numpy(float)
    keep = np.ones(len(v), bool)
    for i in range(len(v)):
        if not keep[i]:
            continue
        dom = np.all(v <= v[i], axis=1) & np.any(v < v[i], axis=1)
        if dom.any():
            keep[i] = False
        else:   # i survives: drop everything i dominates
            keep &= ~(np.all(v[i] <= v, axis=1) & np.any(v[i] < v, axis=1))
            keep[i] = True
    return pd.Series(keep, index=d.index)


def coverage_grid(d, no2=None, heat=None, budgets=range(1100, 2401, 50), commutes=range(20, 76, 5),
                  rent="one_lq"):
    ok = np.ones(len(d), bool)
    if no2 is not None:
        ok &= d.no2_homes.values <= no2
    if heat is not None:
        ok &= d.lst.values < heat
    R = np.array([[d.private_rent.values[ok & (d[rent].values <= B) & (d.cw_min.values <= T)].sum()
                   for B in budgets] for T in commutes])
    return pd.DataFrame(R, index=pd.Index(list(commutes), name="commute"), columns=pd.Index(list(budgets), name="budget"))


def exchange(grid, B0=1550, T0=45, dT=15, dB=300):
    """Coverage at (B0, T0); with +dT minutes; with +£dB; and the smallest budget at T0 that matches +dT."""
    base = grid.at[T0, B0]
    more_t = grid.at[T0 + dT, B0]
    more_b = grid.at[T0, B0 + dB]
    row = grid.loc[T0]
    hit = row[row >= more_t]
    return {"base": base, "plus_time": more_t, "plus_money": more_b,
            "time_gain": more_t / base - 1 if base else np.nan, "money_gain": more_b / base - 1 if base else np.nan,
            "budget_matching_time": float(hit.index.min()) if len(hit) else None,
            "max_at_T0": row.max()}


def commute_needed(d, no2, budget, n=10_000, rent="one_lq"):
    m = (d[rent] <= budget) & (d.no2_homes <= no2)
    s = d[m].sort_values("cw_min")
    c = s.private_rent.cumsum()
    return float(s.cw_min[c >= n].iloc[0]) if (c >= n).any() else np.nan
