# Step 16: Robustness of the queue-priority and fading results, plus cost checks

Script: `scripts/16_robustness.py`. Tables: `results/robust/` (`queue.csv`, `delay.csv`, `summary.md`). Figures: `reports/figures/16_*.png`. Diagnostic only: the test data had already been seen.

**Set-up.** A separate strategy quotes at the best price with 1 ms latency and a decision every 10 ms, on the 11 sampled test days. It uses the skew and fade settings chosen on tune days in step 14.

## A. Queue position

How much of the size already displayed at our price is ahead of us when we join: 0% is the front, 100% the back. All figures are ETH, net profit in bp of volume traded.

| Queue ahead | No fading | With fading | No fading, before rebate | With fading, before rebate |
|---|---|---|---|---|
| 0% (front) | +0.14 | **+0.43** | −0.36 | −0.07 |
| 10% | −0.19 | −0.00 | −0.69 | −0.50 |
| 25% | −0.33 | −0.25 | −0.83 | −0.75 |
| 50% | −0.42 | −0.46 | −0.92 | −0.96 |
| 100% (back) | −0.49 | −0.64 | −0.99 | −1.14 |

- **The edge exists only at the very front.** With 10% of the queue ahead, profit drops to break-even even with fading.
- **Before the 0.5 bp rebate, every case loses,** even front + fading (−0.07 bp).
- **SOL is weaker.** It loses at every queue position without fading. With fading, only the very front is positive (+0.17 bp), and its interval includes zero.

## B. Delay

The whole decision (quote prices, queue and fade signal) uses a book that is 0, 10, 50, 100 or 250 ms old. Front of queue, with fading.

| Delay | ETH net bp | Before rebate |
|---|---|---|
| 0 ms | +0.43 | −0.07 |
| 10 ms | +0.40 | −0.10 |
| 50 ms | +0.29 | −0.21 |
| 100 ms | +0.19 | −0.31 |
| 250 ms | +0.01 | −0.49 |

Fading survives seeing the book 50–100 ms late, but it's gone by 250 ms. SOL turns negative by 100 ms.

## C. Funding and forced-exit costs (S1–S3, test days)

- **Closing out each day's position** with a taker order (5 bp plus half the spread) costs $5–19 a day.
- **Funding** at the standard 0.01% per 8 hours on the average position costs $3–11 a day.
- **Combined:** $8–28 a day. No conclusion changes.
- **Upper bound for any strategy:** about $70k of position × 3 bp ≈ $21 a day of funding.

## Conclusion

The profitable cases in step 14 rest on two things a newcomer doesn't have:

1. being literally first in line at the price;
2. the 0.5 bp maker rebate.

Remove either and quoting at the best price loses money.
