"""Step 8: the three strategies and the random benchmark, as inputs to sim.run_day.

Every strategy is the same quoting rule with different parameters (see sim.py):
  S1 baseline         delta                     (k = 0, alpha = 0)
  S2 inventory-skew   delta, k                  (alpha = 0)
  S3 signal-aware     delta, k, alpha, signal   (signal = step-5 model prediction, bp)
  random              delta ~ U(0, 8) bp and skew ~ U(-5, 5) bp, redrawn every 10 s
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np

from .features import features
from .io import ROOT
from .sim import SimConfig, run_day

SIGNAL_DIR = ROOT / "results" / "signal"


@dataclass(frozen=True)
class Strategy:
    name: str                      # "S1", "S2", "S3", "random"
    delta_bp: float = 0.0
    k_bp: float = 0.0
    alpha: float = 0.0
    seed: int = 0
    extra: dict = field(default_factory=dict, compare=False, hash=False)

    def label(self) -> str:
        if self.name == "random":
            return f"random(seed={self.seed})"
        return f"{self.name}(d={self.delta_bp:g},k={self.k_bp:g},a={self.alpha:g})"


SIGNAL_HORIZON = "5s"


def signal_series(day_data: dict, horizon: str = SIGNAL_HORIZON) -> np.ndarray:
    """Step-5 linear prediction (bp) at every 100 ms step, clipped at its 99.9% |value|.

    On tune days the leave-one-day-out coefficients are used (fitted without that day);
    on test / trial days the model fitted on all tune days is used.
    """
    sym = day_data["symbol"]
    m = json.loads((SIGNAL_DIR / f"model_{sym}_{horizon}.json").read_text())
    coef = m["coef"]
    if day_data["split"] == "tune":
        coef = json.loads((SIGNAL_DIR / f"lodo_{sym}_{horizon}.json").read_text())[day_data["day"]]
    f = features(day_data)
    s = np.zeros(f.height)
    for name, c in coef.items():
        s += c * np.nan_to_num(f[name].to_numpy())
    return np.clip(s, -m["pred_clip_bp"], m["pred_clip_bp"])


def random_arrays(G: int, seed: int, every: int = 100):
    rng = np.random.default_rng(seed)
    n = G // every + 1
    delta = np.repeat(rng.uniform(0, 8, n), every)[:G]
    skew = np.repeat(rng.uniform(-5, 5, n), every)[:G]
    return delta, skew


def run(day_data: dict, strat: Strategy, cfg: SimConfig, signal: np.ndarray | None = None,
        keep_fills: bool = False) -> dict:
    G = len(day_data["t"])
    if strat.name == "random":
        delta, skew = random_arrays(G, strat.seed)
        res = run_day(day_data, cfg, delta, skew_bp=skew, keep_fills=keep_fills)
    elif strat.name == "S3":
        if signal is None:
            signal = signal_series(day_data)
        res = run_day(day_data, cfg, strat.delta_bp, strat.k_bp, strat.alpha, signal_bp=signal,
                      keep_fills=keep_fills)
    else:
        res = run_day(day_data, cfg, strat.delta_bp, strat.k_bp if strat.name == "S2" else 0.0,
                      keep_fills=keep_fills)
    vol = float((day_data["tr_q"] * day_data["tr_px"]).sum())
    res["market_share"] = res["traded_usd"] / vol if vol else np.nan
    res["fill_rate_orders"] = res["n_filled_orders"] / res["n_orders"] if res["n_orders"] else np.nan
    res["fill_rate_qty"] = res["qty_filled"] / res["qty_quoted"] if res["qty_quoted"] else np.nan
    res["fills_per_hour"] = res["n_fills"] / 24.0
    return res
