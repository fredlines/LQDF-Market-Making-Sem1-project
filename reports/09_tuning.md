# Step 9: Tuning on `tune/` and freezing

Script: `scripts/09_tune.py`. Tables: `results/tune/grid.csv` (every setting × asset-day) and `results/tune/grid_summary.csv`. Frozen parameters: **`results/frozen_params.json`** (written 2026-11-23 00:06 UTC, code hash `e01420d9e7730d83`).

## Set-up

| Item | Setting |
|---|---|
| Grid | δ ∈ {0, 0.5, 1, 1.5, 2, 3, 5, 8, 12, 20} bp; k ∈ {1, 2, 5, 10} bp; α ∈ {0.5, 1, 2}. That's 10 S1 + 40 S2 + 120 S3 = 170 settings per asset, each under both fill rules, over 36 tune days. |
| Objective | Across-days Sharpe of daily net PnL, conservative fills, −0.5 bp rebate. Ties go to higher mean PnL. |
| S3 signal on tune days | Each day uses a signal model fitted **without that day** (leave-one-day-out), so tuning never sees a signal that has seen the same day. |
| History | The first freeze (δ up to 8 bp) chose δ = 8 in 5 of 6 cases. The grid was widened before any test run, and that decision is in the protocol change log. The superseded file is `results/tune/frozen_params_v1_superseded.json`. |

## Frozen parameters

| Asset | Strategy | δ (bp) | k (bp) | α | Tune Sharpe [95% CI] | Mean daily PnL | First half / second half of tune period |
|---|---|---|---|---|---|---|---|
| ETH | S1 | 3 | – | – | 8.7 [2.2, 17.9] | $765 | $1,182 / $349 |
| ETH | S2 | 12 | 10 | – | 14.3 [9.4, 20.5] | $305 | $337 / $272 |
| ETH | S3 | 12 | 10 | 0.5 | **15.5 [10.6, 21.7]** | $310 | $323 / $297 |
| SOL | S1 | 8 | – | – | 1.9 [−4.4, 8.4] | $244 | $291 / $197 |
| SOL | S2 | 20 | 10 | – | 4.4 [−1.6, 10.6] | $195 | $303 / $86 |
| SOL | S3 | 20 | 10 | 2 | 5.4 [−0.6, 11.8] | $246 | $424 / $68 |

All under conservative fills and the −0.5 bp rebate.

![Sharpe by delta](figures/09_sharpe_by_delta.png)

![S2 tuning surface](figures/09_s2_tuning_surface.png)

## Reading

1. **Quoting near the best price loses money everywhere** (δ ≤ 2 bp: Sharpe −5 to −27). That's the step 7 result: adverse selection beats spread capture.
2. **ETH has a clear interior optimum.** For S2 and S3, Sharpe rises to a peak at δ = 12 bp and falls at 20 bp. Adding the inventory skew (S1 → S2) and then the signal (S2 → S3) each raise Sharpe, and the S3 interval sits clearly above zero. S1 instead peaks early, at δ = 3, and is erratic beyond. Without the skew, wide quotes end up holding the inventory limit for long stretches.
3. **ETH is stable across the tune period.** The S2 and S3 settings earn similar amounts in 2021–mid 2022 and mid 2022–2023. S1's earnings fall by two thirds, an early warning that S1's edge is fragile.
4. **SOL is weak.** The best Sharpe still sits at the widest δ tested, and every CI includes zero. S2 and S3 earned most of their profit in the first half of the tune period. Expect SOL to struggle out of sample.
5. **Two parameters chose the edge of their grid:** SOL δ = 20 and k = 10 for both assets. That's noted as a limitation. Widening further would mean quoting more than 20 bp away, at which point the strategy is barely market making.
6. **Selection bias:** picking the best of 10–120 settings inflates tune Sharpe. That's why the test set decides. Expect test Sharpe to be meaningfully lower than these tune values.
