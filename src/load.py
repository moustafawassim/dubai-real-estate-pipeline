import argparse
import logging
from pathlib import Path
from time import monotonic

import os

import pandas as pd
from sqlalchemy import create_engine, inspect
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import URL
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data/processed/sales_clean.csv"
LOG = logging.getLogger(__name__)
BATCH_SIZE = 1_000

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("POSTGRES_USER"),
    password=os.getenv("POSTGRES_PASSWORD"),
    host="localhost",
    port=5432,
    database=os.getenv("POSTGRES_DB")
)


def insert_ignore_duplicates(table, conn, keys, data_iter):
    rows = [dict(zip(keys, row)) for row in data_iter]
    if not rows:
        return 0

    statement = insert(table.table).values(rows).on_conflict_do_nothing(
        index_elements=["transaction_id"]
    )
    return conn.execute(statement).rowcount


class ValidationError(ValueError):
    pass


def validate_transactions(df):
    numeric = ("actual_worth", "meter_sale_price", "procedure_area")
    missing = {"transaction_id", "instance_date", *numeric} - set(df.columns)
    if missing:
        raise ValidationError(f"Missing columns: {sorted(missing)}")
    if df.empty:
        raise ValidationError("CSV contains no rows")

    ids = df["transaction_id"].astype("string").str.strip()
    issues = {
        "missing or blank IDs": ids.fillna("").eq("").sum(),
        "duplicate IDs within CSV (extra rows)": ids.dropna().duplicated().sum(),
    }
    dates = pd.to_datetime(df["instance_date"], errors="coerce")
    issues["missing or invalid dates"] = dates.isna().sum()
    for column in numeric:
        values = pd.to_numeric(df[column], errors="coerce")
        issues[f"invalid {column}"] = (
            values.isna() | (values <= 0) | (values == float("inf"))
        ).sum()
        df[column] = values

    errors = [f"{name}: {count}" for name, count in issues.items() if count]
    if errors:
        raise ValidationError("; ".join(errors))
    df["transaction_id"] = ids
    df["instance_date"] = dates
    LOG.info("Validation passed for %s rows", f"{len(df):,}")


def load_transactions(df, conn):
    """Load a validated DataFrame inside the caller's transaction."""
    # On a fresh database, create the empty table and its key before inserting.
    inspector = inspect(conn)
    if not inspector.has_table("transactions"):
        df.head(0).to_sql("transactions", conn, index=False, if_exists="fail")
        conn.exec_driver_sql("ALTER TABLE transactions ADD PRIMARY KEY (transaction_id)")
    elif inspector.get_pk_constraint("transactions")["constrained_columns"] != ["transaction_id"]:
        raise RuntimeError("Expected transactions to have transaction_id as its primary key.")

    processed = 0
    total = len(df)

    def insert_batch(table, connection, keys, data_iter):
        nonlocal processed
        count = insert_ignore_duplicates(table, connection, keys, data_iter)
        processed = min(total, processed + BATCH_SIZE)
        if processed == total or processed == BATCH_SIZE or processed % (25 * BATCH_SIZE) == 0:
            LOG.info("Processed %s / %s rows (%.1f%%)", f"{processed:,}", f"{total:,}",
                     100 * processed / total)
        return count

    return df.to_sql(
        "transactions",
        conn,
        if_exists="append",
        index=False,
        chunksize=BATCH_SIZE,
        method=insert_batch,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate-only", action="store_true",
                        help="Check the CSV without connecting to PostgreSQL")
    args = parser.parse_args()
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(
            log_dir / "load.log", encoding="utf-8")],
    )
    start = monotonic()
    stage = "reading CSV"
    try:
        LOG.info("Reading %s", CSV_PATH.name)
        df = pd.read_csv(CSV_PATH, dtype={"transaction_id": str})
        stage = "validating CSV"
        validate_transactions(df)
        if args.validate_only:
            LOG.info("Validation only. Database untouched.")
            return 0

        stage = "loading PostgreSQL"
        engine = create_engine(DB_URL, hide_parameters=True)
        with engine.begin() as conn:
            inserted = load_transactions(df, conn)
        LOG.info("Committed: %s inserted, %s existing IDs skipped", inserted, len(df) - inserted)
        return 0
    except ValidationError as exc:
        LOG.error("Validation failed. Database untouched. %s", exc)
        return 1
    except Exception as exc:
        # Avoid writing SQL parameters, source records or credentials to disk.
        LOG.error("Failed while %s (%s)", stage, type(exc).__name__)
        return 1
    finally:
        LOG.info("Elapsed: %.1f seconds", monotonic() - start)


if __name__ == "__main__":
    raise SystemExit(main())
