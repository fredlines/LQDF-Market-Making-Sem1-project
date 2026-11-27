"""Run many (strategy, config) combinations over many asset-days in parallel.

Each worker loads one asset-day once (grid + trades + S3 signal) and runs every combination
on it. Returns one row per (day, strategy, config); 1-minute PnL paths are returned
separately when requested (for intraday Sharpe CIs).
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict

import numpy as np
import polars as pl

from .features import load_day
from .sim import SimConfig
from .strategies import Strategy, run, signal_series

SCALARS = ["net_pnl", "fees", "n_fills", "n_orders", "n_filled_orders", "qty_quoted",
           "qty_filled", "traded_usd", "pnl_bp_traded", "end_inv_usd", "max_abs_inv_usd",
           "mean_abs_inv_usd", "uptime_bid", "uptime_ask", "frac_fill_qty_through",
           "pnl_spread_capture", "pnl_adverse_selection", "pnl_inventory",
           "sharpe_intraday_ann", "market_share", "fill_rate_orders", "fill_rate_qty",
           "fills_per_hour", "markout_100ms_bp", "markout_1s_bp", "markout_5s_bp",
           "markout_10s_bp", "markout_30s_bp", "markout_60s_bp"]


def _cfg_tag(c: SimConfig) -> dict:
    d = asdict(c)
    d["fill_rule"] = "conservative" if c.fill_rule == 0 else "optimistic"
    return d


def _work(split, day, sym, combos, keep_minutes):
    dd = load_day(split, day, sym)
    need_sig = any(s.name == "S3" for s, _ in combos)
    sig = signal_series(dd) if need_sig else None
    rows, mins = [], []
    for strat, cfg in combos:
        r = run(dd, strat, cfg, signal=sig)
        row = {"split": split, "day": day, "symbol": sym, "strategy": strat.name,
               "label": strat.label(), "delta_bp": strat.delta_bp, "k_bp": strat.k_bp,
               "alpha": strat.alpha, "seed": strat.seed, **_cfg_tag(cfg)}
        row.update({k: float(r[k]) if r[k] is not None else np.nan for k in SCALARS})
        rows.append(row)
        if keep_minutes:
            mins.append(r["minute_pnl"].astype(np.float32))
    return rows, mins


def run_grid(jobs: list[tuple[str, str, str]], combos: list[tuple[Strategy, SimConfig]],
             workers: int = 6, keep_minutes: bool = False, verbose: bool = True):
    """jobs: (split, day, symbol). combos: (strategy, config) run on every job."""
    rows, minutes = [], []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_work, sp, d, s, combos, keep_minutes) for sp, d, s in jobs]
        for i, f in enumerate(futs, 1):
            r, m = f.result()
            rows.extend(r)
            minutes.extend(m)
            if verbose:
                print(f"  [{i}/{len(jobs)}] {r[0]['split']} {r[0]['day']} {r[0]['symbol']}",
                      flush=True)
    df = pl.DataFrame(rows, infer_schema_length=None)
    return (df, np.stack(minutes)) if keep_minutes else df
