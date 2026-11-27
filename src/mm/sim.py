"""Step 6: event-driven market-making fill simulator.

Decisions happen on the 100 ms book grid. A quote decided at grid time t is live from
t + latency; until then the previous quote stays live (and can still be filled). Fills are
driven by the real trade tape against our hypothetical resting orders.

Fill rules (see reports/02_protocol.md):
  CONSERVATIVE: trade through our price -> fill up to trade size; trade AT our price first
                consumes the displayed queue that was ahead of us when we joined, then us.
                Cancellations ahead of us are ignored (worst case for us).
  OPTIMISTIC:   any trade at or through our price fills us up to trade size (front of queue).

Quoting rule shared by all strategies (parameters in bp):
  r   = mid * (1 + 1e-4 * (-k * inv_usd / inv_max + alpha * signal_bp[t] + skew_bp[t]))
  bid = floor(r * (1 - 1e-4 * delta[t]) / tick) * tick,  ask = ceil(r * (1 + 1e-4*delta[t]) / tick) * tick
  post-only: bid <= best_ask - tick, ask >= best_bid + tick
  no bid when inv_usd >= inv_max, no ask when inv_usd <= -inv_max
S1 baseline: k = alpha = 0. S2: alpha = 0. S3: all. Random benchmark: delta/skew arrays random.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numba import njit

CONSERVATIVE, OPTIMISTIC = 0, 1
MARKOUT_STEPS = np.array([1, 10, 50, 100, 300, 600])   # grid steps of 100 ms -> 0.1s..60s
MARKOUT_LABELS = ["100ms", "1s", "5s", "10s", "30s", "60s"]
DECOMP_STEP = 50                                          # 5 s
MINUTE_STEPS = 600


@dataclass(frozen=True)
class SimConfig:
    quote_usd: float = 10_000.0
    inv_max_usd: float = 50_000.0
    latency_us: int = 5_000
    fee_bp: float = 2.0
    fill_rule: int = CONSERVATIVE


@njit(cache=True)
def _queue_ahead(price, is_bid, row, bpx, bsz, apx, asz, tick):
    """Displayed size ahead of a new order at `price`, using the book at grid row `row`."""
    eps = 0.5 * tick
    nlev = bpx.shape[1]
    if is_bid:
        if not (bpx[row, 0] == bpx[row, 0]) or price > bpx[row, 0] + eps:
            return 0.0
        for k in range(nlev):
            p = bpx[row, k]
            if p != p:
                break
            if abs(p - price) < eps:
                return bsz[row, k]
            if p < price - eps:
                return 0.0          # gap level: nobody resting at our price
        return bsz[row, nlev - 1]   # deeper than top-5: proxy with level-5 size
    else:
        if not (apx[row, 0] == apx[row, 0]) or price < apx[row, 0] - eps:
            return 0.0
        for k in range(nlev):
            p = apx[row, k]
            if p != p:
                break
            if abs(p - price) < eps:
                return asz[row, k]
            if p > price + eps:
                return 0.0
        return asz[row, nlev - 1]


@njit(cache=True)
def simulate(grid_t, bpx, bsz, apx, asz, tr_t, tr_px, tr_q, tr_buy,
             delta_bp, skew_bp, signal_bp, k_bp, alpha,
             quote_usd, inv_max, latency_us, fee_bp, fill_rule, tick):
    G = grid_t.shape[0]
    T = tr_t.shape[0]
    mid = 0.5 * (bpx[:, 0] + apx[:, 0])

    # live order state per side: price (nan = none), remaining qty, queue ahead
    lb_p, lb_q, lb_qa = np.nan, 0.0, 0.0
    la_p, la_q, la_qa = np.nan, 0.0, 0.0
    lb_f, la_f = False, False          # live order already (partly) filled
    n_filled_orders = 0
    # pending (decided, not yet live)
    pb_p, pb_q, pb_qa = np.nan, 0.0, 0.0
    pa_p, pa_q, pa_qa = np.nan, 0.0, 0.0
    pend_t = np.int64(-1)
    have_pend = False

    inv = 0.0
    cash = 0.0
    fees = 0.0
    max_fills = 2_000_000
    f_t = np.empty(max_fills, np.int64)
    f_row = np.empty(max_fills, np.int64)
    f_side = np.empty(max_fills, np.int8)
    f_px = np.empty(max_fills)
    f_q = np.empty(max_fills)
    f_thru = np.empty(max_fills, np.int8)   # 1 = trade went through our price
    nf = 0

    n_orders_b, n_orders_a = 0, 0
    q_quoted = 0.0
    minutes = G // MINUTE_STEPS
    eq_min = np.zeros(minutes)
    inv_min = np.zeros(minutes)
    max_abs_inv_usd = 0.0
    sum_abs_inv_usd = 0.0
    quoting_steps_b, quoting_steps_a = 0, 0

    ti = 0
    for g in range(G):
        t_dec = grid_t[g]
        t_next = grid_t[g + 1] if g + 1 < G else t_dec + 100_000

        # 1) decision at t_dec using book row g
        m = mid[g]
        if m == m:
            inv_usd = inv * m
            r = m * (1.0 + 1e-4 * (-k_bp * inv_usd / inv_max + alpha * signal_bp[g] + skew_bp[g]))
            d = delta_bp[g]
            nb = np.floor(r * (1.0 - 1e-4 * d) / tick + 1e-9) * tick
            na = np.ceil(r * (1.0 + 1e-4 * d) / tick - 1e-9) * tick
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
            # bid
            if nb == nb and lb_p == lb_p and abs(nb - lb_p) < 0.5 * tick and lb_q > 0:
                pb_p, pb_q, pb_qa = lb_p, lb_q, -1.0     # keep queue position (marker -1)
            elif nb == nb:
                pb_p, pb_q, pb_qa = nb, qty, _queue_ahead(nb, True, g, bpx, bsz, apx, asz, tick)
                n_orders_b += 1
                q_quoted += qty
            else:
                pb_p, pb_q, pb_qa = np.nan, 0.0, 0.0
            # ask
            if na == na and la_p == la_p and abs(na - la_p) < 0.5 * tick and la_q > 0:
                pa_p, pa_q, pa_qa = la_p, la_q, -1.0
            elif na == na:
                pa_p, pa_q, pa_qa = na, qty, _queue_ahead(na, False, g, bpx, bsz, apx, asz, tick)
                n_orders_a += 1
                q_quoted += qty
            else:
                pa_p, pa_q, pa_qa = np.nan, 0.0, 0.0
            pend_t = t_dec + latency_us
            have_pend = True
            if pb_p == pb_p:
                quoting_steps_b += 1
            if pa_p == pa_p:
                quoting_steps_a += 1

        # 2) trades in (t_dec, t_next]
        while ti < T and tr_t[ti] <= t_dec:
            ti += 1   # (only on first step; trades at/before decision already in book)
        while ti < T and tr_t[ti] <= t_next:
            tt = tr_t[ti]
            if have_pend and pend_t <= tt:
                if pb_qa >= 0.0 or pb_p != pb_p:   # new order (or none) replaces live
                    lb_p, lb_q, lb_qa = pb_p, pb_q, pb_qa
                    lb_f = False
                if pa_qa >= 0.0 or pa_p != pa_p:
                    la_p, la_q, la_qa = pa_p, pa_q, pa_qa
                    la_f = False
                have_pend = False
            p = tr_px[ti]
            q = tr_q[ti]
            eps = 0.5 * tick
            if tr_buy[ti]:
                # taker buy hits asks: our ask fills if p >= ask
                if la_p == la_p and la_q > 0 and p >= la_p - eps:
                    if fill_rule == OPTIMISTIC or p > la_p + eps:
                        fq = min(la_q, q)
                    else:
                        fq = min(la_q, max(0.0, q - la_qa))
                        la_qa = max(0.0, la_qa - q)
                    if fq > 0:
                        if not la_f:
                            n_filled_orders += 1
                            la_f = True
                        la_q -= fq
                        inv -= fq
                        cash += fq * la_p
                        fee = fee_bp * 1e-4 * fq * la_p
                        fees += fee
                        cash -= fee
                        if nf < max_fills:
                            f_t[nf] = tt; f_row[nf] = g; f_side[nf] = -1
                            f_px[nf] = la_p; f_q[nf] = fq
                            f_thru[nf] = 1 if p > la_p + eps else 0
                            nf += 1
            else:
                if lb_p == lb_p and lb_q > 0 and p <= lb_p + eps:
                    if fill_rule == OPTIMISTIC or p < lb_p - eps:
                        fq = min(lb_q, q)
                    else:
                        fq = min(lb_q, max(0.0, q - lb_qa))
                        lb_qa = max(0.0, lb_qa - q)
                    if fq > 0:
                        if not lb_f:
                            n_filled_orders += 1
                            lb_f = True
                        lb_q -= fq
                        inv += fq
                        cash -= fq * lb_p
                        fee = fee_bp * 1e-4 * fq * lb_p
                        fees += fee
                        cash -= fee
                        if nf < max_fills:
                            f_t[nf] = tt; f_row[nf] = g; f_side[nf] = 1
                            f_px[nf] = lb_p; f_q[nf] = fq
                            f_thru[nf] = 1 if p < lb_p - eps else 0
                            nf += 1
            ti += 1
        # pending order activates by t_next even if no trade arrived
        if have_pend and pend_t <= t_next:
            if pb_qa >= 0.0 or pb_p != pb_p:
                lb_p, lb_q, lb_qa = pb_p, pb_q, pb_qa
                lb_f = False
            if pa_qa >= 0.0 or pa_p != pa_p:
                la_p, la_q, la_qa = pa_p, pa_q, pa_qa
                la_f = False
            have_pend = False

        if m == m:
            iu = abs(inv * m)
            sum_abs_inv_usd += iu
            if iu > max_abs_inv_usd:
                max_abs_inv_usd = iu
        if (g + 1) % MINUTE_STEPS == 0 and m == m:
            j = (g + 1) // MINUTE_STEPS - 1
            eq_min[j] = cash + inv * m
            inv_min[j] = inv * m

    last_mid = mid[G - 1]
    final_eq = cash + inv * last_mid
    return (final_eq, cash, inv, fees, nf, f_t[:nf], f_row[:nf], f_side[:nf], f_px[:nf],
            f_q[:nf], f_thru[:nf], n_filled_orders, n_orders_b, n_orders_a, q_quoted, eq_min, inv_min, max_abs_inv_usd,
            sum_abs_inv_usd / G, quoting_steps_b / G, quoting_steps_a / G)


def _ffill(a: np.ndarray) -> np.ndarray:
    idx = np.where(~np.isnan(a), np.arange(len(a)), 0)
    np.maximum.accumulate(idx, out=idx)
    return a[idx]


def run_day(day_data: dict, cfg: SimConfig, delta_bp, k_bp=0.0, alpha=0.0,
            skew_bp=None, signal_bp=None, keep_fills: bool = False) -> dict:
    """Run one asset-day. `delta_bp` may be scalar or per-grid-step array."""
    G = len(day_data["t"])
    delta = np.broadcast_to(np.asarray(delta_bp, float), (G,)).copy()
    skew = np.zeros(G) if skew_bp is None else np.asarray(skew_bp, float)
    sig = np.zeros(G) if signal_bp is None else np.nan_to_num(np.asarray(signal_bp, float))
    out = simulate(day_data["t"], day_data["bpx"], day_data["bsz"], day_data["apx"],
                   day_data["asz"], day_data["tr_t"], day_data["tr_px"], day_data["tr_q"],
                   day_data["tr_buy"], delta, skew, sig, float(k_bp), float(alpha),
                   cfg.quote_usd, cfg.inv_max_usd, cfg.latency_us, cfg.fee_bp, cfg.fill_rule,
                   day_data["tick"])
    (final_eq, cash, inv, fees, nf, f_t, f_row, f_side, f_px, f_q, f_thru, nfo, nob, noa, q_quoted,
     eq_min, inv_min, max_inv, mean_inv, up_b, up_a) = out
    mid = _ffill(day_data["mid"])
    G = len(mid)

    res = {"net_pnl": final_eq, "fees": fees, "n_fills": int(nf),
           "n_orders": int(nob + noa), "n_filled_orders": int(nfo), "qty_quoted": q_quoted,
           "end_inv_usd": inv * mid[-1], "max_abs_inv_usd": max_inv, "mean_abs_inv_usd": mean_inv,
           "uptime_bid": up_b, "uptime_ask": up_a}
    notional = float((f_px * f_q).sum())
    res["traded_usd"] = notional
    res["qty_filled"] = float(f_q.sum())
    res["frac_fill_qty_through"] = float((f_q * f_thru).sum() / f_q.sum()) if nf else np.nan
    res["pnl_bp_traded"] = final_eq / notional * 1e4 if notional > 0 else np.nan

    # markouts and decomposition
    s = f_side.astype(float)
    m0 = mid[f_row]
    for lab, h in zip(MARKOUT_LABELS, MARKOUT_STEPS):
        mh = mid[np.minimum(f_row + h, G - 1)]
        mk = s * (mh - f_px) / f_px * 1e4
        res[f"markout_{lab}_bp"] = float((mk * f_q).sum() / f_q.sum()) if nf else np.nan
    mH = mid[np.minimum(f_row + DECOMP_STEP, G - 1)]
    spread_cap = float((s * f_q * (m0 - f_px)).sum())
    adverse = float((s * f_q * (mH - m0)).sum())
    res["pnl_spread_capture"] = spread_cap
    res["pnl_adverse_selection"] = adverse
    res["pnl_inventory"] = final_eq - spread_cap - adverse + fees

    # 1-minute equity path -> intraday Sharpe
    eq = np.concatenate([[0.0], eq_min])
    dpnl = np.diff(eq)
    res["minute_pnl"] = dpnl
    sd = dpnl.std(ddof=1)
    res["sharpe_intraday_ann"] = float(dpnl.mean() / sd * np.sqrt(1440 * 365)) if sd > 0 else np.nan
    if keep_fills:
        res["fills"] = {"t": f_t, "row": f_row, "side": f_side, "px": f_px, "q": f_q,
                        "through": f_thru}
    return res
