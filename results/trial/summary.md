# Results on `trial_final/` (frozen parameters)

## Conservative fills, 5 ms latency

| Asset | Strategy | Fee | Mean daily PnL [95% CI] | Sharpe (ann.) [95% CI] | Days > 0 | Max inventory | Net bp of volume |
|---|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | -0.5 bp | $9 [-649, 576] | 0.2 [-10.6, 18.0] | 60% | $69,990 | 0.03 |
| ETHUSDT | S2 inventory-skew | -0.5 bp | $-107 [-247, 17] | -9.0 [-21.7, 2.2] | 40% | $58,189 | -6.38 |
| ETHUSDT | S3 signal-aware | -0.5 bp | $-84 [-197, 22] | -8.5 [-22.8, 3.1] | 40% | $59,520 | -5.04 |
| ETHUSDT | Random quoting | -0.5 bp | $-1,769 [-2,559, -1,045] | -25.5 [-42.6, -19.1] | 0% | $69,007 | -0.50 |
| ETHUSDT | S1 baseline | +0 bp | $-160 [-868, 445] | -2.7 [-13.6, 12.8] | 40% | $69,990 | -0.47 |
| ETHUSDT | S2 inventory-skew | +0 bp | $-116 [-260, 13] | -9.4 [-22.1, 1.7] | 40% | $58,189 | -6.88 |
| ETHUSDT | S3 signal-aware | +0 bp | $-92 [-211, 19] | -8.9 [-23.0, 2.5] | 40% | $59,520 | -5.54 |
| ETHUSDT | Random quoting | +0 bp | $-3,545 [-4,867, -2,306] | -30.3 [-51.4, -22.6] | 0% | $69,007 | -1.00 |
| ETHUSDT | S1 baseline | +2 bp | $-838 [-1,843, 29] | -9.9 [-20.8, 0.7] | 20% | $69,990 | -2.47 |
| ETHUSDT | S2 inventory-skew | +2 bp | $-150 [-319, 1] | -10.4 [-22.7, 0.1] | 40% | $58,189 | -8.88 |
| ETHUSDT | S3 signal-aware | +2 bp | $-126 [-271, 8] | -9.9 [-22.8, 0.9] | 40% | $59,520 | -7.54 |
| ETHUSDT | Random quoting | +2 bp | $-10,648 [-14,241, -7,233] | -33.5 [-58.6, -24.8] | 0% | $69,007 | -3.00 |
| SOLUSDT | S1 baseline | -0.5 bp | $-168 [-913, 350] | -2.8 [-11.0, 21.3] | 70% | $60,811 | -5.50 |
| SOLUSDT | S2 inventory-skew | -0.5 bp | $51 [-38, 142] | 6.3 [-6.8, 19.4] | 50% | $31,175 | 20.65 |
| SOLUSDT | S3 signal-aware | -0.5 bp | $5 [-79, 82] | 0.6 [-10.6, 14.9] | 50% | $31,175 | 1.82 |
| SOLUSDT | Random quoting | -0.5 bp | $-968 [-1,587, -400] | -18.1 [-34.2, -10.2] | 30% | $67,882 | -0.70 |
| SOLUSDT | S1 baseline | +0 bp | $-183 [-934, 339] | -3.1 [-11.1, 20.4] | 50% | $60,811 | -6.00 |
| SOLUSDT | S2 inventory-skew | +0 bp | $50 [-39, 140] | 6.2 [-7.0, 19.3] | 50% | $31,175 | 20.15 |
| SOLUSDT | S3 signal-aware | +0 bp | $3 [-81, 81] | 0.5 [-10.7, 14.6] | 50% | $31,175 | 1.32 |
| SOLUSDT | Random quoting | +0 bp | $-1,658 [-2,515, -889] | -22.7 [-40.7, -15.4] | 0% | $67,882 | -1.20 |
| SOLUSDT | S1 baseline | +2 bp | $-244 [-1,025, 294] | -3.9 [-11.9, 17.8] | 50% | $60,811 | -8.00 |
| SOLUSDT | S2 inventory-skew | +2 bp | $45 [-43, 134] | 5.7 [-7.5, 19.0] | 50% | $31,175 | 18.15 |
| SOLUSDT | S3 signal-aware | +2 bp | $-2 [-88, 78] | -0.2 [-11.3, 12.8] | 40% | $31,175 | -0.68 |
| SOLUSDT | Random quoting | +2 bp | $-4,417 [-6,262, -2,814] | -28.6 [-51.1, -21.4] | 0% | $67,882 | -3.20 |

## Optimistic fills, 5 ms latency

| Asset | Strategy | Fee | Mean daily PnL [95% CI] | Sharpe (ann.) [95% CI] | Days > 0 | Max inventory | Net bp of volume |
|---|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | -0.5 bp | $34 [-598, 596] | 0.6 [-10.3, 18.0] | 70% | $69,990 | 0.10 |
| ETHUSDT | S2 inventory-skew | -0.5 bp | $-105 [-243, 17] | -9.0 [-21.7, 2.3] | 40% | $59,520 | -6.24 |
| ETHUSDT | S3 signal-aware | -0.5 bp | $-102 [-238, 19] | -8.7 [-21.2, 2.8] | 40% | $59,520 | -6.23 |
| ETHUSDT | Random quoting | -0.5 bp | $815 [505, 1,103] | 30.0 [17.4, 74.2] | 90% | $69,322 | 0.10 |
| ETHUSDT | S1 baseline | +0 bp | $-136 [-820, 464] | -2.3 [-13.6, 12.9] | 40% | $69,990 | -0.40 |
| ETHUSDT | S2 inventory-skew | +0 bp | $-114 [-257, 13] | -9.3 [-22.1, 1.8] | 40% | $59,520 | -6.74 |
| ETHUSDT | S3 signal-aware | +0 bp | $-111 [-252, 16] | -9.0 [-21.3, 2.3] | 40% | $59,520 | -6.73 |
| ETHUSDT | Random quoting | +0 bp | $-3,120 [-4,132, -2,183] | -34.8 [-57.4, -26.9] | 0% | $69,322 | -0.40 |
| ETHUSDT | S1 baseline | +2 bp | $-818 [-1,809, 51] | -9.7 [-20.6, 1.2] | 20% | $69,990 | -2.40 |
| ETHUSDT | S2 inventory-skew | +2 bp | $-148 [-315, 2] | -10.3 [-22.8, 0.2] | 40% | $59,520 | -8.74 |
| ETHUSDT | S3 signal-aware | +2 bp | $-143 [-312, 6] | -9.9 [-21.4, 0.7] | 40% | $59,520 | -8.73 |
| ETHUSDT | Random quoting | +2 bp | $-18,857 [-23,163, -14,637] | -48.7 [-86.7, -37.9] | 0% | $69,322 | -2.40 |
| SOLUSDT | S1 baseline | -0.5 bp | $-134 [-861, 465] | -2.2 [-11.8, 16.7] | 60% | $60,239 | -3.35 |
| SOLUSDT | S2 inventory-skew | -0.5 bp | $40 [-61, 133] | 4.6 [-7.7, 19.5] | 50% | $31,175 | 14.42 |
| SOLUSDT | S3 signal-aware | -0.5 bp | $-31 [-160, 81] | -2.9 [-13.6, 12.7] | 40% | $31,175 | -11.08 |
| SOLUSDT | Random quoting | -0.5 bp | $881 [480, 1,227] | 26.1 [12.0, 78.3] | 90% | $66,829 | 0.16 |
| SOLUSDT | S1 baseline | +0 bp | $-154 [-889, 448] | -2.5 [-12.0, 16.3] | 60% | $60,239 | -3.85 |
| SOLUSDT | S2 inventory-skew | +0 bp | $38 [-62, 131] | 4.4 [-7.8, 19.5] | 50% | $31,175 | 13.92 |
| SOLUSDT | S3 signal-aware | +0 bp | $-32 [-163, 81] | -3.0 [-13.7, 12.7] | 40% | $31,175 | -11.58 |
| SOLUSDT | Random quoting | +0 bp | $-1,884 [-2,800, -1,096] | -24.5 [-45.7, -17.3] | 0% | $66,829 | -0.34 |
| SOLUSDT | S1 baseline | +2 bp | $-234 [-1,010, 388] | -3.6 [-13.0, 13.8] | 60% | $60,239 | -5.85 |
| SOLUSDT | S2 inventory-skew | +2 bp | $33 [-68, 124] | 3.8 [-8.3, 19.1] | 50% | $31,175 | 11.92 |
| SOLUSDT | S3 signal-aware | +2 bp | $-38 [-172, 78] | -3.4 [-14.1, 12.3] | 40% | $31,175 | -13.58 |
| SOLUSDT | Random quoting | +2 bp | $-12,944 [-16,366, -9,809] | -44.0 [-79.2, -33.6] | 0% | $66,829 | -2.34 |

## PnL decomposition (conservative, −0.5 bp, bp of traded notional)

| Asset | Strategy | Spread capture | Adverse selection (5 s) | Inventory | Fees | Net |
|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | 2.97 | -3.87 | 0.42 | 0.50 | 0.03 |
| ETHUSDT | S2 inventory-skew | 11.06 | -13.96 | -3.98 | 0.50 | -6.38 |
| ETHUSDT | S3 signal-aware | 11.11 | -13.27 | -3.38 | 0.50 | -5.04 |
| ETHUSDT | Random quoting | 0.25 | -1.26 | 0.01 | 0.50 | -0.50 |
| SOLUSDT | S1 baseline | 8.31 | -9.86 | -4.45 | 0.50 | -5.50 |
| SOLUSDT | S2 inventory-skew | 19.91 | -12.92 | 13.16 | 0.50 | 20.65 |
| SOLUSDT | S3 signal-aware | 19.34 | -14.46 | -3.56 | 0.50 | 1.82 |
| SOLUSDT | Random quoting | 0.79 | -2.13 | 0.14 | 0.50 | -0.70 |

## Fill statistics (conservative, −0.5 bp)

| Asset | Strategy | Orders filled | Qty filled / quoted | Fills per hour | Days with fills | Traded per day | Market share | Markout 1 s | Markout 60 s |
|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | 0.502% | 0.472% | 157.5 | 10/10 | $3,385,140 | 0.038% | -0.76 | -1.13 |
| ETHUSDT | S2 inventory-skew | 0.017% | 0.016% | 5.2 | 8/10 | $168,523 | 0.002% | 1.02 | -3.48 |
| ETHUSDT | S3 signal-aware | 0.003% | 0.003% | 4.9 | 8/10 | $166,430 | 0.002% | 1.28 | -3.36 |
| ETHUSDT | Random quoting | 6.759% | 4.569% | 4,340.1 | 10/10 | $35,515,661 | 0.488% | -0.90 | -1.06 |
| SOLUSDT | S1 baseline | 0.066% | 0.060% | 23.1 | 10/10 | $305,479 | 0.015% | -0.59 | -1.87 |
| SOLUSDT | S2 inventory-skew | 0.004% | 0.004% | 1.0 | 7/10 | $24,656 | 0.001% | 6.19 | 9.40 |
| SOLUSDT | S3 signal-aware | 0.001% | 0.001% | 1.1 | 7/10 | $24,925 | 0.001% | 5.76 | 8.98 |
| SOLUSDT | Random quoting | 3.916% | 2.290% | 1,288.9 | 10/10 | $13,794,188 | 0.783% | -1.26 | -1.33 |

## Latency sensitivity (conservative, −0.5 bp)

| Asset | Strategy | 5 ms mean daily PnL | 50 ms mean daily PnL |
|---|---|---|---|
| ETHUSDT | S1 baseline | $9 | $-127 |
| ETHUSDT | S2 inventory-skew | $-107 | $-84 |
| ETHUSDT | S3 signal-aware | $-84 | $-105 |
| SOLUSDT | S1 baseline | $-168 | $-234 |
| SOLUSDT | S2 inventory-skew | $51 | $32 |
| SOLUSDT | S3 signal-aware | $5 | $-32 |