# Can a simple market maker beat adverse selection?

A study of passive market making on **Binance USDT-margined perpetual futures (ETHUSDT, SOLUSDT)**, using every order-book update and every trade from 2021 to 2026, replayed tick by tick.

**Short answer: no.** The spread a passive quote earns is roughly cancelled by the losses on fills that come just before the price moves against it. The strategies that looked profitable on 2021–23 data did not hold up on 2024–26. In a diagnostic comparison, quoting at the best price only became profitable when it was literally first in the queue **and** received a maker rebate. Before the rebate, every case lost money.

![Cumulative profit through time](reports/figures/15_cum_pnl.png)

## Data

| | |
|---|---|
| Source | [Tardis.dev](https://tardis.dev): full-depth L2 order-book updates and trades |
| Markets | Binance USDT-M perpetuals: ETHUSDT, SOLUSDT |
| Tune set | 36 days (first of each month, 2021–23): settings chosen here |
| Test set | 33 days (first of each month, 2024–26): run once with locked settings |
| Size | 9.2bn book updates, 270m trades, 58.7 GB compressed |

## Strategies

All three use one quoting rule: quotes sit δ either side of a reservation price, `mid × (1 − k·inventory/limit + α·signal)`.

| | Idea | Chosen settings (ETH / SOL) |
|---|---|---|
| **S1** baseline | Fixed distance δ either side of the mid | δ = 3 / 8 bp |
| **S2** inventory skew | Lean both quotes against the position held | δ = 12 / 20 bp, k = 10 bp |
| **S3** signal-aware | S2, plus lean with the order-book imbalance signal | as S2, α = 0.5 / 2 |

Fills come from the real trade tape. Headline results assume we join the **back** of the queue at our price, a 5 ms order latency, $10k quotes, a ±$50k inventory limit and a −0.5 bp maker rebate.

## Results: test days 2024–26 (out of sample)

| Mean daily PnL [95% CI] | ETH | SOL |
|---|---|---|
| S1 baseline | **−$857** [−1,384, −371] | +$104 [−572, 791] |
| S2 inventory skew | −$33 [−194, 138] | +$123 [−57, 314] |
| S3 signal-aware | −$32 [−184, 128] | +$125 [−66, 330] |
| Random quoting | −$3,907 | −$4,134 |

No strategy's interval sits above zero. ETH looked strong on the tune data (S3 tune Sharpe 15.5); on test data it fell to −1.3.

## Findings

1. **Adverse selection cancels the spread.** On ETH, S1 earned 3.0 bp of spread per dollar traded and lost 4.0 bp to price moves right after its fills. Most of each fill's edge is gone within one second.
2. **Inventory skew limits losses but doesn't create profit.** It cut ETH losses from $857 to $33 a day by stopping a one-sided position building up in a trend.
3. **Volatility decides when losses happen.** ETH S1 lost about $0 a day on the calmest third of test days and $1,738 on the most volatile third.
4. **Market direction mattered only for S1.** ETH S1's daily PnL tracked the previous 30-day return (ρ = +0.50 on test days); with inventory skew the link disappeared.
5. **The fee tier decides survival.** ETH's spread is one $0.01 tick (≈ 0.04 bp); a 2 bp retail maker fee is about 50× that, and every ETH strategy loses at 2 bp.
6. **The order-book signal is real but was used the wrong way.** Book imbalance predicts the next second on every tune day (correlation 0.19 for ETH), but nudging a quote 12 bp away by 0.3 bp changes nothing.
7. **Queue priority is where the edge is** (diagnostic: a separate strategy quoting at the best price, upper bound):

   | ETH, net bp of volume (with −0.5 bp rebate) | No quote fading | With quote fading |
   |---|---|---|
   | Back of queue | −0.49 (−$10.6k/day) | −0.64 (−$5.3k/day) |
   | Front of queue | +0.14 (+$9.5k/day) | **+0.43 (+$20.3k/day)** |

   At the front you get the small trades that touch your price and bounce; at the back you only get filled when the whole level is swept. Quote fading (pulling the quote on the side the order book says is about to be hit) helps only at the front.
8. **The edge exists only at the very front, and it is the rebate.** With just 10% of the displayed queue ahead of us, front + fading drops to break-even. Before the 0.5 bp rebate every case loses, even front + fading (−0.07 bp). Fading survives seeing the book 50–100 ms late but is gone by 250 ms.
9. **Funding and exit costs are small.** Funding plus closing out each day's position adds $8–28 a day for S1–S3 and changes no conclusion.

![Profit by queue position](reports/figures/16_queue_position.png)

## Caveats

- No market impact and no reaction from other traders. Front-of-queue results assume we are always first, and a faded quote rejoins at the same queue position, so they are an upper bound.
- The queue and fading tests use every third tune and test day, with a 10 ms decision grid and 1 ms latency.
- Tune and test days are first-of-month only.
- Everything after the test run (the regime analysis and the queue/fading comparison) is diagnostic: those results were produced after the test data had been seen.

## Reproduce

```bash
pip install -r requirements.txt
python scripts/00_download_tardis.py free --symbols ETHUSDT SOLUSDT   # ~57 GB, no API key needed
python scripts/01_convert_audit.py
python scripts/03_rebuild_books.py 2
# then run the remaining scripts in numeric order (04 … 16)
```

The full pipeline takes several hours, mostly decompressing and replaying the order books. The tuned parameters are frozen in `results/frozen_params.json` with a hash of the simulation code; `10_test.py` refuses to run if that code has changed.

## Layout

```
src/mm/      order-book replay, features, fill simulator, strategies, statistics
scripts/     one script per step, run in numeric order
reports/     write-up for each step, and all figures
results/     summary tables (large intermediate files are regenerated by the scripts)
```

## Data, licence and disclaimer

- **Data is not included.** The order-book and trade data come from [Tardis.dev](https://tardis.dev) and are subject to their terms; download them with `scripts/00_download_tardis.py`.
- **Code** is released under the [MIT licence](LICENSE).
- **For research and education only. Not investment advice.** Results come from a simulation with optimistic assumptions and do not show what a live strategy would earn.
