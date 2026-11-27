# Step 13a: Predictions for `trial_final`, written before any trial data is opened

**Written:** 2026-11-23, after the test results (step 10) and regime analysis (steps 11–12), and **before** any file in `data/trial_final/` was read. The only trial information seen so far is file names and sizes (step 1). This file's SHA-256 is recorded in `results/trial/predictions.sha256` before the trial run starts, so any later edit would show.

**Trial block:** 10 consecutive UTC days, 2026-10-01 to 2026-10-10, ETHUSDT and SOLUSDT. Frozen parameters from `results/frozen_params.json`. Each day is simulated independently, as on tune and test days: the simulation starts flat and is marked to the mid at 24:00.

**Headline setting:** conservative fills, −0.5 bp rebate, 5 ms latency.

## Point predictions (mean daily net PnL over the 10 days)

| Asset | Strategy | Prediction | 80% range | P(mean < 0) | Reasoning |
|---|---|---|---|---|---|
| ETH | S1 baseline | **−$900** | −$2,200 to +$100 | 85% | Lost $857 a day on test, with an interval clear of zero. No inventory control, so it bleeds through adverse selection and one-sided inventory on volatile days. |
| ETH | S2 inventory-skew | **−$30** | −$300 to +$250 | 55% | Flat on test (−$33 a day); trades about $0.5m a day, so there's little at stake. |
| ETH | S3 signal-aware | **−$30** | −$300 to +$250 | 55% | Same as S2. The signal is too small to move quotes 12 bp out. |
| SOL | S1 baseline | **$0** | −$1,200 to +$1,200 | 50% | +$104 a day on test, with an interval spanning ±$700. Pure noise. |
| SOL | S2 inventory-skew | **+$80** | −$300 to +$500 | 40% | +$123 a day on test, driven by a few spike days. Ten days may contain none. |
| SOL | S3 signal-aware | **+$80** | −$300 to +$500 | 40% | Same as S2. |
| ETH | Random quoting | **−$3,900** | −$6,000 to −$2,500 | >99% | −$3.9k a day on test, consistent across every period. |
| SOL | Random quoting | **−$4,100** | −$6,500 to −$2,500 | >99% | −$4.1k a day on test. |

## Structural predictions (more reliable than the dollar numbers)

1. **Ranking on ETH:** Random < S1 < S2 ≈ S3. Specifically, S1 loses more than S2 and S3, and random loses most.
2. **S3 vs S2:** within ±$50 a day of each other on both assets. The signal doesn't matter at these quote distances.
3. **Decomposition:** for every strategy except random, adverse selection is between 80% and 120% of spread capture, in magnitude. For SOL S2 and S3, inventory PnL is the largest net contributor.
4. **Activity:**
   - ETH S1: 300–800 fills an hour.
   - ETH S2/S3: 5–40 fills an hour.
   - SOL S2/S3: under 20 fills an hour.
5. **Regime link:** ETH S1's worst day in the trial is one of its three most volatile.
6. **Fees:** at the 2 bp retail fee, every ETH strategy has a negative mean.
7. **Significance:** no strategy will have a 95% CI on mean daily PnL entirely above zero. With only 10 days, intervals will be wider than on test.

## What would change my mind

- **ETH S1 profitable on the trial,** with a positive mean and most days positive: that would point to a market that is calm and mean-reverting in early October 2026, not to a real edge. Check against realised volatility.
- **SOL S2/S3 strongly positive:** expect it to come from one or two spike days (check the daily breakdown), not steady earnings.
- **Random quoting not losing:** that would mean a simulator or data problem in the trial files, and every other trial result would be suspect.
