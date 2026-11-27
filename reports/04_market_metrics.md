# Step 4: Market metrics per asset-day

Script: `scripts/04_market_metrics.py`. Tables: `results/metrics/asset_days.csv` (one row per asset-day, 138 rows) and `results/metrics/bars_1m.parquet` (1-minute bars).

## Medians by asset and period

| Metric | ETH tune | ETH test | SOL tune | SOL test |
|---|---|---|---|---|
| Tick size (bp of price) | 0.05 | 0.04 | 0.45 | 0.08 (to Oct 2024), ~0.6 (after) |
| Median spread (bp) | 0.07 | 0.04 | 0.97 | 0.60 |
| Time the spread is one tick | 97% | 99% | 98% | 99% |
| Std of 1-minute mid return (bp) | 9.7 | 7.7 | 15.2 | 10.1 |
| Realised vol (annualised) | 70% | 56% | 110% | 73% |
| Spread-to-vol ratio | 0.008 | 0.006 | 0.071 | 0.062 |
| Daily traded volume | $6.6bn | $8.8bn | $0.53bn | $2.7bn |
| Average trade size | $2,270 | $1,980 | $870 | $1,260 |
| Depth within 5 bp (both sides) | $2.9m | $6.4m | $0.22m | $1.6m |
| Depth within 25 bp | $26m | $48m | $2.1m | $11m |
| Std of best-level imbalance | 0.71 | 0.64 | 0.61 | 0.59 |
| Trade flow imbalance (buy − sell, as a share of volume) | −0.3% | −2.3% | −2.1% | −2.3% |

![Market metrics](figures/04_market_metrics.png)

## What stands out

1. **Both markets almost always trade at a one-tick spread.** The spread is the tick, so it's set by the exchange, not by competition. For ETH that's about 0.04–0.07 bp, among the tightest markets anywhere. A market maker at the best price earns half a tick per round trip, about 0.02–0.03 bp. That's tiny next to the 1-minute volatility of about 8–10 bp.
2. **The spread-to-vol ratio shows how hostile the environment is.** For ETH it's under 0.01: one minute of normal volatility is more than 100 spreads. SOL's ratio is about 10× higher, mainly because its tick is a much larger fraction of its price. Wider spreads make SOL look better for market making, but SOL's adverse selection is also much worse (step 7).
3. **The tick is a policy choice, and it changes the game.** SOL's median spread jumps on dates when Binance changed the tick: down when SOL's price fell (Dec 2022), up in Nov 2024. Those jumps show in the spread and spread-to-vol panels, and they're not changes in market quality.
4. **Test is calmer and deeper than tune.** ETH's realised vol fell from 70% to 56% and depth within 5 bp doubled. SOL matured a lot: 5× the volume, 7× the depth, and volatility down from 110% to 73%. Parameters tuned on 2021–23 will be tested in a structurally different, more competitive market, which is the right test.
5. **Order flow is close to balanced over a day** (within ±2.5%), even though prices trend on many days. Daily trends come from small imbalances building up, not from one-sided flow.
