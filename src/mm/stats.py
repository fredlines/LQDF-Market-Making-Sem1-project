"""Bootstrap confidence intervals used throughout (protocol section 3)."""
from __future__ import annotations

import numpy as np
from numba import njit

N_BOOT = 10_000


def boot_mean_ci(x, n=N_BOOT, level=0.95, seed=0):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    a = (1 - level) / 2
    return float(np.quantile(m, a)), float(np.quantile(m, 1 - a))


def sharpe(x, periods_per_year):
    x = np.asarray(x, float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(periods_per_year)) if sd > 0 else np.nan


def boot_sharpe_ci(x, periods_per_year=365, n=N_BOOT, level=0.95, seed=0):
    """Across-days Sharpe: iid bootstrap over days."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    rng = np.random.default_rng(seed)
    s = x[rng.integers(0, len(x), (n, len(x)))]
    sd = s.std(1, ddof=1)
    sh = np.where(sd > 0, s.mean(1) / np.where(sd > 0, sd, 1) * np.sqrt(periods_per_year), np.nan)
    a = (1 - level) / 2
    return float(np.nanquantile(sh, a)), float(np.nanquantile(sh, 1 - a))


@njit(cache=True)
def _block_boot(x, n, p, seed, ann):
    np.random.seed(seed)
    T = x.shape[0]
    out = np.empty(n)
    s = np.empty(T)
    for b in range(n):
        j = np.random.randint(T)
        for t in range(T):
            if t > 0:
                j = np.random.randint(T) if np.random.random() < p else (j + 1) % T
            s[t] = x[j]
        sd = s.std() * np.sqrt(T / (T - 1.0))
        out[b] = s.mean() / sd * ann if sd > 0 else np.nan
    return out


def block_boot_sharpe_ci(x, periods_per_year=1440 * 365, block=30, n=2_000, level=0.95, seed=0):
    """Intraday Sharpe from 1-minute PnL: stationary block bootstrap (mean block 30 min)."""
    x = np.asarray(x, float)
    out = _block_boot(x, n, 1.0 / block, seed, np.sqrt(periods_per_year))
    a = (1 - level) / 2
    return float(np.nanquantile(out, a)), float(np.nanquantile(out, 1 - a))
