# Step 10: Test-set results (frozen parameters, run once)

Script: `scripts/10_test.py`. The test set was run once, with the code hash matching the freeze. Afterwards only the summary tables were rebuilt (`--summarise-only`): two display fixes, with no re-simulation.

Tables: `results/test/runs.csv` (every run), `summary.csv`, `summary.md` (all fees, fill rules and latencies), `per_day_headline.csv` (per-day intraday Sharpe with block-bootstrap CIs).

## Headline: conservative fills, −0.5 bp rebate, 5 ms latency, 33 test days

| Asset | Strategy | Mean daily PnL [95% CI] | Sharpe [95% CI] | Tune Sharpe | Days > 0 | Max inventory |
|---|---|---|---|---|---|---|
| ETH | S1 baseline (δ = 3) | **−$857** [−1,384, −371] | **−10.7** [−16.6, −5.4] | 8.7 | 27% | $69.7k |
| ETH | S2 inventory-skew (δ = 12, k = 10) | −$33 [−194, 138] | −1.3 [−8.8, 5.1] | 14.3 | 42% | $59.9k |
| ETH | S3 signal-aware (δ = 12, k = 10, α = 0.5) | −$32 [−184, 128] | −1.3 [−8.7, 5.0] | 15.5 | 42% | $59.9k |
| ETH | Random quoting | −$3,907 [−4,881, −3,078] | −27.3 | | 0% | $70.0k |
| SOL | S1 baseline (δ = 8) | +$104 [−572, 791] | 1.0 [−5.8, 7.9] | 1.9 | 64% | $69.6k |
| SOL | S2 inventory-skew (δ = 20, k = 10) | +$123 [−57, 314] | 4.2 [−2.3, 9.9] | 4.4 | 55% | $59.1k |
| SOL | S3 signal-aware (δ = 20, k = 10, α = 2) | +$125 [−66, 330] | 4.0 [−2.6, 9.6] | 5.4 | 55% | $57.4k |
| SOL | Random quoting | −$4,134 [−5,469, −3,002] | −21.1 | | 0% | $70.0k |

![Cumulative PnL](figures/10_test_cum_pnl.png)

![Sharpe CIs](figures/10_test_sharpe_ci.png)

## Under the other fees (conservative fills)

| Asset | Strategy | −0.5 bp rebate | 0 bp | 2 bp (retail) |
|---|---|---|---|---|
| ETH | S1 | −$857 | −$1,338 | −$3,263 |
| ETH | S2 | −$33 | −$58 | **−$156** (CI excludes 0) |
| ETH | S3 | −$32 | −$57 | **−$155** (CI excludes 0) |
| SOL | S1 | +$104 | +$37 | −$231 |
| SOL | S2 | +$123 | +$115 | +$84 |
| SOL | S3 | +$125 | +$117 | +$85 |

Optimistic fills change little (`summary.md`). The chosen settings quote far from the best price, so almost all their fills are trade-throughs, where the queue doesn't matter (step 6).

## PnL decomposition and fill statistics (headline setting)

| Asset | Strategy | Spread capture | Adverse selection | Inventory | Rebate | **Net** (bp of volume) | Traded per day | Fills per hour | Order fill rate | Markout 60 s |
|---|---|---|---|---|---|---|---|---|---|---|
| ETH | S1 | +2.98 | −4.02 | −0.35 | +0.50 | **−0.89** | $9.6m | 512 | 0.65% | −0.98 bp |
| ETH | S2 | +10.99 | −10.93 | −1.23 | +0.50 | **−0.68** | $0.49m | 15 | 0.026% | +1.15 bp |
| ETH | S3 | +10.99 | −11.00 | −1.14 | +0.50 | **−0.65** | $0.49m | 15 | 0.006% | +0.80 bp |
| SOL | S1 | +8.08 | −8.56 | +0.76 | +0.50 | **+0.78** | $1.3m | 48 | 0.079% | −0.74 bp |
| SOL | S2 | +19.29 | −17.87 | +6.01 | +0.50 | **+7.93** | $0.16m | 6 | 0.008% | +1.93 bp |
| SOL | S3 | +19.11 | −17.43 | +5.60 | +0.50 | **+7.78** | $0.16m | 6 | 0.003% | +2.27 bp |

## Latency sensitivity: 50 ms instead of 5 ms (mean daily PnL)

| | ETH S1 | ETH S2 | ETH S3 | SOL S1 | SOL S2 | SOL S3 |
|---|---|---|---|---|---|---|
| 5 ms | −$857 | −$33 | −$32 | +$104 | +$123 | +$125 |
| 50 ms | −$1,138 | −$61 | −$90 | −$27 | +$176 | +$189 |

## Verdict

1. **No strategy has a statistically significant profit out of sample.** ETH S1 has a significant *loss*. ETH S2 and S3 are flat. SOL S2 and S3 have positive point estimates (Sharpe ≈ 4, similar to tune) with CIs that include zero.
2. **The tune-period edge on ETH did not survive.** Tune Sharpe was 8.7–15.5, test Sharpe −10.7 to −1.3. That's the selection bias warned about in step 9, combined with a real market change: ETH was calmer and twice as deep in 2024–26 (step 4), and fills became more toxic.
3. **Inventory control (S2) is what prevented losses.** On ETH, S2's wide, skewed quotes kept losses near zero, while S1 lost $857 a day with an interval well clear of zero. On both assets, S2 had lower maximum inventory than S1 ($59k vs $70k).
4. **The signal (S3 vs S2) made no measurable difference** on either asset at the chosen settings. Quotes 12–20 bp away aren't moved meaningfully by a 0.5–1 bp prediction. The signal does help close to the best price: on ETH tune days at δ = 0, S3 lost $13.6k a day against S2's $16.7k. But no setting close to the best price is profitable at all.
5. **The fee tier decides everything.** At the 2 bp retail fee, ETH S2 and S3 lose money with CIs excluding zero. The SOL strategies survive only because they trade so rarely.
6. **The benchmarks behaved as expected.** Random quoting lost $3.9–4.1k a day on both assets, far worse than every strategy. So the frozen strategies are clearly better than chance, even though they aren't reliably profitable.
