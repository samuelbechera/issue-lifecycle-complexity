"""Time-dependent effects in the stratified Cox model with a time-varying covariate (added 2026-11-25).

Why this module exists. Earlier versions of a05_rq3.py built the interaction of the covariate x(t) with
log t as `x * log(stop)`, where `stop` is the end of a row of the counting process. That is wrong: at an
event time t the partial likelihood compares the failing issue with all issues at risk, and for EVERY one
of them the interaction must be x_i(t) * log(t) with the same t. With log(stop), an issue that stays open
enters the risk set with the end of its own interval, i.e. with a time that lies in the future. This
biases the interaction strongly downwards (see tests/test_cox_tv.py) and produced an apparent reversal of
the hazard ratio that is not in the data.

Two correct estimators are provided:
  * interaction_fit: maximises the Breslow partial likelihood with covariates (x, x*log t), where t is the
    event time of the risk set;
  * window_rows: restricts the counting process to a window of issue age, so that an ordinary Cox model
    (no interaction, any software) gives the hazard ratio in that window.
"""
from __future__ import annotations

import numpy as np

# windows of issue age (hours) used in the article
WINDOWS = [("0-1h", 0.0, 1.0), ("1-24h", 1.0, 24.0), ("1-7d", 24.0, 168.0), ("7-30d", 168.0, 720.0),
           ("30-365d", 720.0, 8760.0), (">365d", 8760.0, np.inf)]


def risk_sets(d, x="log_cum", strata="full_name"):
    """Per stratum: list of (event time, x of the failing issues, distinct x at risk, their counts)."""
    out = {}
    for name, g in d.groupby(strata):
        s, e, v, xv = (g[k].to_numpy() for k in ("start", "stop", "event", x))
        rows = []
        for t in np.unique(e[v == 1]):
            at = (s < t) & (e >= t)
            u, n = np.unique(xv[at], return_counts=True)
            rows.append((t, xv[(e == t) & (v == 1)], u, n))
        out[name] = rows
    return out


def interaction_fit(rs, weights=None, time=np.log, max_iter=50, tol=1e-9):
    """Newton-Raphson for coefficients (b0, b1) of x + x*time(t). weights: {stratum: multiplicity}."""
    rows = [(time(t), xf, u, n, 1.0 if weights is None else weights.get(k, 0)) for k, rr in rs.items()
            for t, xf, u, n in rr]
    rows = [r for r in rows if r[4] > 0]
    b = np.zeros(2)
    for _ in range(max_iter):
        U, I = np.zeros(2), np.zeros((2, 2))
        for lt, xf, u, n, w in rows:
            eta = u * (b[0] + b[1] * lt)
            p = n * np.exp(eta - eta.max())
            p = p / p.sum()
            mu = float(p @ u)
            var = float(p @ (u * u)) - mu * mu
            z = np.array([1.0, lt])
            U += w * (xf.sum() - len(xf) * mu) * z
            I += w * len(xf) * var * np.outer(z, z)
        step = np.linalg.solve(I, U)
        b = b + step
        if np.abs(step).max() < tol:
            break
    return b, np.linalg.inv(I)


def constant_fit(rs, weights=None, max_iter=50, tol=1e-9):
    """Newton-Raphson for one constant coefficient (same likelihood as PHReg with Breslow ties)."""
    rows = [(xf, u, n, 1.0 if weights is None else weights.get(k, 0)) for k, rr in rs.items() for _, xf, u, n in rr]
    rows = [r for r in rows if r[3] > 0]
    b = 0.0
    for _ in range(max_iter):
        U = I = 0.0
        for xf, u, n, w in rows:
            p = n * np.exp(u * b - (u * b).max())
            p = p / p.sum()
            mu = float(p @ u)
            U += w * (xf.sum() - len(xf) * mu)
            I += w * len(xf) * (float(p @ (u * u)) - mu * mu)
        if I <= 0:
            return float("nan")
        step = U / I
        b += step
        if abs(step) < tol:
            break
    return b


def bootstrap_weights(names, reps, seed):
    """Repository-cluster bootstrap. A repository drawn k times enters as k separate strata, which is the
    same as multiplying its partial-likelihood contribution by k."""
    rng = np.random.default_rng(seed)
    names = np.array(sorted(names))
    for _ in range(reps):
        u, n = np.unique(rng.choice(names, len(names)), return_counts=True)
        yield dict(zip(u, n))


def window_rows(d, lo, hi):
    """Counting-process rows restricted to issue age (lo, hi]; later closures are censored at hi."""
    w = d[(d.stop > lo) & (d.start < hi)].copy()
    w["event"] = np.where(w.stop > hi, 0, w.event)
    w["start"] = w.start.clip(lower=lo)
    w["stop"] = w.stop.clip(upper=hi)
    return w[w.stop > w.start]
