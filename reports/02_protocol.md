# Step 2: Research protocol

The protocol is fixed before any strategy is tuned. Anything that changes after tuning starts is logged in the change log at the bottom, with the reason.

## 1. Data and folder roles

| Folder | Days | Role | Rule |
|---|---|---|---|
| `data/tune/` | 36 first-of-month days, 2021-01 to 2023-12 | Development: book rebuild, signal research, simulator checks, parameter tuning | Use as often as needed |
| `data/test/` | 33 first-of-month days, 2024-01 to 2026-09 | Out-of-sample test | Touched once per frozen strategy version. No re-tuning after seeing results. |
| `data/trial_final/` | 10 consecutive days, 2026-10-01 to 2026-10-10 | Final hold-out | Read-only. Opened once, in step 13, after written predictions are committed. |
| `data/probe/` | 2026-10-02 ETHUSDT | Leftover from the size probe; duplicates a trial day | Never read. Delete or ignore. |
| `data/parquet/` | Parquet copies of tune/ and test/ | Working format | Derived; can be regenerated |

- **Venue:** Binance USDT-margined perpetual futures (`binance-futures` on Tardis.dev).
- **Instruments:** ETHUSDT and SOLUSDT, analysed and tuned separately.
- **Data types:** `incremental_book_L2` (full-depth price-level updates) and `trades`.
- **Days:** UTC days, 00:00 to 24:00. The tune and test days are spread out (one per month), so treat each day as an independent session. The trial days are consecutive.

## 2. Simulation model

- **Clock.** Exchange timestamps (`ts`, microseconds). The strategy acts on a fixed 100 ms grid and sees every book and trade event with `ts <= t`.
- **Latency.** An order decided at time `t` is live from `t + 5 ms`. A cancel decided at `t` takes effect at `t + 5 ms`, so the old quote can still be filled until then. Sensitivity runs use 50 ms.
- **Orders.** One post-only limit order per side, never crossing. If the desired bid is at or above the best ask, it's clipped to one tick below the best ask; asks are mirrored. If the desired price is unchanged at the next decision, the order keeps its place in the queue. If it changes, the old order is cancelled and a new one joins at the back of the queue.
- **Size.** Each quote is worth $10,000 at the current mid, so size in coins is `10000 / mid`. This isn't tuned.
- **Inventory limit.** ±$50,000. At the limit, the side that would add more inventory stops quoting.
- **No market impact.** Our orders are assumed not to change the book or other traders' behaviour. That's reasonable for $10k clips in these markets, but it's an assumption.
- **End of day.** Inventory is marked to the mid at 24:00 and not liquidated, because the inventory limit keeps it small. As a sensitivity, I also report the cost of liquidating with a taker order (5 bp fee + half the spread).

### Fill rules

Our resting buy at price `P`, with queue ahead `Q` (the displayed size at `P` when we joined; zero if we set a new best price):

| Rule | Fill condition |
|---|---|
| **Conservative** (headline) | A sell trade at a price below `P` fills us up to its size, because it went through our level. A sell trade at `P` first uses up `Q`, and only the excess fills us. Cancellations ahead of us are ignored: we assume everyone ahead stays in the queue. |
| **Optimistic** | Any sell trade at or below `P` fills us up to its size: we're treated as first in the queue. |

Asks are mirrored. Partial fills are allowed. Reality should sit between the two rules. Any result that holds only under the optimistic rule is treated as not real.

### Fees

All our fills are maker fills, because orders are post-only.

| | Maker fee |
|---|---|
| **Headline and tuning** (market-maker rebate tier) | −0.5 bp of notional (we are paid) |
| Also reported | 2 bp (Binance VIP0 retail), 0 bp (gross) |

## 3. Metrics

### Strategy performance (per strategy × asset × day, then aggregated)

| Metric | Definition |
|---|---|
| **Net PnL** | Change in mark-to-mid portfolio value over the day, after fees, in USD. Also reported in bp of traded notional. |
| **Sharpe (per day)** | Mean ÷ std of 1-minute net PnL changes within the day, × √(1440·365). 95% CI from a stationary block bootstrap over minutes (30-minute blocks). |
| **Sharpe (across days)** | Mean ÷ std of daily net PnL, × √365. 95% CI by bootstrapping days (10,000 resamples). This is the headline Sharpe for tune and test. |
| **Max inventory** | Maximum absolute inventory in USD. Mean absolute inventory is also reported. |
| **Fill rate** (table only) | Filled orders ÷ orders placed; filled quantity ÷ quoted quantity; fills per hour. |
| **Markouts** | For each fill, `side × (mid(t+h) − fill price) / fill price` in bp, at h = 100 ms, 1 s, 5 s, 10 s, 30 s, 60 s. Averaged by quantity. |

### PnL decomposition

For a fill of signed quantity `s·q` at price `p`, with mid `m₀` at the fill and `m_H` at H = 5 s later:

| Component | Formula |
|---|---|
| Spread capture | `s·q·(m₀ − p)` |
| Adverse selection | `s·q·(m_H − m₀)`, usually negative |
| Fees | `fee × p × q` |
| Inventory PnL | Net PnL − spread capture − adverse selection + fees. This is what the position earns or loses after the H-second window. |

These four add up to net PnL exactly. H is fixed at 5 s; markout curves at the other horizons show how sensitive the split is to that choice.

### Market regime (per asset-day)

| Metric | Definition |
|---|---|
| **Daily return** | ln(mid at 24:00 ÷ mid at 00:00) |
| **Trailing 30-day return** | ln(close of the previous day ÷ close 30 days earlier), from Binance public daily klines. This is the only external data used. |
| **Realised volatility** | √(sum of squared 1-minute log mid returns), annualised with √365 |
| **Traded volume** | Total USD notional traded that day |
| **Spread-to-vol ratio** | Time-weighted mean quoted spread (bp) ÷ std of 1-minute mid returns (bp). Low means the spread is small next to the typical move, so quoting is riskier. |
| **Trade flow imbalance** | (buy volume − sell volume) ÷ total volume, by taker side |

The microstructure metrics in step 4 (depth, book imbalance, flow) are also kept per asset-day.

## 4. Strategies and tunable parameters

The fixed settings apply to all three: $10k per quote, ±$50k inventory limit, 100 ms decisions, 5 ms latency.

| Strategy | Quotes | Tuned parameters |
|---|---|---|
| **S1 Baseline** | `bid = mid·(1 − δ)`, `ask = mid·(1 + δ)`, rounded away from mid to the tick, then post-only clipped. δ = 0 means joining the best bid and ask. | δ ∈ {0, 0.5, 1, 1.5, 2, 3, 5, 8, 12, 20} bp |
| **S2 Inventory-skewed** | A reservation price `r = mid·(1 − k·inv/I_max)` replaces mid. At full long inventory both quotes move down by k bp, so the ask fills more easily and the bid less (a simplified Avellaneda–Stoikov skew). | δ as S1; k ∈ {1, 2, 5, 10} bp |
| **S3 Signal-aware** | `r = mid·(1 − k·inv/I_max + α·ŝ)`, where ŝ is the predicted short-term mid move in bp, from the step-5 model fitted on tune data only. | δ, k as S2; α ∈ {0.5, 1, 2}. Signal horizon and features are fixed in step 5. |

- **Tuning objective.** Maximise the across-days Sharpe of daily net PnL on all 36 tune days, under conservative fills and the −0.5 bp rebate. Ties go to higher mean PnL. Each asset is tuned separately.
- **Freezing.** Once chosen, parameters are written to `results/frozen_params.json` with the date and a hash of the code, before any `test/` run.
- **Benchmark.** Random quoting: δ is drawn uniformly from 0–8 bp and the skew uniformly from ±5 bp, redrawn every 10 s. It must lose money under conservative fills at the 0 bp and 2 bp fees; if it doesn't, the simulator is wrong.

## 5. Order of operations and leakage rules

1. Steps 3–8 use `tune/` only. That covers the book rebuild, metrics, the signal fit and simulator checks.
2. Step 9 tunes on `tune/` and freezes the parameters.
3. Step 10 runs the frozen parameters on `test/` once. Any bug fix after that is logged, and the rerun is reported as a new version alongside the original.
4. Step 11 computes the regime metrics for tune and test. This is descriptive only, so it doesn't feed back into the parameters.
5. Step 13: written predictions for `trial_final` are committed first. Then `trial_final` is converted and run once, and the results are compared with the predictions.

## Change log

| Date | Change | Reason |
|---|---|---|
| 2026-11-22 | Initial version | |
| 2026-11-22 | Tuning and headline fee changed from 2 bp to **−0.5 bp maker rebate**. 2 bp and 0 bp are still reported for every result. δ grid refined to {0, 0.5, 1, 1.5, 2, 3, 5, 8} bp. | A first simulator run on one tune day (2021-01-01 ETHUSDT) showed the spread is about 0.14 bp (one $0.01 tick), so a 2 bp fee is about 15× the spread. At 2 bp every strategy tunes itself toward barely trading. The rebate tier is the realistic setting for a market maker. Decided by the project owner before any tuning. |
| 2026-11-22 | Tick size inferred as the largest power of ten that at least 99% of the day's trades sit on (was: smallest gap between best-bid prices). Steps 4, 6, 7 and 9 rerun; tuning had not finished, so no parameters had been frozen. | Binance raised SOLUSDT's tick from $0.001 to $0.01 between 2024-10 and 2024-11. A few legacy orders at $0.001 prices kept trading (under 0.5% of trades), so the old rule picked $0.001 on 22 SOL days and the simulator could have quoted at prices that don't exist. |
| 2026-11-22 | δ grid widened to add 12 and 20 bp; re-tuned. The superseded first freeze is kept at `results/tune/frozen_params_v1_superseded.json`. | The first tuning picked δ = 8 bp, the edge of the grid, in 5 of 6 cases. Decided by the project owner before any test-set run. |
