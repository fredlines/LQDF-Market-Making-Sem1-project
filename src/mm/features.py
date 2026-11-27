"""Load a rebuilt asset-day and compute 100 ms features used by steps 4, 5 and 8.

All features at grid time t use only information with timestamp <= t.
Targets (future mid returns) look forward and are only used for research/evaluation.
"""
from __future__ import annotations

import numpy as np
import polars as pl

from .io import DATA, load

DERIVED = DATA / "derived"
NLEV = 5
FLOW_WINDOWS = {"1s": 10, "10s": 100, "60s": 600}      # in 100 ms steps
TARGET_STEPS = {"1s": 10, "5s": 50, "30s": 300}


def trading_tick(trade_px: np.ndarray, coverage: float = 0.99) -> float:
    """The tick new orders must use: the largest power of ten that >= 99% of trades sit on.

    The smallest price gap is not enough: after Binance raised SOLUSDT's tick from 0.001
    to 0.01 (between 2024-10-01 and 2024-11-01), a few legacy orders at 0.001 prices stayed
    in the book and still traded occasionally (<0.5% of trades).
    """
    for c in (1.0, 0.1, 0.01, 0.001, 0.0001, 0.00001):
        if np.mean(np.abs(trade_px / c - np.round(trade_px / c)) < 1e-6) >= coverage:
            return c
    return 0.00001


def load_day(split: str, day: str, sym: str) -> dict:
    g = pl.read_parquet(DERIVED / split / sym / f"{day}_grid.parquet")
    tr = load(split, day, "trades", sym, columns=["ts", "price", "amount", "buy"])
    bpx = np.column_stack([g[f"bp{k}"].to_numpy() for k in range(1, NLEV + 1)])
    apx = np.column_stack([g[f"ap{k}"].to_numpy() for k in range(1, NLEV + 1)])
    bsz = np.column_stack([g[f"bs{k}"].to_numpy().astype(float) for k in range(1, NLEV + 1)])
    asz = np.column_stack([g[f"as{k}"].to_numpy().astype(float) for k in range(1, NLEV + 1)])
    mid = 0.5 * (bpx[:, 0] + apx[:, 0])
    tick = trading_tick(tr["price"].to_numpy())
    return {"split": split, "day": day, "symbol": sym, "t": g["t"].to_numpy(),
            "bpx": bpx, "apx": apx, "bsz": bsz, "asz": asz, "mid": mid, "tick": tick,
            "tr_t": tr["ts"].to_numpy(), "tr_px": tr["price"].to_numpy(),
            "tr_q": tr["amount"].to_numpy(), "tr_buy": tr["buy"].to_numpy()}


def trade_bins(d: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per grid bin (t[g-1], t[g]]: buy qty, sell qty, USD volume."""
    t = d["t"]
    idx = np.searchsorted(t, d["tr_t"], side="left")      # trade at ts goes to first t >= ts
    ok = idx < len(t)
    idx, q, px, buy = idx[ok], d["tr_q"][ok], d["tr_px"][ok], d["tr_buy"][ok]
    G = len(t)
    bq = np.bincount(idx[buy], weights=q[buy], minlength=G)
    sq = np.bincount(idx[~buy], weights=q[~buy], minlength=G)
    usd = np.bincount(idx, weights=q * px, minlength=G)
    return bq, sq, usd


def _rolling_sum(x: np.ndarray, w: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(x)])
    out = c[w:] - c[:-w]
    return np.concatenate([c[1:w], out])


def features(d: dict) -> pl.DataFrame:
    np.seterr(invalid="ignore", divide="ignore")  # NaN rows before the first snapshot
    bpx, apx, bsz, asz, mid = d["bpx"], d["apx"], d["bsz"], d["asz"], d["mid"]
    b1, a1 = bsz[:, 0], asz[:, 0]
    spread_bp = (apx[:, 0] - bpx[:, 0]) / mid * 1e4
    micro = (bpx[:, 0] * a1 + apx[:, 0] * b1) / (b1 + a1)
    b5, a5 = bsz.sum(1), asz.sum(1)
    cols = {
        "t": d["t"], "mid": mid, "spread_bp": spread_bp,
        "imb1": (b1 - a1) / (b1 + a1),
        "imb5": (b5 - a5) / (b5 + a5),
        "micro_bp": (micro - mid) / mid * 1e4,
    }
    bq, sq, usd = trade_bins(d)
    cols["vol_usd"] = usd
    cols["signed_qty"] = bq - sq
    for name, w in FLOW_WINDOWS.items():
        b, s = _rolling_sum(bq, w), _rolling_sum(sq, w)
        tot = b + s
        cols[f"flow_{name}"] = np.where(tot > 0, (b - s) / np.where(tot > 0, tot, 1), 0.0)
    logm = np.log(mid)
    for name, h in TARGET_STEPS.items():
        fwd = np.full_like(logm, np.nan)
        fwd[:-h] = (logm[h:] - logm[:-h]) * 1e4
        cols[f"ret_fwd_{name}"] = fwd
    return pl.DataFrame(cols)
