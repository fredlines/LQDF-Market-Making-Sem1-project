"""Step 1: convert tune/ and test/ CSV.gz to Parquet and audit every file.

Does NOT read trial_final/ contents (held out until step 13): only file counts and sizes.

Output: results/audit/files.csv  (one row per split/day/symbol/dtype)
        results/audit/gaps.csv   (every message gap > GAP_LIST_S seconds)
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import polars as pl  # noqa: E402

from mm.io import DATA, ROOT, SYMBOLS, convert, days, load, pq_path, raw_path  # noqa: E402

OUT = ROOT / "results" / "audit"
GAP_LIST_S = 5.0
US = 1_000_000


def day_bounds(day: str) -> tuple[int, int]:
    d = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
    start = int(d.timestamp() * US)
    return start, start + 86_400 * US


def gap_stats(ts: pl.Series, day: str, prefix: str) -> tuple[dict, pl.DataFrame]:
    d = ts.diff().drop_nulls()
    start, end = day_bounds(day)
    stats = {
        f"{prefix}_first_s": (ts[0] - start) / US,
        f"{prefix}_last_s": (end - ts[-1]) / US,
        f"{prefix}_max_gap_s": d.max() / US,
        f"{prefix}_gaps_gt1s": int((d > 1 * US).sum()),
        f"{prefix}_gaps_gt5s": int((d > 5 * US).sum()),
        f"{prefix}_gaps_gt60s": int((d > 60 * US).sum()),
        f"{prefix}_ts_backwards": int((d < 0).sum()),
    }
    idx = (d > GAP_LIST_S * US).arg_true()
    gaps = pl.DataFrame({
        "gap_start_ts": ts.gather(idx), "gap_s": d.gather(idx) / US,
    })
    return stats, gaps


def audit_book(split: str, day: str, sym: str) -> tuple[dict, pl.DataFrame]:
    # Column-at-a-time to bound memory: recent ETH days exceed 150M rows.
    path = pq_path(split, day, "book", sym)
    snap = pl.read_parquet(path, columns=["snap"])["snap"]
    block_starts = snap & ~snap.shift(1, fill_value=False)
    n_snap0 = int(snap.arg_min() or 0) if not snap.all() else snap.len()
    s = {"rows": snap.len(), "snapshot_rows": int(snap.sum()),
         "snapshot_blocks": int(block_starts.sum())}
    del snap, block_starts
    first = pl.scan_parquet(path).head(n_snap0).collect()
    s.update({
        "snap0_bid_levels": int(first["bid"].sum()),
        "snap0_ask_levels": int((~first["bid"]).sum()),
        "snap0_depth_bps": float((first["price"].max() - first["price"].min())
                                 / first["price"].median() * 1e4) if first.height else None,
    })
    px = pl.read_parquet(path, columns=["price", "amount"])
    s.update({"zero_amount_frac": float((px["amount"] == 0).mean()),
              "price_min": float(px["price"].min()), "price_max": float(px["price"].max())})
    del px
    t = pl.read_parquet(path, columns=["ts", "lts"])
    lat = (t["lts"] - t["ts"]) / 1000.0  # ms
    s.update({
        "ts_ms_resolution": bool((t["ts"] % 1000 == 0).all()),
        "lts_backwards": int((t["lts"].diff() < 0).sum()),
        "lat_ms_p50": float(lat.quantile(0.5)), "lat_ms_p99": float(lat.quantile(0.99)),
        "lat_ms_max": float(lat.max()),
    })
    del lat
    g, gaps = gap_stats(t["ts"], day, "msg")
    s.update(g)
    return s, gaps


def audit_trades(split: str, day: str, sym: str) -> tuple[dict, pl.DataFrame]:
    df = load(split, day, "trades", sym)
    ids = df["id"]
    did = ids.diff().drop_nulls()
    lat = (df["lts"] - df["ts"]) / 1000.0
    s = {
        "rows": df.height,
        "id_missing": int((did.filter(did > 1) - 1).sum()),
        "id_jumps": int((did > 1).sum()),
        "id_dupes": int((did == 0).sum()),
        "id_backwards": int((did < 0).sum()),
        "buy_frac": float(df["buy"].mean()),
        "volume_base": float(df["amount"].sum()),
        "volume_usd": float((df["amount"] * df["price"]).sum()),
        "lts_backwards": int((df["lts"].diff() < 0).sum()),
        "lat_ms_p50": float(lat.quantile(0.5)),
        "lat_ms_p99": float(lat.quantile(0.99)),
        "lat_ms_max": float(lat.max()),
        "price_min": float(df["price"].min()),
        "price_max": float(df["price"].max()),
    }
    g, gaps = gap_stats(df["ts"], day, "msg")
    s.update(g)
    return s, gaps


def job(split: str, day: str, sym: str, dtype: str):
    raw = raw_path(split, day, dtype, sym)
    base = {"split": split, "day": day, "symbol": sym, "dtype": dtype,
            "raw_mb": raw.stat().st_size / 1e6 if raw.exists() else None}
    if not raw.exists():
        return {**base, "error": "missing raw file"}, None
    try:
        convert(split, day, dtype, sym)
        s, gaps = (audit_book if dtype == "book" else audit_trades)(split, day, sym)
    except Exception as e:  # keep going; report the failure in the table
        return {**base, "error": f"{type(e).__name__}: {e}"}, None
    gaps = gaps.with_columns(pl.lit(split).alias("split"), pl.lit(day).alias("day"),
                             pl.lit(sym).alias("symbol"), pl.lit(dtype).alias("dtype"))
    return {**base, **s, "error": None}, gaps


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(sp, d, sym, dt) for sp in ("tune", "test") for d in days(sp)
            for sym in SYMBOLS for dt in ("book", "trades")]
    # Big book files first so the pool stays busy at the end.
    jobs.sort(key=lambda j: -raw_path(*j[:2], j[3], j[2]).stat().st_size)
    rows, gap_frames = [], []
    with ProcessPoolExecutor(max_workers=2) as ex:
        futs = {ex.submit(job, *j): j for j in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            r, g = f.result()
            rows.append(r)
            if g is not None and g.height:
                gap_frames.append(g)
            print(f"[{i}/{len(jobs)}] {r['split']} {r['day']} {r['symbol']} {r['dtype']}"
                  f" rows={r.get('rows')} err={r.get('error')}", flush=True)
    files = pl.DataFrame(rows, infer_schema_length=None).sort("split", "day", "symbol", "dtype")
    files.write_csv(OUT / "files.csv")
    if gap_frames:
        pl.concat(gap_frames, how="diagonal").write_csv(OUT / "gaps.csv")

    # trial_final: metadata only, never contents.
    tf = DATA / "trial_final"
    meta = [{"day": p.parent.name, "file": p.name, "mb": p.stat().st_size / 1e6}
            for p in sorted(tf.rglob("*.csv.gz"))]
    pl.DataFrame(meta).write_csv(OUT / "trial_final_metadata.csv")
    print("done")


if __name__ == "__main__":
    main()
