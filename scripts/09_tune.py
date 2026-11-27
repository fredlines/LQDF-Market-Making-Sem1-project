"""Step 9: tune S1/S2/S3 on tune/ and freeze the parameters.

Objective (protocol section 4): across-days Sharpe of daily net PnL on all 36 tune days,
conservative fills, -0.5 bp maker rebate; ties -> higher mean PnL. Each asset separately.
Optimistic-fill results are computed for the same grid for reporting only.
S3 uses leave-one-day-out signal coefficients on tune days (never fitted on the same day).

Output: results/tune/grid.csv            every combination x day
        results/tune/grid_summary.csv    every combination, aggregated
        results/frozen_params.json       chosen parameters + code hash (written once)
        reports/figures/09_*.png
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm import plots  # noqa: E402
from mm.io import ROOT, SYMBOLS, days  # noqa: E402
from mm.runner import run_grid  # noqa: E402
from mm.sim import CONSERVATIVE, OPTIMISTIC, SimConfig  # noqa: E402
from mm.stats import boot_sharpe_ci, sharpe  # noqa: E402
from mm.strategies import Strategy  # noqa: E402

OUT = ROOT / "results" / "tune"
FROZEN = ROOT / "results" / "frozen_params.json"
DELTAS = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0]
KS = [1.0, 2.0, 5.0, 10.0]
ALPHAS = [0.5, 1.0, 2.0]
TUNE_FEE = -0.5


RESULT_MODULES = ["io.py", "book.py", "features.py", "sim.py", "strategies.py", "runner.py"]


def code_hash() -> str:
    """Hash of the modules that determine simulated results (not plotting/statistics)."""
    h = hashlib.sha256()
    for name in RESULT_MODULES:
        h.update((ROOT / "src" / "mm" / name).read_bytes())
    return h.hexdigest()[:16]


def strategies() -> list[Strategy]:
    s = [Strategy("S1", d) for d in DELTAS]
    s += [Strategy("S2", d, k) for d in DELTAS for k in KS]
    s += [Strategy("S3", d, k, a) for d in DELTAS for k in KS for a in ALPHAS]
    return s


def main() -> None:
    if FROZEN.exists():
        sys.exit(f"{FROZEN} already exists: parameters are frozen. Delete it deliberately "
                 "(and log the reason in the protocol change log) to re-tune.")
    OUT.mkdir(parents=True, exist_ok=True)
    combos = [(s, SimConfig(fill_rule=r, fee_bp=TUNE_FEE)) for s in strategies()
              for r in (CONSERVATIVE, OPTIMISTIC)]
    jobs = [("tune", d, s) for d in days("tune") for s in SYMBOLS]
    print(f"{len(combos)} combinations x {len(jobs)} asset-days")
    df = run_grid(jobs, combos)
    df.write_csv(OUT / "grid.csv")

    half = sorted(days("tune"))[18]  # 2021-01..2022-06 vs 2022-07..2023-12
    rows = []
    for (sym, label, rule), g in df.group_by("symbol", "label", "fill_rule"):
        x = g.sort("day")["net_pnl"].to_numpy()
        d1 = g.filter(pl.col("day") < half)["net_pnl"].to_numpy()
        d2 = g.filter(pl.col("day") >= half)["net_pnl"].to_numpy()
        lo, hi = boot_sharpe_ci(x)
        rows.append({"symbol": sym, "label": label, "fill_rule": rule,
                     "strategy": g["strategy"][0], "delta_bp": g["delta_bp"][0],
                     "k_bp": g["k_bp"][0], "alpha": g["alpha"][0],
                     "mean_daily_pnl": float(x.mean()), "sharpe": sharpe(x, 365),
                     "sharpe_lo": lo, "sharpe_hi": hi,
                     "mean_first_half": float(d1.mean()), "mean_second_half": float(d2.mean()),
                     "frac_days_positive": float((x > 0).mean()),
                     "mean_traded_usd": float(g["traded_usd"].mean()),
                     "max_abs_inv_usd": float(g["max_abs_inv_usd"].max()),
                     "market_share": float(g["market_share"].mean())})
    summ = pl.DataFrame(rows).sort("symbol", "fill_rule", "sharpe", descending=[False, False, True])
    summ.write_csv(OUT / "grid_summary.csv")

    frozen = {"frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "code_hash": code_hash(),
              "objective": "across-days Sharpe of daily net PnL, conservative fills, -0.5 bp fee, tune/",
              "params": {}}
    for sym in SYMBOLS:
        frozen["params"][sym] = {}
        for st in ("S1", "S2", "S3"):
            c = (summ.filter((pl.col("symbol") == sym) & (pl.col("fill_rule") == "conservative")
                             & (pl.col("strategy") == st))
                     .sort(["sharpe", "mean_daily_pnl"], descending=True, nulls_last=True))
            best = c.row(0, named=True)
            frozen["params"][sym][st] = {
                "delta_bp": best["delta_bp"], "k_bp": best["k_bp"], "alpha": best["alpha"],
                "tune_sharpe": best["sharpe"], "tune_sharpe_ci": [best["sharpe_lo"], best["sharpe_hi"]],
                "tune_mean_daily_pnl": best["mean_daily_pnl"],
                "tune_mean_first_half": best["mean_first_half"],
                "tune_mean_second_half": best["mean_second_half"],
                "n_combinations_searched": c.height}
    FROZEN.write_text(json.dumps(frozen, indent=2))
    print(json.dumps(frozen, indent=2))
    figures(summ, frozen)


def figures(summ: pl.DataFrame, frozen: dict) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
    plots.style()
    cmap = LinearSegmentedColormap.from_list("div", plots.DIVERGING[::-1])  # red = loss, blue = gain
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, sym in zip(axes, SYMBOLS):
        s = summ.filter((pl.col("symbol") == sym) & (pl.col("strategy") == "S2")
                        & (pl.col("fill_rule") == "conservative"))
        M = np.array([[s.filter((pl.col("delta_bp") == d) & (pl.col("k_bp") == k))["sharpe"][0]
                       for d in DELTAS] for k in KS])
        lim = np.nanmax(np.abs(M))
        im = ax.imshow(M, cmap=cmap, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto", origin="lower")
        for i in range(len(KS)):
            for j in range(len(DELTAS)):
                ax.text(j, i, f"{M[i, j]:.1f}", ha="center", va="center", fontsize=7, color=plots.TEXT)
        p = frozen["params"][sym]["S2"]
        ax.add_patch(plt.Rectangle((DELTAS.index(p["delta_bp"]) - 0.5, KS.index(p["k_bp"]) - 0.5), 1, 1,
                                   fill=False, ec=plots.TEXT, lw=1.6))
        ax.set_xticks(range(len(DELTAS)), [f"{d:g}" for d in DELTAS])
        ax.set_yticks(range(len(KS)), [f"{k:g}" for k in KS])
        ax.set_xlabel("Half-spread δ (bp)")
        ax.set_title(sym)
        ax.grid(False)
        fig.colorbar(im, ax=ax, shrink=0.8, label="Tune Sharpe (ann.)")
    axes[0].set_ylabel("Inventory skew k (bp at limit)")
    fig.suptitle("Step 9 - S2 tuning surface (conservative fills, −0.5 bp); box = chosen",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "09_s2_tuning_surface")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=False)
    for ax, sym in zip(axes, SYMBOLS):
        for i, st in enumerate(("S1", "S2", "S3")):
            s = summ.filter((pl.col("symbol") == sym) & (pl.col("strategy") == st)
                            & (pl.col("fill_rule") == "conservative"))
            best = s.group_by("delta_bp").agg(pl.col("sharpe").max()).sort("delta_bp")
            ax.plot(best["delta_bp"], best["sharpe"], "-o", color=plots.STRAT_COLOR[st],
                    label=plots.STRAT_NAME[st])
        ax.axhline(0, color=plots.TEXT2, lw=0.8)
        ax.set_xlabel("Half-spread δ (bp)")
        ax.set_title(sym)
    axes[0].set_ylabel("Best tune Sharpe at this δ")
    axes[1].legend()
    fig.suptitle("Step 9 - best tune Sharpe by quote distance (other parameters optimised)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    plots.save(fig, "09_sharpe_by_delta")


if __name__ == "__main__":
    main()
