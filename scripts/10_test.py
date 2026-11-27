"""Step 10: run the frozen strategies once on test/ (ETH and SOL) with CIs.

Runs: frozen S1/S2/S3 per asset + random benchmark (5 seeds)
      x {conservative, optimistic} x fees {-0.5, 0, 2} bp, latency 5 ms
      + latency sensitivity (50 ms, conservative, -0.5 bp) for S1-S3

Refuses to run if the code hash differs from the one recorded at freeze time, unless
--allow-code-change is passed (then the change must be logged in the protocol).

Output: results/test/runs.csv, minute_pnl.npy (+ index), summary.csv, summary.md
        reports/figures/10_*.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm import plots  # noqa: E402
from mm.io import ROOT, SYMBOLS, days  # noqa: E402
from mm.runner import run_grid  # noqa: E402
from mm.sim import CONSERVATIVE, OPTIMISTIC, SimConfig  # noqa: E402
from mm.stats import block_boot_sharpe_ci, boot_mean_ci, boot_sharpe_ci, sharpe  # noqa: E402
from mm.strategies import Strategy  # noqa: E402

FROZEN = ROOT / "results" / "frozen_params.json"
FEES = [-0.5, 0.0, 2.0]
SEEDS = range(5)


def frozen_strategies(sym: str, frozen: dict) -> list[Strategy]:
    p = frozen["params"][sym]
    return [Strategy(st, p[st]["delta_bp"], p[st]["k_bp"], p[st]["alpha"]) for st in ("S1", "S2", "S3")]


def evaluate(split: str, out_dir: Path, allow_code_change: bool = False) -> pl.DataFrame:
    import importlib
    tune_mod = importlib.import_module("09_tune")
    frozen = json.loads(FROZEN.read_text())
    if frozen["code_hash"] != tune_mod.code_hash() and not allow_code_change:
        sys.exit("Code changed since parameters were frozen. Re-run with --allow-code-change "
                 "and record the change in the protocol change log.")
    out_dir.mkdir(parents=True, exist_ok=True)
    all_rows, all_min, index = [], [], []
    for sym in SYMBOLS:
        strats = frozen_strategies(sym, frozen) + [Strategy("random", seed=s) for s in SEEDS]
        combos = [(s, SimConfig(fill_rule=r, fee_bp=f)) for s in strats
                  for r in (CONSERVATIVE, OPTIMISTIC) for f in FEES]
        combos += [(s, SimConfig(fill_rule=CONSERVATIVE, fee_bp=-0.5, latency_us=50_000))
                   for s in strats[:3]]
        jobs = [(split, d, sym) for d in days(split)]
        df, mins = run_grid(jobs, combos, keep_minutes=True)
        all_rows.append(df)
        all_min.append(mins)
    df = pl.concat(all_rows, how="diagonal")
    mins = np.concatenate(all_min)
    df = df.with_row_index("run_id")
    df.write_csv(out_dir / "runs.csv")
    np.save(out_dir / "minute_pnl.npy", mins)
    summarise(df, mins, out_dir, split)
    return df


def _wmean(g: pl.DataFrame, col: str) -> float:
    s = g.filter((pl.col("qty_filled") > 0) & pl.col(col).is_not_nan())
    q = s["qty_filled"].sum()
    return float((s[col] * s["qty_filled"]).sum() / q) if q > 0 else np.nan


def summarise(df: pl.DataFrame, mins: np.ndarray, out_dir: Path, split: str) -> None:
    rows = []
    groups = df.group_by("symbol", "strategy", "fill_rule", "fee_bp", "latency_us")
    for (sym, st, rule, fee, lat), g in groups:
        daily = g.group_by("day").agg(pl.col("net_pnl").mean()).sort("day")["net_pnl"].to_numpy()
        lo, hi = boot_mean_ci(daily)
        slo, shi = boot_sharpe_ci(daily)
        tot = g["traded_usd"].sum()
        r = {"symbol": sym, "strategy": st, "fill_rule": rule, "fee_bp": fee, "latency_ms": lat / 1000,
             "n_days": len(daily), "mean_daily_pnl": float(daily.mean()), "pnl_ci_lo": lo,
             "pnl_ci_hi": hi, "total_pnl": float(daily.sum()), "sharpe": sharpe(daily, 365),
             "sharpe_ci_lo": slo, "sharpe_ci_hi": shi,
             "frac_days_positive": float((daily > 0).mean()),
             "median_intraday_sharpe": float(g["sharpe_intraday_ann"].median()),
             "max_abs_inv_usd": float(g["max_abs_inv_usd"].max()),
             "mean_max_abs_inv_usd": float(g["max_abs_inv_usd"].mean()),
             "mean_abs_inv_usd": float(g["mean_abs_inv_usd"].mean()),
             "spread_capture_bp": float(g["pnl_spread_capture"].sum() / tot * 1e4) if tot else np.nan,
             "adverse_selection_bp": float(g["pnl_adverse_selection"].sum() / tot * 1e4) if tot else np.nan,
             "inventory_bp": float(g["pnl_inventory"].sum() / tot * 1e4) if tot else np.nan,
             "fees_bp": float(-g["fees"].sum() / tot * 1e4) if tot else np.nan,
             "net_bp": float(g["net_pnl"].sum() / tot * 1e4) if tot else np.nan,
             "spread_capture_usd_day": float(g["pnl_spread_capture"].mean()),
             "adverse_selection_usd_day": float(g["pnl_adverse_selection"].mean()),
             "inventory_usd_day": float(g["pnl_inventory"].mean()),
             "fees_usd_day": float(-g["fees"].mean()),
             "traded_usd_day": float(g["traded_usd"].mean()),
             "market_share": float(g["market_share"].mean()),
             "fill_rate_orders": float(g["fill_rate_orders"].mean()),
             "fill_rate_qty": float(g["fill_rate_qty"].mean()),
             "fills_per_hour": float(g["fills_per_hour"].mean()),
             # quantity-weighted over days that had fills (no-fill days have NaN markouts)
             **{f"markout_{h}_bp": _wmean(g, f"markout_{h}_bp") for h in ("1s", "5s", "60s")},
             "n_fills_total": int(g["n_fills"].sum()),
             "days_with_fills": int(g.filter(pl.col("n_fills") > 0)["day"].n_unique())}
        rows.append(r)
    summ = pl.DataFrame(rows).sort("symbol", "fill_rule", "fee_bp", "latency_ms", "strategy")
    summ.write_csv(out_dir / "summary.csv")

    # per-day intraday Sharpe with block-bootstrap CI for the headline configuration
    head = df.filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5)
                     & (pl.col("latency_us") == 5000) & (pl.col("strategy") != "random"))
    per_day = []
    for r in head.iter_rows(named=True):
        lo, hi = block_boot_sharpe_ci(mins[r["run_id"]].astype(float))
        per_day.append({"symbol": r["symbol"], "day": r["day"], "strategy": r["strategy"],
                        "net_pnl": r["net_pnl"], "sharpe_intraday": r["sharpe_intraday_ann"],
                        "sharpe_intraday_lo": lo, "sharpe_intraday_hi": hi,
                        "max_abs_inv_usd": r["max_abs_inv_usd"],
                        "pnl_spread_capture": r["pnl_spread_capture"],
                        "pnl_adverse_selection": r["pnl_adverse_selection"],
                        "pnl_inventory": r["pnl_inventory"], "fees": -r["fees"],
                        "fill_rate_orders": r["fill_rate_orders"], "traded_usd": r["traded_usd"]})
    pl.DataFrame(per_day).sort("symbol", "strategy", "day").write_csv(out_dir / "per_day_headline.csv")
    write_md(summ, out_dir, split)
    figures(df, summ, out_dir, split)


def write_md(summ: pl.DataFrame, out_dir: Path, split: str) -> None:
    L = [f"# Results on `{split}/` (frozen parameters)", ""]
    for rule in ("conservative", "optimistic"):
        L += [f"## {rule.capitalize()} fills, 5 ms latency", "",
              "| Asset | Strategy | Fee | Mean daily PnL [95% CI] | Sharpe (ann.) [95% CI] | Days > 0 | Max inventory | Net bp of volume |",
              "|---|---|---|---|---|---|---|---|"]
        s = summ.filter((pl.col("fill_rule") == rule) & (pl.col("latency_ms") == 5))
        for r in s.iter_rows(named=True):
            L.append(f"| {r['symbol']} | {plots.STRAT_NAME[r['strategy']]} | {r['fee_bp']:+g} bp | "
                     f"${r['mean_daily_pnl']:,.0f} [{r['pnl_ci_lo']:,.0f}, {r['pnl_ci_hi']:,.0f}] | "
                     f"{r['sharpe']:.1f} [{r['sharpe_ci_lo']:.1f}, {r['sharpe_ci_hi']:.1f}] | "
                     f"{r['frac_days_positive']:.0%} | ${r['max_abs_inv_usd']:,.0f} | {r['net_bp']:.2f} |")
        L.append("")
    L += ["## PnL decomposition (conservative, −0.5 bp, bp of traded notional)", "",
          "| Asset | Strategy | Spread capture | Adverse selection (5 s) | Inventory | Fees | Net |",
          "|---|---|---|---|---|---|---|"]
    s = summ.filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5)
                    & (pl.col("latency_ms") == 5))
    for r in s.iter_rows(named=True):
        L.append(f"| {r['symbol']} | {plots.STRAT_NAME[r['strategy']]} | {r['spread_capture_bp']:.2f} | "
                 f"{r['adverse_selection_bp']:.2f} | {r['inventory_bp']:.2f} | {r['fees_bp']:.2f} | {r['net_bp']:.2f} |")
    L += ["", "## Fill statistics (conservative, −0.5 bp)", "",
          "| Asset | Strategy | Orders filled | Qty filled / quoted | Fills per hour | Days with fills | Traded per day | Market share | Markout 1 s | Markout 60 s |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in s.iter_rows(named=True):
        L.append(f"| {r['symbol']} | {plots.STRAT_NAME[r['strategy']]} | {r['fill_rate_orders']:.3%} | "
                 f"{r['fill_rate_qty']:.3%} | {r['fills_per_hour']:,.1f} | {r['days_with_fills']}/{r['n_days']} | "
                 f"${r['traded_usd_day']:,.0f} | {r['market_share']:.3%} | "
                 f"{r['markout_1s_bp']:.2f} | {r['markout_60s_bp']:.2f} |")
    L += ["", "## Latency sensitivity (conservative, −0.5 bp)", "",
          "| Asset | Strategy | 5 ms mean daily PnL | 50 ms mean daily PnL |", "|---|---|---|---|"]
    for sym in SYMBOLS:
        for st in ("S1", "S2", "S3"):
            a = s.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
            b = summ.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st)
                            & (pl.col("latency_ms") == 50))
            if a.height and b.height:
                L.append(f"| {sym} | {plots.STRAT_NAME[st]} | ${a['mean_daily_pnl'][0]:,.0f} | ${b['mean_daily_pnl'][0]:,.0f} |")
    (out_dir / "summary.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


def figures(df: pl.DataFrame, summ: pl.DataFrame, out_dir: Path, split: str) -> None:
    import matplotlib.pyplot as plt
    plots.style()
    tag = "10" if split == "test" else "13"
    head = df.filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == -0.5)
                     & (pl.col("latency_us") == 5000))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, sym in zip(axes, SYMBOLS):
        for st in ("S1", "S2", "S3", "random"):
            g = (head.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st))
                     .group_by("day").agg(pl.col("net_pnl").mean()).sort("day"))
            ax.plot(np.arange(g.height), np.cumsum(g["net_pnl"].to_numpy()) / 1e3,
                    "--" if st == "random" else "-", color=plots.STRAT_COLOR[st],
                    label=plots.STRAT_NAME[st])
        ds = sorted(head["day"].unique().to_list())
        step = max(1, len(ds) // 6)
        cut = slice(0, 7) if len({d[:7] for d in ds}) > 1 else slice(5, 10)   # month, or MM-DD
        ax.set_xticks(range(0, len(ds), step), [ds[i][cut] for i in range(0, len(ds), step)], rotation=20)
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_title(sym)
    axes[0].set_ylabel("Cumulative net PnL ($k)")
    axes[1].legend(fontsize=7)
    fig.suptitle(f"Cumulative net PnL over {split} days (conservative fills, −0.5 bp rebate)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, f"{tag}_{split}_cum_pnl")

    s = summ.filter((pl.col("latency_ms") == 5) & (pl.col("strategy") != "random"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, sym in zip(axes, SYMBOLS):
        labels, y = [], 0
        for fee in FEES:
            for rule in ("conservative", "optimistic"):
                for st in ("S1", "S2", "S3"):
                    r = s.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st)
                                 & (pl.col("fill_rule") == rule) & (pl.col("fee_bp") == fee))
                    if not r.height:
                        continue
                    r = r.row(0, named=True)
                    ax.errorbar(r["sharpe"], y, xerr=[[r["sharpe"] - r["sharpe_ci_lo"]],
                                                      [r["sharpe_ci_hi"] - r["sharpe"]]],
                                fmt="o" if rule == "conservative" else "s", ms=5,
                                color=plots.STRAT_COLOR[st], ecolor=plots.STRAT_COLOR[st],
                                mfc=plots.STRAT_COLOR[st] if rule == "conservative" else plots.SURFACE,
                                elinewidth=1.2, capsize=0)
                    y += 1
                labels.append(f"{fee:+g} bp, {rule[:4]}.")
            y += 0.6
        ax.axvline(0, color=plots.TEXT2, lw=0.8)
        ax.set_yticks([i * 3.6 + 1 for i in range(len(labels))], labels)
        ax.invert_yaxis()
        ax.set_xlabel("Sharpe of daily PnL (ann.), 95% CI")
        ax.set_title(sym)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color=plots.STRAT_COLOR[st], marker="o", ls="", label=plots.STRAT_NAME[st])
               for st in ("S1", "S2", "S3")]
    handles += [Line2D([], [], color=plots.TEXT2, marker="s", mfc=plots.SURFACE, ls="", label="optimistic fills (hollow)")]
    axes[1].legend(handles=handles, fontsize=7, loc="lower right")
    fig.suptitle(f"Sharpe with 95% CI on {split} days, by fee and fill rule",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, f"{tag}_{split}_sharpe_ci")


if __name__ == "__main__":
    if "--summarise-only" in sys.argv:   # rebuild tables/figures from saved runs, no simulation
        split = "trial_final" if "--trial" in sys.argv else "test"
        out = ROOT / "results" / ("trial" if split == "trial_final" else "test")
        summarise(pl.read_csv(out / "runs.csv"), np.load(out / "minute_pnl.npy"), out, split)
    else:
        evaluate("test", ROOT / "results" / "test", "--allow-code-change" in sys.argv)
