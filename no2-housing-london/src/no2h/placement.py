"""P2: where should new monitoring sites go, if the aim is a model that is right where people live?

The land-use regression learns from the places it is trained on. If the training sites do not cover the
conditions homes are in (far from main roads, low traffic, suburban density), the model extrapolates there.
So treat site selection as a facility-location (p-median) problem in feature space:

    choose k new sites S from candidate locations C to minimise
        sum over homes h of  w_h * min over sites s in (existing ∪ S) of || f(h) - f(s) ||

where f is the LUR's 18 standardised features and w_h household weights. The objective is monotone and
submodular, so adding sites greedily is within (1 - 1/e) of the best possible choice.

The test is real, not simulated: the candidates are the boroughs' diffusion tubes, which have measured
2022 values. For each strategy, add k tubes to the 80 monitors, refit the LUR, and score it on the tubes
that were not added, weighted to where homes are (sampling.tube_scores). Strategies:
  greedy     the p-median choice above
  random     k tubes at random (50 draws)
  roadside   k roadside tubes at random (50 draws): more of what the network already has
  worst      the k tubes with the highest NO2: placing monitors where pollution is expected to be worst

In `compare` each strategy is scored on the tubes it did not add, so the test sets differ slightly between
strategies. `compare_fixed` removes that: each split fixes one test set of tubes, every strategy chooses only from
the other tubes, and all are scored on the same test tubes. Splits are spatial (whole clusters of tubes held out,
so a chosen tube never sits next to a test tube in the same cluster) or random, repeated.
"""
import numpy as np
import pandas as pd

from . import models, sampling


def standardise(D, n_homes=20_000, seed=1):
    h = D["Xh"]
    mu, sd = h.mean(), h.std().replace(0, 1)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(h), n_homes, replace=False)
    z = lambda X: ((X - mu) / sd).to_numpy("float32")
    return z(D["Xs"]), z(D["Xt"]), z(h.iloc[idx])


def _dist(A, B, chunk=2000):
    out = np.empty((len(A), len(B)), "float32")
    for i in range(0, len(A), chunk):
        a = A[i:i + chunk]
        out[i:i + chunk] = np.sqrt(np.maximum((a ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * a @ B.T, 0))
    return out


def greedy(D, k, cand=None, Z=None):
    """Greedy p-median choice of k tubes; cand restricts the candidates (tube indices)."""
    Zs, Zt, Zh = standardise(D) if Z is None else Z
    cand = np.arange(len(Zt)) if cand is None else np.asarray(cand)
    cur = _dist(Zh, Zs).min(axis=1)                  # each home's distance to its nearest monitor
    Dc = _dist(Zt[cand], Zh)                         # candidates x homes
    chosen, obj = [], [float(cur.mean())]
    for _ in range(k):
        gain = np.maximum(cur[None] - Dc, 0).sum(axis=1)
        gain[chosen] = -1
        c = int(gain.argmax())
        chosen.append(c)
        cur = np.minimum(cur, Dc[c])
        obj.append(float(cur.mean()))
    return list(cand[chosen]), obj


def score_with(D, add):
    """Refit the LUR on the monitors plus tubes `add`, score on the remaining tubes and at homes."""
    s, t = D["sites"], D["tubes"]
    rest = np.setdiff1d(np.arange(len(t)), add)
    X = pd.concat([D["Xs"], D["Xt"].iloc[add]], ignore_index=True)
    y = np.r_[s.no2.values, t.no2.values[add]]
    m = models.fit_lur(X, y)
    tr = t.iloc[rest].reset_index(drop=True)
    tr["w_home"] = tr.w_home / tr.w_home.mean()
    out = sampling.tube_scores(m.predict(D["Xt"].iloc[rest]), tr)
    out.update(sampling.home_scores(m.predict(D["Xh"])))
    return out


def compare(D, ks=(10, 20, 40), draws=50, seed=0):
    rng = np.random.default_rng(seed)
    t = D["tubes"]
    road = np.where(t.site_type == "roadside")[0]
    order, obj = greedy(D, max(ks))
    rows = [{"strategy": "none", "k": 0, **score_with(D, np.array([], int))}]
    for k in ks:
        rows.append({"strategy": "greedy", "k": k, **score_with(D, np.array(order[:k]))})
        rows.append({"strategy": "worst", "k": k, **score_with(D, np.argsort(-t.no2.values)[:k])})
        for j in range(draws):
            rows.append({"strategy": "random", "k": k, "draw": j,
                         **score_with(D, rng.choice(len(t), k, replace=False))})
            rows.append({"strategy": "roadside", "k": k, "draw": j,
                         **score_with(D, rng.choice(road, k, replace=False))})
    return pd.DataFrame(rows), order, obj


def score_fixed(D, add, test):
    """Refit the LUR on the monitors plus tubes `add`; score home-weighted on the fixed tubes `test`."""
    s, t = D["sites"], D["tubes"]
    X = pd.concat([D["Xs"], D["Xt"].iloc[add]], ignore_index=True)
    y = np.r_[s.no2.values, t.no2.values[add]]
    m = models.fit_lur(X, y)
    tr = t.iloc[test].reset_index(drop=True)
    tr["w_home"] = tr.w_home / tr.w_home.mean()
    return sampling.tube_scores(m.predict(D["Xt"].iloc[test]), tr)


def splits(D, kind="spatial", n=20, test_share=0.5, clusters=20, seed=0):
    """Yield (split, test, candidates) index arrays over the tubes."""
    from sklearn.cluster import KMeans
    t = D["tubes"]
    rng = np.random.default_rng(seed)
    xy = t[["x", "y"]].to_numpy()
    for r in range(n):
        if kind == "spatial":
            lab = KMeans(clusters, n_init=4, random_state=seed + r).fit_predict(xy)
            held = rng.choice(clusters, int(round(clusters * test_share)), replace=False)
            test = np.flatnonzero(np.isin(lab, held))
        else:
            test = np.sort(rng.choice(len(t), int(len(t) * test_share), replace=False))
        yield r, test, np.setdiff1d(np.arange(len(t)), test)


def compare_fixed(D, ks=(10, 20, 40), kind="spatial", n=20, draws=10, seed=0):
    """Every strategy scored on the same test tubes within each split; candidates are the other tubes."""
    rng = np.random.default_rng(seed + 1)
    t = D["tubes"]
    Z = standardise(D)
    road = (t.site_type == "roadside").to_numpy()
    rows = []
    for r, test, cand in splits(D, kind, n, seed=seed):
        base = {"split": r, "n_test": len(test)}
        rows.append({**base, "strategy": "none", "k": 0, **score_fixed(D, np.array([], int), test)})
        order, _ = greedy(D, max(ks), cand=cand, Z=Z)
        worst = cand[np.argsort(-t.no2.values[cand])]
        cand_road = cand[road[cand]]
        for k in ks:
            rows.append({**base, "strategy": "greedy", "k": k, **score_fixed(D, np.array(order[:k]), test)})
            rows.append({**base, "strategy": "worst", "k": k, **score_fixed(D, worst[:k], test)})
            for j in range(draws):
                rows.append({**base, "strategy": "random", "k": k, "draw": j,
                             **score_fixed(D, rng.choice(cand, k, replace=False), test)})
                rows.append({**base, "strategy": "roadside", "k": k, "draw": j,
                             **score_fixed(D, rng.choice(cand_road, k, replace=False), test)})
    return pd.DataFrame(rows)
