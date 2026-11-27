# Steps 11–12: Strategy performance across market regimes (test days)

Script: `scripts/11_regimes.py`. Tables: `results/regimes/test_days.csv` (one row per asset × strategy × test day, with every regime and performance metric, ready to slice), `test_correlations.csv` and `test_terciles.csv`.

## Regime metrics

These were computed in step 4 from our own data. The trailing 30-day return uses Binance daily closes.

| Metric | Definition |
|---|---|
| Daily return | ln(mid at 24:00 ÷ mid at 00:00) |
| Trailing 30-day return | ln(close of the previous day ÷ close 30 days before that). Known before the day starts. |
| Realised volatility | From 1-minute mid returns, annualised |
| Traded volume | Total USD traded that day |
| Spread-to-vol ratio | Mean spread (bp) ÷ std of 1-minute returns (bp) |
| Trade flow imbalance | (buy − sell volume) ÷ total, by taker side |

![Regime overview](figures/11_test_regime_overview.png)

Strategy metrics per day (headline setting): net PnL, intraday Sharpe with a 95% block-bootstrap CI, max inventory, the PnL decomposition, and fill rate. All are in `test_days.csv`.

## Results

![PnL vs regime](figures/12_test_pnl_vs_regime.png)

![Sharpe vs regime](figures/12_test_sharpe_vs_regime.png)

![Decomposition by vol](figures/12_test_decomposition_vs_vol.png)

**Mean daily PnL by tercile of each regime metric** (low / mid / high; 11 days each):

| Metric | ETH S1 | ETH S2 | ETH S3 | SOL S1 | SOL S2 | SOL S3 |
|---|---|---|---|---|---|---|
| Realised vol | −4 / −829 / **−1,738** | −20 / −113 / +34 | −30 / −111 / +45 | −47 / −525 / +885 | +48 / −38 / +359 | +64 / −17 / +329 |
| Trailing 30-day return | **−1,807** / −451 / −312 | +136 / −246 / +11 | +114 / −213 / +3 | +830 / −1,128 / +611 | +176 / +123 / +71 | +213 / +91 / +72 |
| Daily return | −1,463 / −761 / −345 | −59 / +55 / −95 | −47 / +66 / −116 | −257 / +188 / +382 | −186 / +84 / **+472** | −235 / +78 / **+533** |
| Spread-to-vol | −1,102 / −1,083 / −385 | −218 / +204 / −85 | −194 / +185 / −88 | +693 / −128 / −253 | +342 / −10 / +37 | +340 / −3 / +39 |
| Volume | −505 / −526 / −1,539 | −48 / −99 / +48 | −58 / −107 / +69 | +549 / −254 / +17 | +156 / +12 / +202 | +162 / +42 / +172 |
| Flow imbalance | −783 / −1,038 / −749 | +105 / −264 / +59 | +129 / −268 / +43 | +30 / +119 / +163 | −156 / +355 / +170 | −157 / +358 / +174 |

**Statistically significant relationships** (Spearman, p < 0.05):

| Asset | Strategy | Metric | ρ with net PnL | ρ with intraday Sharpe |
|---|---|---|---|---|
| ETH | S1 | Realised vol | **−0.45** | −0.35 |
| ETH | S1 | Trailing 30-day return | **+0.50** | +0.41 |
| SOL | S2 | Daily return | **+0.42** | +0.45 |
| SOL | S3 | Daily return | **+0.46** | +0.49 |

**Multiple-testing caveat:** 72 correlations were tested, and 8 came out significant against about 3.6 expected by chance. The PnL and Sharpe versions of each relationship move together, so these are really 4 findings. Treat them as supported only where a mechanism explains them, as below.

## Why each result happened

**1. ETH S1 loses most on volatile days and after sell-offs.**
- On the most volatile third of days, S1 lost $1.7k a day; on the calmest third, it broke even.
- After the worst trailing month it lost $1.8k a day; after the best, $0.3k.
- *Mechanism:* S1 quotes 3 bp either side with no inventory control. On a volatile or falling day, its bid gets hit again and again as the price moves down, through the quote. Those are trade-throughs, with −4 bp of adverse selection. It hits the +$50k inventory limit and then holds that long position as the price keeps falling (inventory PnL −0.35 bp). The decomposition by volatility shows this directly: on high-vol days spread capture rises (+$5.8k), but adverse selection rises faster (−$7.7k).
- After a bad month the market is usually still trending and volatile, which is the same mechanism. The trailing-return link is probably a stand-in for volatility, not a separate effect.

**2. ETH S2 and S3 are flat in every regime.**
- No tercile moves them more than ±$250 a day, and no correlation is significant.
- *Mechanism:* quoting 12 bp out, they trade $0.5m a day (15 fills an hour), so there's little to win or lose. When they're filled, it's after a sharp move. The fills have *positive* 60-second markouts (+0.8 to +1.2 bp): they catch overshoots that partly reverse. But holding the resulting inventory costs about the same (−1.2 bp), so net is close to zero.
- Inventory skew works as risk control, not as a source of profit.

**3. SOL S2 and S3 make their money on up days.**
- On the best third of days by daily return they earned about $500 a day; on the worst third they lost about $200.
- *Mechanism:* the profit is almost all inventory PnL (+6 bp of volume), which correlates +0.6 with the day's return.
- These strategies quote 20 bp out, so they only get filled during sharp intraday spikes, often liquidation cascades, and they end the average day slightly long (+$4k). On up days, the inventory bought during dips rises in value. Their end-of-day inventory is actually *negatively* related to the daily return (−0.5): the skew sells the position back into the recovery.
- **This is fragile.** The three best test days account for more than 100% of the total profit; without them, the strategies lose money overall. It's a bet on spikes reversing, not market making.

**4. The spread-to-vol ratio matters less than expected.**
- In theory, market making should do best when the spread is wide relative to volatility. In practice the spread is one tick almost all the time for both assets, so the ratio mostly measures volatility *inversely*.
- ETH S1 does best in the high-ratio (calm) tercile (−$385 vs −$1.1k). That's the volatility effect again, seen from the other side.
- For SOL the ratio mostly reflects tick-size changes (step 4), which have no consistent effect on PnL.

**5. Volume and trade flow imbalance show no reliable link.**
- ETH S1 loses more on the highest-volume days, but volume and volatility move together (busy days are volatile days), so it's the same effect.
- Trade flow imbalance (±5%) is too small over a whole day to matter. The signal from flow works over seconds (step 5), not over days.

**The overall picture for the presentation:** in these markets, the regime that matters is **volatility**, and the strategy feature that matters is **inventory control**. Without it (S1), high-vol days produce large one-sided inventory and losses. With it (S2/S3), losses are contained, but there's no reliable profit left after adverse selection.
