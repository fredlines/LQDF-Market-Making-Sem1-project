"""Step 4 (+ regime metrics for step 11): market metrics per asset-day.

Output: results/metrics/asset_days.csv       one row per split/day/symbol
        results/metrics/bars_1m.parquet      1-minute bars (mid, spread, volume, flow)
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm.features import DERIVED, features, load_day  # noqa: E402
from mm.io import DATA, ROOT, SYMBOLS, days  # noqa: E402

OUT = ROOT / "results" / "metrics"


def klines(sym: str) -> pl.DataFrame:
    return pl.read_csv(DATA / "external" / f"{sym}_daily_klines.csv", try_parse_dates=True)


def trailing_30d(k: pl.DataFrame, day: str) -> float:
    """ln(close of day-1 / close of day-31): known at the start of `day`."""
    d = date.fromisoformat(day)
    c = dict(zip(k["date"].to_list(), k["close"].to_list()))
    a, b = c.get(d - timedelta(days=1)), c.get(d - timedelta(days=31))
    return float(np.log(a / b)) if a and b else np.nan


def asset_day(split: str, day: str, sym: str):
    d = load_day(split, day, sym)
    f = features(d)
    dep = pl.read_parquet(DERIVED / split / sym / f"{day}_depth.parquet")
    m = f["mid"].to_numpy()
    valid = ~np.isnan(m)
    first, last = np.argmax(valid), len(m) - 1 - np.argmax(valid[::-1])

    bars = (f.with_columns((pl.col("t") - 1).floordiv(60_000_000).alias("minute"))
             .group_by("minute", maintain_order=True)
             .agg(pl.col("mid").last().alias("mid"),
                  pl.col("spread_bp").mean().alias("spread_bp"),
                  pl.col("vol_usd").sum().alias("vol_usd"),
                  pl.col("signed_qty").sum().alias("signed_qty"),
                  pl.col("imb1").mean().alias("imb1")))
    r1m = np.diff(np.log(bars["mid"].to_numpy())) * 1e4
    r1m = r1m[~np.isnan(r1m)]
    sd1m = float(r1m.std(ddof=1))

    tr_usd = d["tr_q"] * d["tr_px"]
    buy_usd, sell_usd = tr_usd[d["tr_buy"]].sum(), tr_usd[~d["tr_buy"]].sum()
    spread = f["spread_bp"].to_numpy()
    tick_bp = d["tick"] / np.nanmean(m) * 1e4
    row = {
        "split": split, "day": day, "symbol": sym, "tick": d["tick"], "tick_bp": tick_bp,
        "mid_open": m[first], "mid_close": m[last], "mid_mean": float(np.nanmean(m)),
        "daily_ret": float(np.log(m[last] / m[first])),
        "trailing_30d_ret": trailing_30d(klines(sym), day),
        "rv_ann": float(np.sqrt((r1m ** 2).sum()) * 1e-4 * np.sqrt(365)),
        "ret_1m_std_bp": sd1m,
        "spread_mean_bp": float(np.nanmean(spread)),
        "spread_median_bp": float(np.nanmedian(spread)),
        "frac_one_tick": float(np.nanmean(spread <= tick_bp * 1.5)),
        "spread_to_vol": float(np.nanmean(spread) / sd1m),
        "volume_usd": float(tr_usd.sum()), "n_trades": int(len(tr_usd)),
        "avg_trade_usd": float(tr_usd.mean()),
        "flow_imbalance": float((buy_usd - sell_usd) / (buy_usd + sell_usd)),
        "imb1_mean": float(np.nanmean(f["imb1"].to_numpy())),
        "imb1_std": float(np.nanstd(f["imb1"].to_numpy())),
        "imb5_std": float(np.nanstd(f["imb5"].to_numpy())),
        "flow_1m_std": float(((bars["signed_qty"] / (bars["vol_usd"] / bars["mid"]))
                              .fill_nan(None).drop_nulls()).std()),
    }
    for b in (5, 10, 25):
        row[f"depth_{b}bp_usd"] = float((dep[f"bid_usd_{b}bp"] + dep[f"ask_usd_{b}bp"]).mean())
    bars = bars.with_columns(pl.lit(split).alias("split"), pl.lit(day).alias("day"),
                             pl.lit(sym).alias("symbol"))
    return row, bars


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(sp, d, s) for sp in ("tune", "test") for d in days(sp) for s in SYMBOLS]
    rows, bars = [], []
    with ProcessPoolExecutor(max_workers=6) as ex:
        for r, b in ex.map(asset_day, *zip(*jobs)):
            rows.append(r)
            bars.append(b)
            print(r["split"], r["day"], r["symbol"], flush=True)
    pl.DataFrame(rows).sort("split", "day", "symbol").write_csv(OUT / "asset_days.csv")
    pl.concat(bars).write_parquet(OUT / "bars_1m.parquet")
    print("done")



def figure() -> None:
    """Market metrics across all tune and test days (both assets)."""
    import matplotlib.pyplot as plt
    from mm import plots
    plots.style()
    m = pl.read_csv(OUT / "asset_days.csv").sort("day")
    panels = [("spread_median_bp", "Median spread (bp)", True), ("rv_ann", "Realised vol (ann.)", False),
              ("volume_usd", "Traded volume ($)", True), ("depth_10bp_usd", "Depth within 10 bp ($)", True),
              ("spread_to_vol", "Spread-to-vol ratio", True), ("imb1_std", "Std of best-level imbalance", False)]
    fig, axes = plt.subplots(2, 3, figsize=(13, 5.6))
    days_all = sorted(m["day"].unique().to_list())
    pos = {d: i for i, d in enumerate(days_all)}
    for ax, (c, title, logy) in zip(axes.flat, panels):
        for sym in SYMBOLS:
            s = m.filter(pl.col("symbol") == sym)
            ax.plot([pos[d] for d in s["day"]], s[c], "-o", ms=2.5, color=plots.ASSET_COLOR[sym], label=sym)
        ax.axvline(35.5, color=plots.TEXT2, lw=0.8, ls="--")
        if logy:
            ax.set_yscale("log")
        ax.set_xticks(range(0, len(days_all), 12), [days_all[i][:4] for i in range(0, len(days_all), 12)])
        ax.set_title(title)
    axes[0, 0].legend()
    axes[0, 0].text(36, axes[0, 0].get_ylim()[0], " test →", fontsize=8, color=plots.TEXT2, va="bottom")
    fig.suptitle("Step 4 - market metrics per asset-day (dashed line: tune | test)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "04_market_metrics")


if __name__ == "__main__":
    if "--figure-only" not in sys.argv:
        main()
    figure()
