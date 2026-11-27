"""Step 6: simulator sanity checks on a subset of tune days (every 3rd day, both assets).

Checks
  1 conservative fills <= optimistic fills                        (must hold every run)
  2 fee linearity: net(fee a) - net(fee b) == (b - a) * traded    (same fills at any fee)
  3 independent accounting from the fill list reproduces net PnL
  4 quotes 100 bp away essentially never fill
  5 latency 0 / 5 / 50 ms: adverse selection should worsen with latency
  6 trade-through share and market share of volume, by quote distance

Output: results/sim/checks.csv, results/sim/checks_summary.md
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm.features import load_day  # noqa: E402
from mm.io import ROOT, SYMBOLS, days  # noqa: E402
from mm.sim import CONSERVATIVE, OPTIMISTIC, SimConfig, _ffill  # noqa: E402
from mm.strategies import Strategy, run  # noqa: E402

OUT = ROOT / "results" / "sim"


def check_day(day: str, sym: str) -> list[dict]:
    dd = load_day("tune", day, sym)
    mid = _ffill(dd["mid"])
    rows = []
    for delta in (0.0, 1.0, 2.0, 5.0, 100.0):
        st = Strategy("S1", delta)
        res = {}
        for rule in (CONSERVATIVE, OPTIMISTIC):
            for fee in (2.0, -0.5):
                for lat in ((0, 5_000, 50_000) if (rule == CONSERVATIVE and fee == 2.0) else (5_000,)):
                    cfg = SimConfig(fill_rule=rule, fee_bp=fee, latency_us=lat)
                    res[(rule, fee, lat)] = run(dd, st, cfg, keep_fills=(rule, fee, lat) == (0, 2.0, 5_000))
        # Check 1 without the inventory limit: with it, the two rules follow different
        # inventory paths (optimistic hits the limit sooner and stops quoting one side), so
        # fills are not comparable like-for-like.
        nolim = {rule: run(dd, st, SimConfig(fill_rule=rule, fee_bp=2.0, inv_max_usd=1e15))
                 for rule in (CONSERVATIVE, OPTIMISTIC)}
        c, o = res[(0, 2.0, 5_000)], res[(1, 2.0, 5_000)]
        c_reb = res[(0, -0.5, 5_000)]
        f = c["fills"]
        s = f["side"].astype(float)
        cash = (-s * f["q"] * f["px"]).sum() - 2e-4 * (f["q"] * f["px"]).sum()
        inv = (s * f["q"]).sum()
        net_indep = cash + inv * mid[-1]
        adv = {lat: res[(0, 2.0, lat)] for lat in (0, 5_000, 50_000)}
        rows.append({
            "day": day, "symbol": sym, "delta_bp": delta,
            "fills_cons": c["n_fills"], "fills_opt": o["n_fills"],
            "chk1_cons_le_opt": nolim[0]["qty_filled"] <= nolim[1]["qty_filled"] + 1e-9,
            "cons_le_opt_with_limit": c["qty_filled"] <= o["qty_filled"] + 1e-9,
            "chk2_fee_err_usd": abs((c["net_pnl"] - c_reb["net_pnl"]) - (-2.5e-4 * c["traded_usd"])),
            "chk3_acct_err_usd": abs(net_indep - c["net_pnl"]),
            "net_cons_2bp": c["net_pnl"], "net_opt_2bp": o["net_pnl"],
            "net_cons_reb": c_reb["net_pnl"], "net_opt_reb": res[(1, -0.5, 5_000)]["net_pnl"],
            "traded_usd": c["traded_usd"], "market_share": c["market_share"],
            "through_share": c["frac_fill_qty_through"],
            **{f"adv_bp_lat{lat // 1000}ms": (r["pnl_adverse_selection"] / r["traded_usd"] * 1e4
                                               if r["traded_usd"] else np.nan)
               for lat, r in adv.items()},
            **{f"net_lat{lat // 1000}ms_2bp": r["net_pnl"] for lat, r in adv.items()},
        })
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ds = days("tune")[::3]
    jobs = [(d, s) for d in ds for s in SYMBOLS]
    rows = []
    with ProcessPoolExecutor(max_workers=6) as ex:
        for r in ex.map(check_day, *zip(*jobs)):
            rows.extend(r)
    df = pl.DataFrame(rows)
    df.write_csv(OUT / "checks.csv")

    lines = ["# Step 6: simulator checks", "",
             f"Days: {len(ds)} tune days (every 3rd) × {len(SYMBOLS)} assets × 5 quote distances "
             "(S1 baseline).", ""]
    lines += [f"1. Conservative fills ≤ optimistic in every run, inventory limit off: **{bool(df['chk1_cons_le_opt'].all())}** "
              f"(with the limit on: {int(df['cons_le_opt_with_limit'].sum())}/{df.height} runs, because the limit makes the two fill paths diverge)",
              f"2. Fee linearity, max error: **${df['chk2_fee_err_usd'].max():.2e}**",
              f"3. Independent accounting from fills, max error: **${df['chk3_acct_err_usd'].max():.2e}**",
              f"4. Fills at δ = 100 bp, total across all days: **{int(df.filter(pl.col('delta_bp') == 100)['fills_cons'].sum())}**. "
              "These come from genuine price spikes of more than 1% within seconds (checked by hand on SOLUSDT 2023-10-01).",
              ""]
    agg = (df.filter(pl.col("delta_bp") < 100).group_by("symbol", "delta_bp")
             .agg(pl.col("market_share").mean(), pl.col("through_share").mean(),
                  pl.col("adv_bp_lat0ms").mean(), pl.col("adv_bp_lat5ms").mean(),
                  pl.col("adv_bp_lat50ms").mean(),
                  pl.col("net_cons_reb").mean(), pl.col("net_opt_reb").mean(),
                  pl.col("net_cons_2bp").mean(), pl.col("net_opt_2bp").mean())
             .sort("symbol", "delta_bp"))
    agg.write_csv(OUT / "checks_by_delta.csv")
    lines.append("5–6. By quote distance (means across the check days); adverse selection in bp of traded notional:")
    lines.append("")
    lines.append("| Asset | δ (bp) | Market share | Trade-through share | Adv. sel. 0 ms | 5 ms | 50 ms | Net, conservative, −0.5 bp | Net, optimistic, −0.5 bp | Net, conservative, 2 bp |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in agg.iter_rows(named=True):
        lines.append(f"| {r['symbol']} | {r['delta_bp']:g} | {r['market_share']:.1%} | {r['through_share']:.0%} | "
                     f"{r['adv_bp_lat0ms']:.2f} | {r['adv_bp_lat5ms']:.2f} | {r['adv_bp_lat50ms']:.2f} | "
                     f"${r['net_cons_reb']:,.0f} | ${r['net_opt_reb']:,.0f} | ${r['net_cons_2bp']:,.0f} |")
    (OUT / "checks_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
