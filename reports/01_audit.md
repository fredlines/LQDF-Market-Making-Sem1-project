# Step 1: Data audit

Script: `scripts/01_convert_audit.py`. Full tables: `results/audit/files.csv` (one row per file) and `results/audit/gaps.csv` (every gap longer than 5 s).

All 276 tune and test files converted to Parquet and audited without errors. `trial_final/` was **not opened**: only its file count and sizes were recorded (40 files, 8.47 GB), in `results/audit/trial_final_metadata.csv`.

## Venue and contents

| Item | Finding |
|---|---|
| Venue | Binance USDT-margined perpetual futures (`binance-futures` on Tardis.dev) |
| Instruments | ETHUSDT, SOLUSDT |
| Data types | `incremental_book_L2` (price-level updates) **and** `trades`. Trades are included, so nothing extra needed downloading. |
| Days | Tune: 36 days (first of each month, 2021-01 to 2023-12). Test: 33 days (2024-01 to 2026-09). Every asset-day has both files. |
| Size | 58.7 GB raw CSV.gz; 9.2 billion book updates; 270 million trades |
| Tick size (inferred per day from trade prices) | ETHUSDT $0.01 throughout (≈0.03–0.4 bp of price). SOLUSDT changed several times: $0.0001 (Jan–May 2021), $0.001 (Jun–Dec 2021), $0.01 (Jan–Nov 2022), $0.001 (Dec 2022 to Oct 2024), $0.01 (from Nov 2024). After the 2024 change a few legacy orders at $0.001 prices still traded (under 0.5% of trades); they're ignored when inferring the tick. |

## Book depth

- Each day starts with a full snapshot of about **1,000 price levels per side**. After that, every level change at any depth arrives as an update.
- For ETHUSDT on tune days, the opening snapshot spans about ±300 bp around the mid (median). On test days it spans much more, because of sparse far-away orders.
- So the book near the touch is complete. The simulator and metrics use only the top 5 levels and the levels within 25 bp, all well inside the snapshot range.

## Timestamps

| Check | Result |
|---|---|
| Resolution | Exchange timestamps are in **milliseconds**, stored as microseconds. Events in the same millisecond can't be ordered between the two files. |
| Order | No timestamp ever goes backwards, in any file, on either the exchange or the local clock. |
| Feed delay (local − exchange) | Median 3–4 ms, 99th percentile 9–78 ms. Tardis records close to Binance's servers. |
| Day coverage | The first book message arrives within 2–11 s after 00:00 UTC; the last within 1.4 s of 24:00. |

## Gaps and reconnects

| Issue | Where | Size | Handling |
|---|---|---|---|
| **Outage** | 2022-05-01 (tune), both assets, book **and** trades | 29.5 minutes of silence from 22:25:37 UTC | A real Binance outage, not a recording fault. The simulator sees no trades and a frozen book, so no fills happen and PnL is flat for that window. Kept, and noted. |
| Short silences | 2026-08-01 (60 s), 2021-02-01 SOL trades (73 s), a few 12–17 s gaps | Rare: 30 gaps longer than 5 s in all 276 files | Same as above |
| Mid-day re-snapshots | 24 tune and 36 test asset-days have more than one snapshot (up to 15 per day) | Feed reconnects | The book rebuild resets on each snapshot. Step 3 reconciles each one against the rebuilt book. |
| Missing trade IDs | Tune: 0.014–0.017% of trades. Test: 0.20–0.22%, worst day 2.9% | Small | Fills come only from recorded trades, so missing trades can only mean missed fills. That biases results down, never up. |
| Duplicate or out-of-order trade IDs | None | | |

## Takeaways for the rest of the project

1. The data is complete enough to rebuild the book and simulate fills without any repair beyond resetting on each snapshot.
2. With millisecond timestamps, 5 ms latency is close to the data's resolution. Same-millisecond book and trade events are ordered conservatively in step 3: a trade is checked against the book as it stood before that millisecond.
3. Test days are 30–60% busier than tune days (more updates, more trades, more reconnects). Keep that in mind when comparing tune and test results.
