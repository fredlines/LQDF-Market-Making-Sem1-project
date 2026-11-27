# Step 16: robustness of the queue-priority and fading results (sampled test days)

Quoting at the best price, 1 ms latency, 10 ms decisions, −0.5 bp rebate. Settings from step 14.

## A. Queue position (share of the displayed queue ahead of us)

| Asset | Fading | Queue ahead | Mean $/day [95% CI] | Days > 0 | Spread | Adverse | Inventory | Rebate | Net bp | Net bp, no fee |
|---|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | no | 0% | $9,476 [5,715, 13,937] | 100% | 0.10 | -0.45 | -0.00 | 0.50 | 0.14 | -0.36 |
| ETHUSDT | no | 10% | $-6,466 [-8,991, -3,993] | 0% | 0.16 | -0.83 | -0.01 | 0.50 | -0.19 | -0.69 |
| ETHUSDT | no | 25% | $-9,103 [-12,049, -6,186] | 0% | 0.18 | -1.00 | -0.01 | 0.50 | -0.33 | -0.83 |
| ETHUSDT | no | 50% | $-10,241 [-13,423, -7,071] | 0% | 0.20 | -1.11 | -0.02 | 0.50 | -0.42 | -0.92 |
| ETHUSDT | no | 75% | $-10,519 [-13,739, -7,315] | 0% | 0.21 | -1.16 | -0.02 | 0.50 | -0.46 | -0.96 |
| ETHUSDT | no | 100% | $-10,586 [-13,802, -7,373] | 0% | 0.22 | -1.19 | -0.02 | 0.50 | -0.49 | -0.99 |
| ETHUSDT | yes | 0% | $20,341 [15,402, 25,641] | 100% | 0.02 | -0.10 | 0.01 | 0.50 | 0.43 | -0.07 |
| ETHUSDT | yes | 10% | $-33 [-1,169, 954] | 55% | 0.02 | -0.50 | -0.02 | 0.50 | -0.00 | -0.50 |
| ETHUSDT | yes | 25% | $-3,475 [-5,201, -1,824] | 9% | 0.02 | -0.75 | -0.01 | 0.50 | -0.25 | -0.75 |
| ETHUSDT | yes | 50% | $-4,857 [-6,876, -2,952] | 0% | 0.02 | -0.97 | -0.01 | 0.50 | -0.46 | -0.96 |
| ETHUSDT | yes | 75% | $-5,211 [-7,311, -3,224] | 0% | 0.02 | -1.08 | -0.01 | 0.50 | -0.57 | -1.07 |
| ETHUSDT | yes | 100% | $-5,254 [-7,344, -3,287] | 0% | 0.02 | -1.16 | -0.00 | 0.50 | -0.64 | -1.14 |
| SOLUSDT | no | 0% | $-3,545 [-12,596, 4,706] | 55% | 0.40 | -0.98 | -0.00 | 0.50 | -0.08 | -0.58 |
| SOLUSDT | no | 10% | $-11,658 [-17,999, -6,080] | 9% | 0.40 | -1.25 | -0.00 | 0.50 | -0.35 | -0.85 |
| SOLUSDT | no | 25% | $-13,230 [-19,439, -7,770] | 0% | 0.40 | -1.37 | -0.00 | 0.50 | -0.47 | -0.97 |
| SOLUSDT | no | 50% | $-13,833 [-20,067, -8,363] | 0% | 0.40 | -1.48 | -0.00 | 0.50 | -0.58 | -1.08 |
| SOLUSDT | no | 75% | $-13,749 [-20,052, -8,208] | 0% | 0.40 | -1.54 | 0.00 | 0.50 | -0.63 | -1.13 |
| SOLUSDT | no | 100% | $-13,572 [-19,852, -8,040] | 0% | 0.41 | -1.58 | 0.00 | 0.50 | -0.67 | -1.17 |
| SOLUSDT | yes | 0% | $3,301 [-1,607, 7,744] | 64% | 0.38 | -0.71 | 0.01 | 0.50 | 0.17 | -0.33 |
| SOLUSDT | yes | 10% | $-2,486 [-5,342, -67] | 64% | 0.36 | -1.06 | 0.01 | 0.50 | -0.18 | -0.68 |
| SOLUSDT | yes | 25% | $-4,077 [-6,667, -1,826] | 0% | 0.37 | -1.25 | 0.01 | 0.50 | -0.37 | -0.87 |
| SOLUSDT | yes | 50% | $-4,688 [-7,314, -2,382] | 0% | 0.38 | -1.43 | 0.03 | 0.50 | -0.51 | -1.01 |
| SOLUSDT | yes | 75% | $-4,789 [-7,468, -2,451] | 0% | 0.40 | -1.54 | 0.04 | 0.50 | -0.59 | -1.09 |
| SOLUSDT | yes | 100% | $-4,618 [-7,253, -2,321] | 0% | 0.42 | -1.61 | 0.04 | 0.50 | -0.64 | -1.14 |

## B. Delay (whole decision uses a stale book), front of queue with fading

| Asset | Delay | Mean $/day [95% CI] | Net bp | Net bp, no fee |
|---|---|---|---|---|
| ETHUSDT | 0 ms | $20,341 [15,402, 25,641] | 0.43 | -0.07 |
| ETHUSDT | 10 ms | $18,543 [13,883, 23,588] | 0.40 | -0.10 |
| ETHUSDT | 50 ms | $13,367 [8,803, 18,101] | 0.29 | -0.21 |
| ETHUSDT | 100 ms | $8,775 [3,792, 13,403] | 0.19 | -0.31 |
| ETHUSDT | 250 ms | $407 [-6,119, 5,724] | 0.01 | -0.49 |
| SOLUSDT | 0 ms | $3,301 [-1,607, 7,744] | 0.17 | -0.33 |
| SOLUSDT | 10 ms | $2,637 [-2,343, 7,143] | 0.14 | -0.36 |
| SOLUSDT | 50 ms | $751 [-4,413, 5,417] | 0.04 | -0.46 |
| SOLUSDT | 100 ms | $-1,090 [-6,521, 3,789] | -0.06 | -0.56 |
| SOLUSDT | 250 ms | $-4,384 [-10,738, 1,223] | -0.23 | -0.73 |

## Funding and forced-exit costs (S1–S3, test days, estimates)

Exit: closing the end-of-day position with a taker order = |position| × (5 bp taker fee + half the spread).
Funding: Binance charges funding every 8 hours; at the standard 0.01% rate, a position held all day costs about |position| × 3 bp. The estimate uses the average absolute position.

| Asset | Strategy | Mean daily PnL | Exit cost / day | Funding / day (est.) | PnL after both |
|---|---|---|---|---|---|
| ETHUSDT | S1 | $-857 | $16 | $11 | $-883 |
| ETHUSDT | S2 | $-33 | $5 | $3 | $-41 |
| ETHUSDT | S3 | $-32 | $5 | $3 | $-40 |
| SOLUSDT | S1 | $104 | $19 | $9 | $76 |
| SOLUSDT | S2 | $123 | $7 | $3 | $114 |
| SOLUSDT | S3 | $125 | $6 | $3 | $116 |

Funding can be paid or received depending on the sign of the rate and the position; the estimate treats it as a cost. Upper bound for any strategy: the ±$50k limit (about $70k with one quote of overshoot) × 3 bp ≈ $21 a day.