from __future__ import annotations
import argparse
import logging
from pathlib import Path

from .logging_config import setup_logging
from . import db as dbmod
from .etl import read_csv_and_clean


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="t_pipe",
        description="CSV → cleaned → SQLite pipeline with basic CLI",
    )
    parser.add_argument("--db", default="data/transactions.db", help="Path to SQLite DB file (default: data/transactions.db)")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="Logging level")

    sub_parser = parser.add_subparsers(dest="command", required=True)

    subparser_init = sub_parser.add_parser("init-db", help="Initialize the database schema")

    subparser_load = sub_parser.add_parser("load", help="Load CSV → clean → store in DB")
    subparser_load.add_argument("csv", help="Path to source CSV")
    subparser_load.add_argument("--chunksize", type=int, default=None, help="Optional pandas chunksize for large files")

    subparser_summary = sub_parser.add_parser("summary", help="Print basic summary from DB")

    return parser


def cmd_init_db(db_path: str) -> None:
    dbmod.init_db(db_path)


def cmd_load(db_path: str, csv_path: str, chunksize: int | None) -> None:
    logger = logging.getLogger("t_pipe.load")

    if not Path(csv_path).exists():
        raise SystemExit(f"CSV not found: {csv_path}")

    dbmod.init_db(db_path)

    total_inserted = 0
    total_rows = 0

    with dbmod.connect(db_path) as conn:
        for cleaned_chunk in read_csv_and_clean(csv_path, chunksize=chunksize):
            total_rows += len(cleaned_chunk)
            inserted = dbmod.insert_transactions(conn, cleaned_chunk)
            total_inserted += inserted
            logger.info("Inserted %d rows (running total: %d)", inserted, total_inserted)

    logger.info("Load completed. Rows after cleaning: %d. Inserted: %d.", total_rows, total_inserted)


def cmd_summary(db_path: str) -> None:
    from pprint import pprint
    with dbmod.connect(db_path) as conn:
        out = dbmod.get_summary(conn)
    pprint(out)


def main(argv: list[str] | None = None):
    parser = build_parser()
    args = parser.parse_args(argv)

    setup_logging(getattr(logging, args.log_level))

    if args.command == "init-db":
        cmd_init_db(args.db)
    elif args.command == "load":
        cmd_load(args.db, args.csv, args.chunksize)
    elif args.command == "summary":
        cmd_summary(args.db)
    else:
        parser.error("Unknown command")


if __name__ == "__main__":
    main()