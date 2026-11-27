# Step 6: Fill simulator

Code: `src/mm/sim.py` (numba event loop), `src/mm/strategies.py`, `src/mm/runner.py`. Checks: `scripts/06_sim_checks.py` → `results/sim/checks.csv`, `checks_by_delta.csv`, `checks_summary.md`.

## How it works

- **Clock:** a decision every 100 ms, using the rebuilt book as of that moment. New quotes go live 5 ms later; until then the previous quotes stay live and can still be filled.
- **Orders:** one post-only order per side, worth $10k at the mid. An unchanged price keeps its place in the queue; a changed price is a cancel and replace, joining the back of the queue.
- **Fills come from the real trade tape.** Each recorded trade is checked against our hypothetical resting orders:

| Rule | A taker sell at our bid price `P` | A taker sell below `P` |
|---|---|---|
| **Conservative** (headline) | First uses up the displayed queue ahead of us when we joined (cancellations ahead are ignored); only the remainder fills us | Fills us up to the trade size, because it went through our level |
| **Optimistic** | Fills us up to the trade size (we're treated as first in the queue) | Same |

Asks are mirrored.

- **Inventory:** ±$50k limit. At the limit, the side that would add inventory stops quoting. One clip can still overshoot the limit between decisions, so the observed maximum is about $70k.
- **Accounting:** cash plus inventory marked to the mid, minus fees. A rebate is a negative fee.
- **Speed:** about 0.06 s per asset-day for one strategy, so the 272-setting tuning grid over 72 asset-days takes about 10 minutes.

## Checks

12 tune days (every third) × 2 assets, S1 at δ = 0, 1, 2, 5 and 100 bp:

| # | Check | Result |
|---|---|---|
| 1 | Conservative fills ≤ optimistic fills | **Passes in every run** with the inventory limit off. With the limit on, 119/120: the two rules then follow different inventory paths, so one isn't a strict subset of the other. |
| 2 | Changing the fee changes net PnL by exactly fee × traded value | Max error **$5 × 10⁻⁸** |
| 3 | Recounting PnL from the fill list alone gives the simulator's PnL | Max error **$3 × 10⁻⁸** |
| 4 | Quotes 100 bp away essentially never fill | 216 fills, all during genuine spikes of more than 1% within seconds. Checked by hand on SOLUSDT 2023-10-01, which traded across 22.90–23.85 in four seconds. |
| 5 | Latency 0 / 5 / 50 ms | Adverse selection barely changes (ETH δ = 1: −1.86 / −1.85 / −1.83 bp). With 100 ms decisions, a 5–50 ms delay is a small fraction of each quote's life. |
| 6 | Trade-throughs and market share | Below |

| Asset | δ | Share of market volume | Fills that are trade-throughs | Net/day, conservative, −0.5 bp | Net/day, optimistic, −0.5 bp |
|---|---|---|---|---|---|
| ETH | 0 bp | 10.5% | 61% | −$24.1k | −$11.5k |
| ETH | 1 bp | 3.2% | 86% | −$4.1k | −$3.8k |
| ETH | 2 bp | 1.1% | 79% | −$0.4k | −$0.4k |
| ETH | 5 bp | 0.1% | 74% | −$0.3k | −$0.3k |
| SOL | 0 bp | 35.2% | 77% | −$26.2k | −$22.8k |
| SOL | 1 bp | 19.6% | 86% | −$11.9k | −$9.0k |
| SOL | 2 bp | 11.2% | 87% | −$3.6k | −$1.9k |
| SOL | 5 bp | 4.0% | 73% | −$0.6k | +$0.4k |

## What this means

- **The fill rule matters only when we quote at or near the best price.** There, the queue decides who gets filled, and conservative fills lose about twice as much as optimistic ones. Further out, most fills are trade-throughs, where the price runs through our level and every rule agrees we were filled. So for wide quotes the conservative/optimistic gap closes, and conclusions about them don't depend on the queue model.
- **Market share is the main realism caveat.** Quoting at the best price would give us 10% of ETH volume and 35% of SOL volume. That's only possible because we assume no other trader reacts to our orders and our orders don't change the book. Results for δ ≤ 1 bp should be read as an upper bound on how active a single strategy could be. At δ ≥ 2 bp our share is 1–11%, which is more plausible.
- **Missing trades in the recorded data** (0.2% on test days; step 1) can only remove fills. They bias PnL toward zero, not up.
