"""Step 14: 'professional tier' simulator for the tier comparison (diagnostic only).

Same accounting and fill rules as sim.py (which stays frozen), plus:
  * any decision grid (10 ms top-of-book grid from scripts/14a_fast_grid.py, or the 100 ms grid)
  * quote fading: at each decision, if best-level imbalance is below -theta the bid is pulled
    (sell pressure: the bid is about to be hit), above +theta the ask is pulled
  * latency set per run (1 ms for the fast tiers)
Quotes are at the best price (delta = 0) with inventory skew k.
"""
from __future__ import annotations

import numpy as np
from numba import njit

from .sim import OPTIMISTIC, SimConfig, _ffill, _queue_ahead

MARKOUT_SECONDS = {"100ms": 0.1, "1s": 1.0, "5s": 5.0, "10s": 10.0, "30s": 30.0, "60s": 60.0}
DECOMP_SECONDS = 5.0


@njit(cache=True)
def simulate_fast(grid_t, bpx, bsz, apx, asz, tr_t, tr_px, tr_q, tr_buy,
                  imb, theta, delta_bp, k_bp, quote_usd, inv_max, latency_us, fee_bp,
                  fill_rule, tick, step_us, minute_steps, queue_frac):
    G = grid_t.shape[0]
    T = tr_t.shape[0]
    mid = 0.5 * (bpx[:, 0] + apx[:, 0])
    lb_p, lb_q, lb_qa = np.nan, 0.0, 0.0
    la_p, la_q, la_qa = np.nan, 0.0, 0.0
    pb_p, pb_q, pb_qa = np.nan, 0.0, 0.0
    pa_p, pa_q, pa_qa = np.nan, 0.0, 0.0
    pend_t = np.int64(-1)
    have_pend = False
    inv = 0.0
    cash = 0.0
    fees = 0.0
    max_fills = 4_000_000
    f_row = np.empty(max_fills, np.int64)
    f_side = np.empty(max_fills, np.int8)
    f_px = np.empty(max_fills)
    f_q = np.empty(max_fills)
    nf = 0
    n_orders = 0
    n_fades = 0
    minutes = G // minute_steps
    eq_min = np.zeros(minutes)
    max_abs_inv_usd = 0.0
    up_b, up_a = 0, 0

    ti = 0
    for g in range(G):
        t_dec = grid_t[g]
        t_next = grid_t[g + 1] if g + 1 < G else t_dec + step_us
        m = mid[g]
        if m == m:
            inv_usd = inv * m
            r = m * (1.0 - 1e-4 * k_bp * inv_usd / inv_max)
            nb = np.floor(r * (1.0 - 1e-4 * delta_bp) / tick + 1e-9) * tick
            na = np.ceil(r * (1.0 + 1e-4 * delta_bp) / tick - 1e-9) * tick
            if nb > apx[g, 0] - tick:
                nb = apx[g, 0] - tick
            if na < bpx[g, 0] + tick:
                na = bpx[g, 0] + tick
            nb = np.round(nb / tick) * tick
            na = np.round(na / tick) * tick
            qty = quote_usd / m
            if inv_usd >= inv_max:
                nb = np.nan
            if inv_usd <= -inv_max:
                na = np.nan
            x = imb[g]
            if x == x:
                if x < -theta and nb == nb:
                    nb = np.nan
                    n_fades += 1
                if x > theta and na == na:
                    na = np.nan
                    n_fades += 1
            if nb == nb and lb_p == lb_p and abs(nb - lb_p) < 0.5 * tick and lb_q > 0:
                pb_p, pb_q, pb_qa = lb_p, lb_q, -1.0
            elif nb == nb:
                pb_p, pb_q, pb_qa = nb, qty, queue_frac * _queue_ahead(nb, True, g, bpx, bsz, apx, asz, tick)
                n_orders += 1
            else:
                pb_p, pb_q, pb_qa = np.nan, 0.0, 0.0
            if na == na and la_p == la_p and abs(na - la_p) < 0.5 * tick and la_q > 0:
                pa_p, pa_q, pa_qa = la_p, la_q, -1.0
            elif na == na:
                pa_p, pa_q, pa_qa = na, qty, queue_frac * _queue_ahead(na, False, g, bpx, bsz, apx, asz, tick)
                n_orders += 1
            else:
                pa_p, pa_q, pa_qa = np.nan, 0.0, 0.0
            pend_t = t_dec + latency_us
            have_pend = True
            if pb_p == pb_p:
                up_b += 1
            if pa_p == pa_p:
                up_a += 1

        while ti < T and tr_t[ti] <= t_dec:
            ti += 1
        while ti < T and tr_t[ti] <= t_next:
            tt = tr_t[ti]
            if have_pend and pend_t <= tt:
                if pb_qa >= 0.0 or pb_p != pb_p:
                    lb_p, lb_q, lb_qa = pb_p, pb_q, pb_qa
                if pa_qa >= 0.0 or pa_p != pa_p:
                    la_p, la_q, la_qa = pa_p, pa_q, pa_qa
                have_pend = False
            p = tr_px[ti]
            q = tr_q[ti]
            eps = 0.5 * tick
            if tr_buy[ti]:
                if la_p == la_p and la_q > 0 and p >= la_p - eps:
                    if fill_rule == OPTIMISTIC or p > la_p + eps:
                        fq = min(la_q, q)
                    else:
                        fq = min(la_q, max(0.0, q - la_qa))
                        la_qa = max(0.0, la_qa - q)
                    if fq > 0:
                        la_q -= fq
                        inv -= fq
                        cash += fq * la_p
                        fee = fee_bp * 1e-4 * fq * la_p
                        fees += fee
                        cash -= fee
                        if nf < max_fills:
                            f_row[nf] = g; f_side[nf] = -1; f_px[nf] = la_p; f_q[nf] = fq; nf += 1
            else:
                if lb_p == lb_p and lb_q > 0 and p <= lb_p + eps:
                    if fill_rule == OPTIMISTIC or p < lb_p - eps:
                        fq = min(lb_q, q)
                    else:
                        fq = min(lb_q, max(0.0, q - lb_qa))
                        lb_qa = max(0.0, lb_qa - q)
                    if fq > 0:
                        lb_q -= fq
                        inv += fq
                        cash -= fq * lb_p
                        fee = fee_bp * 1e-4 * fq * lb_p
                        fees += fee
                        cash -= fee
                        if nf < max_fills:
                            f_row[nf] = g; f_side[nf] = 1; f_px[nf] = lb_p; f_q[nf] = fq; nf += 1
            ti += 1
        if have_pend and pend_t <= t_next:
            if pb_qa >= 0.0 or pb_p != pb_p:
                lb_p, lb_q, lb_qa = pb_p, pb_q, pb_qa
            if pa_qa >= 0.0 or pa_p != pa_p:
                la_p, la_q, la_qa = pa_p, pa_q, pa_qa
            have_pend = False
        if m == m:
            iu = abs(inv * m)
            if iu > max_abs_inv_usd:
                max_abs_inv_usd = iu
        if (g + 1) % minute_steps == 0 and m == m:
            eq_min[(g + 1) // minute_steps - 1] = cash + inv * m

    final_eq = cash + inv * mid[G - 1]
    return (final_eq, inv, fees, nf, f_row[:nf], f_side[:nf], f_px[:nf], f_q[:nf],
            n_orders, n_fades, eq_min, max_abs_inv_usd, up_b / G, up_a / G)


def _lag(a: np.ndarray, n: int) -> np.ndarray:
    if n <= 0:
        return a
    pad = np.full((n,) + a.shape[1:], np.nan, dtype=float)
    return np.concatenate([pad, a[:-n].astype(float)])


def run_fast_day(day_data: dict, cfg: SimConfig, k_bp: float, theta: float,
                 delta_bp: float = 0.0, signal_lag_steps: int = 0, queue_frac: float = 1.0,
                 info_lag_steps: int = 0) -> dict:
    """theta = np.inf disables fading.
    signal_lag_steps: the fade rule sees imbalance that many grid steps late.
    queue_frac: share of the displayed size at our price that is ahead of us when we join
        (1 = back of the queue, 0 = front). Only matters for the conservative fill rule.
    info_lag_steps: the whole decision (quote prices, queue, fade signal) uses the book from
        that many grid steps earlier, i.e. we see the market late. Fills still come from the
        real trade tape at their true times."""
    t = day_data["t"]
    step_us = int(np.median(np.diff(t[:1000])))
    true_mid = 0.5 * (day_data["bpx"][:, 0] + day_data["apx"][:, 0])
    bpx, apx, bsz, asz = (_lag(day_data[k], info_lag_steps) for k in ("bpx", "apx", "bsz", "asz"))
    b1, a1 = bsz[:, 0], asz[:, 0]
    with np.errstate(invalid="ignore", divide="ignore"):
        imb = (b1 - a1) / (b1 + a1)
    if signal_lag_steps > 0:
        imb = np.concatenate([np.full(signal_lag_steps, np.nan), imb[:-signal_lag_steps]])
    minute_steps = 60_000_000 // step_us
    out = simulate_fast(t, bpx, bsz, apx, asz, day_data["tr_t"], day_data["tr_px"],
                        day_data["tr_q"], day_data["tr_buy"], imb, float(theta), float(delta_bp),
                        float(k_bp), cfg.quote_usd, cfg.inv_max_usd, cfg.latency_us, cfg.fee_bp,
                        cfg.fill_rule, day_data["tick"], step_us, minute_steps, float(queue_frac))
    (final_eq, inv, fees, nf, f_row, f_side, f_px, f_q, n_orders, n_fades, eq_min, max_inv,
     up_b, up_a) = out
    mid = _ffill(true_mid)
    if info_lag_steps > 0:   # mark the final position at the true (not stale) mid
        final_eq = final_eq + inv * (mid[-1] - _ffill(0.5 * (bpx[:, 0] + apx[:, 0]))[-1])
    G = len(mid)
    notional = float((f_px * f_q).sum())
    res = {"net_pnl": final_eq, "fees": fees, "n_fills": int(nf), "n_orders": int(n_orders),
           "n_fades": int(n_fades), "traded_usd": notional, "max_abs_inv_usd": max_inv,
           "uptime_bid": up_b, "uptime_ask": up_a, "end_inv_usd": inv * mid[-1]}
    s = f_side.astype(float)
    for lab, sec in MARKOUT_SECONDS.items():
        h = max(1, int(round(sec * 1e6 / step_us)))
        mh = mid[np.minimum(f_row + h, G - 1)]
        res[f"markout_{lab}_bp"] = (float((s * (mh - f_px) / f_px * 1e4 * f_q).sum() / f_q.sum())
                                    if nf else np.nan)
    H = int(round(DECOMP_SECONDS * 1e6 / step_us))
    m0, mH = mid[f_row], mid[np.minimum(f_row + H, G - 1)]
    res["pnl_spread_capture"] = float((s * f_q * (m0 - f_px)).sum())
    res["pnl_adverse_selection"] = float((s * f_q * (mH - m0)).sum())
    res["pnl_inventory"] = final_eq - res["pnl_spread_capture"] - res["pnl_adverse_selection"] + fees
    dpnl = np.diff(np.concatenate([[0.0], eq_min]))
    sd = dpnl.std(ddof=1)
    res["sharpe_intraday_ann"] = float(dpnl.mean() / sd * np.sqrt(1440 * 365)) if sd > 0 else np.nan
    return res
