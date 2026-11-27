"""Step 7: markouts, PnL decomposition, and the random-quoting sanity check (tune/ only).

Runs S1 at several quote distances and 5 random-quoting seeds on all tune days, both assets,
conservative and optimistic fills, at the three fee levels.

Output: results/markouts/runs.csv, summary.csv, random_check.md
        reports/figures/07_markout_curves.png, 07_pnl_decomposition.png
Usage:  python scripts/07_markouts.py [--figure-only]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm import plots  # noqa: E402
from mm.io import ROOT, SYMBOLS, days  # noqa: E402
from mm.runner import run_grid  # noqa: E402
from mm.sim import CONSERVATIVE, MARKOUT_LABELS, OPTIMISTIC, SimConfig  # noqa: E402
from mm.stats import boot_mean_ci  # noqa: E402
from mm.strategies import Strategy  # noqa: E402

OUT = ROOT / "results" / "markouts"
DELTAS = [0.0, 0.5, 1.0, 2.0, 3.0, 5.0]
FEES = [-0.5, 0.0, 2.0]
SEEDS = range(5)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    strats = [Strategy("S1", d) for d in DELTAS] + [Strategy("random", seed=s) for s in SEEDS]
    combos = [(s, SimConfig(fill_rule=r, fee_bp=f)) for s in strats
              for r in (CONSERVATIVE, OPTIMISTIC) for f in FEES]
    jobs = [("tune", d, s) for d in days("tune") for s in SYMBOLS]
    df = run_grid(jobs, combos)
    df.write_csv(OUT / "runs.csv")

    key = ["symbol", "strategy", "delta_bp", "fill_rule", "fee_bp"]
    df2 = df.with_columns(pl.when(pl.col("strategy") == "random").then(-1.0)
                          .otherwise(pl.col("delta_bp")).alias("delta_bp"))
    mk_cols = [f"markout_{m}_bp" for m in MARKOUT_LABELS]
    summ = (df2.group_by(key).agg(
        pl.col("net_pnl").mean().alias("net_pnl_mean"),
        pl.col("net_pnl").std().alias("net_pnl_std"),
        pl.col("traded_usd").sum().alias("traded_usd_total"),
        pl.col("pnl_spread_capture").sum(), pl.col("pnl_adverse_selection").sum(),
        pl.col("pnl_inventory").sum(), pl.col("fees").sum(), pl.col("net_pnl").sum().alias("net_total"),
        *[((pl.col(c) * pl.col("qty_filled")).sum() / pl.col("qty_filled").sum()).alias(c)
          for c in mk_cols],
        pl.col("market_share").mean(), pl.col("fill_rate_orders").mean(),
        pl.col("max_abs_inv_usd").max(), pl.len().alias("n_days"))
        .sort(key))
    for c in ["pnl_spread_capture", "pnl_adverse_selection", "pnl_inventory", "fees", "net_total"]:
        summ = summ.with_columns((pl.col(c) / pl.col("traded_usd_total") * 1e4).alias(f"{c}_bp"))
    summ.write_csv(OUT / "summary.csv")

    # random-quoting check: one mean per (asset, fill rule, fee) over 36 days x 5 seeds
    rnd = df.filter(pl.col("strategy") == "random")
    lines = ["# Step 7: random-quoting sanity check", "",
             "Random quoting: δ ~ U(0, 8) bp and skew ~ U(−5, 5) bp, redrawn every 10 s; 5 seeds × 36 tune days.",
             "Mean daily net PnL with 95% bootstrap CI (resampling days; seeds averaged within each day).", "",
             "| Asset | Fill rule | Fee | Mean daily net PnL | 95% CI | Loses money? |", "|---|---|---|---|---|---|"]
    for sym in SYMBOLS:
        for rule in ("conservative", "optimistic"):
            for fee in FEES:
                x = (rnd.filter((pl.col("symbol") == sym) & (pl.col("fill_rule") == rule)
                                & (pl.col("fee_bp") == fee))
                        .group_by("day").agg(pl.col("net_pnl").mean())["net_pnl"].to_numpy())
                lo, hi = boot_mean_ci(x)
                verdict = "yes" if hi < 0 else ("no (significantly positive)" if lo > 0 else "not significant")
                lines.append(f"| {sym} | {rule} | {fee:+g} bp | ${x.mean():,.0f} | ${lo:,.0f} to ${hi:,.0f} | {verdict} |")
    (OUT / "random_check.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    figures(summ)


def figures(summ: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    plots.style()
    s = summ.filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5))
    secs = [0.1, 1, 5, 10, 30, 60]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=False)
    seq = ["#86b6ef", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]  # sequential blue, light = small δ
    for ax, sym in zip(axes, SYMBOLS):
        for i, d in enumerate(DELTAS):
            r = s.filter((pl.col("symbol") == sym) & (pl.col("delta_bp") == d))
            ax.plot(secs, [r[f"markout_{m}_bp"][0] for m in MARKOUT_LABELS], "-o",
                    color=seq[i], label=f"S1 δ = {d:g} bp", ms=4)
        r = s.filter((pl.col("symbol") == sym) & (pl.col("delta_bp") == -1))
        ax.plot(secs, [r[f"markout_{m}_bp"][0] for m in MARKOUT_LABELS], "--", color=plots.NEUTRAL,
                label="Random quoting")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xscale("log")
        ax.set_xticks(secs, ["0.1s", "1s", "5s", "10s", "30s", "60s"])
        ax.set_xlabel("Horizon after fill")
        ax.set_title(sym)
    axes[0].set_ylabel("Markout, bp of fill price (+ = good for us)")
    axes[1].legend(loc="lower left", fontsize=7)
    fig.suptitle("Step 7 - markouts after our fills (conservative fills, tune days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "07_markout_curves")

    comps = [("pnl_spread_capture_bp", "Spread capture", plots.SERIES[0]),
             ("pnl_adverse_selection_bp", "Adverse selection (5 s)", plots.SERIES[7]),
             ("pnl_inventory_bp", "Inventory PnL", plots.SERIES[3]),
             ("fees_bp", "Fees (−0.5 bp rebate shown as +)", plots.SERIES[2])]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    labels = [f"δ={d:g}" for d in DELTAS] + ["random"]
    w = 0.2
    for ax, sym in zip(axes, SYMBOLS):
        r = s.filter(pl.col("symbol") == sym).sort("delta_bp")
        order = [*DELTAS, -1.0]
        rows = [r.filter(pl.col("delta_bp") == d) for d in order]
        x = np.arange(len(order))
        for j, (c, name, col) in enumerate(comps):
            vals = [row[c][0] * (-1 if c == "fees_bp" else 1) for row in rows]
            ax.bar(x + (j - 1.5) * w, vals, w * 0.9, color=col, label=name)
        ax.plot(x, [row["net_total_bp"][0] for row in rows], "D", color=plots.TEXT, ms=5,
                label="Net")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(x, labels)
        ax.set_title(sym)
    axes[0].set_ylabel("bp of traded notional")
    handles, labels_ = axes[0].get_legend_handles_labels()
    fig.suptitle("Step 7 - PnL decomposition, S1 by quote distance vs random (−0.5 bp rebate)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(handles, labels_, loc="lower center", ncol=5, fontsize=8, bbox_to_anchor=(0.5, -0.07))
    plots.save(fig, "07_pnl_decomposition")


if __name__ == "__main__":
    if "--figure-only" in sys.argv:
        figures(pl.read_csv(OUT / "summary.csv"))
    else:
        main()
