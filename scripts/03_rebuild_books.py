"""Step 3: rebuild the order book for every tune/test asset-day and save validation stats.

Output: data/derived/<split>/<SYMBOL>/<day>_grid.parquet   (100 ms top-5 book)
        data/derived/<split>/<SYMBOL>/<day>_depth.parquet  (1 s depth bands)
        results/book/validation.csv
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import polars as pl  # noqa: E402

from mm.book import rebuild_day  # noqa: E402
from mm.io import DATA, ROOT, SYMBOLS, days, pq_path, raw_path  # noqa: E402

DERIVED = DATA / "derived"
OUT = ROOT / "results" / "book"


def job(split: str, day: str, sym: str) -> dict:
    out = DERIVED / split / sym
    out.mkdir(parents=True, exist_ok=True)
    g_path, d_path = out / f"{day}_grid.parquet", out / f"{day}_depth.parquet"
    diag_path = out / f"{day}_diag.json"
    if g_path.exists() and d_path.exists() and diag_path.exists():
        return {"split": split, "day": day, "symbol": sym, **json.loads(diag_path.read_text())}
    try:
        grid, depth, diag = rebuild_day(split, day, sym)
    except Exception as e:
        return {"split": split, "day": day, "symbol": sym, "error": f"{type(e).__name__}: {e}"}
    grid.write_parquet(g_path, compression="zstd")
    depth.write_parquet(d_path, compression="zstd")
    diag["error"] = None
    diag_path.write_text(json.dumps(diag))
    return {"split": split, "day": day, "symbol": sym, **diag}


def main(workers: int = 2, symbols=SYMBOLS) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(sp, d, s) for sp in ("tune", "test") for d in days(sp) for s in symbols
            if pq_path(sp, d, "book", s).exists() and pq_path(sp, d, "trades", s).exists()]
    jobs.sort(key=lambda j: -raw_path(j[0], j[1], "book", j[2]).stat().st_size)
    if os.environ.get("MM_REVERSE"):   # second process working from the small end
        jobs.reverse()
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(job, *j) for j in jobs]
        for i, f in enumerate(as_completed(futs), 1):
            r = f.result()
            rows.append(r)
            print(f"[{i}/{len(jobs)}] {r['split']} {r['day']} {r['symbol']} err={r['error']}", flush=True)
    if len(jobs) < 2 * sum(len(days(sp)) for sp in ("tune", "test")):
        print(f"partial run ({len(jobs)} asset-days); validation.csv written at the full run")
        return
    v = pl.DataFrame(rows, infer_schema_length=None).sort("split", "day", "symbol")
    v = v.with_columns(
        (pl.col("trade_ok") / pl.col("trades")).alias("trade_ok_frac"),
        (pl.col("trade_inside") / pl.col("trades")).alias("trade_inside_frac"),
        (pl.col("trade_wrong") / pl.col("trades")).alias("trade_wrong_frac"),
        (pl.col("crossed_events") / pl.col("book_rows")).alias("crossed_event_frac"),
    )
    v.write_csv(OUT / "validation.csv")
    print("done")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2,
         tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else SYMBOLS)
