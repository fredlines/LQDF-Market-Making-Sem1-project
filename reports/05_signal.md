# Step 5: Do book imbalance and trade flow predict short-term moves?

Script: `scripts/05_signal.py`. Tables: `results/signal/` (`ic.csv`, `ic_by_day.csv`, `oos.csv`, `oos_by_day.csv`, `deciles.csv`). Models: `model_<SYMBOL>_<horizon>.json` (fitted on all tune days) and `lodo_<SYMBOL>_<horizon>.json` (leave-one-day-out). Tune days only.

## Set-up

Features are measured every second (one sample per 10 grid steps). Each uses only information available at that moment:

| Feature | Definition |
|---|---|
| `imb1` | Best-level imbalance: (bid size − ask size) ÷ (bid size + ask size) |
| `imb5` | The same over the top 5 levels |
| `micro_bp` | Microprice − mid, in bp. The microprice weights the bid and ask prices by the size on the *opposite* side. |
| `flow_1s`, `flow_10s`, `flow_60s` | Taker buy volume minus sell volume, divided by total volume, over the last 1, 10 or 60 s |

The targets are the mid-price return 1 s, 5 s and 30 s ahead, in bp.

- **Per-feature test:** the correlation (IC) is computed separately for each day. The t-stat is then mean ÷ standard deviation × √36 across the 36 days. Treating days as independent avoids the inflated t-stats that come from overlapping forward returns within a day.
- **Combined model:** a linear regression on all six features. Every prediction for a day comes from a model fitted on the *other* 35 days, so all numbers below are out of sample.

## Results

**Every book feature predicts the next move, on every tune day.**

| | ETH 1 s | ETH 5 s | ETH 30 s | SOL 1 s | SOL 5 s | SOL 30 s |
|---|---|---|---|---|---|---|
| `imb1` IC (t-stat), share of days with IC > 0 | **0.19** (31), 100% | 0.14 (16), 100% | 0.07 (11), 100% | **0.15** (12), 100% | 0.11 (10), 100% | 0.05 (9), 100% |
| `imb5` | 0.19 (27), 100% | 0.14 (15), 100% | 0.07 (11), 100% | 0.11 (16), 100% | 0.08 (11), 100% | 0.04 (9), 97% |
| `micro_bp` | 0.10 (9), 97% | 0.07 (6), 89% | 0.04 (6), 92% | 0.13 (9), 97% | 0.10 (8), 100% | 0.05 (8), 100% |
| `flow_1s` | 0.06 (15), 97% | 0.04 (12), 100% | 0.01 (8), 83% | 0.05 (15), 97% | 0.03 (11), 97% | 0.01 (8), 92% |
| `flow_10s` | 0.03 (9), 94% | 0.02 (4), 81% | 0.00 (0), 50% | 0.02 (8), 89% | 0.01 (3), 69% | 0.00 (0), 42% |
| `flow_60s` | 0.01 (5), 83% | 0.00 (0), 56% | −0.01 (−4), 33% | 0.00 (3), 67% | 0.00 (−1), 39% | −0.01 (−2), 33% |
| **Combined model, out-of-sample correlation** | **0.18** | **0.12** | 0.06 | **0.13** | **0.09** | 0.04 |
| Out-of-sample R² | 3.2% | 1.4% | 0.3% | 1.7% | 0.8% | 0.1% |

![IC by feature](figures/05_ic_by_feature.png)

![Signal deciles](figures/05_signal_deciles.png)

## Interpretation

1. **Imbalance is the signal; trade flow adds little.** Resting size at the best level is the strongest predictor for both assets. When the bid is much bigger than the ask, the next tick is more likely up, because the thin side is the one that gets used up first. Flow over the last second helps a little. Flow over 10–60 s has no predictive power, and over 30 s even slightly reverses.
2. **The signal fades quickly.** Correlation roughly halves from 1 s to 5 s and halves again by 30 s. It's information about the next few ticks, not about where the price is heading.
3. **The model is well calibrated out of sample.** Across the ten deciles, the realised 5-second move tracks the predicted move almost exactly: about ±0.6 bp for ETH, ±0.7 bp for SOL. That held when predicting days the model never saw.
4. **The signal is too small to trade on directly.** The strongest decile predicts a move of about 0.6–0.7 bp. Taking liquidity costs half the spread plus a 5 bp taker fee. Even ETH, whose 0.04 bp half-spread is far below the predicted move, can't cover the taker fee.
5. **But it's the right size to steer passive quotes.** A market maker loses most on fills just before the price moves against it (adverse selection, step 7). Shifting both quotes by a fraction of the predicted move pulls the quote that's about to be hit the wrong way and leans into the side that's about to be hit the right way. That's how S3 uses it (`r = mid·(1 + α·ŝ)`), with ŝ the 5-second prediction, chosen as the horizon where the signal is still strong but longer than our 100 ms reaction time.

**The S3 model:**

| Asset | `imb1` | `imb5` | `micro_bp` | `flow_1s` | `flow_10s` | `flow_60s` |
|---|---|---|---|---|---|---|
| ETH | +0.30 | +0.26 | −0.31 | +0.05 | −0.02 | −0.07 |
| SOL | +0.54 | +0.31 | +0.03 | +0.12 | +0.01 | −0.05 |

Coefficients are in bp per unit of each feature. Predictions are clipped at the 99.9th percentile (ETH ±0.64 bp, SOL ±1.16 bp), and the intercept is dropped so the signal has no built-in up or down bias. For ETH, `micro_bp` gets a negative weight. That's because it's almost a rescaled copy of `imb1` (ETH's spread is nearly always one tick), so the regression splits their shared effect between them. Only the combined prediction is meaningful, not the individual coefficients.
