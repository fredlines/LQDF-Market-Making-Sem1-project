"""Step 14a: 10 ms top-of-book grid for the tier comparison's sample days.

Re-runs the step-3 replay engine (mm.book.replay, unchanged) with a 10 ms grid and one level.
Sample: every 3rd tune day, every 3rd test day, all 10 trial days, both assets.
Output: data/derived_fast/<split>/<SYMBOL>/<day>_l1.parquet  (t, bp1, bs1, ap1, as1)
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from mm.book import BANDS_BP, infer_tick, replay  # noqa: E402
from mm.io import DATA, SYMBOLS, days, load  # noqa: E402

FAST = DATA / "derived_fast"
STEP_US = 10_000


def sample_days() -> list[tuple[str, str]]:
    return ([("tune", d) for d in days("tune")[::3]] + [("test", d) for d in days("test")[::3]]
            + [("trial_final", d) for d in days("trial_final")])


def path(split: str, day: str, sym: str) -> Path:
    return FAST / split / sym / f"{day}_l1.parquet"


def build(split: str, day: str, sym: str) -> str:
    out = path(split, day, sym)
    if out.exists():
        return f"{split} {day} {sym} exists"
    out.parent.mkdir(parents=True, exist_ok=True)
    bk = load(split, day, "book", sym)
    px = bk["price"].to_numpy()
    tick = infer_tick(px[: min(len(px), 5_000_000)])
    base_px = np.round(px.min() / tick) * tick
    tk = np.round((px - base_px) / tick).astype(np.int64)
    nticks = int(tk.max()) + 1
    del px
    ts, snap = bk["ts"].to_numpy(), bk["snap"].to_numpy()
    isbid, amt = bk["bid"].to_numpy(), bk["amount"].to_numpy()
    del bk
    tr = load(split, day, "trades", sym, columns=["ts", "price", "buy"])
    day0 = int(np.datetime64(day, "us").astype(np.int64))
    grid_t = np.arange(day0 + STEP_US, day0 + 86_400_000_000 + 1, STEP_US, dtype=np.int64)
    depth_t = np.array([day0 + 1_000_000], dtype=np.int64)
    g_bp, g_bs, g_ap, g_as, _, _, diag = replay(
        ts, snap, isbid, tk, amt, nticks, float(base_px), tick,
        tr["ts"].to_numpy(), tr["price"].to_numpy(), tr["buy"].to_numpy(),
        grid_t, depth_t, BANDS_BP, 1, 20)

    def to_px(a):
        return np.where(a >= 0, np.round(base_px + a * tick, 10), np.nan)

    tmp = out.with_suffix(".tmp")
    pl.DataFrame({"t": grid_t, "bp1": to_px(g_bp[:, 0]), "bs1": g_bs[:, 0],
                  "ap1": to_px(g_ap[:, 0]), "as1": g_as[:, 0]}).write_parquet(tmp, compression="zstd")
    tmp.replace(out)
    return f"{split} {day} {sym} ok crossed_grid={diag[1]}"


def main() -> None:
    jobs = [(sp, d, s) for sp, d in sample_days() for s in SYMBOLS]
    with ProcessPoolExecutor(max_workers=2) as ex:
        for msg in ex.map(build, *zip(*jobs)):
            print(msg, flush=True)
    print("done")


if __name__ == "__main__":
    main()
