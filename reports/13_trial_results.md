# Step 13b: `trial_final` results vs the locked predictions

Script: `scripts/13_trial.py`, run once. It first checked that `reports/13_predictions.md` matched the hash locked at 2026-11-23 00:14 UTC.
- Results: `results/trial/` (`summary.md`, `runs.csv`, `per_day_headline.csv`, `audit.csv`, `book_validation.csv`).
- Regimes: `results/regimes/trial_final_*`.
- After the run, the summary tables and figures were rebuilt once to fix date labels on the axes. Nothing was re-simulated.

## Data checks on the trial block

| Check | Result |
|---|---|
| Files | 40 files converted and audited with no errors; longest silence 26 s |
| Missing trade IDs | 0.46% of trades (worst day 0.95%). Higher than on test (0.20%), but fills can only be missed, never added. |
| Rebuilt book | Never crossed at any sample point; 98.6% of trades print on the correct side |
| Tick size | $0.01 for both assets on every trial day |

## The market in the trial block

The trial was **calmer and quieter than the test period**, with a sharp two-day sell-off on 7–8 October:

| | ETH test (median) | ETH trial (median) | SOL test (median) | SOL trial (median) |
|---|---|---|---|---|
| Realised vol (ann.) | 56% | **37%** | 73% | **44%** |
| Daily volume | $8.8bn | $6.7bn | $2.7bn | $1.6bn |

- **7–8 October sell-off:** ETH −4.7% and −3.9%; SOL −3.8% and −5.9%.
- **3–4 October:** a quiet weekend.

![Trial regime](figures/13_trial_final_regime_overview.png)

![Trial cumulative PnL](figures/13_trial_final_cum_pnl.png)

## Headline results vs predictions

Conservative fills, −0.5 bp rebate, mean daily net PnL over the 10 days:

| Asset | Strategy | Predicted | 80% range | **Actual** [95% CI] | In range? | Predicted P(mean < 0) | Sign right? |
|---|---|---|---|---|---|---|---|
| ETH | S1 | −$900 | −$2,200 to +$100 | **+$9** [−649, 576] | ✅ (top edge) | 85% | ❌ |
| ETH | S2 | −$30 | −$300 to +$250 | **−$107** [−247, 17] | ✅ | 55% | ✅ |
| ETH | S3 | −$30 | −$300 to +$250 | **−$84** [−197, 22] | ✅ | 55% | ✅ |
| SOL | S1 | $0 | −$1,200 to +$1,200 | **−$168** [−913, 350] | ✅ | 50% | (coin flip) |
| SOL | S2 | +$80 | −$300 to +$500 | **+$51** [−38, 142] | ✅ | 40% | ✅ |
| SOL | S3 | +$80 | −$300 to +$500 | **+$5** [−79, 82] | ✅ | 40% | ✅ |
| ETH | Random | −$3,900 | −$6,000 to −$2,500 | **−$1,769** [−2,559, −1,045] | ❌ (lost less) | >99% | ✅ |
| SOL | Random | −$4,100 | −$6,500 to −$2,500 | **−$968** [−1,587, −400] | ❌ (lost less) | >99% | ✅ |

**Point estimates:** all 6 strategy outcomes landed inside their 80% ranges; both random benchmarks lost less than predicted.

## Structural predictions

| # | Prediction | Outcome | |
|---|---|---|---|
| 1 | On ETH: Random < S1 < S2 ≈ S3 | Random < S2 (−$107) ≈ S3 (−$84) < **S1 (+$9)** | ❌ S1 did best |
| 2 | S3 within ±$50 a day of S2 | ETH: $23 apart. SOL: $46 apart. | ✅ |
| 3a | Adverse selection 80–120% of spread capture (non-random) | ETH S3 119%, SOL S1 119%. ETH S1 130%, ETH S2 126%, SOL S2 65%, SOL S3 75%. | ❌ 2 of 6 |
| 3b | For SOL S2/S3, inventory PnL is the largest net contributor | S2 yes (+13.2 bp). S3 no (−3.6 bp). | ❌ half |
| 4 | Activity: ETH S1 300–800 fills/h; ETH S2/S3 5–40; SOL S2/S3 under 20 | ETH S1 **158**; ETH S2 5.2, S3 **4.9**; SOL 1.0 | ❌ partly |
| 5 | ETH S1's worst day is one of its 3 most volatile | 7 Oct (−$2.3k), volatility rank 3 of 10 | ✅ |
| 6 | At the 2 bp fee, every ETH strategy has a negative mean | S1 −$838, S2 −$150, S3 −$126 | ✅ |
| 7 | No strategy has a 95% CI entirely above zero | None does | ✅ |

**Score:** 4 of 7 structural predictions held fully, 3 partly or not at all.

## Why the misses happened

**1. ETH S1 broke even instead of losing $900 a day, because the trial was calm.**
- Step 12 showed S1's losses depend heavily on volatility: −$4 a day in the calmest third of test days, −$1.7k in the most volatile. Trial volatility (median 37%) sits in that calm tercile.
- So the *conditional* model from step 12 would have predicted roughly break-even. My prediction used the unconditional test mean, and should have conditioned on the regime.
- The mechanism showed up exactly where expected. S1 lost $2.3k on 7 Oct, the sell-off day: it bought through the decline and held the inventory limit as the price fell. On calm days it made small gains.
- The "What would change my mind" section of the predictions anticipated this case: a profitable or flat S1 "would point to a market that is calm".

**2. Random quoting and ETH S1 traded much less than on test.**
- Fewer and smaller moves mean fewer trade-throughs. Losses for a quoter with no edge scale with how often the price runs through its quotes.
- ETH S1 dropped from 512 to 158 fills an hour. Random quoting lost about half (ETH) to a quarter (SOL) of its test-period loss.
- Calm conditions make every passive strategy look less bad.

**3. ETH S2/S3 lost a little more than predicted, from inventory.**
- They traded only about $170k a day, but the few fills came during the 7–8 Oct sell-off. Holding them cost −3.4 to −4.0 bp of volume.
- In dollars that's small ($84–107 a day). In bp it looks large because volume was tiny.

**4. SOL S2's profit again comes from one episode.**
- S2 made +$745 over 7–9 Oct, the sell-off and rebound, and −$236 over the other seven days combined (+$509 total). It caught the spike and the bounce.
- S3, identical except for the signal, didn't catch it and finished at +$45 for the 10 days.
- That's the fragility flagged in step 12. With so few fills, a tiny difference in timing decides the outcome.
- SOL S2's correlation with daily return also flipped sign: +0.42 on test, −0.83 on trial. That confirms the test-period relationship wasn't a stable feature.

## Conclusion of the hold-out

The trial **confirms the test-period conclusions**:
- No strategy is reliably profitable.
- Inventory control and volatility drive outcomes.
- The order-book signal doesn't change results at the chosen quote distances.
- At the retail fee, every ETH strategy loses.

Where the predictions missed, it was because they ignored the regime. Calm markets flatter naive market making, and the volatility-conditional view from step 12 would have predicted the trial better than the unconditional test averages.
