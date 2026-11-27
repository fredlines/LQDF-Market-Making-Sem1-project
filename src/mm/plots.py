"""Shared figure style for the report (static PNGs, light surface).

Colour roles (validated reference palette, fixed order, never cycled):
  strategies  S1 baseline = blue, S2 inventory-skew = orange, S3 signal-aware = aqua,
              random benchmark = neutral grey
  assets (when colour is needed for asset identity): ETH = blue, SOL = orange
  diverging (signed quantities, e.g. PnL heatmaps): blue <-> red, grey midpoint
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .io import ROOT  # noqa: E402

FIG = ROOT / "reports" / "figures"

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT2 = "#52514e"
GRID = "#e4e3df"
NEUTRAL = "#8a8984"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
STRAT_COLOR = {"S1": SERIES[0], "S2": SERIES[1], "S3": SERIES[2], "random": NEUTRAL}
STRAT_NAME = {"S1": "S1 baseline", "S2": "S2 inventory-skew", "S3": "S3 signal-aware",
              "random": "Random quoting"}
ASSET_COLOR = {"ETHUSDT": SERIES[0], "SOLUSDT": SERIES[1]}
DIVERGING = ["#1c5cab", "#6da7ec", "#f0efec", "#ec8a89", "#b52f2f"]


def style() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "text.color": TEXT,
        "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "legend.fontsize": 8, "legend.frameon": False, "lines.linewidth": 1.6,
        "lines.markersize": 5, "font.family": "DejaVu Sans", "figure.dpi": 110,
        "savefig.dpi": 160, "savefig.bbox": "tight",
    })


def save(fig, name: str) -> Path:
    FIG.mkdir(parents=True, exist_ok=True)
    p = FIG / f"{name}.png"
    if fig._suptitle is not None:
        fig.tight_layout()
        fig.subplots_adjust(top=1 - 0.55 / fig.get_figheight())
    fig.savefig(p)
    plt.close(fig)
    return p
