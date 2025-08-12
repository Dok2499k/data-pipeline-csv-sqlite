# Data Pipeline Test Task (CSV → Cleaned Data → SQLite)

## Features
- Robust date normalization to ISO (YYYY-MM-DD) using `python-dateutil`
- Cleans data by dropping: null amounts, negative amounts, invalid dates, and duplicate `transaction_id`
- SQLite schema with useful indexes
- CLI with `init-db`, `load`, and `summary` commands
- Logging to console and rotating file under `./logs/app.log`

## Quickstart
```bash
  python -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt

  # Initialize DB
  python -m app.cli init-db --db data/transactions.db

  # Load from CSV (optionally, use --chunksize for large files)
  python -m app.cli load --db data/transactions.db path/to/transactions.csv --chunksize 50000

  # Show summary
  python -m app.cli summary --db data/transactions.db
```
## CSV Format
- Columns expected:
transaction_id (string),
user_id (integer),
transaction_date (string; various formats supported),
amount (float; may be null; negative values are dropped),
category (string),

## Notes
- Zero amounts are allowed (only values < 0 are dropped).
- Duplicate transactions are identified by transaction_id and the first occurrence is kept.
- The loader creates the DB dirs if needed and runs init-db automatically.

## Development
- Code is modular: etl.py for cleaning, db.py for storage, cli.py for interface, and logging_conf.py for logging.