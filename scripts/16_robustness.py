"""Step 16: robustness of the queue-priority / fading results, plus cost checks.

On the sampled test days (both assets), quoting at the best price, 1 ms latency, 10 ms decisions:
  A. queue position: share of the displayed queue ahead of us when we join
       0 (front), 0.1, 0.25, 0.5, 0.75, 1 (back) - without and with quote fading
  B. delay: the whole decision (prices, queue, fade signal) uses a book 0/10/50/100/250 ms old
       - front of queue, with fading
  C. funding and forced-exit costs for S1-S3 on test days (estimates / bounds)
Settings (skew k, fade threshold) are those chosen on tune days in step 14 (T3 = no fading,
T4 = fading). Diagnostic only: test data had already been seen.

Output: results/robust/runs.csv, queue.csv, delay.csv, split.csv, costs.md, summary.md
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
from mm.sim import CONSERVATIVE, SimConfig  # noqa: E402
from mm.sim_fast import run_fast_day  # noqa: E402
from mm.stats import boot_mean_ci  # noqa: E402

tiers = importlib.import_module("14b_tiers")
grid = importlib.import_module("14a_fast_grid")
OUT = ROOT / "results" / "robust"
FRACS = [0.0, 0.1, 0.25, 0.5, 0.75, 1.0]
LAGS = {0: 0, 1: 10, 5: 50, 10: 100, 25: 250}      # grid steps of 10 ms -> ms
FEE = -0.5
COLS = ["net_pnl", "fees", "traded_usd", "n_fills", "pnl_spread_capture", "pnl_adverse_selection",
        "pnl_inventory", "end_inv_usd", "max_abs_inv_usd"]


def settings() -> dict:
    c = pl.read_csv(ROOT / "results" / "pro" / "choice.csv")
    out = {}
    for r in c.iter_rows(named=True):
        out[(r["symbol"], r["tier"])] = (r["k_bp"], r["theta"] if r["theta"] >= 0 else np.inf)
    return out


def work(day: str, sym: str, par: dict) -> list[dict]:
    d = tiers.load_fast("test", day, sym)
    cfg = SimConfig(fill_rule=CONSERVATIVE, latency_us=1_000, fee_bp=FEE)
    rows = []
    for fade, tier in ((False, "T3"), (True, "T4")):
        k, th = par[(sym, tier)]
        for f in FRACS:
            r = run_fast_day(d, cfg, k, th, queue_frac=f)
            rows.append({"day": day, "symbol": sym, "test": "queue", "fade": fade, "queue_frac": f,
                         "delay_ms": 0, **{c: r[c] for c in COLS}})
    k, th = par[(sym, "T4")]
    for steps, ms in LAGS.items():
        if steps == 0:
            continue
        r = run_fast_day(d, cfg, k, th, queue_frac=0.0, info_lag_steps=steps)
        rows.append({"day": day, "symbol": sym, "test": "delay", "fade": True, "queue_frac": 0.0,
                     "delay_ms": ms, **{c: r[c] for c in COLS}})
    return rows


def agg(g: pl.DataFrame) -> dict:
    daily = g.sort("day")["net_pnl"].to_numpy()
    lo, hi = boot_mean_ci(daily)
    tot = g["traded_usd"].sum()
    bp = lambda c: float(g[c].sum() / tot * 1e4) if tot else np.nan  # noqa: E731
    return {"mean_daily_pnl": float(daily.mean()), "ci_lo": lo, "ci_hi": hi,
            "frac_days_positive": float((daily > 0).mean()), "traded_usd_day": float(g["traded_usd"].mean()),
            "spread_bp": bp("pnl_spread_capture"), "adverse_bp": bp("pnl_adverse_selection"),
            "inventory_bp": bp("pnl_inventory"), "rebate_bp": float(-g["fees"].sum() / tot * 1e4) if tot else np.nan,
            "net_bp": bp("net_pnl"),
            "net_no_fee_bp": float((g["net_pnl"].sum() + g["fees"].sum()) / tot * 1e4) if tot else np.nan}


def costs() -> list[str]:
    """Forced exit at day end and funding, for the frozen S1-S3 on test days."""
    r = (pl.read_csv(ROOT / "results" / "test" / "runs.csv")
           .filter((pl.col("fill_rule") == "conservative") & (pl.col("fee_bp") == FEE)
                   & (pl.col("latency_us") == 5000) & pl.col("strategy").is_in(["S1", "S2", "S3"])))
    m = pl.read_csv(ROOT / "results" / "metrics" / "asset_days.csv").select("day", "symbol", "spread_median_bp")
    r = r.join(m, on=["day", "symbol"], how="left")
    TAKER_BP, FUNDING_BP_8H = 5.0, 1.0
    L = ["## Funding and forced-exit costs (S1–S3, test days, estimates)", "",
         "Exit: closing the end-of-day position with a taker order = |position| × (5 bp taker fee + half the spread).",
         "Funding: Binance charges funding every 8 hours; at the standard 0.01% rate, a position held all day costs "
         "about |position| × 3 bp. The estimate uses the average absolute position.", "",
         "| Asset | Strategy | Mean daily PnL | Exit cost / day | Funding / day (est.) | PnL after both |",
         "|---|---|---|---|---|---|"]
    for (sym, st), g in sorted(r.group_by("symbol", "strategy"), key=lambda x: x[0]):
        exit_ = (g["end_inv_usd"].abs() * (TAKER_BP + g["spread_median_bp"] / 2) * 1e-4).mean()
        fund = (g["mean_abs_inv_usd"] * 3 * FUNDING_BP_8H * 1e-4).mean()
        pnl = g["net_pnl"].mean()
        L.append(f"| {sym} | {st} | ${pnl:,.0f} | ${exit_:,.0f} | ${fund:,.0f} | ${pnl - exit_ - fund:,.0f} |")
    L += ["", "Funding can be paid or received depending on the sign of the rate and the position; "
          "the estimate treats it as a cost. Upper bound for any strategy: the ±$50k limit (about $70k with "
          "one quote of overshoot) × 3 bp ≈ $21 a day."]
    return L


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    par = settings()
    days = [d for sp, d in grid.sample_days() if sp == "test"]
    jobs = [(d, s) for d in days for s in SYMBOLS]
    rows = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for r in ex.map(work, *zip(*jobs), [par] * len(jobs)):
            rows.extend(r)
            print(r[0]["day"], r[0]["symbol"], flush=True)
    df = pl.DataFrame(rows)
    df.write_csv(OUT / "runs.csv")

    q = [{"symbol": s, "fade": fd, "queue_frac": f, **agg(g)}
         for (s, fd, f), g in df.filter(pl.col("test") == "queue").group_by("symbol", "fade", "queue_frac")]
    q = pl.DataFrame(q).sort("symbol", "fade", "queue_frac")
    q.write_csv(OUT / "queue.csv")
    dl = df.filter((pl.col("test") == "delay") | ((pl.col("test") == "queue") & pl.col("fade") & (pl.col("queue_frac") == 0)))
    dl = pl.DataFrame([{"symbol": s, "delay_ms": ms, **agg(g)} for (s, ms), g in dl.group_by("symbol", "delay_ms")]).sort("symbol", "delay_ms")
    dl.write_csv(OUT / "delay.csv")

    L = ["# Step 16: robustness of the queue-priority and fading results (sampled test days)", "",
         "Quoting at the best price, 1 ms latency, 10 ms decisions, −0.5 bp rebate. Settings from step 14.", "",
         "## A. Queue position (share of the displayed queue ahead of us)", "",
         "| Asset | Fading | Queue ahead | Mean $/day [95% CI] | Days > 0 | Spread | Adverse | Inventory | Rebate | Net bp | Net bp, no fee |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in q.iter_rows(named=True):
        L.append(f"| {r['symbol']} | {'yes' if r['fade'] else 'no'} | {r['queue_frac']:.0%} | ${r['mean_daily_pnl']:,.0f} "
                 f"[{r['ci_lo']:,.0f}, {r['ci_hi']:,.0f}] | {r['frac_days_positive']:.0%} | {r['spread_bp']:.2f} | "
                 f"{r['adverse_bp']:.2f} | {r['inventory_bp']:.2f} | {r['rebate_bp']:.2f} | {r['net_bp']:.2f} | {r['net_no_fee_bp']:.2f} |")
    L += ["", "## B. Delay (whole decision uses a stale book), front of queue with fading", "",
          "| Asset | Delay | Mean $/day [95% CI] | Net bp | Net bp, no fee |", "|---|---|---|---|---|"]
    for r in dl.iter_rows(named=True):
        L.append(f"| {r['symbol']} | {r['delay_ms']} ms | ${r['mean_daily_pnl']:,.0f} [{r['ci_lo']:,.0f}, {r['ci_hi']:,.0f}] | "
                 f"{r['net_bp']:.2f} | {r['net_no_fee_bp']:.2f} |")
    L += [""] + costs()
    (OUT / "summary.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
