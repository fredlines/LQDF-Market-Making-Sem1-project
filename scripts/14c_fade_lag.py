"""Step 14c: does quote fading survive seeing the book late?

Re-runs the chosen T4 setting (front of queue, 1 ms latency, 10 ms decisions, fading) with the
imbalance the fade rule sees delayed by 0, 1 or 5 grid steps (0, 10, 50 ms). Real feeds arrive
a few ms after the exchange timestamp (median 3-4 ms in this data), so 10 ms is a realistic
fast trader and 50 ms a slow one.

Output: results/pro/fade_lag.csv, fade_lag.md
"""
from __future__ import annotations

import importlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm.io import ROOT, SYMBOLS  # noqa: E402
from mm.sim import OPTIMISTIC, SimConfig  # noqa: E402
from mm.sim_fast import run_fast_day  # noqa: E402
from mm.stats import boot_mean_ci, sharpe  # noqa: E402

tiers = importlib.import_module("14b_tiers")
grid = importlib.import_module("14a_fast_grid")
OUT = ROOT / "results" / "pro"
LAGS = {0: "0 ms", 1: "10 ms", 5: "50 ms"}


def work(split, day, sym, k, theta):
    dd = tiers.load_fast(split, day, sym)
    cfg = SimConfig(fill_rule=OPTIMISTIC, latency_us=1_000, fee_bp=-0.5)
    rows = []
    for lag in LAGS:
        r = run_fast_day(dd, cfg, k, theta, signal_lag_steps=lag)
        tot = r["traded_usd"]
        rows.append({"split": split, "day": day, "symbol": sym, "lag_steps": lag,
                     "net_pnl": r["net_pnl"], "traded_usd": tot,
                     "pnl_adverse_selection": r["pnl_adverse_selection"]})
    return rows


def main() -> None:
    ch = pl.read_csv(OUT / "choice.csv").filter(pl.col("tier") == "T4")
    par = {r["symbol"]: (r["k_bp"], r["theta"]) for r in ch.iter_rows(named=True)}
    jobs = [(sp, d, s, *par[s]) for sp, d in grid.sample_days() for s in SYMBOLS]
    rows = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for r in ex.map(work, *zip(*jobs)):
            rows.extend(r)
    df = pl.DataFrame(rows)
    df.write_csv(OUT / "fade_lag.csv")
    L = ["# Step 14c: quote fading with a delayed view of the book", "",
         "T4 settings (front of queue, 1 ms latency, 10 ms decisions); imbalance seen 0 / 10 / 50 ms late.", "",
         "| Asset | Period | Delay | Mean $/day [95% CI] | Sharpe | Adverse selection (bp) |", "|---|---|---|---|---|---|"]
    for (sym, split, lag), g in sorted(df.group_by("symbol", "split", "lag_steps"), key=lambda x: x[0]):
        x = g.sort("day")["net_pnl"].to_numpy()
        lo, hi = boot_mean_ci(x)
        adv = g["pnl_adverse_selection"].sum() / g["traded_usd"].sum() * 1e4
        L.append(f"| {sym} | {split} | {LAGS[lag]} | ${x.mean():,.0f} [{lo:,.0f}, {hi:,.0f}] | "
                 f"{sharpe(x, 365):.1f} | {adv:.2f} |")
    (OUT / "fade_lag.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
