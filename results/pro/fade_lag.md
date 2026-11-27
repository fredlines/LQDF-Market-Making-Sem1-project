# Step 14c: quote fading with a delayed view of the book

T4 settings (front of queue, 1 ms latency, 10 ms decisions); imbalance seen 0 / 10 / 50 ms late.

| Asset | Period | Delay | Mean $/day [95% CI] | Sharpe | Adverse selection (bp) |
|---|---|---|---|---|---|
| ETHUSDT | test | 0 ms | $20,341 [15,402, 25,641] | 42.8 | -0.10 |
| ETHUSDT | test | 10 ms | $19,510 [14,717, 24,692] | 42.0 | -0.13 |
| ETHUSDT | test | 50 ms | $17,025 [12,335, 22,160] | 37.1 | -0.19 |
| ETHUSDT | trial_final | 0 ms | $17,360 [12,547, 22,226] | 39.8 | 0.01 |
| ETHUSDT | trial_final | 10 ms | $16,716 [12,173, 21,325] | 40.6 | -0.02 |
| ETHUSDT | trial_final | 50 ms | $15,365 [11,349, 19,400] | 42.5 | -0.08 |
| ETHUSDT | tune | 0 ms | $1,393 [-7,786, 8,375] | 1.8 | -0.52 |
| ETHUSDT | tune | 10 ms | $524 [-8,955, 7,805] | 0.6 | -0.54 |
| ETHUSDT | tune | 50 ms | $-1,354 [-11,522, 6,511] | -1.5 | -0.58 |
| SOLUSDT | test | 0 ms | $3,301 [-1,607, 7,744] | 7.6 | -0.71 |
| SOLUSDT | test | 10 ms | $3,014 [-1,975, 7,525] | 6.8 | -0.73 |
| SOLUSDT | test | 50 ms | $2,254 [-2,807, 6,850] | 5.0 | -0.78 |
| SOLUSDT | trial_final | 0 ms | $6,219 [4,725, 7,811] | 44.8 | -0.33 |
| SOLUSDT | trial_final | 10 ms | $6,047 [4,636, 7,553] | 46.0 | -0.37 |
| SOLUSDT | trial_final | 50 ms | $5,810 [4,513, 7,169] | 48.5 | -0.42 |
| SOLUSDT | tune | 0 ms | $-7,316 [-14,223, -1,206] | -11.6 | -1.60 |
| SOLUSDT | tune | 10 ms | $-7,565 [-14,477, -1,450] | -11.9 | -1.61 |
| SOLUSDT | tune | 50 ms | $-8,029 [-14,826, -1,894] | -12.8 | -1.66 |