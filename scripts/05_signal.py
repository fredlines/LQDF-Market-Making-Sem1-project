"""Step 5: does book imbalance / trade flow predict short-term mid moves? (tune/ only)

For each asset, on a 1 s subsample of the 100 ms grid:
  * per-day information coefficient (Pearson corr) of each feature with forward returns
    at 1 s / 5 s / 30 s; mean IC and t-stat across days (days are independent sessions,
    so this avoids the overlapping-target problem of pooled t-stats)
  * combined OLS per horizon, evaluated leave-one-day-out (out-of-sample R^2 vs predicting 0)
  * decile table of LODO predictions vs realised 5 s return, compared with half-spread
  * final model fitted on all tune days -> results/signal/model_<SYMBOL>.json (used by S3)

Output: results/signal/ic.csv, oos.csv, deciles.csv, model_<SYMBOL>.json
        reports/figures/05_*.png
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm import plots  # noqa: E402
from mm.features import features, load_day  # noqa: E402
from mm.io import ROOT, SYMBOLS, days  # noqa: E402

OUT = ROOT / "results" / "signal"
FEATS = ["imb1", "imb5", "micro_bp", "flow_1s", "flow_10s", "flow_60s"]
HORIZONS = ["1s", "5s", "30s"]
SUB = 10  # 1 s subsample


def day_frame(day: str, sym: str) -> pl.DataFrame:
    f = features(load_day("tune", day, sym))
    f = f.gather_every(SUB).select(["t", "spread_bp", *FEATS, *[f"ret_fwd_{h}" for h in HORIZONS]])
    f = f.fill_nan(None).drop_nulls()
    return f.with_columns(pl.lit(day).alias("day"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    plots.style()
    ic_rows, oos_rows, dec_rows = [], [], []
    for sym in SYMBOLS:
        ds = days("tune")
        with ProcessPoolExecutor(max_workers=6) as ex:
            frames = list(ex.map(day_frame, ds, [sym] * len(ds)))
        # --- per-day IC
        for f in frames:
            for h in HORIZONS:
                y = f[f"ret_fwd_{h}"].to_numpy()
                for x in FEATS:
                    ic_rows.append({"symbol": sym, "day": f["day"][0], "feature": x, "horizon": h,
                                    "ic": float(np.corrcoef(f[x].to_numpy(), y)[0, 1])})
        # --- combined OLS, leave-one-day-out
        for h in HORIZONS:
            XtX, Xty, parts = [], [], []
            for f in frames:
                X = np.column_stack([np.ones(f.height), f.select(FEATS).to_numpy()])
                y = f[f"ret_fwd_{h}"].to_numpy()
                XtX.append(X.T @ X)
                Xty.append(X.T @ y)
                parts.append((X, y, f["spread_bp"].to_numpy(), f["day"][0]))
            A, b = sum(XtX), sum(Xty)
            sse = sst = 0.0
            preds = []
            lodo = {}
            for i, (X, y, spr, day) in enumerate(parts):
                beta = np.linalg.solve(A - XtX[i], b - Xty[i])
                beta[0] = 0.0                     # no drift term in the trading signal
                lodo[day] = dict(zip(FEATS, beta[1:].tolist()))
                p = X @ beta
                sse += ((y - p) ** 2).sum()
                sst += (y ** 2).sum()
                preds.append(pl.DataFrame({"pred": p, "y": y, "spread_bp": spr}))
                d_r2 = 1 - ((y - p) ** 2).sum() / (y ** 2).sum()
                oos_rows.append({"symbol": sym, "horizon": h, "day": day, "r2_oos": d_r2,
                                 "corr_oos": float(np.corrcoef(p, y)[0, 1])})
            beta_all = np.linalg.solve(A, b)
            P = pl.concat(preds)
            if h == "5s":
                edges = np.quantile(P["pred"].to_numpy(), np.linspace(0.1, 0.9, 9))
                P = P.with_columns(pl.Series("decile", np.digitize(P["pred"].to_numpy(), edges) + 1))
                dec = (P.group_by("decile").agg(pl.col("pred").mean().alias("pred_mean_bp"),
                                                pl.col("y").mean().alias("realised_mean_bp"),
                                                pl.col("spread_bp").mean().alias("spread_mean_bp"),
                                                pl.len().alias("n"))
                        .sort("decile")
                        .with_columns(pl.lit(sym).alias("symbol")))
                dec_rows.append(dec)
            oos_rows.append({"symbol": sym, "horizon": h, "day": "ALL",
                             "r2_oos": float(1 - sse / sst),
                             "corr_oos": float(np.corrcoef(P["pred"], P["y"])[0, 1])})
            model = {"symbol": sym, "horizon": h, "features": FEATS,
                     "coef": dict(zip(FEATS, beta_all[1:].tolist())),
                     "intercept_dropped": float(beta_all[0]),
                     "fit_on": "tune (all 36 days), 1 s subsample", "target": f"ret_fwd_{h} (bp)",
                     "pred_std_bp": float(P["pred"].std()),
                     "pred_clip_bp": float(np.quantile(np.abs(P["pred"].to_numpy()), 0.999))}
            (OUT / f"model_{sym}_{h}.json").write_text(json.dumps(model, indent=2))
            # leave-one-day-out coefficients: used for S3 on tune days so tuning never sees
            # a signal fitted on the same day
            (OUT / f"lodo_{sym}_{h}.json").write_text(json.dumps(lodo, indent=2))
        print(sym, "done", flush=True)

    ic = pl.DataFrame(ic_rows)
    ic.write_csv(OUT / "ic_by_day.csv")
    ics = (ic.group_by("symbol", "feature", "horizon")
             .agg(pl.col("ic").mean().alias("ic_mean"), pl.col("ic").std().alias("ic_std"),
                  pl.len().alias("n_days"), (pl.col("ic") > 0).mean().alias("frac_days_pos"))
             .with_columns((pl.col("ic_mean") / pl.col("ic_std") * pl.col("n_days").sqrt())
                           .alias("t_stat"))
             .sort("symbol", "horizon", "feature"))
    ics.write_csv(OUT / "ic.csv")
    oos = pl.DataFrame(oos_rows)
    oos.write_csv(OUT / "oos_by_day.csv")
    oos.filter(pl.col("day") == "ALL").write_csv(OUT / "oos.csv")
    dec = pl.concat(dec_rows)
    dec.write_csv(OUT / "deciles.csv")
    figures(ics, dec)
    print(ics)
    print(oos.filter(pl.col("day") == "ALL"))
    print(dec)


def figures(ics: pl.DataFrame, dec: pl.DataFrame) -> None:
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    w = 0.26
    for ax, sym in zip(axes, SYMBOLS):
        for j, h in enumerate(HORIZONS):
            s = ics.filter((pl.col("symbol") == sym) & (pl.col("horizon") == h))
            vals = [s.filter(pl.col("feature") == x)["ic_mean"][0] for x in FEATS]
            ax.bar(np.arange(len(FEATS)) + (j - 1) * w, vals, w * 0.9, color=plots.SERIES[j],
                   label=f"{h} ahead")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(range(len(FEATS)), FEATS, rotation=20)
        ax.set_title(sym)
    axes[0].set_ylabel("Mean daily IC (corr. with forward mid return)")
    axes[1].legend(loc="upper right")
    fig.suptitle("Step 5 - predictive power of book and flow features (tune days)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "05_ic_by_feature")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, sym in zip(axes, SYMBOLS):
        s = dec.filter(pl.col("symbol") == sym)
        x = s["decile"].to_numpy()
        ax.plot(x, s["realised_mean_bp"], "-o", color=plots.SERIES[0], label="Realised 5 s return")
        ax.plot(x, s["pred_mean_bp"], "--", color=plots.NEUTRAL, label="Predicted (out of sample)")
        hs = float(s["spread_mean_bp"].mean()) / 2
        ax.axhspan(-hs, hs, color=plots.GRID, alpha=0.7, lw=0, label=f"± half-spread ({hs:.2f} bp)")
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xticks(x)
        ax.set_xlabel("Decile of predicted 5 s return")
        ax.set_title(sym)
    axes[0].set_ylabel("Mean 5 s mid return (bp)")
    axes[0].legend(loc="upper left")
    fig.suptitle("Step 5 - combined signal: predicted vs realised 5 s move, leave-one-day-out",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "05_signal_deciles")


if __name__ == "__main__":
    main()
