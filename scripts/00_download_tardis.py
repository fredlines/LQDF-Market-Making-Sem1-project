#!/usr/bin/env python3
"""
Download Tardis.dev data for the market-making / microstructure project.

Modes
-----
free   Free first-of-month days (NO API key used). Split into:
         tune: 2021-01 .. 2023-12   (build and tune everything here)
         test: 2024-01 .. 2026-09   (unseen test, run once per strategy version)
       Any first-of-month day that falls inside the trial window is skipped,
       so the final block can never leak into tune/test.
probe  Downloads ONE trial day for ONE symbol and prints sizes, then projects
       the total for the whole trial block against the 20 GB cap. Needs key.
final  Downloads the full trial block, enforces a byte budget, then makes the
       folder read-only. Needs key and --confirm-final. Do NOT open the data
       until your strategies are frozen.

Usage
-----
    pip install tardis-dev            # needs Python >= 3.11
    export TARDIS_API_KEY="..."       # Windows PowerShell: $env:TARDIS_API_KEY="..."

    python scripts/00_download_tardis.py free  --symbols ETHUSDT SOLUSDT
    python scripts/00_download_tardis.py probe --symbols ETHUSDT
    python scripts/00_download_tardis.py final --symbols ETHUSDT --confirm-final

Check your exact trial dates on tardis.dev/account and pass --trial-start /
--trial-end (end is EXCLUSIVE) if they differ from the defaults.
"""

import argparse
import os
import shutil
import stat
import sys
from datetime import date, timedelta
from pathlib import Path

from tardis_dev import download_datasets

EXCHANGE = "binance-futures"  # Binance USDT-M futures on Tardis
DATA_TYPES = ["incremental_book_L2", "trades"]

# Inclusive month bounds (first-of-month days only).
TUNE_RANGE = (date(2021, 1, 1), date(2023, 12, 1))
TEST_RANGE = (date(2024, 1, 1), date(2026, 9, 1))

# Default trial window: days 1-10 of the previous calendar month (UTC).
# Trial started Nov 2026 -> Oct 1..Oct 10. End is exclusive.
DEFAULT_TRIAL_START = date(2026, 10, 1)
DEFAULT_TRIAL_END = date(2026, 10, 11)

DEFAULT_BUDGET_GB = 15.0  # stay under the 20 GB trial cap with headroom


# ----------------------------------------------------------------- helpers
def parse_date(s: str) -> date:
    return date.fromisoformat(s)


def first_of_months(start: date, end: date):
    """Yield the first day of every month from start's month to end's month, inclusive."""
    d = date(start.year, start.month, 1)
    while d <= end:
        yield d
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def folder_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*.csv.gz"))


def fmt_mb(n: int) -> str:
    return f"{n / 1e6:,.1f} MB"


def fetch_day(day: date, symbols: list[str], root: Path, api_key: str | None) -> bool:
    """Download one UTC day into root/<YYYY-MM-DD>/. Resumable. Returns True on success."""
    out = root / day.isoformat()
    expected = len(symbols) * len(DATA_TYPES)
    if out.exists() and len(list(out.glob("*.csv.gz"))) >= expected:
        print(f"  {day}  already complete, skipping")
        return True

    if out.exists():
        shutil.rmtree(out)  # clear any partial leftovers before retrying
    out.mkdir(parents=True)

    kwargs = dict(
        exchange=EXCHANGE,
        data_types=DATA_TYPES,
        from_date=day.isoformat(),
        to_date=(day + timedelta(days=1)).isoformat(),  # to_date is non-inclusive
        symbols=symbols,
        download_dir=str(out),
    )
    if api_key:
        kwargs["api_key"] = api_key

    try:
        download_datasets(**kwargs)
    except RuntimeError as e:
        shutil.rmtree(out, ignore_errors=True)
        if "event loop" in str(e):
            print("  Running inside a notebook? Use download_datasets_async() or run as a script.")
        print(f"  {day}  FAILED: {e}")
        return False
    except Exception as e:  # network error, 4xx for missing day/symbol, etc.
        shutil.rmtree(out, ignore_errors=True)
        print(f"  {day}  FAILED: {type(e).__name__}: {e}")
        return False

    files = list(out.glob("*.csv.gz"))
    empty = [f.name for f in files if f.stat().st_size == 0]
    if len(files) < expected or empty:
        print(f"  {day}  INCOMPLETE: got {len(files)}/{expected} files, empty={empty}")
        shutil.rmtree(out, ignore_errors=True)
        return False

    print(f"  {day}  ok  {len(files)} files  {fmt_mb(folder_bytes(out))}")
    return True


def make_read_only(root: Path) -> None:
    for p in sorted(root.rglob("*"), reverse=True):
        if p.is_file():
            p.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        else:
            p.chmod(stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    root.chmod(stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)


def need_key() -> str:
    key = os.environ.get("TARDIS_API_KEY")
    if not key:
        sys.exit("TARDIS_API_KEY is not set. Set it in your shell; never hard-code or commit it.")
    return key


# ------------------------------------------------------------------- modes
def run_free(args) -> None:
    out_root = Path(args.out)
    trial = (args.trial_start, args.trial_end)
    for split, (lo, hi) in (("tune", TUNE_RANGE), ("test", TEST_RANGE)):
        days = []
        for d in first_of_months(lo, hi):
            if trial[0] <= d < trial[1]:
                print(f"  {d} falls inside the trial window, excluded to prevent leakage")
                continue
            days.append(d)
        print(f"\n[{split}] {len(days)} days -> {out_root / split}")
        ok = sum(fetch_day(d, args.symbols, out_root / split, api_key=None) for d in days)
        print(f"[{split}] {ok}/{len(days)} days downloaded")
        if ok < len(days):
            print(f"[{split}] some days failed; re-run to retry only the missing ones")


def run_probe(args) -> None:
    key = need_key()
    if len(args.symbols) != 1:
        sys.exit("probe: pass exactly one symbol")
    day = args.trial_start + timedelta(days=1)
    root = Path(args.out) / "probe"
    print(f"Probing {day} for {args.symbols[0]} (counts toward the 20 GB trial cap)")
    if not fetch_day(day, args.symbols, root, key):
        sys.exit("probe failed; check key, trial dates and symbol name")
    n_days = (args.trial_end - args.trial_start).days
    day_bytes = folder_bytes(root / day.isoformat())
    for f in sorted((root / day.isoformat()).glob("*.csv.gz")):
        print(f"    {f.name}: {fmt_mb(f.stat().st_size)}")
    print(f"\nOne day, one symbol: {fmt_mb(day_bytes)}")
    print(f"Projected for {n_days} days x 1 symbol: {day_bytes * n_days / 1e9:,.2f} GB")
    print("Multiply by your number of symbols. Volume varies by day, so keep headroom under 20 GB.")


def run_final(args) -> None:
    if not args.confirm_final:
        sys.exit("final: re-run with --confirm-final once pipeline and symbol choice are settled")
    key = need_key()
    root = Path(args.out) / "trial_final"
    budget = int(args.budget_gb * 1e9)
    days = []
    d = args.trial_start
    while d < args.trial_end:
        days.append(d)
        d += timedelta(days=1)

    print(f"Final block: {days[0]} .. {days[-1]}  symbols={args.symbols}  budget={args.budget_gb} GB")
    failed = []
    for d in days:
        if root.exists() and folder_bytes(root) >= budget:
            sys.exit(f"Budget of {args.budget_gb} GB reached before {d}; stopping. Nothing locked.")
        if not fetch_day(d, args.symbols, root, key):
            failed.append(d)

    total = folder_bytes(root) if root.exists() else 0
    print(f"\nTotal on disk: {total / 1e9:,.2f} GB")
    if failed:
        print(f"{len(failed)} day(s) failed: {[str(x) for x in failed]}\nRe-run to retry; folder NOT locked.")
        sys.exit(1)

    make_read_only(root)
    print(f"All {len(days)} days downloaded. {root} is now read-only. Do not open it until your final test.")


# --------------------------------------------------------------------- cli
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["free", "probe", "final"])
    ap.add_argument("--symbols", nargs="+", default=["ETHUSDT", "SOLUSDT"])
    ap.add_argument("--out", default="data")
    ap.add_argument("--trial-start", type=parse_date, default=DEFAULT_TRIAL_START)
    ap.add_argument("--trial-end", type=parse_date, default=DEFAULT_TRIAL_END, help="exclusive")
    ap.add_argument("--budget-gb", type=float, default=DEFAULT_BUDGET_GB)
    ap.add_argument("--confirm-final", action="store_true")
    args = ap.parse_args()

    if args.trial_end <= args.trial_start:
        sys.exit("--trial-end must be after --trial-start")

    {"free": run_free, "probe": run_probe, "final": run_final}[args.mode](args)


if __name__ == "__main__":
    main()