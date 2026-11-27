"""Step 3 figures: rebuilt top of book with trades overlaid, and per-day validation."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm import plots  # noqa: E402
from mm.features import load_day  # noqa: E402
from mm.io import ROOT, SYMBOLS  # noqa: E402


def main() -> None:
    import matplotlib.pyplot as plt
    plots.style()
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, sym in zip(axes, SYMBOLS):
        d = load_day("tune", "2023-03-01", sym)
        t0 = d["t"][0] + 14 * 3600 * 1_000_000          # 14:00 UTC, 60 s window
        t1 = t0 + 60 * 1_000_000
        g = (d["t"] >= t0) & (d["t"] <= t1)
        x = (d["t"][g] - t0) / 1e6
        ax.step(x, d["bpx"][g, 0], where="post", color=plots.SERIES[0], lw=1.6, label="Rebuilt best bid")
        ax.step(x, d["apx"][g, 0], where="post", color=plots.SERIES[1], lw=1.6, label="Rebuilt best ask")
        tr = (d["tr_t"] >= t0) & (d["tr_t"] <= t1)
        tx = (d["tr_t"][tr] - t0) / 1e6
        buy = d["tr_buy"][tr]
        ax.scatter(tx[buy], d["tr_px"][tr][buy], marker="^", s=14, color=plots.TEXT,
                   edgecolors=plots.SURFACE, linewidths=0.5, label="Buy trade (taker)", zorder=3)
        ax.scatter(tx[~buy], d["tr_px"][tr][~buy], marker="v", s=14, color=plots.NEUTRAL,
                   edgecolors=plots.SURFACE, linewidths=0.5, label="Sell trade (taker)", zorder=3)
        ax.set_xlabel("Seconds after 14:00 UTC, 2023-03-01")
        ax.set_title(sym)
    axes[0].set_ylabel("Price (USDT)")
    axes[1].legend(fontsize=7, loc="best")
    fig.suptitle("Step 3 - rebuilt best bid/ask with trades: buys print at the ask, sells at the bid",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "03_book_vs_trades")

    v = pl.read_csv(ROOT / "results" / "book" / "validation.csv").sort("day")
    fig, ax = plt.subplots(figsize=(11, 3.4))
    for sym in SYMBOLS:
        s = v.filter(pl.col("symbol") == sym)
        ax.plot(np.arange(s.height), s["trade_ok_frac"] * 100, "-o", ms=3,
                color=plots.ASSET_COLOR[sym], label=sym)
    days = v.filter(pl.col("symbol") == SYMBOLS[0])["day"].to_list()
    step = 6
    ax.set_xticks(range(0, len(days), step), [days[i][:7] for i in range(0, len(days), step)], rotation=20)
    ax.axvline(35.5, color=plots.TEXT2, lw=0.8, ls="--")
    ax.text(35.7, ax.get_ylim()[0] + 1, "tune | test", fontsize=8, color=plots.TEXT2)
    ax.set_ylabel("% of trades on the correct\nside of the rebuilt book")
    ax.legend()
    fig.suptitle("Step 3 - trade/book consistency per day",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "03_trade_consistency")


if __name__ == "__main__":
    main()
