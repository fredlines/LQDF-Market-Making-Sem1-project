# Step 3: Order book rebuild and validation

Code: `src/mm/book.py` (numba replay engine), `scripts/03_rebuild_books.py`, `scripts/03_book_figures.py`.
Full table: `results/book/validation.csv` (one row per asset-day).

## Method

- Prices are converted to integer ticks, so each side of the book is a plain array of sizes indexed by tick.
- Every update sets the size at its price level; a size of 0 deletes the level. The best bid and ask are maintained as updates arrive.
- A block of snapshot rows (the day's opening snapshot, or one after a feed reconnect) clears the book and reloads it.
- Output per asset-day:
  - top 5 levels per side every **100 ms**, in `data/derived/<split>/<SYMBOL>/<day>_grid.parquet`;
  - resting dollar value within 5, 10 and 25 bp of the mid every **1 s** (`..._depth.parquet`).
- Speed: about 27 s for a 43-million-update day; all 138 asset-days in about 2 hours.

## Validation

| Check | ETH tune | ETH test | SOL tune | SOL test |
|---|---|---|---|---|
| Crossed book (bid ≥ ask) at any 100 ms sample | **0** | **0** | **0** | **0** |
| Updates crossed only partway through a same-millisecond batch | 6.8% | 12.6% | 4.5% | 9.4% |
| Trades printing at or beyond the correct side of the book (buys at or above the ask, sells at or below the bid) | **95.0%** | **97.6%** | **93.3%** | **96.9%** |
| Trades printing strictly inside the spread | 2.2% | 0.4% | 3.9% | 0.4% |
| Trades printing on the wrong side | 2.7% | 2.0% | 2.8% | 2.6% |
| Mid-day re-snapshots reconciled | 52 | 113 | 52 | 112 |
| Top-20 levels whose price was still present after the re-snapshot | 71% | 64% | 87% | 89% |

![Rebuilt book vs trades](figures/03_book_vs_trades.png)

![Trade consistency per day](figures/03_trade_consistency.png)

## Interpretation

1. **The rebuilt book is never crossed at any sample point.** Updates cross only briefly, partway through one millisecond's batch. Binance applies the bid and ask changes from a single message one after another, so the book can look crossed mid-batch. It's always consistent by the end of the millisecond.
2. **Trades agree with the book.** 93–98% of trades print exactly where the book says they should. The few on the wrong side are a timing artefact: with millisecond timestamps, a trade and the book change it caused can share a timestamp.
3. **Early SOL (Jan–Jun 2021) is the weak spot.** Up to 36% of trades printed inside the spread on 2021-02-01. SOL was then a new, thin market with spreads of many ticks. Orders placed inside the spread and filled within the same update batch never appear in the book. This is a limitation of the data feed, not the rebuild. It matters for the simulator: on those days the true queue at the best price is less well known.
4. **Re-snapshots don't match the pre-reconnect book exactly, and shouldn't.** A re-snapshot happens because the feed dropped, so the old book is missing whatever changed during the drop. The 64–89% of price levels that survive shows the drift during a disconnection. It doesn't measure rebuild error. The rebuild resets on every snapshot, so that drift never carries forward.

**Conclusion:** the rebuilt book is fit for computing spreads, depth, imbalance, and queue position at our quote price. The weakest days (early SOL) are flagged and will be checked in step 12.
