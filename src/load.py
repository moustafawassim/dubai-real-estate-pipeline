import os
import pandas as pd
from sqlalchemy import create_engine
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


def main():
    print("Reading the clean CSV...")
    df = pd.read_csv(CSV_PATH, parse_dates=["instance_date"])
    print("Rows:", len(df))

    print("Connecting to the database...")
    engine = create_engine(DB_URL)

    print("Loading into the 'transactions' table... (this can take a minute)")
    df.to_sql("transactions", engine, if_exists="replace", index=False, chunksize=10_000)

    print("Done! ✅")


if __name__ == "__main__":
    main()