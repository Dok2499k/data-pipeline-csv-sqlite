from __future__ import annotations
import logging
from dataclasses import dataclass
from typing import Iterable, Tuple

import pandas as pd
import numpy as np
from dateutil import parser as dtparser

logger = logging.getLogger(__name__)


@dataclass
class CleanStats:
    total_rows: int = 0
    dropped_null_amount: int = 0
    dropped_negative_amount: int = 0
    dropped_bad_date: int = 0
    dropped_duplicates: int = 0

    def as_dict(self):
        return self.__dict__.copy()


def _parse_date_to_iso(value: str) -> str | None:
    if pd.isna(value):
        return None
    string_date = str(value).strip()
    if not string_date:
        return None
    for kwargs in (dict(yearfirst=True), dict(dayfirst=True), dict()):
        try:
            dt = dtparser.parse(string_date, **kwargs)
            return dt.date().isoformat()
        except Exception:
            continue
    return None


def clean_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, CleanStats]:
    stats = CleanStats(total_rows=len(df))

    required_cols = {"transaction_id", "user_id", "transaction_date", "amount", "category"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = df.copy()
    df["transaction_date"] = df["transaction_date"].map(_parse_date_to_iso)

    mask_bad_date = df["transaction_date"].isna()
    stats.dropped_bad_date = int(mask_bad_date.sum())
    if stats.dropped_bad_date:
        logger.warning("Dropping %d rows due to invalid transaction_date", stats.dropped_bad_date)
    df = df[~mask_bad_date]

    mask_null_amt = df["amount"].isna()
    stats.dropped_null_amount = int(mask_null_amt.sum())
    if stats.dropped_null_amount:
        logger.warning("Dropping %d rows with null amount", stats.dropped_null_amount)
    df = df[~mask_null_amt]

    mask_neg_amt = df["amount"] < 0
    stats.dropped_negative_amount = int(mask_neg_amt.sum())
    if stats.dropped_negative_amount:
        logger.warning("Dropping %d rows with negative amount", stats.dropped_negative_amount)
    df = df[~mask_neg_amt]

    before = len(df)
    df = df.drop_duplicates(subset=["transaction_id"], keep="first")
    stats.dropped_duplicates = before - len(df)
    if stats.dropped_duplicates:
        logger.info("Removed %d duplicate transaction_id rows", stats.dropped_duplicates)

    # Enforce dtypes
    df = df.astype({
        "transaction_id": "string",
        "user_id": "int64",
        "transaction_date": "string",
        "amount": "float64",
        "category": "string",
    })

    return df, stats


def read_csv_and_clean(path: str, chunksize: int | None = None):

    reader = pd.read_csv(path, dtype={ 'transaction_id': str, 'user_id': 'Int64','transaction_date': str,
                                       'amount': np.float64, "category": str}, keep_default_na=True,
        na_values=["", "null", "None", "NaN"],
        chunksize=chunksize)

    if chunksize is None:
        reader = [reader]

    total_stats = CleanStats()
    for chunk in reader:
        clean_chunk, stats = clean_dataframe(chunk)
        for k, v in stats.as_dict().items():
            setattr(total_stats, k, getattr(total_stats, k) + v)
        yield clean_chunk