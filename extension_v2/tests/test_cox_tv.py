"""Simulation tests of analysis/scripts/cox_tv.py (no data files, no network).

Issues receive events over time; the closure hazard is h0(t) * exp((b0 + b1*log t) * x(t)) with known
b0, b1 and x(t) = log(1 + events up to t).
  1. With b1 = 0 (constant effect) the correct estimator finds no interaction, while the earlier
     `x*log(stop)` construction reports a strongly negative interaction that does not exist.
  2. With b1 != 0 the correct estimator recovers b0 and b1.
  3. The age windows partition the closures.

Run: extension_v2\\.venv-analysis\\Scripts\\python.exe extension_v2/tests/test_cox_tv.py -v
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis" / "scripts"))
import cox_tv  # noqa: E402

CENSOR = 2000.0


def simulate(b0, b1, n=2500, seed=1):
    rng = np.random.default_rng(seed)
    grid = np.concatenate([[0.0], np.logspace(-1, np.log10(CENSOR), 300)])
    rows = []
    for i in range(n):
        ev = CENSOR * rng.uniform(0, 1, rng.poisson(6)) ** 2.0          # more events early
        k = np.minimum(np.searchsorted(grid, ev, side="left"), len(grid) - 1)
        ev = np.sort(grid[k])                                            # events happen on grid points
        x = np.log1p(np.searchsorted(ev, grid[:-1], side="right"))       # x on [grid_j, grid_j+1)
        mid = np.sqrt(np.maximum(grid[:-1], 0.05) * grid[1:])
        haz = 0.0012 * (1 + 20 / (1 + mid)) * np.exp((b0 + b1 * np.log(mid)) * x)
        cum = np.cumsum(haz * np.diff(grid))
        target = rng.exponential()
        j = np.searchsorted(cum, target)
        if j < len(cum):
            T, closed = grid[j] + (target - (cum[j - 1] if j else 0.0)) / haz[j], 1
        else:
            T, closed = CENSOR, 0
        bounds = np.concatenate([[0.0], np.unique(ev[(ev > 0) & (ev < T)]), [T]])
        for a, b in zip(bounds[:-1], bounds[1:]):
            rows.append((i, a, b, int(closed and b == T), np.log1p((ev <= a).sum())))
    d = pd.DataFrame(rows, columns=["id", "start", "stop", "event", "log_cum"])
    return d.assign(full_name="r")


def old_construction(d):
    from statsmodels.duration.hazard_regression import PHReg
    x = np.column_stack([d.log_cum, d.log_cum * np.log(d.stop)])
    return PHReg(d.stop.to_numpy(), x, status=d.event.to_numpy(), entry=d.start.to_numpy()).fit().params


class TimeInteractionTest(unittest.TestCase):
    def test_constant_effect_gives_no_interaction(self):
        d = simulate(0.6, 0.0)
        b, cov = cox_tv.interaction_fit(cox_tv.risk_sets(d))
        self.assertLess(abs(b[1]), 3 * np.sqrt(cov[1, 1]))
        self.assertLess(old_construction(d)[1], -0.15)      # the earlier construction invents an effect

    def test_time_dependent_effect_is_recovered(self):
        d = simulate(1.2, -0.15, seed=2)
        b, cov = cox_tv.interaction_fit(cox_tv.risk_sets(d))
        self.assertLess(abs(b[0] - 1.2), 3 * np.sqrt(cov[0, 0]))
        self.assertLess(abs(b[1] + 0.15), 3 * np.sqrt(cov[1, 1]))

    def test_windows_partition_the_closures(self):
        d = simulate(0.6, 0.0, n=400, seed=3)
        n = sum(int(cox_tv.window_rows(d, lo, hi).event.sum()) for _, lo, hi in cox_tv.WINDOWS)
        self.assertEqual(n, int(d.event.sum()))


if __name__ == "__main__":
    unittest.main()
