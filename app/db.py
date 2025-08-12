from __future__ import annotations
import logging
import sqlite3
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    user_id        INTEGER NOT NULL,
    transaction_date TEXT NOT NULL,
    amount         REAL NOT NULL,
    category       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_transactions_user ON transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
"""


def connect(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def init_db(db_path: str):
    with connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        logger.info("Initialized DB schema at %s", db_path)


def insert_transactions(conn: sqlite3.Connection, df: pd.DataFrame, batch_size: int = 1000):
    rows = df[["transaction_id", "user_id", "transaction_date", "amount", "category"]].values.tolist()
    total = 0
    with conn:
        for i in range(0, len(rows), batch_size):
            chunk = rows[i : i + batch_size]
            try:
                conn.executemany(
                    """
                        INSERT INTO transactions(transaction_id, user_id, transaction_date, amount, category)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                    chunk,
                )
            except sqlite3.IntegrityError as e:
                logger.error("Integrity error during insert: %s", e)
            total += len(chunk)
    return total


def get_summary(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Total number of transactions
    cur.execute("SELECT COUNT(*) FROM transactions")
    total_t = cur.fetchone()[0]

    # Total and average amount per category
    cur.execute(
        """
        SELECT category, COUNT(*) AS n, SUM(amount) AS total_amount, AVG(amount) AS avg_amount
        FROM transactions
        GROUP BY category
        ORDER BY total_amount DESC
        """
    )
    per_category = []
    for category, count, total_amt, avg_amt in cur.fetchall():
        per_category.append({
            "category": category,
            "count": count,
            "total_amount": float(total_amt or 0),
            "avg_amount": float(avg_amt or 0),
        })

    # Date range
    cur.execute("SELECT MIN(transaction_date), MAX(transaction_date) FROM transactions")
    date_min, date_max = cur.fetchone()

    return {
        "total_transactions": total_t,
        "per_category": per_category,
        "date_range": {"min": date_min, "max": date_max},
    }