"""Steps 11-12: market-regime metrics per test day, joined to strategy results, plotted.

Regime metrics (from results/metrics/asset_days.csv, step 4):
  daily_ret, trailing_30d_ret, rv_ann, volume_usd, spread_to_vol, flow_imbalance
Strategy metrics (from results/test/per_day_headline.csv, step 10; headline config):
  net PnL, intraday Sharpe (with CI), max inventory, PnL decomposition, fill rate

Output: results/regimes/test_days.csv         one row per asset x strategy x test day
        results/regimes/correlations.csv      Spearman rho (+ p) of PnL / Sharpe vs each metric
        results/regimes/terciles.csv          mean PnL by tercile of each metric
        reports/figures/11_regime_overview.png, 12_pnl_vs_regime.png, 12_sharpe_vs_regime.png,
        12_decomposition_vs_vol.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from matplotlib.ticker import (FixedLocator, FormatStrFormatter, MaxNLocator,  # noqa: E402
                               NullFormatter)
from scipy import stats as sst  # noqa: E402

from mm import plots  # noqa: E402
from mm.io import ROOT, SYMBOLS  # noqa: E402

OUT = ROOT / "results" / "regimes"
REGIME = {"daily_ret": "Daily return", "trailing_30d_ret": "Trailing 30-day return",
          "rv_ann": "Realised vol (ann.)", "volume_usd": "Traded volume ($)",
          "spread_to_vol": "Spread-to-vol ratio", "flow_imbalance": "Trade flow imbalance"}
STRATS = ("S1", "S2", "S3")
# display units for the scatter x-axes
XSCALE = {"daily_ret": 100.0, "trailing_30d_ret": 100.0, "rv_ann": 100.0, "volume_usd": 1e-9,
          "flow_imbalance": 100.0}
XLABEL = {"daily_ret": "Daily return (%)", "trailing_30d_ret": "Trailing 30-day return (%)",
          "rv_ann": "Realised vol (%, ann.)", "volume_usd": "Traded volume ($bn, log)",
          "spread_to_vol": "Spread-to-vol ratio", "flow_imbalance": "Trade flow imbalance (%)"}


def load(split: str = "test", res_dir: Path | None = None) -> pl.DataFrame:
    res_dir = res_dir or ROOT / "results" / {"trial_final": "trial"}.get(split, split)
    mdir = ROOT / "results" / "metrics"
    files = [mdir / "asset_days.csv"] + ([mdir / "asset_days_trial.csv"]
                                         if (mdir / "asset_days_trial.csv").exists() else [])
    m = pl.concat([pl.read_csv(f) for f in files], how="diagonal").filter(pl.col("split") == split)
    r = pl.read_csv(res_dir / "per_day_headline.csv")
    return r.join(m, on=["symbol", "day"], how="left")


def main(split: str = "test") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    plots.style()
    df = load(split)
    df.write_csv(OUT / f"{split}_days.csv")

    corr = []
    for sym in SYMBOLS:
        for st in STRATS:
            g = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
            for k in REGIME:
                for y in ("net_pnl", "sharpe_intraday"):
                    rho, p = sst.spearmanr(g[k].to_numpy(), g[y].to_numpy(), nan_policy="omit")
                    corr.append({"symbol": sym, "strategy": st, "metric": k, "outcome": y,
                                 "spearman_rho": float(rho), "p_value": float(p), "n": g.height})
    corr = pl.DataFrame(corr)
    corr.write_csv(OUT / f"{split}_correlations.csv")

    terc = []
    for sym in SYMBOLS:
        for k in REGIME:
            base = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == "S1"))
            q = np.quantile(base[k].to_numpy(), [1 / 3, 2 / 3])
            for st in STRATS:
                g = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
                b = np.digitize(g[k].to_numpy(), q)
                for i, name in enumerate(("low", "mid", "high")):
                    sel = g.filter(pl.Series(b == i))
                    terc.append({"symbol": sym, "strategy": st, "metric": k, "tercile": name,
                                 "mean_net_pnl": float(sel["net_pnl"].mean()),
                                 "mean_sharpe": float(sel["sharpe_intraday"].mean()),
                                 "n_days": sel.height})
    pl.DataFrame(terc).write_csv(OUT / f"{split}_terciles.csv")
    figures(df, corr, split)
    print(corr.filter(pl.col("p_value") < 0.05))


def _scatter(df, corr, ycol, ylabel, scale, name, split):
    import matplotlib.pyplot as plt
    keys = list(REGIME)
    fig, axes = plt.subplots(len(SYMBOLS), len(keys), figsize=(15, 5.6), sharey="row")
    for i, sym in enumerate(SYMBOLS):
        for j, k in enumerate(keys):
            ax = axes[i, j]
            for st in STRATS:
                g = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
                x, y = g[k].to_numpy() * XSCALE.get(k, 1.0), g[ycol].to_numpy() / scale
                ax.scatter(x, y, s=16, color=plots.STRAT_COLOR[st], alpha=0.85,
                           edgecolors=plots.SURFACE, linewidths=0.6, label=plots.STRAT_NAME[st])
                ok = ~(np.isnan(x) | np.isnan(y))
                if ok.sum() > 3:
                    logx = k == "volume_usd"
                    xf = np.log10(x[ok]) if logx else x[ok]
                    b = np.polyfit(xf, y[ok], 1)
                    xs = np.linspace(xf.min(), xf.max(), 20)
                    ax.plot(10 ** xs if logx else xs, np.polyval(b, xs), color=plots.STRAT_COLOR[st],
                            lw=1.2, alpha=0.8)
            rhos = [corr.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st)
                                & (pl.col("metric") == k) & (pl.col("outcome") == ycol)).row(0, named=True)
                    for st in STRATS]
            txt = "  ".join(f"{st} ρ={r['spearman_rho']:+.2f}{'*' if r['p_value'] < 0.05 else ''}"
                            for st, r in zip(STRATS, rhos))
            ax.text(0.02, 0.98, txt, transform=ax.transAxes, va="top", fontsize=6.2, color=plots.TEXT2)
            ax.axhline(0, color=plots.TEXT2, lw=0.6)
            if k == "volume_usd":
                ax.set_xscale("log")
                ax.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20, 50]))
                ax.xaxis.set_major_formatter(FormatStrFormatter("%g"))
                ax.xaxis.set_minor_formatter(NullFormatter())
            else:
                ax.xaxis.set_major_locator(MaxNLocator(4))
            if i == len(SYMBOLS) - 1:
                ax.set_xlabel(XLABEL.get(k, REGIME[k]))
            if j == 0:
                ax.set_ylabel(f"{sym}\n{ylabel}")
    axes[0, -1].legend(fontsize=7, loc="lower right")
    fig.suptitle(f"Step 12 - {ylabel} vs market regime, {split} days (Spearman ρ, * = p < 0.05)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    plots.save(fig, name)


def figures(df: pl.DataFrame, corr: pl.DataFrame, split: str) -> None:
    import matplotlib.pyplot as plt
    tag = "12" if split == "test" else "13"
    _scatter(df, corr, "net_pnl", "Net PnL ($k/day)", 1e3, f"{tag}_{split}_pnl_vs_regime", split)
    _scatter(df, corr, "sharpe_intraday", "Intraday Sharpe (ann.)", 1, f"{tag}_{split}_sharpe_vs_regime", split)

    # regime overview: each metric through time, both assets
    s1 = df.filter(pl.col("strategy") == "S1").sort("day")
    fig, axes = plt.subplots(2, 3, figsize=(13, 5.4))
    for ax, k in zip(axes.flat, REGIME):
        for sym in SYMBOLS:
            g = s1.filter(pl.col("symbol") == sym)
            ax.plot(np.arange(g.height), g[k], "-o", ms=3, color=plots.ASSET_COLOR[sym], label=sym)
        ds = s1.filter(pl.col("symbol") == SYMBOLS[0])["day"].to_list()
        step = max(1, len(ds) // 5)
        cut = slice(0, 7) if len({d[:7] for d in ds}) > 1 else slice(5, 10)   # month, or MM-DD
        ax.set_xticks(range(0, len(ds), step), [ds[i][cut] for i in range(0, len(ds), step)], rotation=20)
        if k == "volume_usd":
            ax.set_yscale("log")
        ax.set_title(REGIME[k])
    axes[0, 0].legend()
    fig.suptitle(f"Step 11 - market regime on each {split} day",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    plots.save(fig, f"{'11' if split == 'test' else '13'}_{split}_regime_overview")

    # decomposition vs volatility tercile
    comps = [("pnl_spread_capture", "Spread capture", plots.SERIES[0]),
             ("pnl_adverse_selection", "Adverse selection", plots.SERIES[7]),
             ("pnl_inventory", "Inventory", plots.SERIES[3]), ("fees", "Fees (rebate +)", plots.SERIES[2])]
    fig, axes = plt.subplots(1, len(SYMBOLS), figsize=(11, 3.8), sharey=False)
    for ax, sym in zip(axes, SYMBOLS):
        g = df.filter(pl.col("symbol") == sym)
        q = np.quantile(g.filter(pl.col("strategy") == "S1")["rv_ann"].to_numpy(), [1 / 3, 2 / 3])
        g = g.with_columns(pl.Series("vol_t", np.digitize(g["rv_ann"].to_numpy(), q)))
        x0, ticks, labs = 0, [], []
        for st in STRATS:
            for t, tn in enumerate(("low", "mid", "high")):
                sel = g.filter((pl.col("strategy") == st) & (pl.col("vol_t") == t))
                pos = neg = 0.0
                for c, nm, col in comps:
                    v = float(sel[c].mean()) / 1e3
                    bottom = pos if v >= 0 else neg
                    ax.bar(x0, v, 0.8, bottom=bottom, color=col, label=nm if (st, t) == ("S1", 0) else None,
                           edgecolor=plots.SURFACE, linewidth=1)
                    if v >= 0:
                        pos += v
                    else:
                        neg += v
                ax.plot(x0, float(sel["net_pnl"].mean()) / 1e3, "D", color=plots.TEXT, ms=4,
                        label="Net" if (st, t) == ("S1", 0) else None)
                ticks.append(x0)
                labs.append(f"{st}\n{tn}")
                x0 += 1
            x0 += 0.6
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(ticks, labs, fontsize=7)
        ax.set_title(f"{sym} - by realised-vol tercile")
    axes[0].set_ylabel("Mean $k per day")
    axes[-1].legend(fontsize=7)
    fig.suptitle(f"Step 12 - PnL decomposition by volatility regime, {split} days",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, f"{tag}_{split}_decomposition_vs_vol")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")
