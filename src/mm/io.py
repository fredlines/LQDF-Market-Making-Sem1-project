"""Raw Tardis CSV.gz -> compact Parquet, plus loaders.

Raw layout:   data/<split>/<YYYY-MM-DD>/binance-futures_<dtype>_<date>_<SYMBOL>.csv.gz
Parquet:      data/parquet/<split>/<dtype>/<SYMBOL>/<YYYY-MM-DD>.parquet

Columns kept (exchange and symbol are constant per file, so dropped):
  book:   ts, lts (int64 us since epoch, exchange / local receive), snap (bool),
          bid (bool, True = bid side), price (f64), amount (f64, new absolute size)
  trades: ts, lts, id (int64), buy (bool, taker side is buy), price, amount
"""
from __future__ import annotations

import gzip
import os
from pathlib import Path

import polars as pl
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PARQ = DATA / "parquet"
EXCHANGE = "binance-futures"
# MM_SYMBOLS=SOLUSDT restricts every script to a subset (used for partial early runs).
SYMBOLS = tuple(os.environ.get("MM_SYMBOLS", "ETHUSDT,SOLUSDT").split(","))
DTYPES = {"book": "incremental_book_L2", "trades": "trades"}


def raw_path(split: str, day: str, dtype: str, symbol: str) -> Path:
    return DATA / split / day / f"{EXCHANGE}_{DTYPES[dtype]}_{day}_{symbol}.csv.gz"


def pq_path(split: str, day: str, dtype: str, symbol: str) -> Path:
    return PARQ / split / dtype / symbol / f"{day}.parquet"


def days(split: str) -> list[str]:
    return sorted(p.name for p in (DATA / split).iterdir() if p.is_dir())


_BOOK_TYPES = {"timestamp": pa.int64(), "local_timestamp": pa.int64(), "is_snapshot": pa.string(),
               "side": pa.string(), "price": pa.float64(), "amount": pa.float64()}
_TRADE_TYPES = {"timestamp": pa.int64(), "local_timestamp": pa.int64(), "id": pa.int64(),
                "side": pa.string(), "price": pa.float64(), "amount": pa.float64()}


def _convert_batch(b: pa.RecordBatch, dtype: str) -> pa.Table:
    t = pa.Table.from_batches([b])
    if dtype == "book":
        return pa.table({
            "ts": t["timestamp"], "lts": t["local_timestamp"],
            "snap": pc.equal(t["is_snapshot"], "true"),
            "bid": pc.equal(t["side"], "bid"),
            "price": t["price"], "amount": t["amount"],
        })
    return pa.table({
        "ts": t["timestamp"], "lts": t["local_timestamp"], "id": t["id"],
        "buy": pc.equal(t["side"], "buy"),
        "price": t["price"], "amount": t["amount"],
    })


def convert(split: str, day: str, dtype: str, symbol: str, overwrite: bool = False) -> Path:
    """Stream one CSV.gz into Parquet with bounded memory."""
    src, dst = raw_path(split, day, dtype, symbol), pq_path(split, day, dtype, symbol)
    if dst.exists() and not overwrite:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    types = _BOOK_TYPES if dtype == "book" else _TRADE_TYPES
    opts = pacsv.ConvertOptions(column_types=types, include_columns=list(types))
    read = pacsv.ReadOptions(block_size=64 << 20)
    writer = None
    with gzip.open(src, "rb") as fh:
        reader = pacsv.open_csv(fh, read_options=read, convert_options=opts)
        for batch in reader:
            tbl = _convert_batch(batch, dtype)
            if writer is None:
                writer = pq.ParquetWriter(tmp, tbl.schema, compression="zstd")
            writer.write_table(tbl)
    writer.close()
    tmp.replace(dst)
    return dst


def load(split: str, day: str, dtype: str, symbol: str, columns: list[str] | None = None) -> pl.DataFrame:
    return pl.read_parquet(pq_path(split, day, dtype, symbol), columns=columns)
