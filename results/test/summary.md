# Results on `test/` (frozen parameters)

## Conservative fills, 5 ms latency

| Asset | Strategy | Fee | Mean daily PnL [95% CI] | Sharpe (ann.) [95% CI] | Days > 0 | Max inventory | Net bp of volume |
|---|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | -0.5 bp | $-857 [-1,384, -371] | -10.7 [-16.6, -5.4] | 27% | $69,671 | -0.89 |
| ETHUSDT | S2 inventory-skew | -0.5 bp | $-33 [-194, 138] | -1.3 [-8.8, 5.1] | 42% | $59,944 | -0.68 |
| ETHUSDT | S3 signal-aware | -0.5 bp | $-32 [-184, 128] | -1.3 [-8.7, 5.0] | 42% | $59,944 | -0.65 |
| ETHUSDT | Random quoting | -0.5 bp | $-3,907 [-4,881, -3,078] | -27.3 [-38.9, -22.3] | 0% | $70,027 | -0.59 |
| ETHUSDT | S1 baseline | +0 bp | $-1,338 [-1,999, -745] | -13.5 [-19.1, -9.0] | 18% | $69,671 | -1.39 |
| ETHUSDT | S2 inventory-skew | +0 bp | $-58 [-216, 107] | -2.3 [-9.6, 4.1] | 36% | $59,944 | -1.18 |
| ETHUSDT | S3 signal-aware | +0 bp | $-57 [-206, 99] | -2.4 [-9.7, 4.0] | 39% | $59,944 | -1.15 |
| ETHUSDT | Random quoting | +0 bp | $-7,206 [-8,671, -5,891] | -32.5 [-45.2, -26.8] | 0% | $70,027 | -1.09 |
| ETHUSDT | S1 baseline | +2 bp | $-3,263 [-4,658, -2,112] | -16.1 [-22.6, -12.9] | 9% | $69,671 | -3.39 |
| ETHUSDT | S2 inventory-skew | +2 bp | $-156 [-309, -5] | -6.5 [-13.2, -0.2] | 33% | $59,944 | -3.18 |
| ETHUSDT | S3 signal-aware | +2 bp | $-155 [-301, -13] | -6.9 [-13.6, -0.7] | 36% | $59,944 | -3.15 |
| ETHUSDT | Random quoting | +2 bp | $-20,401 [-24,006, -17,090] | -37.4 [-50.5, -31.0] | 0% | $70,027 | -3.09 |
| SOLUSDT | S1 baseline | -0.5 bp | $104 [-572, 791] | 1.0 [-5.8, 7.9] | 64% | $69,601 | 0.78 |
| SOLUSDT | S2 inventory-skew | -0.5 bp | $123 [-57, 314] | 4.2 [-2.3, 9.9] | 55% | $59,145 | 7.93 |
| SOLUSDT | S3 signal-aware | -0.5 bp | $125 [-66, 330] | 4.0 [-2.6, 9.6] | 55% | $57,420 | 7.78 |
| SOLUSDT | Random quoting | -0.5 bp | $-4,134 [-5,469, -3,002] | -21.1 [-30.7, -17.3] | 0% | $69,983 | -0.79 |
| SOLUSDT | S1 baseline | +0 bp | $37 [-637, 717] | 0.4 [-6.4, 7.2] | 58% | $69,601 | 0.28 |
| SOLUSDT | S2 inventory-skew | +0 bp | $115 [-63, 304] | 3.9 [-2.6, 9.7] | 55% | $59,145 | 7.43 |
| SOLUSDT | S3 signal-aware | +0 bp | $117 [-73, 319] | 3.7 [-2.8, 9.5] | 55% | $57,420 | 7.28 |
| SOLUSDT | Random quoting | +0 bp | $-6,759 [-8,757, -5,020] | -22.7 [-31.9, -18.8] | 0% | $69,983 | -1.29 |
| SOLUSDT | S1 baseline | +2 bp | $-231 [-903, 438] | -2.2 [-8.9, 4.5] | 58% | $69,601 | -1.72 |
| SOLUSDT | S2 inventory-skew | +2 bp | $84 [-90, 264] | 3.0 [-3.7, 9.0] | 52% | $59,145 | 5.43 |
| SOLUSDT | S3 signal-aware | +2 bp | $85 [-101, 281] | 2.8 [-3.9, 8.8] | 55% | $57,420 | 5.28 |
| SOLUSDT | Random quoting | +2 bp | $-17,257 [-22,020, -12,968] | -24.0 [-32.4, -20.0] | 0% | $69,983 | -3.29 |

## Optimistic fills, 5 ms latency

| Asset | Strategy | Fee | Mean daily PnL [95% CI] | Sharpe (ann.) [95% CI] | Days > 0 | Max inventory | Net bp of volume |
|---|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | -0.5 bp | $-816 [-1,347, -330] | -10.2 [-16.0, -4.8] | 27% | $69,940 | -0.84 |
| ETHUSDT | S2 inventory-skew | -0.5 bp | $-26 [-189, 148] | -1.0 [-8.7, 5.2] | 36% | $59,944 | -0.53 |
| ETHUSDT | S3 signal-aware | -0.5 bp | $-31 [-185, 134] | -1.3 [-8.9, 5.0] | 42% | $59,944 | -0.64 |
| ETHUSDT | Random quoting | -0.5 bp | $-701 [-1,406, -113] | -7.0 [-11.6, -1.7] | 48% | $70,018 | -0.06 |
| ETHUSDT | S1 baseline | +0 bp | $-1,301 [-1,961, -708] | -13.1 [-18.8, -8.6] | 24% | $69,940 | -1.34 |
| ETHUSDT | S2 inventory-skew | +0 bp | $-51 [-211, 118] | -2.0 [-9.6, 4.4] | 36% | $59,944 | -1.03 |
| ETHUSDT | S3 signal-aware | +0 bp | $-56 [-208, 104] | -2.3 [-9.8, 4.1] | 39% | $59,944 | -1.14 |
| ETHUSDT | Random quoting | +0 bp | $-6,179 [-7,326, -5,175] | -36.2 [-51.4, -29.7] | 0% | $70,018 | -0.56 |
| ETHUSDT | S1 baseline | +2 bp | $-3,241 [-4,635, -2,086] | -16.0 [-22.4, -12.8] | 9% | $69,940 | -3.34 |
| ETHUSDT | S2 inventory-skew | +2 bp | $-149 [-302, 2] | -6.2 [-13.1, 0.1] | 33% | $59,944 | -3.03 |
| ETHUSDT | S3 signal-aware | +2 bp | $-154 [-301, -11] | -6.8 [-13.5, -0.5] | 36% | $59,944 | -3.14 |
| ETHUSDT | Random quoting | +2 bp | $-28,092 [-31,371, -24,986] | -55.8 [-75.4, -46.1] | 0% | $70,018 | -2.56 |
| SOLUSDT | S1 baseline | -0.5 bp | $108 [-563, 787] | 1.0 [-5.5, 8.0] | 61% | $69,134 | 0.74 |
| SOLUSDT | S2 inventory-skew | -0.5 bp | $110 [-62, 297] | 3.8 [-2.7, 9.6] | 48% | $59,145 | 6.80 |
| SOLUSDT | S3 signal-aware | -0.5 bp | $148 [-39, 355] | 4.7 [-1.6, 10.2] | 55% | $57,420 | 8.86 |
| SOLUSDT | Random quoting | -0.5 bp | $-2,132 [-3,590, -855] | -9.9 [-14.8, -5.4] | 42% | $70,012 | -0.22 |
| SOLUSDT | S1 baseline | +0 bp | $35 [-634, 707] | 0.3 [-6.2, 7.3] | 58% | $69,134 | 0.24 |
| SOLUSDT | S2 inventory-skew | +0 bp | $102 [-69, 286] | 3.6 [-2.9, 9.4] | 48% | $59,145 | 6.30 |
| SOLUSDT | S3 signal-aware | +0 bp | $140 [-46, 344] | 4.5 [-1.9, 10.1] | 55% | $57,420 | 8.36 |
| SOLUSDT | Random quoting | +0 bp | $-6,912 [-8,887, -5,156] | -23.4 [-32.2, -19.1] | 0% | $70,012 | -0.72 |
| SOLUSDT | S1 baseline | +2 bp | $-254 [-919, 414] | -2.5 [-9.1, 4.4] | 52% | $69,134 | -1.76 |
| SOLUSDT | S2 inventory-skew | +2 bp | $70 [-98, 246] | 2.5 [-4.2, 8.6] | 48% | $59,145 | 4.30 |
| SOLUSDT | S3 signal-aware | +2 bp | $106 [-76, 302] | 3.6 [-3.1, 9.4] | 55% | $57,420 | 6.36 |
| SOLUSDT | Random quoting | +2 bp | $-26,033 [-30,279, -22,047] | -39.8 [-55.1, -32.5] | 0% | $70,012 | -2.72 |

## PnL decomposition (conservative, −0.5 bp, bp of traded notional)

| Asset | Strategy | Spread capture | Adverse selection (5 s) | Inventory | Fees | Net |
|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | 2.98 | -4.02 | -0.35 | 0.50 | -0.89 |
| ETHUSDT | S2 inventory-skew | 10.99 | -10.93 | -1.23 | 0.50 | -0.68 |
| ETHUSDT | S3 signal-aware | 10.99 | -11.00 | -1.14 | 0.50 | -0.65 |
| ETHUSDT | Random quoting | 0.33 | -1.41 | -0.02 | 0.50 | -0.59 |
| SOLUSDT | S1 baseline | 8.08 | -8.56 | 0.76 | 0.50 | 0.78 |
| SOLUSDT | S2 inventory-skew | 19.29 | -17.87 | 6.01 | 0.50 | 7.93 |
| SOLUSDT | S3 signal-aware | 19.11 | -17.43 | 5.60 | 0.50 | 7.78 |
| SOLUSDT | Random quoting | 0.67 | -1.99 | 0.03 | 0.50 | -0.79 |

## Fill statistics (conservative, −0.5 bp)

| Asset | Strategy | Orders filled | Qty filled / quoted | Fills per hour | Days with fills | Traded per day | Market share | Markout 1 s | Markout 60 s |
|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | S1 baseline | 0.651% | 0.601% | 512.5 | 33/33 | $9,626,990 | 0.086% | -0.88 | -0.98 |
| ETHUSDT | S2 inventory-skew | 0.026% | 0.025% | 15.2 | 32/33 | $490,241 | 0.004% | 1.00 | 1.15 |
| ETHUSDT | S3 signal-aware | 0.006% | 0.006% | 14.8 | 32/33 | $491,037 | 0.004% | 0.85 | 0.80 |
| ETHUSDT | Random quoting | 7.628% | 4.535% | 7,231.8 | 33/33 | $65,978,291 | 0.710% | -1.00 | -1.08 |
| SOLUSDT | S1 baseline | 0.079% | 0.074% | 47.7 | 33/33 | $1,340,409 | 0.043% | -0.28 | -0.74 |
| SOLUSDT | S2 inventory-skew | 0.008% | 0.008% | 5.6 | 30/33 | $155,301 | 0.005% | 1.93 | 1.93 |
| SOLUSDT | S3 signal-aware | 0.003% | 0.003% | 5.6 | 30/33 | $160,983 | 0.005% | 2.18 | 2.27 |
| SOLUSDT | Random quoting | 5.595% | 3.053% | 3,066.7 | 33/33 | $52,492,563 | 1.810% | -1.26 | -1.28 |

## Latency sensitivity (conservative, −0.5 bp)

| Asset | Strategy | 5 ms mean daily PnL | 50 ms mean daily PnL |
|---|---|---|---|
| ETHUSDT | S1 baseline | $-857 | $-1,138 |
| ETHUSDT | S2 inventory-skew | $-33 | $-61 |
| ETHUSDT | S3 signal-aware | $-32 | $-90 |
| SOLUSDT | S1 baseline | $104 | $-27 |
| SOLUSDT | S2 inventory-skew | $123 | $176 |
| SOLUSDT | S3 signal-aware | $125 | $189 |