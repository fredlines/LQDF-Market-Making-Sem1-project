# Step 14: Would a professional firm's advantages make it profitable? (diagnostic)

Scripts: `scripts/14a_fast_grid.py` (10 ms top-of-book grid), `scripts/14b_tiers.py` (the tier ladder), `scripts/14c_fade_lag.py` (delayed-signal check). Code: `src/mm/sim_fast.py`. Tables: `results/pro/` (`runs.csv`, `choice.csv`, `summary.md`, `fade_lag.md`).

**Status: diagnostic, not a new out-of-sample claim.** The test and trial data were seen before this step was designed. Settings were still chosen on tune days only. The frozen simulator and the step 10/13 results are untouched: on the same inputs, the new simulator reproduces the frozen one exactly (same PnL to the cent, same fill counts).

## Set-up

All tiers quote **at the best price** (δ = 0), with inventory skew k, $10k clips, a ±$50k limit and the −0.5 bp rebate.

| Tier | Queue position | Order latency | Decisions | Quote fading |
|---|---|---|---|---|
| T1 Retail | Back (conservative rule) | 5 ms | every 100 ms | No |
| T2 + Front of queue | **Front** (optimistic rule) | 5 ms | every 100 ms | No |
| T3 + Speed | Front | **1 ms** | **every 10 ms** | No |
| T4 + Quote fading | Front | 1 ms | every 10 ms | **Yes** |
| T5 Fading without queue priority | Back | 1 ms | every 10 ms | Yes |

- **Quote fading:** when the best-level imbalance is below −θ, sellers are pressing, so the bid is pulled; above +θ, the ask is pulled.
- **Tuning:** k ∈ {0, 1, 2, 5, 10} and θ ∈ {0.1, 0.2, 0.4, 0.6, 0.8}, chosen per tier and asset by Sharpe on the sampled tune days.
- **Sample:** every third tune day (12), every third test day (11), all 10 trial days.

## Results: mean daily net PnL on the sampled days [95% CI]

| Asset | Tier | Tune 2021–23 | Test 2024–26 | Trial Oct 2026 | Test: adverse selection (bp) | Test: share of market volume |
|---|---|---|---|---|---|---|
| ETH | T1 Retail | −$15.0k [−24.8, −7.6] | −$10.8k [−14.1, −7.6] | −$6.9k | −1.22 | 2.3% |
| ETH | T2 + Front | −$6.7k [−16.6, +1.1] | **+$7.0k** [+3.3, +10.8] | +$9.1k | −0.47 | 7.2% |
| ETH | T3 + Speed | −$5.9k [−17.0, +2.0] | +$9.5k [+5.7, +13.9] | +$10.6k | −0.45 | 8.1% |
| ETH | T4 + Fading | +$1.4k [−7.8, +8.4] | **+$20.3k** [+15.4, +25.6] | +$17.4k | −0.10 | 5.7% |
| ETH | T5 Fading, back of queue | −$5.3k [−10.8, −1.7] | −$2.6k [−3.5, −1.6] | −$1.5k | −1.24 | 0.6% |
| SOL | T1 Retail | −$25.6k [−38.5, −14.7] | −$19.7k [−28.8, −12.0] | −$5.3k | −1.53 | 9.5% |
| SOL | T2 + Front | −$16.9k [−27.3, −7.2] | −$3.7k [−12.2, +4.0] | +$5.1k | −0.97 | 15.8% |
| SOL | T3 + Speed | −$18.8k [−29.8, −8.7] | −$3.5k [−12.6, +4.7] | +$5.6k | −0.98 | 17.2% |
| SOL | T4 + Fading | −$7.3k [−14.2, −1.2] | +$3.3k [−1.6, +7.7] | +$6.2k | −0.71 | 7.2% |
| SOL | T5 Fading, back of queue | −$14.2k [−23.2, −7.2] | −$7.0k [−11.1, −3.4] | −$1.3k | −1.57 | 3.5% |

![Tier ladder](figures/14_tier_ladder.png)

![Tier decomposition](figures/14_tier_decomposition.png)

**Chosen settings.** T4 uses θ = 0.1 for both assets (k = 0 for ETH, k = 10 for SOL). That's the most aggressive θ in the grid, so a still lower threshold might do even better. At θ = 0.1 the strategy pulls one side most of the time, quoting on average only about one side (0.8–1.1 sides). In effect it sits only on the side the order book favours.

**Fading survives a delayed view of the book** (`fade_lag.md`). ETH test profit is +$20.3k a day with no delay, +$19.5k with 10 ms and +$17.0k with 50 ms. So instant reaction to the book is not what drives the result.

## What this shows

1. **Queue position is the single biggest advantage.**
   - On ETH test days, moving from the back to the front of the queue turns −$10.8k a day into +$7.0k. Adverse selection drops from −1.22 to −0.47 bp.
   - At the front you collect the many small trades that touch the price and bounce. At the back you are filled only when the whole level is swept.
   - Its value grows as markets deepen. On the thinner 2021–23 markets the front of the queue was still a loss for both assets. On the deeper 2024–26 ETH book (about twice the depth) it is clearly profitable.
2. **Speed adds little on its own.** Going from 5 ms latency and 100 ms decisions to 1 ms and 10 ms is worth +$2.5k a day on ETH test days and nothing on SOL.
3. **Quote fading is the second big advantage, but only with queue priority.**
   - With front-of-queue priority, fading brings ETH's adverse selection close to zero (−0.10 bp test, +0.01 bp trial) and roughly triples profit.
   - Without priority (T5), the same fading still loses on every sampled test day. It cuts the loss from about −$10.8k to −$2.6k a day on ETH, but it doesn't make money.
   - Fading tells you *when* to leave. Queue priority decides *which* fills you get while you're there.
4. **The order-book signal does matter, used the right way.** In steps 8–10, the signal shifted quotes placed 12 bp away and did nothing. Here the same information, used to *pull* a quote at the best price, is worth more than $10k a day on ETH. The study's earlier conclusion that "the signal is too small" holds for the way S3 used it, not for the signal itself.
5. **This is consistent with the main study.** A trader without queue priority loses money at the best price in every period and every variant (T1, T5). That's the retail position the main study modelled.

## Why these profits are an upper bound

- **The optimistic rule puts us first in every queue we join, instantly.** That's impossible. In a time-priority market, the front of a deep queue belongs to whoever arrived first, and the firms there pay heavily (co-location, fast hardware) to keep resting orders at the best price continuously. The step-1 → step-2 jump is the *value* of queue priority, not something a new entrant can capture.
- **No competition.** Every tier assumes no other trader fades or reacts to our orders. Real firms fade on the same imbalance signal, so the benign flow is shared or competed away. Our implied market share (5–8% of ETH volume for one $10k-quote strategy) is implausible.
- **No market impact or queue dynamics.** Pulling and re-placing orders thousands of times an hour would in reality lose priority and change the book.
- **Tuning edge:** θ = 0.1 sits at the edge of the grid, and the sample covers only 33 days.

## Conclusion

In this simulation, **the edge in market making at the best price belongs to whoever holds queue priority, and fading turns that priority into a strong profit.** Without queue priority, the same strategy loses money in every period and every variant. A retail participant can't buy speed or a smarter signal and close the gap; the gap is the queue itself. That explains why the strategies in the main study, which never had priority, couldn't make money: the profitable part of the order flow is taken by whoever is already at the front of the queue.
