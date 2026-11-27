"""Step 3: rebuild the L2 order book from Tardis incremental_book_L2 and sample it.

Prices are converted to integer ticks relative to the day's minimum price so the book
is two dense arrays (bid sizes, ask sizes) indexed by tick. One numba pass over every
update produces:

  grid (100 ms): best bid/ask and the top-5 levels (price, size) on each side
  depth (1 s):   resting notional within 5 / 10 / 25 bp of mid on each side
  diagnostics:   crossed-book counts, trade-vs-book consistency, snapshot reconciliation

Book semantics (Tardis): `amount` is the new absolute size at a price level, 0 deletes it.
A run of rows with is_snapshot=True is a full book image: the book is reset and reloaded.
"""
from __future__ import annotations

import numpy as np
import polars as pl
from numba import njit

from .io import load

GRID_US = 100_000       # 100 ms book sampling
DEPTH_US = 1_000_000    # 1 s depth sampling
NLEV = 5
BANDS_BP = np.array([5.0, 10.0, 25.0])
SNAP_CMP_LEV = 20       # levels compared when a mid-day snapshot arrives


def infer_tick(prices: np.ndarray) -> float:
    """Smallest positive gap between distinct prices, snapped to a power-of-ten tick."""
    u = np.unique(np.round(prices, 8))
    d = np.diff(u)
    d = d[d > 1e-12]
    raw = d.min()
    return float(10 ** np.round(np.log10(raw)))


@njit(cache=True)
def _best_bid_from(sz, start):
    i = start
    while i >= 0 and sz[i] <= 0.0:
        i -= 1
    return i


@njit(cache=True)
def _best_ask_from(sz, start):
    n = sz.shape[0]
    i = start
    while i < n and sz[i] <= 0.0:
        i += 1
    return i if i < n else -1


@njit(cache=True)
def _top_levels(bsz, asz, bb, ba, nlev, out_bp, out_bs, out_ap, out_as, row):
    k, i = 0, bb
    while k < nlev and i >= 0:
        if bsz[i] > 0.0:
            out_bp[row, k] = i
            out_bs[row, k] = bsz[i]
            k += 1
        i -= 1
    while k < nlev:
        out_bp[row, k] = -1
        out_bs[row, k] = 0.0
        k += 1
    n = asz.shape[0]
    k, i = 0, ba
    while k < nlev and 0 <= i < n:
        if asz[i] > 0.0:
            out_ap[row, k] = i
            out_as[row, k] = asz[i]
            k += 1
        i += 1
    while k < nlev:
        out_ap[row, k] = -1
        out_as[row, k] = 0.0
        k += 1


@njit(cache=True)
def replay(ts, snap, isbid, tk, amt, nticks, base_px, tick,
           t_ts, t_px, t_buy, grid_t, depth_t, bands_bp, nlev, ncmp):
    nb = np.zeros(nticks)
    na = np.zeros(nticks)
    bb, ba = -1, -1

    G = grid_t.shape[0]
    g_bp = np.full((G, nlev), -1, np.int64)
    g_bs = np.zeros((G, nlev), np.float32)
    g_ap = np.full((G, nlev), -1, np.int64)
    g_as = np.zeros((G, nlev), np.float32)
    D = depth_t.shape[0]
    nbands = bands_bp.shape[0]
    d_b = np.zeros((D, nbands), np.float32)
    d_a = np.zeros((D, nbands), np.float32)

    # diagnostics
    crossed_events = 0
    crossed_grid = 0
    trade_ok = 0      # buy at >= best ask or sell at <= best bid
    trade_inside = 0  # printed strictly inside the reconstructed spread
    trade_wrong = 0   # buy at <= best bid or sell at >= best ask (book clearly stale)
    trade_nobook = 0
    # snapshot reconciliation: [levels compared, levels with same price, same price and size]
    snap_stats = np.zeros(3, np.int64)
    snap_blocks = 0
    pre_bp = np.full(ncmp, -1, np.int64)
    pre_bs = np.zeros(ncmp)
    pre_ap = np.full(ncmp, -1, np.int64)
    pre_as = np.zeros(ncmp)
    have_pre = False

    n = ts.shape[0]
    T = t_ts.shape[0]
    gi, di, ti = 0, 0, 0
    in_snap = False
    tmp_bp = np.full((1, ncmp), -1, np.int64)
    tmp_bs = np.zeros((1, ncmp), np.float32)
    tmp_ap = np.full((1, ncmp), -1, np.int64)
    tmp_as = np.zeros((1, ncmp), np.float32)

    for i in range(n + 1):
        cur_t = ts[i] if i < n else np.int64(9_223_372_036_854_775_807)

        # Trades are checked against the book built from events strictly before the trade's
        # timestamp (same-ms updates may already include the trade's own depletion).
        # Grid/depth samples at time g include every event with ts <= g.
        while ti < T and t_ts[ti] <= cur_t:
            if bb < 0 or ba < 0:
                trade_nobook += 1
            else:
                bpx = base_px + bb * tick
                apx = base_px + ba * tick
                p = t_px[ti]
                eps = tick * 0.5
                if t_buy[ti]:
                    if p >= apx - eps:
                        trade_ok += 1
                    elif p <= bpx + eps:
                        trade_wrong += 1
                    else:
                        trade_inside += 1
                else:
                    if p <= bpx + eps:
                        trade_ok += 1
                    elif p >= apx - eps:
                        trade_wrong += 1
                    else:
                        trade_inside += 1
            ti += 1
        while gi < G and grid_t[gi] < cur_t:
            if bb >= 0 and ba >= 0 and bb >= ba:
                crossed_grid += 1
            _top_levels(nb, na, bb, ba, nlev, g_bp, g_bs, g_ap, g_as, gi)
            gi += 1
        while di < D and depth_t[di] < cur_t:
            if bb >= 0 and ba >= 0:
                mid = base_px + 0.5 * (bb + ba) * tick
                for k in range(nbands):
                    lo = mid * (1.0 - bands_bp[k] * 1e-4)
                    hi = mid * (1.0 + bands_bp[k] * 1e-4)
                    s = 0.0
                    j = bb
                    while j >= 0 and base_px + j * tick >= lo:
                        s += nb[j] * (base_px + j * tick)
                        j -= 1
                    d_b[di, k] = s
                    s = 0.0
                    j = ba
                    while j < nticks and base_px + j * tick <= hi:
                        s += na[j] * (base_px + j * tick)
                        j += 1
                    d_a[di, k] = s
            di += 1
        if i == n:
            break

        # Snapshot block boundaries.
        if snap[i] and not in_snap:
            in_snap = True
            snap_blocks += 1
            if bb >= 0 and ba >= 0:
                _top_levels(nb, na, bb, ba, ncmp, tmp_bp, tmp_bs, tmp_ap, tmp_as, 0)
                for k in range(ncmp):
                    pre_bp[k] = tmp_bp[0, k]
                    pre_bs[k] = tmp_bs[0, k]
                    pre_ap[k] = tmp_ap[0, k]
                    pre_as[k] = tmp_as[0, k]
                have_pre = True
            nb[:] = 0.0
            na[:] = 0.0
            bb, ba = -1, -1
        elif not snap[i] and in_snap:
            in_snap = False
            if have_pre and bb >= 0 and ba >= 0:
                _top_levels(nb, na, bb, ba, ncmp, tmp_bp, tmp_bs, tmp_ap, tmp_as, 0)
                for k in range(ncmp):
                    for side in range(2):
                        pp = pre_bp[k] if side == 0 else pre_ap[k]
                        ps = pre_bs[k] if side == 0 else pre_as[k]
                        if pp < 0:
                            continue
                        snap_stats[0] += 1
                        sz = nb[pp] if side == 0 else na[pp]
                        if sz > 0.0:
                            snap_stats[1] += 1
                            if abs(sz - ps) <= 1e-9 + 1e-6 * ps:
                                snap_stats[2] += 1
            have_pre = False

        # Apply the update.
        j = tk[i]
        a = amt[i]
        if isbid[i]:
            nb[j] = a
            if a > 0.0:
                if j > bb:
                    bb = j
            elif j == bb:
                bb = _best_bid_from(nb, j)
        else:
            na[j] = a
            if a > 0.0:
                if ba < 0 or j < ba:
                    ba = j
            elif j == ba:
                ba = _best_ask_from(na, j)
        if not in_snap and bb >= 0 and ba >= 0 and bb >= ba:
            crossed_events += 1

    diag = np.array([crossed_events, crossed_grid, trade_ok, trade_inside, trade_wrong,
                     trade_nobook, snap_blocks, snap_stats[0], snap_stats[1], snap_stats[2]],
                    np.int64)
    return g_bp, g_bs, g_ap, g_as, d_b, d_a, diag


DIAG_NAMES = ["crossed_events", "crossed_grid", "trade_ok", "trade_inside", "trade_wrong",
              "trade_nobook", "snap_blocks", "snap_lv_cmp", "snap_lv_price_match",
              "snap_lv_exact_match"]


def rebuild_day(split: str, day: str, sym: str):
    """Return (grid DataFrame, depth DataFrame, diagnostics dict) for one asset-day."""
    bk = load(split, day, "book", sym)
    px = bk["price"].to_numpy()
    tick = infer_tick(px[: min(len(px), 5_000_000)])
    pmin, pmax = px.min(), px.max()
    base_px = np.round(pmin / tick) * tick
    tk = np.round((px - base_px) / tick).astype(np.int64)
    nticks = int(tk.max()) + 1
    del px
    ts = bk["ts"].to_numpy()
    snap = bk["snap"].to_numpy()
    isbid = bk["bid"].to_numpy()
    amt = bk["amount"].to_numpy()
    del bk

    tr = load(split, day, "trades", sym, columns=["ts", "price", "buy"])
    day0 = int(np.datetime64(day, "us").astype(np.int64))
    grid_t = np.arange(day0 + GRID_US, day0 + 86_400_000_000 + 1, GRID_US, dtype=np.int64)
    depth_t = np.arange(day0 + DEPTH_US, day0 + 86_400_000_000 + 1, DEPTH_US, dtype=np.int64)

    g_bp, g_bs, g_ap, g_as, d_b, d_a, diag = replay(
        ts, snap, isbid, tk, amt, nticks, float(base_px), tick,
        tr["ts"].to_numpy(), tr["price"].to_numpy(), tr["buy"].to_numpy(),
        grid_t, depth_t, BANDS_BP, NLEV, SNAP_CMP_LEV)

    def to_px(a):
        out = base_px + a * tick
        return np.where(a >= 0, np.round(out, 10), np.nan)

    cols = {"t": grid_t}
    for k in range(NLEV):
        cols[f"bp{k + 1}"] = to_px(g_bp[:, k])
        cols[f"bs{k + 1}"] = g_bs[:, k]
    for k in range(NLEV):
        cols[f"ap{k + 1}"] = to_px(g_ap[:, k])
        cols[f"as{k + 1}"] = g_as[:, k]
    grid = pl.DataFrame(cols)

    dcols = {"t": depth_t}
    for k, b in enumerate(BANDS_BP):
        dcols[f"bid_usd_{int(b)}bp"] = d_b[:, k]
        dcols[f"ask_usd_{int(b)}bp"] = d_a[:, k]
    depth = pl.DataFrame(dcols)

    d = dict(zip(DIAG_NAMES, diag.tolist()))
    d.update({"tick": tick, "book_rows": len(ts), "trades": tr.height,
              "price_min": float(pmin), "price_max": float(pmax)})
    return grid, depth, d
