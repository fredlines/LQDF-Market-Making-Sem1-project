"""Step 14b: would a professional firm's advantages make quoting at the best price profitable?

A diagnostic ladder: each tier adds one advantage. All tiers quote AT the best price (delta = 0)
with inventory skew k; same $10k clips, +/-$50k limit, -0.5 bp rebate, same accounting.

  T1 retail      back of queue (conservative), 5 ms latency, 100 ms decisions
  T2 + front     front of queue (optimistic),  5 ms latency, 100 ms decisions
  T3 + speed     front of queue,               1 ms latency,  10 ms decisions
  T4 + fading    T3 + pull the side about to be hit when |best-level imbalance| > theta
  T5 fade only   back of queue, 1 ms, 10 ms decisions, with fading (is speed+fading enough
                 without queue priority?)

k (and theta) chosen per tier and asset on the sampled tune days only (Sharpe of daily PnL).
Test and trial were already seen earlier in the project, so this is a diagnostic, not a new
out-of-sample claim.

Output: results/pro/runs.csv, choice.csv, summary.csv, summary.md; reports/figures/14_*.png
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm import plots  # noqa: E402
from mm.features import load_day, trading_tick  # noqa: E402
from mm.io import ROOT, SYMBOLS, load  # noqa: E402
from mm.sim import CONSERVATIVE, OPTIMISTIC, SimConfig  # noqa: E402
from mm.sim_fast import run_fast_day  # noqa: E402
from mm.stats import boot_mean_ci, sharpe  # noqa: E402

import importlib  # noqa: E402
grid = importlib.import_module("14a_fast_grid")

OUT = ROOT / "results" / "pro"
KS = [0.0, 1.0, 2.0, 5.0, 10.0]
THETAS = [0.1, 0.2, 0.4, 0.6, 0.8]
FEE = -0.5
TIERS = {
    "T1": ("Retail", "100ms", CONSERVATIVE, 5_000, False),
    "T2": ("+ Front of queue", "100ms", OPTIMISTIC, 5_000, False),
    "T3": ("+ Speed (1 ms, 10 ms decisions)", "10ms", OPTIMISTIC, 1_000, False),
    "T4": ("+ Quote fading", "10ms", OPTIMISTIC, 1_000, True),
    "T5": ("Fast + fading, back of queue", "10ms", CONSERVATIVE, 1_000, True),
}


def load_fast(split: str, day: str, sym: str) -> dict:
    g = pl.read_parquet(grid.path(split, day, sym))
    tr = load(split, day, "trades", sym, columns=["ts", "price", "amount", "buy"])
    col = lambda c, f=float: g[c].to_numpy().astype(f).reshape(-1, 1)  # noqa: E731
    bpx, apx = col("bp1"), col("ap1")
    return {"split": split, "day": day, "symbol": sym, "t": g["t"].to_numpy(),
            "bpx": bpx, "apx": apx, "bsz": col("bs1"), "asz": col("as1"),
            "mid": 0.5 * (bpx[:, 0] + apx[:, 0]), "tick": trading_tick(tr["price"].to_numpy()),
            "tr_t": tr["ts"].to_numpy(), "tr_px": tr["price"].to_numpy(),
            "tr_q": tr["amount"].to_numpy(), "tr_buy": tr["buy"].to_numpy()}


def work(split: str, day: str, sym: str) -> list[dict]:
    d100 = load_day(split, day, sym)
    d10 = load_fast(split, day, sym)
    mkt_usd = float((d100["tr_q"] * d100["tr_px"]).sum())
    rows = []
    for tier, (_, res, rule, lat, fade) in TIERS.items():
        dd = d100 if res == "100ms" else d10
        cfg = SimConfig(fill_rule=rule, latency_us=lat, fee_bp=FEE)
        for k in KS:
            for th in (THETAS if fade else [np.inf]):
                r = run_fast_day(dd, cfg, k, th)
                rows.append({"split": split, "day": day, "symbol": sym, "tier": tier, "k_bp": k,
                             "theta": th if np.isfinite(th) else None,
                             "market_share": r["traded_usd"] / mkt_usd,
                             **{c: r[c] for c in ["net_pnl", "fees", "n_fills", "n_orders", "n_fades",
                                                  "traded_usd", "max_abs_inv_usd", "uptime_bid",
                                                  "uptime_ask", "pnl_spread_capture",
                                                  "pnl_adverse_selection", "pnl_inventory",
                                                  "markout_1s_bp", "markout_60s_bp",
                                                  "sharpe_intraday_ann"]}})
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(sp, d, s) for sp, d in grid.sample_days() for s in SYMBOLS]
    rows = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for i, r in enumerate(ex.map(work, *zip(*jobs)), 1):
            rows.extend(r)
            print(f"[{i}/{len(jobs)}] {r[0]['split']} {r[0]['day']} {r[0]['symbol']}", flush=True)
    df = pl.DataFrame(rows, infer_schema_length=None).with_columns(pl.col("theta").fill_null(-1.0))
    df.write_csv(OUT / "runs.csv")
    summarise(df)


def summarise(df: pl.DataFrame) -> None:
    # choose k, theta per tier x asset on the sampled tune days
    tune = df.filter(pl.col("split") == "tune")
    choice = []
    for (sym, tier), g in tune.group_by("symbol", "tier"):
        best = None
        for (k, th), h in g.group_by("k_bp", "theta"):
            x = h.sort("day")["net_pnl"].to_numpy()
            key = (sharpe(x, 365), x.mean())
            if best is None or key > best[0]:
                best = (key, k, th)
        choice.append({"symbol": sym, "tier": tier, "k_bp": best[1], "theta": best[2],
                       "tune_sharpe": best[0][0]})
    choice = pl.DataFrame(choice).sort("symbol", "tier")
    choice.write_csv(OUT / "choice.csv")

    chosen = df.join(choice.select("symbol", "tier", "k_bp", "theta"),
                     on=["symbol", "tier", "k_bp", "theta"])
    rows = []
    for (sym, tier, split), g in chosen.group_by("symbol", "tier", "split"):
        x = g.sort("day")["net_pnl"].to_numpy()
        lo, hi = boot_mean_ci(x)
        tot = g["traded_usd"].sum()
        gross = g["net_pnl"].sum() + g["fees"].sum()          # PnL at a zero fee
        rows.append({"symbol": sym, "tier": tier, "name": TIERS[tier][0], "split": split,
                     "n_days": len(x), "mean_daily_pnl": float(x.mean()), "ci_lo": lo, "ci_hi": hi,
                     "sharpe": sharpe(x, 365), "frac_days_positive": float((x > 0).mean()),
                     "traded_usd_day": float(g["traded_usd"].mean()),
                     "market_share": float(g["market_share"].mean()),
                     "fills_per_hour": float(g["n_fills"].mean() / 24),
                     "fade_share": float(g["n_fades"].sum() / max(1, g["n_orders"].sum() + g["n_fades"].sum())),
                     "spread_bp": float(g["pnl_spread_capture"].sum() / tot * 1e4) if tot else np.nan,
                     "adverse_bp": float(g["pnl_adverse_selection"].sum() / tot * 1e4) if tot else np.nan,
                     "inventory_bp": float(g["pnl_inventory"].sum() / tot * 1e4) if tot else np.nan,
                     "net_bp": float(g["net_pnl"].sum() / tot * 1e4) if tot else np.nan,
                     "breakeven_fee_bp": float(gross / tot * 1e4) if tot else np.nan,
                     "max_abs_inv_usd": float(g["max_abs_inv_usd"].max())})
    summ = pl.DataFrame(rows).sort("symbol", "split", "tier")
    summ.write_csv(OUT / "summary.csv")
    write_md(summ, choice)
    figures(summ)


def write_md(summ: pl.DataFrame, choice: pl.DataFrame) -> None:
    L = ["# Step 14: tier comparison (diagnostic)", "",
         "All tiers quote at the best price; −0.5 bp rebate; k and θ chosen on sampled tune days.", "",
         "## Chosen settings", "", "| Asset | Tier | k (bp) | θ (fade threshold) | Tune Sharpe |", "|---|---|---|---|---|"]
    for r in choice.iter_rows(named=True):
        L.append(f"| {r['symbol']} | {r['tier']} {TIERS[r['tier']][0]} | {r['k_bp']:g} | "
                 f"{'off' if r['theta'] < 0 else r['theta']} | {r['tune_sharpe']:.1f} |")
    for split in ("tune", "test", "trial_final"):
        L += ["", f"## {split} (sampled days)", "",
              "| Asset | Tier | Mean $/day [95% CI] | Sharpe | Days > 0 | Spread | Adverse | Inventory | Net bp | Break-even fee (bp) | Fills/h | Market share |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in summ.filter(pl.col("split") == split).iter_rows(named=True):
            L.append(f"| {r['symbol']} | {r['tier']} {r['name']} | ${r['mean_daily_pnl']:,.0f} "
                     f"[{r['ci_lo']:,.0f}, {r['ci_hi']:,.0f}] | {r['sharpe']:.1f} | {r['frac_days_positive']:.0%} | "
                     f"{r['spread_bp']:.2f} | {r['adverse_bp']:.2f} | {r['inventory_bp']:.2f} | {r['net_bp']:.2f} | "
                     f"{r['breakeven_fee_bp']:+.2f} | {r['fills_per_hour']:,.0f} | {r['market_share']:.1%} |")
    (OUT / "summary.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


def figures(summ: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    plots.style()
    tiers = ["T1", "T2", "T3", "T4"]
    labels = ["Retail", "+ Front\nof queue", "+ Speed", "+ Quote\nfading"]
    cols = {"tune": plots.SERIES[0], "test": plots.SERIES[1], "trial_final": plots.SERIES[2]}
    names = {"tune": "Tune (2021–23)", "test": "Test (2024–26)", "trial_final": "Trial (Oct 2026)"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    w = 0.26
    for ax, sym in zip(axes, SYMBOLS):
        for j, split in enumerate(("tune", "test", "trial_final")):
            s = summ.filter((pl.col("symbol") == sym) & (pl.col("split") == split))
            vals = [s.filter(pl.col("tier") == t) for t in tiers]
            y = [v["mean_daily_pnl"][0] / 1e3 for v in vals]
            lo = [y[i] - vals[i]["ci_lo"][0] / 1e3 for i in range(4)]
            hi = [vals[i]["ci_hi"][0] / 1e3 - y[i] for i in range(4)]
            x = np.arange(4) + (j - 1) * w
            ax.bar(x, y, w * 0.9, color=cols[split], label=names[split])
            ax.errorbar(x, y, yerr=[lo, hi], fmt="none", ecolor=plots.TEXT2, elinewidth=1, capsize=2)
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(range(4), labels)
        ax.set_yscale("symlog", linthresh=1)
        ax.set_title(sym)
    axes[0].set_ylabel("Mean net PnL, $k per day (symlog), 95% CI")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle("Step 14 - quoting at the best price, adding one professional advantage at a time",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "14_tier_ladder")

    comps = [("spread_bp", "Spread capture", plots.SERIES[0]), ("adverse_bp", "Adverse selection (5 s)", plots.SERIES[7]),
             ("inventory_bp", "Inventory", plots.SERIES[3])]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, sym in zip(axes, SYMBOLS):
        s = summ.filter((pl.col("symbol") == sym) & (pl.col("split") == "test"))
        rows = [s.filter(pl.col("tier") == t).row(0, named=True) for t in tiers]
        x = np.arange(4)
        for j, (c, nm, col) in enumerate(comps):
            ax.bar(x + (j - 1) * 0.25, [r[c] for r in rows], 0.23, color=col, label=nm)
        ax.plot(x, [r["net_bp"] for r in rows], "D", color=plots.TEXT, label="Net (incl. rebate)")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(x, labels)
        ax.set_title(f"{sym} - test days")
    axes[0].set_ylabel("bp of traded notional")
    h, l = axes[0].get_legend_handles_labels()
    fig.suptitle("Step 14 - where each advantage changes the PnL", x=0.01, ha="left",
                 fontsize=12, fontweight="bold")
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.07))
    plots.save(fig, "14_tier_decomposition")


if __name__ == "__main__":
    if "--summarise-only" in sys.argv:
        summarise(pl.read_csv(OUT / "runs.csv"))
    else:
        main()
