"""Step 13b: run the frozen strategies on trial_final, once.

Refuses to start unless reports/13_predictions.md still matches the hash locked in
results/trial/predictions.sha256 (so predictions provably came first).

Pipeline (reuses each step's own code):
  1. fetch Binance daily klines for 2026-10-01..10 (trailing 30-day return)
  2. convert + audit the trial files                 -> results/trial/audit.csv
  3. rebuild the order books                          -> data/derived/trial_final/
  4. market metrics                                   -> results/metrics/asset_days_trial.csv
  5. frozen strategies, all fees / fill rules         -> results/trial/ (via 10_test.evaluate)
  6. regime analysis                                  -> results/regimes/trial_final_*
"""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib
import json
import sys
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import polars as pl  # noqa: E402

from mm.io import DATA, ROOT, SYMBOLS, days  # noqa: E402

SPLIT = "trial_final"
OUT = ROOT / "results" / "trial"


def check_predictions_locked() -> None:
    lock = (OUT / "predictions.sha256").read_text().split()
    h = hashlib.sha256((ROOT / "reports" / "13_predictions.md").read_bytes()).hexdigest()
    if h != lock[0]:
        sys.exit("reports/13_predictions.md changed after it was locked; refusing to run.")
    print(f"predictions locked at {lock[-1]}, hash ok")


def fetch_october_klines() -> None:
    for sym in SYMBOLS:
        path = DATA / "external" / f"{sym}_daily_klines.csv"
        k = pl.read_csv(path, try_parse_dates=True)
        if k["date"].max() >= dt.date(2026, 10, 10):
            continue
        start = int(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        end = int(dt.datetime(2026, 10, 10, 23, 59, tzinfo=dt.timezone.utc).timestamp() * 1000)
        url = (f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1d"
               f"&startTime={start}&endTime={end}&limit=20")
        req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
        rows = json.load(urllib.request.urlopen(req, timeout=30))
        new = pl.DataFrame({
            "date": [dt.datetime.fromtimestamp(r[0] / 1000, dt.timezone.utc).date() for r in rows],
            "open": [float(r[1]) for r in rows], "high": [float(r[2]) for r in rows],
            "low": [float(r[3]) for r in rows], "close": [float(r[4]) for r in rows],
            "volume_usd": [float(r[7]) for r in rows]})
        pl.concat([k, new]).unique("date", keep="first").sort("date").write_csv(path)
        print(sym, "klines through", new["date"].max())


def main() -> None:
    check_predictions_locked()
    OUT.mkdir(parents=True, exist_ok=True)
    fetch_october_klines()
    ds = days(SPLIT)
    print("trial days:", ds)

    audit = importlib.import_module("01_convert_audit")
    jobs = [(SPLIT, d, s, t) for d in ds for s in SYMBOLS for t in ("book", "trades")]
    rows = []
    with ProcessPoolExecutor(max_workers=2) as ex:
        for r, _ in ex.map(audit.job, *zip(*jobs)):
            rows.append(r)
            print("converted", r["day"], r["symbol"], r["dtype"], "err=", r.get("error"), flush=True)
    pl.DataFrame(rows, infer_schema_length=None).write_csv(OUT / "audit.csv")

    rebuild = importlib.import_module("03_rebuild_books")
    with ProcessPoolExecutor(max_workers=2) as ex:
        diag = list(ex.map(rebuild.job, *zip(*[(SPLIT, d, s) for d in ds for s in SYMBOLS])))
    pl.DataFrame(diag, infer_schema_length=None).write_csv(OUT / "book_validation.csv")
    print("rebuilt books; errors:", [d for d in diag if d.get("error")])

    metrics = importlib.import_module("04_market_metrics")
    with ProcessPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(metrics.asset_day, *zip(*[(SPLIT, d, s) for d in ds for s in SYMBOLS])))
    pl.DataFrame([r for r, _ in res]).sort("day", "symbol").write_csv(
        ROOT / "results" / "metrics" / "asset_days_trial.csv")

    test = importlib.import_module("10_test")
    test.evaluate(SPLIT, OUT)

    regimes = importlib.import_module("11_regimes")
    regimes.main(SPLIT)
    print("trial done")


if __name__ == "__main__":
    main()
