"""Presentation figures built from saved results (no new simulation).

  15_strategy_results   tune vs test mean daily PnL per strategy, 95% CI (ETH, SOL)
  15_pnl_over_time      daily PnL per strategy through time, with the asset's trailing 30-day return
  15_queue_effect       quoting at the best price: back vs front of queue (test days)
  15_fading_effect      adverse selection with and without quote fading (test days)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from scipy import stats as sst  # noqa: E402

from mm import plots  # noqa: E402
from mm.io import ROOT, SYMBOLS  # noqa: E402
from mm.stats import boot_mean_ci  # noqa: E402
from mm.strategies import Strategy  # noqa: E402

R = ROOT / "results"
STRATS = ("S1", "S2", "S3")


def daily_frozen() -> pl.DataFrame:
    """Daily net PnL of the frozen strategies on tune and test days (conservative, -0.5 bp)."""
    fz = json.loads((R / "frozen_params.json").read_text())["params"]
    tune = pl.read_csv(R / "tune" / "grid.csv").filter(pl.col("fill_rule") == "conservative")
    rows = []
    for sym in SYMBOLS:
        for st in STRATS:
            p = fz[sym][st]
            lab = Strategy(st, p["delta_bp"], p["k_bp"], p["alpha"]).label()
            t = tune.filter((pl.col("symbol") == sym) & (pl.col("label") == lab))
            rows.append(t.select("day", "symbol", "strategy", "net_pnl").with_columns(pl.lit("tune").alias("split")))
    test = (pl.read_csv(R / "test" / "runs.csv")
              .filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5)
                      & (pl.col("latency_us") == 5000) & pl.col("strategy").is_in(STRATS))
              .select("day", "symbol", "strategy", "net_pnl").with_columns(pl.lit("test").alias("split")))
    df = pl.concat(rows + [test])
    m = pl.read_csv(R / "metrics" / "asset_days.csv").select("day", "symbol", "trailing_30d_ret", "rv_ann")
    return df.join(m, on=["day", "symbol"], how="left").sort("symbol", "strategy", "day")


def fig_strategy_results(df: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    cols = {"tune": plots.SERIES[0], "test": plots.SERIES[1]}
    names = {"tune": "Tune 2021–23 (settings chosen here)", "test": "Test 2024–26 (run once)"}
    for ax, sym in zip(axes, SYMBOLS):
        for j, split in enumerate(("tune", "test")):
            ys, lo, hi, ends = [], [], [], []
            for st in STRATS:
                x = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st) & (pl.col("split") == split))["net_pnl"].to_numpy()
                m = x.mean()
                a, b = boot_mean_ci(x)
                ys.append(m); lo.append(m - a); hi.append(b - m); ends.append(b if m >= 0 else a)
            xs = np.arange(3) + (j - 0.5) * 0.36
            ax.bar(xs, ys, 0.34, color=cols[split], label=names[split])
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=plots.TEXT2, elinewidth=1.2, capsize=3)
            for x_, y_, e_ in zip(xs, ys, ends):
                ax.text(x_, e_ + (25 if y_ >= 0 else -25), f"{y_:+,.0f}", ha="center",
                        va="bottom" if y_ >= 0 else "top", fontsize=8, color=plots.TEXT)
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(range(3), ["S1 baseline", "S2 inventory skew", "S3 signal-aware"])
        ax.set_title(sym)
    axes[0].set_ylabel("Mean net PnL per day ($), 95% CI")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle("How each strategy did: tune vs test (conservative fills, −0.5 bp rebate)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, bbox_to_anchor=(0.5, -0.06))
    plots.save(fig, "15_strategy_results")


def fig_over_time(df: pl.DataFrame) -> dict:
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(13, 6.2), sharex="col",
                             gridspec_kw={"height_ratios": [1, 1.6]})
    stats = {}
    for c, sym in enumerate(SYMBOLS):
        base = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == "S1")).sort("day")
        days = base["day"].to_list()
        x = np.arange(len(days))
        tr = base["trailing_30d_ret"].to_numpy() * 100
        ax = axes[0, c]
        ax.bar(x, tr, 0.8, color=[plots.SERIES[0] if v >= 0 else plots.SERIES[7] for v in tr])
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_title(sym)
        if c == 0:
            ax.set_ylabel("Previous 30-day\nreturn (%)")
        ax2 = axes[1, c]
        for st in STRATS:
            s = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st)).sort("day")
            ax2.plot(x, s["net_pnl"].to_numpy() / 1e3, "-o", ms=3, lw=1.4,
                     color=plots.STRAT_COLOR[st], label=plots.STRAT_NAME[st])
            y = s["net_pnl"].to_numpy()
            rho_all, p_all = sst.spearmanr(s["trailing_30d_ret"].to_numpy(), y)
            t = s.filter(pl.col("split") == "test")
            rho_t, p_t = sst.spearmanr(t["trailing_30d_ret"].to_numpy(), t["net_pnl"].to_numpy())
            stats[(sym, st)] = (rho_all, p_all, rho_t, p_t)
        ax2.axhline(0, color=plots.TEXT2, lw=0.8)
        for a in (ax, ax2):
            a.axvline(35.5, color=plots.TEXT2, lw=0.8, ls="--")
        ax2.text(35.8, ax2.get_ylim()[0], " test →", fontsize=8, color=plots.TEXT2, va="bottom")
        ax2.text(35.2, ax2.get_ylim()[0], "← tune ", fontsize=8, color=plots.TEXT2, va="bottom", ha="right")
        ticks = [i for i, d in enumerate(days) if d.endswith("-01-01")]
        ax2.set_xticks(ticks, [days[i][:4] for i in ticks])
        if c == 0:
            ax2.set_ylabel("Net PnL per day ($k)")
    h, l = axes[1, 0].get_legend_handles_labels()
    fig.suptitle("Daily profit through time, next to the asset’s previous 30-day return",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.04))
    plots.save(fig, "15_pnl_over_time")
    return stats


def tier_daily() -> pl.DataFrame:
    r = pl.read_csv(R / "pro" / "runs.csv")
    c = pl.read_csv(R / "pro" / "choice.csv")
    return r.join(c.select("symbol", "tier", "k_bp", "theta"), on=["symbol", "tier", "k_bp", "theta"]) \
            .filter(pl.col("split") == "test")


def fig_queue_effect(t: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    tiers = [("T1", "Back of queue\n(retail)", plots.NEUTRAL), ("T2", "Front of queue", plots.SERIES[0]),
             ("T3", "Front of queue\n+ speed", "#1c5cab")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, sym in zip(axes, SYMBOLS):
        for i, (tier, lab, col) in enumerate(tiers):
            x = t.filter((pl.col("symbol") == sym) & (pl.col("tier") == tier)).sort("day")["net_pnl"].to_numpy() / 1e3
            m = x.mean(); a, b = boot_mean_ci(x)
            ax.bar(i, m, 0.6, color=col)
            ax.errorbar(i, m, yerr=[[m - a], [b - m]], fmt="none", ecolor=plots.TEXT2, elinewidth=1.2, capsize=3)
            ax.text(i, (b + 0.5) if m >= 0 else (a - 0.5), f"{m:+.1f}k", ha="center",
                    va="bottom" if m >= 0 else "top", fontsize=9, color=plots.TEXT)
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(range(3), [l for _, l, _ in tiers])
        ax.set_title(sym)
    axes[0].set_ylabel("Mean net PnL per day ($k), 95% CI")
    fig.suptitle("Quoting at the best price: back vs front of the queue (test days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "15_queue_effect")


def fig_fading_effect(t: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    groups = [("Back of queue", "T1", "T5"), ("Front of queue", "T3", "T4")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, sym in zip(axes, SYMBOLS):
        for g, (gname, nofade, fade) in enumerate(groups):
            for j, (tier, lab, col) in enumerate([(nofade, "No fading", plots.NEUTRAL), (fade, "With fading", plots.SERIES[2])]):
                s = t.filter((pl.col("symbol") == sym) & (pl.col("tier") == tier))
                adv = s["pnl_adverse_selection"].sum() / s["traded_usd"].sum() * 1e4
                x = g + (j - 0.5) * 0.36
                ax.bar(x, adv, 0.34, color=col, label=lab if (g, sym) == (0, SYMBOLS[0]) else None)
                ax.text(x, adv - 0.04, f"{adv:.2f}", ha="center", va="top", fontsize=9, color=plots.TEXT)
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(range(2), [g[0] for g in groups])
        ax.set_title(sym)
    axes[0].set_ylabel("Adverse selection, bp of volume\n(closer to 0 = fewer toxic fills)")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle("Quote fading cuts adverse selection (test days, quoting at the best price)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, bbox_to_anchor=(0.5, -0.06))
    plots.save(fig, "15_fading_effect")


def fig_cum_pnl(df: pl.DataFrame) -> None:
    """Cumulative net PnL through all tune then test days, with the hand-over marked."""
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    for ax, sym in zip(axes, SYMBOLS):
        ntune = None
        ends = []
        for st in STRATS:
            s = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st)).sort("day")
            days = s["day"].to_list()
            y = np.cumsum(s["net_pnl"].to_numpy()) / 1e3
            ntune = int((s["split"] == "tune").sum())
            ax.plot(np.arange(len(y)), y, "-", lw=2, color=plots.STRAT_COLOR[st], label=plots.STRAT_NAME[st])
            ax.plot([ntune - 1], [y[ntune - 1]], "o", ms=5, color=plots.STRAT_COLOR[st])
            ends.append([y[-1], st, y[-1] - y[ntune - 1]])
        # end-of-line labels, nudged apart so they never overlap
        span = ax.get_ylim()[1] - ax.get_ylim()[0]
        ends.sort()
        pos = [e[0] for e in ends]
        for i in range(1, len(pos)):
            pos[i] = max(pos[i], pos[i - 1] + 0.10 * span)
        for (v, st, tv), p_ in zip(ends, pos):
            ax.text(len(days) - 0.5, p_, f" {st} {v:+.0f}k\n (test {tv:+.1f}k)", fontsize=7.5,
                    color=plots.STRAT_COLOR[st], va="center", fontweight="bold")
        ax.axvspan(-0.5, ntune - 0.5, color="#EAF1FB", lw=0, zorder=0)
        ax.axvspan(ntune - 0.5, len(days) - 0.5, color="#FBEFE6", lw=0, zorder=0)
        ax.axvline(ntune - 0.5, color=plots.TEXT2, lw=1.2, ls="--")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        top = ax.get_ylim()[1]
        ax.text(ntune / 2, top, "Tune data 2021–23\n(settings chosen)", ha="center", va="top", fontsize=8, color=plots.TEXT2)
        ax.text(ntune + (len(days) - ntune) / 2, top, "Test data 2024–26\n(run once)", ha="center", va="top", fontsize=8, color=plots.TEXT2)
        ticks = [i for i, d in enumerate(days) if d.endswith("-01-01")]
        ax.set_xticks(ticks, [days[i][:4] for i in ticks])
        ax.set_xlim(-0.5, len(days) + 11)
        ax.set_title(sym)
    axes[0].set_ylabel("Cumulative net PnL ($k)")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle("Cumulative profit through time: tune data, then test data",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.06))
    plots.save(fig, "15_cum_pnl")


def fig_corr(df: pl.DataFrame, sym: str) -> None:
    """Daily PnL vs previous 30-day return, one panel per strategy."""
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    for ax, st in zip(axes, STRATS):
        s = df.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
        for split, col, mk in (("tune", plots.SERIES[0], "o"), ("test", plots.SERIES[1], "s")):
            t = s.filter(pl.col("split") == split)
            ax.scatter(t["trailing_30d_ret"].to_numpy() * 100, t["net_pnl"].to_numpy() / 1e3, s=22,
                       marker=mk, color=col, edgecolors=plots.SURFACE, linewidths=0.6,
                       label="Tune days 2021–23" if split == "tune" else "Test days 2024–26")
        x = s["trailing_30d_ret"].to_numpy() * 100
        y = s["net_pnl"].to_numpy() / 1e3
        rho, p = sst.spearmanr(x, y)
        t = s.filter(pl.col("split") == "test")
        rt, pt = sst.spearmanr(t["trailing_30d_ret"].to_numpy(), t["net_pnl"].to_numpy())
        # trend line only where the link is significant over all days AND on test days alone
        if p < 0.05 and pt < 0.05:
            b = np.polyfit(x, y, 1)
            xs = np.linspace(x.min(), x.max(), 20)
            ax.plot(xs, np.polyval(b, xs), color=plots.TEXT, lw=1.4)
            note = ""
        else:
            note = "\nno reliable link"
        star = lambda q: "*" if q < 0.05 else ""  # noqa: E731
        ax.text(0.03, 0.97, f"ρ all days {rho:+.2f}{star(p)}\nρ test days {rt:+.2f}{star(pt)}{note}",
                transform=ax.transAxes, va="top", fontsize=9, color=plots.TEXT,
                bbox=dict(facecolor=plots.SURFACE, edgecolor=plots.GRID, boxstyle="round,pad=0.3"))
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.axvline(0, color=plots.TEXT2, lw=0.6)
        ax.set_xlabel("Previous 30-day return (%)")
        ax.set_title(plots.STRAT_NAME[st])
    axes[0].set_ylabel("Net PnL that day ($k)")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle(f"{sym}: daily profit vs the previous 30-day return (Spearman ρ, * = p < 0.05)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, bbox_to_anchor=(0.5, -0.07))
    plots.save(fig, f"15_corr_{sym}")


def fig_vol_breakdown() -> None:
    """Spread capture, adverse selection and net PnL by volatility third (ETH test days)."""
    import matplotlib.pyplot as plt
    d = pl.read_csv(R / "regimes" / "test_days.csv").filter(pl.col("symbol") == "ETHUSDT")
    q = np.quantile(d.filter(pl.col("strategy") == "S1")["rv_ann"].to_numpy(), [1 / 3, 2 / 3])
    d = d.with_columns(pl.Series("t", np.digitize(d["rv_ann"].to_numpy(), q)))
    labs = ["Calm third", "Middle third", "Volatile third"]
    comps = [("pnl_spread_capture", "Spread captured", plots.SERIES[0]),
             ("pnl_adverse_selection", "Lost to adverse selection", plots.SERIES[7]),
             ("net_pnl", "Net PnL", plots.TEXT)]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=False)
    for ax, st in zip(axes, ("S1", "S2")):
        g = d.filter(pl.col("strategy") == st)
        allv = [abs(float(g[c].mean())) for c, _, _ in comps]
        pad = 0.02 * max(abs(float(g.filter(pl.col("t") == i)[c].mean())) for i in range(3) for c, _, _ in comps) / 1e3
        for j, (c, name, col) in enumerate(comps):
            vals = [float(g.filter(pl.col("t") == i)[c].mean()) / 1e3 for i in range(3)]
            x = np.arange(3) + (j - 1) * 0.27
            ax.bar(x, vals, 0.25, color=col, label=name)
            for x_, v in zip(x, vals):
                ax.text(x_, v + (pad if v >= 0 else -pad), f"{v:+.1f}" if st == "S1" else f"{v:+.2f}",
                        ha="center", va="bottom" if v >= 0 else "top", fontsize=8, color=plots.TEXT)
        rv = [float(g.filter(pl.col("t") == i)["rv_ann"].mean()) * 100 for i in range(3)]
        ax.set_xticks(range(3), [f"{l}\n(vol ≈ {v:.0f}%)" for l, v in zip(labs, rv)])
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_title(f"ETH · {plots.STRAT_NAME[st]}")
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo * 1.15, hi * 1.15)
    axes[0].set_ylabel("Average $k per day")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle("As volatility rises, adverse selection grows faster than spread capture (ETH test days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.08))
    plots.save(fig, "15_vol_breakdown")


def fig_markouts() -> None:
    """Markout curves per strategy on test days: edge at the fill, then 0.1 s ... 60 s later."""
    import matplotlib.pyplot as plt
    r = (pl.read_csv(R / "test" / "runs.csv")
           .filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5)
                   & (pl.col("latency_us") == 5000) & (pl.col("qty_filled") > 0)))
    hs = ["100ms", "1s", "5s", "10s", "30s", "60s"]
    xl = ["At fill", "0.1 s", "1 s", "5 s", "10 s", "30 s", "60 s"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    for ax, sym in zip(axes, SYMBOLS):
        ends = []
        for st in ("S1", "S2", "S3", "random"):
            g = r.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
            q = g["qty_filled"].sum()
            y = [float(g["pnl_spread_capture"].sum() / g["traded_usd"].sum() * 1e4)]
            y += [float((g[f"markout_{h}_bp"] * g["qty_filled"]).sum() / q) for h in hs]
            ax.plot(range(7), y, "--" if st == "random" else "-o", ms=4, lw=2,
                    color=plots.STRAT_COLOR[st], label=plots.STRAT_NAME[st])
            ends.append([y[-1], st])
        span = ax.get_ylim()[1] - ax.get_ylim()[0]
        ends.sort()
        pos = [e[0] for e in ends]
        for i in range(1, len(pos)):
            pos[i] = max(pos[i], pos[i - 1] + 0.05 * span)
        for (v, st), p_ in zip(ends, pos):
            ax.text(6.15, p_, f"{v:+.1f}", fontsize=8, color=plots.STRAT_COLOR[st], va="center",
                    fontweight="bold")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(range(7), xl)
        ax.set_xlim(-0.3, 6.7)
        ax.set_xlabel("Time after the fill")
        ax.set_title(sym)
    axes[0].set_ylabel("Markout: gain per fill in bp\n(+ = price moved in our favour)")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle("Markouts: how much of each fill's edge is left as time passes (test days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.07))
    plots.save(fig, "15_markouts")


ETH = "ETHUSDT"


def fig_cum_eth(df: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ends = []
    for st in STRATS:
        s = df.filter((pl.col("symbol") == ETH) & (pl.col("strategy") == st)).sort("day")
        days = s["day"].to_list()
        y = np.cumsum(s["net_pnl"].to_numpy()) / 1e3
        nt = int((s["split"] == "tune").sum())
        ax.plot(np.arange(len(y)), y, "-", lw=2.2, color=plots.STRAT_COLOR[st], label=plots.STRAT_NAME[st])
        ax.plot([nt - 1], [y[nt - 1]], "o", ms=6, color=plots.STRAT_COLOR[st])
        ends.append([y[-1], st, y[-1] - y[nt - 1]])
    ax.axvspan(-0.5, nt - 0.5, color="#EAF1FB", lw=0, zorder=0)
    ax.axvspan(nt - 0.5, len(days) - 0.5, color="#FBEFE6", lw=0, zorder=0)
    ax.axvline(nt - 0.5, color=plots.TEXT2, lw=1.2, ls="--")
    ax.axhline(0, color=plots.TEXT2, lw=0.8)
    top = ax.get_ylim()[1]
    ax.text(nt / 2, top, "Tune data 2021–23 (settings chosen here)", ha="center", va="top", fontsize=9, color=plots.TEXT2)
    ax.text(nt + (len(days) - nt) / 2, top, "Test data 2024–26 (run once)", ha="center", va="top", fontsize=9, color=plots.TEXT2)
    span = ax.get_ylim()[1] - ax.get_ylim()[0]
    ends.sort()
    pos = [e[0] for e in ends]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + 0.10 * span)
    for (v, st, tv), p_ in zip(ends, pos):
        ax.text(len(days) - 0.3, p_, f" {st} {v:+.0f}k\n (test {tv:+.1f}k)", fontsize=8.5,
                color=plots.STRAT_COLOR[st], va="center", fontweight="bold")
    ticks = [i for i, d in enumerate(days) if d.endswith("-01-01")]
    ax.set_xticks(ticks, [days[i][:4] for i in ticks])
    ax.set_xlim(-0.5, len(days) + 8)
    ax.set_ylabel("Cumulative net PnL ($k)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88), fontsize=8)
    fig.suptitle("ETH: cumulative profit through time, tune data then test data",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "16_cum_pnl_eth")


def fig_markouts_eth() -> None:
    import matplotlib.pyplot as plt
    r = (pl.read_csv(R / "test" / "runs.csv")
           .filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5)
                   & (pl.col("latency_us") == 5000) & (pl.col("qty_filled") > 0) & (pl.col("symbol") == ETH)))
    hs = ["100ms", "1s", "5s", "10s", "30s", "60s"]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ends = []
    for st in ("S1", "S2", "S3", "random"):
        g = r.filter(pl.col("strategy") == st)
        q = g["qty_filled"].sum()
        y = [float(g["pnl_spread_capture"].sum() / g["traded_usd"].sum() * 1e4)]
        y += [float((g[f"markout_{h}_bp"] * g["qty_filled"]).sum() / q) for h in hs]
        ax.plot(range(7), y, "--" if st == "random" else "-o", ms=5, lw=2.2, color=plots.STRAT_COLOR[st],
                label=plots.STRAT_NAME[st])
        ends.append([y[-1], st])
    span = ax.get_ylim()[1] - ax.get_ylim()[0]
    ends.sort()
    pos = [e[0] for e in ends]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + 0.05 * span)
    for (v, st), p_ in zip(ends, pos):
        ax.text(6.12, p_, f"{v:+.1f} bp", fontsize=9, color=plots.STRAT_COLOR[st], va="center", fontweight="bold")
    ax.axhline(0, color=plots.TEXT2, lw=0.8)
    ax.set_xticks(range(7), ["At fill", "0.1 s", "1 s", "5 s", "10 s", "30 s", "60 s"])
    ax.set_xlim(-0.3, 6.8)
    ax.set_xlabel("Time after the fill")
    ax.set_ylabel("Gain per fill (bp)\n+ = price moved our way")
    ax.legend(loc="upper right", fontsize=8)
    fig.suptitle("ETH markouts: how much of each fill’s edge is left as time passes (test days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "16_markouts_eth")


def fig_signal_eth() -> None:
    import matplotlib.pyplot as plt
    ic = pl.read_csv(R / "signal" / "ic.csv").filter(pl.col("symbol") == ETH)
    dec = pl.read_csv(R / "signal" / "deciles.csv").filter(pl.col("symbol") == ETH).sort("decile")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.4), gridspec_kw={"width_ratios": [1, 1.1]})
    feats = [("imb1", "Best-level\nimbalance"), ("imb5", "Top-5\nimbalance"), ("micro_bp", "Microprice\noffset"),
             ("flow_1s", "Trade flow\n1 s"), ("flow_10s", "Trade flow\n10 s"), ("flow_60s", "Trade flow\n60 s")]
    w = 0.26
    for j, h in enumerate(("1s", "5s", "30s")):
        vals = [float(ic.filter((pl.col("feature") == f) & (pl.col("horizon") == h))["ic_mean"][0]) for f, _ in feats]
        a1.bar(np.arange(len(feats)) + (j - 1) * w, vals, w * 0.9, color=plots.SERIES[j], label=f"next {h}")
    a1.axhline(0, color=plots.TEXT2, lw=0.8)
    a1.set_xticks(range(len(feats)), [l for _, l in feats], fontsize=8)
    a1.set_ylabel("Correlation with the next mid move\n(mean of 36 tune days)")
    a1.set_title("Which features predict the next move?")
    a1.legend(fontsize=8)
    x = dec["decile"].to_numpy()
    a2.plot(x, dec["realised_mean_bp"], "-o", color=plots.SERIES[0], lw=2, label="Realised 5 s move")
    a2.plot(x, dec["pred_mean_bp"], "--", color=plots.NEUTRAL, lw=1.6, label="Predicted (out of sample)")
    a2.axhline(0, color=plots.TEXT2, lw=0.8)
    a2.set_xticks(x)
    a2.set_xlabel("Decile of the predicted move")
    a2.set_ylabel("Mean 5 s mid move (bp)")
    a2.set_title("Calibrated, but only ±0.6 bp")
    a2.legend(fontsize=8, loc="upper left")
    fig.suptitle("ETH: the order-book signal on its own (tune days, each day predicted by a model fitted without it)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "16_signal_eth")


def fig_sensitivity_eth() -> None:
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    s = pl.read_csv(R / "tune" / "grid_summary.csv").filter((pl.col("fill_rule") == "conservative") & (pl.col("symbol") == ETH))
    deltas = sorted(s["delta_bp"].unique().to_list())
    cmap = LinearSegmentedColormap.from_list("div", plots.DIVERGING[::-1])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    specs = [("S2", "k_bp", [1.0, 2.0, 5.0, 10.0], "Inventory skew k (bp)", None),
             ("S3", "alpha", [0.5, 1.0, 2.0], "Signal weight α", 10.0)]
    for ax, (st, col, vals, ylab, kfix) in zip(axes, specs):
        g = s.filter(pl.col("strategy") == st)
        if kfix is not None:
            g = g.filter(pl.col("k_bp") == kfix)
        M = np.array([[g.filter((pl.col("delta_bp") == d) & (pl.col(col) == v))["sharpe"][0] for d in deltas] for v in vals])
        lim = np.nanmax(np.abs(M))
        ax.imshow(M, cmap=cmap, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto", origin="lower")
        for i in range(len(vals)):
            for j in range(len(deltas)):
                ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=8, color=plots.TEXT)
        ax.set_xticks(range(len(deltas)), [f"{d:g}" for d in deltas])
        ax.set_yticks(range(len(vals)), [f"{v:g}" for v in vals])
        ax.set_xlabel("Quote distance δ (bp)")
        ax.set_ylabel(ylab)
        ax.set_title(f"{plots.STRAT_NAME[st]}" + (" (k = 10)" if kfix else ""))
        ax.grid(False)
    fig.suptitle("ETH: tune-period Sharpe across settings (blue = gain, red = loss)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "16_sensitivity_eth")


def fig_queue_position() -> None:
    import matplotlib.pyplot as plt
    q = pl.read_csv(R / "robust" / "queue.csv").filter(pl.col("symbol") == ETH).sort("queue_frac")
    fig, ax = plt.subplots(figsize=(12, 4.6))
    for fade, col, name in ((False, plots.SERIES[0], "No fading"), (True, plots.SERIES[2], "With quote fading")):
        s = q.filter(pl.col("fade") == fade)
        x = s["queue_frac"].to_numpy() * 100
        ax.plot(x, s["net_bp"], "-o", lw=2.2, ms=6, color=col, label=f"{name}: with −0.5 bp rebate")
        ax.plot(x, s["net_no_fee_bp"], ":", lw=1.8, color=col, label=f"{name}: before rebate")
        for xi, v, usd in zip(x, s["net_bp"], s["mean_daily_pnl"]):
            ax.text(xi, v + (0.04 if fade else -0.05), f"${usd / 1e3:+.1f}k", ha="center",
                    va="bottom" if fade else "top", fontsize=7.5, color=col)
    ax.axhline(0, color=plots.TEXT2, lw=1)
    ax.set_xticks([0, 10, 25, 50, 75, 100], ["Front\n(0%)", "10%", "25%", "50%", "75%", "Back\n(100%)"])
    ax.set_xlabel("Share of the displayed queue ahead of us when we join")
    ax.set_ylabel("Net profit (bp of volume traded)")
    ax.legend(fontsize=8, loc="upper right")
    fig.suptitle("ETH: quoting at the best price, by queue position (test days; labels = $ per day, upper bound)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "16_queue_position")


def fig_fading_delay() -> None:
    import matplotlib.pyplot as plt
    d = pl.read_csv(R / "robust" / "delay.csv").filter(pl.col("symbol") == ETH).sort("delay_ms")
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(d.height)
    ax.bar(x - 0.18, d["net_bp"], 0.34, color=plots.SERIES[2], label="With −0.5 bp rebate")
    ax.bar(x + 0.18, d["net_no_fee_bp"], 0.34, color=plots.NEUTRAL, label="Before rebate")
    for xi, v in zip(x, d["net_bp"]):
        ax.text(xi - 0.18, v + 0.01, f"{v:+.2f}", ha="center", fontsize=8, color=plots.TEXT)
    for xi, v in zip(x, d["net_no_fee_bp"]):
        ax.text(xi + 0.18, v - 0.01, f"{v:+.2f}", ha="center", va="top", fontsize=8, color=plots.TEXT)
    ax.axhline(0, color=plots.TEXT2, lw=1)
    ax.set_xticks(x, [f"{m} ms" for m in d["delay_ms"]])
    ax.set_xlabel("How late we see the order book")
    ax.set_ylabel("Net profit (bp of volume)")
    ax.legend(fontsize=8)
    fig.suptitle("ETH: front of queue + fading, with the whole decision delayed (test days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "16_fading_delay")


def fig_rebate_split() -> None:
    import matplotlib.pyplot as plt
    q = pl.read_csv(R / "robust" / "queue.csv").filter((pl.col("symbol") == ETH) & pl.col("queue_frac").is_in([0.0, 1.0]))
    cases = [(1.0, False, "Back of queue"), (1.0, True, "Back + fading"), (0.0, False, "Front of queue"), (0.0, True, "Front + fading")]
    comps = [("spread_bp", "Spread captured", plots.SERIES[0]), ("adverse_bp", "Adverse selection", plots.SERIES[7]),
             ("inventory_bp", "Inventory", plots.SERIES[3]), ("rebate_bp", "Maker rebate", plots.SERIES[2])]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    w = 0.18
    for i, (f, fade, _) in enumerate(cases):
        r = q.filter((pl.col("queue_frac") == f) & (pl.col("fade") == fade)).row(0, named=True)
        for j, (c, name, col) in enumerate(comps):
            ax.bar(i + (j - 1.5) * w, r[c], w * 0.92, color=col, label=name if i == 0 else None)
        ax.plot(i + 0.5, r["net_bp"], "D", color=plots.TEXT, ms=7, label="Net (with rebate)" if i == 0 else None)
        ax.plot(i + 0.5, r["net_no_fee_bp"], "o", mfc=plots.SURFACE, mec=plots.TEXT, ms=8, mew=1.6,
                label="Net before rebate" if i == 0 else None)
        ax.text(i + 0.5, r["net_bp"] + 0.06, f"{r['net_bp']:+.2f}", ha="center", fontsize=8, color=plots.TEXT)
        ax.text(i + 0.5, r["net_no_fee_bp"] - 0.07, f"{r['net_no_fee_bp']:+.2f}", ha="center", va="top", fontsize=8, color=plots.TEXT2)
    ax.axhline(0, color=plots.TEXT2, lw=1)
    ax.set_xticks(np.arange(4) + 0.1, [c[2] for c in cases])
    ax.set_xlim(-0.6, 4.0)
    ax.set_ylabel("bp of volume traded")
    h, l = ax.get_legend_handles_labels()
    fig.suptitle("ETH: where the profit comes from, quoting at the best price (test days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=6, fontsize=8, bbox_to_anchor=(0.5, -0.07))
    plots.save(fig, "16_rebate_split")


def main() -> None:
    plots.style()
    fig_queue_position()
    fig_fading_delay()
    fig_rebate_split()
    fig_markouts_eth()
    fig_signal_eth()
    fig_sensitivity_eth()
    fig_cum_eth(daily_frozen())
    fig_markouts()
    df = daily_frozen()
    fig_cum_pnl(df)
    for sym in SYMBOLS:
        fig_corr(df, sym)
    fig_vol_breakdown()
    print(df.group_by("symbol", "strategy", "split").agg(pl.len(), pl.col("net_pnl").mean()).sort("symbol", "strategy", "split"))
    fig_strategy_results(df)
    stats = fig_over_time(df)
    for k, v in stats.items():
        print(k, "all days rho=%.2f p=%.3f | test rho=%.2f p=%.3f" % v)
    t = tier_daily()
    fig_queue_effect(t)
    fig_fading_effect(t)


if __name__ == "__main__":
    main()
