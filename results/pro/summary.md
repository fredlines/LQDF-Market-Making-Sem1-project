# Step 14: tier comparison (diagnostic)

All tiers quote at the best price; −0.5 bp rebate; k and θ chosen on sampled tune days.

## Chosen settings

| Asset | Tier | k (bp) | θ (fade threshold) | Tune Sharpe |
|---|---|---|---|---|
| ETHUSDT | T1 Retail | 10 | off | -17.7 |
| ETHUSDT | T2 + Front of queue | 10 | off | -7.7 |
| ETHUSDT | T3 + Speed (1 ms, 10 ms decisions) | 10 | off | -6.1 |
| ETHUSDT | T4 + Quote fading | 0 | 0.1 | 1.8 |
| ETHUSDT | T5 Fast + fading, back of queue | 10 | 0.1 | -11.1 |
| SOLUSDT | T1 Retail | 1 | off | -22.0 |
| SOLUSDT | T2 + Front of queue | 10 | off | -17.3 |
| SOLUSDT | T3 + Speed (1 ms, 10 ms decisions) | 10 | off | -18.3 |
| SOLUSDT | T4 + Quote fading | 10 | 0.1 | -11.6 |
| SOLUSDT | T5 Fast + fading, back of queue | 1 | 0.1 | -17.8 |

## tune (sampled days)

| Asset | Tier | Mean $/day [95% CI] | Sharpe | Days > 0 | Spread | Adverse | Inventory | Net bp | Break-even fee (bp) | Fills/h | Market share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | T1 Retail | $-15,030 [-24,756, -7,605] | -17.7 | 0% | 0.22 | -1.14 | 0.00 | -0.42 | -0.92 | 14,773 | 7.1% |
| ETHUSDT | T2 + Front of queue | $-6,742 [-16,592, 1,082] | -7.7 | 42% | 0.16 | -0.78 | 0.00 | -0.12 | -0.62 | 25,900 | 12.2% |
| ETHUSDT | T3 + Speed (1 ms, 10 ms decisions) | $-5,876 [-16,971, 1,979] | -6.1 | 33% | 0.17 | -0.76 | -0.00 | -0.09 | -0.59 | 28,139 | 13.6% |
| ETHUSDT | T4 + Quote fading | $1,393 [-7,786, 8,375] | 1.8 | 67% | 0.03 | -0.52 | 0.03 | 0.03 | -0.47 | 17,532 | 10.1% |
| ETHUSDT | T5 Fast + fading, back of queue | $-5,252 [-10,833, -1,713] | -11.1 | 0% | 0.21 | -1.04 | 0.00 | -0.32 | -0.82 | 4,997 | 3.0% |
| SOLUSDT | T1 Retail | $-25,598 [-38,493, -14,690] | -22.0 | 0% | 0.35 | -1.95 | 0.01 | -1.10 | -1.60 | 11,542 | 33.8% |
| SOLUSDT | T2 + Front of queue | $-16,874 [-27,300, -7,249] | -17.3 | 17% | 0.65 | -1.74 | -0.03 | -0.62 | -1.12 | 15,279 | 38.3% |
| SOLUSDT | T3 + Speed (1 ms, 10 ms decisions) | $-18,807 [-29,825, -8,726] | -18.3 | 8% | 0.70 | -1.80 | -0.02 | -0.62 | -1.12 | 16,290 | 41.0% |
| SOLUSDT | T4 + Quote fading | $-7,316 [-14,223, -1,206] | -11.6 | 17% | 0.63 | -1.60 | -0.01 | -0.48 | -0.98 | 7,218 | 21.2% |
| SOLUSDT | T5 Fast + fading, back of queue | $-14,201 [-23,226, -7,228] | -17.8 | 0% | 0.29 | -2.00 | 0.04 | -1.17 | -1.67 | 5,071 | 17.6% |

## test (sampled days)

| Asset | Tier | Mean $/day [95% CI] | Sharpe | Days > 0 | Spread | Adverse | Inventory | Net bp | Break-even fee (bp) | Fills/h | Market share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | T1 Retail | $-10,804 [-14,088, -7,552] | -35.7 | 0% | 0.20 | -1.22 | -0.02 | -0.55 | -1.05 | 19,470 | 2.3% |
| ETHUSDT | T2 + Front of queue | $6,965 [3,269, 10,830] | 19.8 | 91% | 0.09 | -0.47 | -0.00 | 0.12 | -0.38 | 31,650 | 7.2% |
| ETHUSDT | T3 + Speed (1 ms, 10 ms decisions) | $9,476 [5,715, 13,937] | 24.5 | 100% | 0.10 | -0.45 | -0.00 | 0.14 | -0.36 | 33,594 | 8.1% |
| ETHUSDT | T4 + Quote fading | $20,341 [15,402, 25,641] | 42.8 | 100% | 0.02 | -0.10 | 0.01 | 0.43 | -0.07 | 15,589 | 5.7% |
| ETHUSDT | T5 Fast + fading, back of queue | $-2,588 [-3,547, -1,647] | -29.7 | 0% | 0.27 | -1.24 | -0.02 | -0.49 | -0.99 | 2,760 | 0.6% |
| SOLUSDT | T1 Retail | $-19,673 [-28,812, -11,960] | -24.7 | 0% | 0.26 | -1.53 | -0.00 | -0.77 | -1.27 | 14,205 | 9.5% |
| SOLUSDT | T2 + Front of queue | $-3,697 [-12,226, 4,022] | -4.8 | 55% | 0.39 | -0.97 | -0.00 | -0.09 | -0.59 | 23,780 | 15.8% |
| SOLUSDT | T3 + Speed (1 ms, 10 ms decisions) | $-3,545 [-12,596, 4,706] | -4.4 | 55% | 0.40 | -0.98 | -0.00 | -0.08 | -0.58 | 25,315 | 17.2% |
| SOLUSDT | T4 + Quote fading | $3,301 [-1,607, 7,744] | 7.6 | 64% | 0.38 | -0.71 | 0.01 | 0.17 | -0.33 | 9,302 | 7.2% |
| SOLUSDT | T5 Fast + fading, back of queue | $-6,993 [-11,096, -3,409] | -19.4 | 0% | 0.24 | -1.57 | 0.09 | -0.74 | -1.24 | 4,168 | 3.5% |

## trial_final (sampled days)

| Asset | Tier | Mean $/day [95% CI] | Sharpe | Days > 0 | Spread | Adverse | Inventory | Net bp | Break-even fee (bp) | Fills/h | Market share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | T1 Retail | $-6,875 [-9,831, -4,276] | -27.5 | 0% | 0.20 | -1.29 | -0.03 | -0.62 | -1.12 | 12,819 | 1.4% |
| ETHUSDT | T2 + Front of queue | $9,122 [7,429, 10,886] | 58.8 | 100% | 0.07 | -0.36 | -0.01 | 0.21 | -0.29 | 21,144 | 6.3% |
| ETHUSDT | T3 + Speed (1 ms, 10 ms decisions) | $10,560 [8,367, 12,847] | 52.6 | 100% | 0.08 | -0.36 | -0.01 | 0.22 | -0.28 | 22,735 | 6.8% |
| ETHUSDT | T4 + Quote fading | $17,360 [12,547, 22,226] | 39.8 | 100% | 0.02 | 0.01 | 0.01 | 0.54 | +0.04 | 10,349 | 4.5% |
| ETHUSDT | T5 Fast + fading, back of queue | $-1,510 [-2,455, -752] | -19.5 | 0% | 0.27 | -1.38 | -0.00 | -0.61 | -1.11 | 1,657 | 0.3% |
| SOLUSDT | T1 Retail | $-5,297 [-7,913, -3,102] | -24.4 | 0% | 0.51 | -1.83 | -0.01 | -0.83 | -1.33 | 5,925 | 3.6% |
| SOLUSDT | T2 + Front of queue | $5,095 [4,388, 5,831] | 78.1 | 100% | 0.53 | -0.79 | -0.01 | 0.22 | -0.28 | 18,166 | 13.4% |
| SOLUSDT | T3 + Speed (1 ms, 10 ms decisions) | $5,586 [4,639, 6,571] | 63.6 | 100% | 0.54 | -0.80 | -0.02 | 0.23 | -0.27 | 18,895 | 14.2% |
| SOLUSDT | T4 + Quote fading | $6,219 [4,725, 7,811] | 44.8 | 100% | 0.53 | -0.33 | 0.02 | 0.71 | +0.21 | 5,871 | 5.1% |
| SOLUSDT | T5 Fast + fading, back of queue | $-1,282 [-2,109, -689] | -19.6 | 0% | 0.54 | -2.22 | 0.30 | -0.88 | -1.38 | 903 | 0.8% |