import os
import pandas as pd
from sqlalchemy import create_engine, inspect
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import URL
from dotenv import load_dotenv

load_dotenv()

CSV_PATH = "data/processed/sales_clean.csv"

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


def load_transactions(df, conn):
    ids = df["transaction_id"]
    if ids.isna().any() or ids.str.strip().eq("").any():
        raise ValueError("CSV contains missing or blank transaction IDs.")

    # On a fresh database, create the empty table and its key before inserting.
    inspector = inspect(conn)
    if not inspector.has_table("transactions"):
        df.head(0).to_sql("transactions", conn, index=False, if_exists="fail")
        conn.exec_driver_sql("ALTER TABLE transactions ADD PRIMARY KEY (transaction_id)")
    elif inspector.get_pk_constraint("transactions")["constrained_columns"] != ["transaction_id"]:
        raise RuntimeError("Expected transactions to have transaction_id as its primary key.")

    return df.to_sql(
        "transactions",
        conn,
        if_exists="append",
        index=False,
        chunksize=1_000,
        method=insert_ignore_duplicates,
    )


def main():
    print("Reading the clean CSV...")
    df = pd.read_csv(
        CSV_PATH, parse_dates=["instance_date"], dtype={"transaction_id": str}
    )
    print("Rows:", len(df))
    if df.empty:
        print("No transactions to load.")
        return

    engine = create_engine(DB_URL)
    print("Inserting new transactions...")
    # Commit all batches together, or roll back the load if any batch fails.
    with engine.begin() as conn:
        inserted = load_transactions(df, conn)

    print(f"New transactions inserted: {inserted}")
    print(f"Rows skipped due to duplicate IDs: {len(df) - inserted}")


if __name__ == "__main__":
    main()
