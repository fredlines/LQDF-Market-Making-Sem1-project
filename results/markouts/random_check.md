# Step 7: random-quoting sanity check

Random quoting: δ ~ U(0, 8) bp and skew ~ U(−5, 5) bp, redrawn every 10 s; 5 seeds × 36 tune days.
Mean daily net PnL with 95% bootstrap CI (resampling days; seeds averaged within each day).

| Asset | Fill rule | Fee | Mean daily net PnL | 95% CI | Loses money? |
|---|---|---|---|---|---|
| ETHUSDT | conservative | -0.5 bp | $-3,734 | $-4,901 to $-2,830 | yes |
| ETHUSDT | conservative | +0 bp | $-8,434 | $-10,253 to $-6,831 | yes |
| ETHUSDT | conservative | +2 bp | $-27,232 | $-32,334 to $-22,394 | yes |
| ETHUSDT | optimistic | -0.5 bp | $-1,766 | $-2,921 to $-798 | yes |
| ETHUSDT | optimistic | +0 bp | $-7,840 | $-9,597 to $-6,272 | yes |
| ETHUSDT | optimistic | +2 bp | $-32,135 | $-36,769 to $-27,695 | yes |
| SOLUSDT | conservative | -0.5 bp | $-6,447 | $-8,216 to $-4,769 | yes |
| SOLUSDT | conservative | +0 bp | $-9,711 | $-12,422 to $-7,239 | yes |
| SOLUSDT | conservative | +2 bp | $-22,767 | $-29,671 to $-16,893 | yes |
| SOLUSDT | optimistic | -0.5 bp | $-5,217 | $-7,192 to $-3,454 | yes |
| SOLUSDT | optimistic | +0 bp | $-9,599 | $-12,319 to $-7,130 | yes |
| SOLUSDT | optimistic | +2 bp | $-27,128 | $-33,973 to $-21,158 | yes |