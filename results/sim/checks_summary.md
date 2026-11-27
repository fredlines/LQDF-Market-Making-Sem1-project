# Step 6: simulator checks

Days: 12 tune days (every 3rd) × 2 assets × 5 quote distances (S1 baseline).

1. Conservative fills ≤ optimistic in every run, inventory limit off: **True** (with the limit on: 119/120 runs, because the limit makes the two fill paths diverge)
2. Fee linearity, max error: **$4.86e-08**
3. Independent accounting from fills, max error: **$3.42e-08**
4. Fills at δ = 100 bp, total across all days: **216**. These come from genuine price spikes of more than 1% within seconds (checked by hand on SOLUSDT 2023-10-01).

5–6. By quote distance (means across the check days); adverse selection in bp of traded notional:

| Asset | δ (bp) | Market share | Trade-through share | Adv. sel. 0 ms | 5 ms | 50 ms | Net, conservative, −0.5 bp | Net, optimistic, −0.5 bp | Net, conservative, 2 bp |
|---|---|---|---|---|---|---|---|---|---|
| ETHUSDT | 0 | 10.5% | 61% | -0.98 | -0.98 | -0.99 | $-24,107 | $-11,495 | $-151,319 |
| ETHUSDT | 1 | 3.2% | 86% | -1.86 | -1.85 | -1.83 | $-4,051 | $-3,849 | $-44,846 |
| ETHUSDT | 2 | 1.1% | 79% | -2.71 | -2.70 | -2.60 | $-383 | $-364 | $-14,825 |
| ETHUSDT | 5 | 0.1% | 74% | -5.23 | -5.23 | -4.89 | $-300 | $-294 | $-1,845 |
| SOLUSDT | 0 | 35.2% | 77% | -2.53 | -2.53 | -2.53 | $-26,215 | $-22,839 | $-86,956 |
| SOLUSDT | 1 | 19.6% | 86% | -3.24 | -3.24 | -3.19 | $-11,862 | $-8,957 | $-43,549 |
| SOLUSDT | 2 | 11.2% | 87% | -4.48 | -4.45 | -4.31 | $-3,624 | $-1,939 | $-17,013 |
| SOLUSDT | 5 | 4.0% | 73% | -7.37 | -7.42 | -6.96 | $-568 | $384 | $-3,172 |