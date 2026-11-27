# Step 7: Markouts, PnL decomposition, and the random-quoting check

Script: `scripts/07_markouts.py`. Tables: `results/markouts/runs.csv` (every run), `summary.csv`, `random_check.md`. Tune days only; S1 at six quote distances and random quoting with 5 seeds, under both fill rules and all three fees.

## Markouts: what happens to the price after we're filled

The markout is `side × (mid(t + h) − fill price) ÷ fill price`, in bp. Positive is good for us.

![Markout curves](figures/07_markout_curves.png)

| | δ = 0 | δ = 1 | δ = 2 | δ = 3 | δ = 5 | Random |
|---|---|---|---|---|---|---|
| ETH, 100 ms | −0.52 | −0.13 | +0.39 | +0.95 | +2.22 | −0.30 |
| ETH, 1 s | −0.97 | −0.78 | −0.57 | −0.42 | −0.14 | −0.90 |
| ETH, 60 s | −0.99 | −0.76 | −0.54 | −0.43 | −0.43 | −0.96 |
| SOL, 100 ms | −0.97 | −0.60 | −0.20 | +0.13 | +0.78 | −0.67 |
| SOL, 1 s | −1.93 | −1.91 | −2.06 | −2.32 | −2.84 | −2.29 |
| SOL, 60 s | −2.08 | −2.18 | −2.62 | −3.16 | −4.28 | −2.87 |

**Reading:** at 100 ms a wide quote looks good: we bought δ below the mid. By one second most of that advantage is gone, because we were filled *because* the price was moving through us. Almost all of the adverse move happens in the first second, then the curves go flat. That supports measuring adverse selection at 5 s (protocol) as a fair split between "the spread we earned" and "what the market took back".

The two assets behave differently:
- **ETH:** wider quotes get less adverse selection per fill, so going wider helps.
- **SOL:** wider quotes get *more* adverse selection per fill (−2.1 → −4.3 bp at 60 s). In SOL, a fill at 5 bp out happens only during a strong one-way move, and that move keeps going.

## PnL decomposition: where the money comes from and goes

Conservative fills, −0.5 bp rebate; all values in bp of traded notional.

![PnL decomposition](figures/07_pnl_decomposition.png)

| | Spread capture | Adverse selection (5 s) | Inventory | Rebate | **Net** | Net per day |
|---|---|---|---|---|---|---|
| ETH δ = 0 | +0.02 | −0.99 | +0.01 | +0.50 | **−0.46** | −$28.7k |
| ETH δ = 1 | +1.01 | −1.76 | +0.04 | +0.50 | **−0.20** | −$3.9k |
| ETH δ = 2 | +2.00 | −2.55 | +0.12 | +0.50 | **+0.06** | +$0.4k |
| ETH δ = 3 | +2.99 | −3.39 | +0.23 | +0.50 | **+0.33** | +$0.8k |
| ETH δ = 5 | +4.98 | −5.10 | +0.28 | +0.50 | **+0.66** | +$0.4k |
| SOL δ = 0 | +0.21 | −1.76 | −0.02 | +0.50 | **−1.06** | −$30.9k |
| SOL δ = 2 | +2.19 | −3.42 | +0.16 | +0.50 | **−0.57** | −$3.9k |
| SOL δ = 5 | +5.17 | −6.29 | +0.66 | +0.50 | **+0.04** | +$0.1k |
| Random, ETH | +0.45 | −1.37 | +0.02 | +0.50 | **−0.40** | −$3.7k |
| Random, SOL | +1.09 | −2.66 | +0.09 | +0.50 | **−0.99** | −$6.4k |

**The central finding:** at every quote distance, adverse selection is roughly as large as the spread captured. It's slightly larger close in, and slightly smaller far out. Net profit comes from the thin gap between them plus the rebate:

- **ETH turns profitable from δ ≈ 2 bp,** but only because of the rebate. At 0 bp fee, ETH δ = 3 would make −0.17 bp; at the 2 bp retail fee, −2.17 bp.
- **SOL barely breaks even even at δ = 5.** Its adverse selection grows faster than its spread capture.
- **Inventory PnL is small and positive.** Holding a position past 5 s earns a little, consistent with the small reversal seen in the 30 s signal (step 5).

## Random-quoting check: passed

| Asset | Fill rule | −0.5 bp | 0 bp | 2 bp |
|---|---|---|---|---|
| ETH | Conservative | −$3.7k [−4.9k, −2.8k] | −$8.4k [−10.3k, −6.8k] | −$27.2k [−32.3k, −22.4k] |
| ETH | Optimistic | −$1.8k [−2.9k, −0.8k] | −$7.8k [−9.6k, −6.3k] | −$32.1k [−36.8k, −27.7k] |
| SOL | Conservative | −$6.4k [−8.2k, −4.8k] | −$9.7k [−12.4k, −7.2k] | −$22.8k [−29.7k, −16.9k] |
| SOL | Optimistic | −$5.2k [−7.2k, −3.5k] | −$9.6k [−12.3k, −7.1k] | −$27.1k [−34.0k, −21.2k] |

Values are mean daily net PnL with 95% bootstrap CIs, from 36 tune days × 5 seeds.

Random quoting loses money in **all 12 settings**, every one statistically significant, even under optimistic fills with the rebate. The simulator doesn't hand out free profits. Any strategy that makes money has to earn it by quoting better than random. Random quoting loses less than S1 at δ = 0–1 bp only because it spends most of its time quoting wider and trades less.
