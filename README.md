# Dubai Real Estate Sales Analysis

How do Dubai's most active areas compare with its most expensive ones? This Power BI report explores **683,797 property sales** from the cleaned Dubai Land Department dataset. Use the year slicer to compare transaction counts, prices per square metre and the mix of existing and off-plan properties.

## Dashboard Preview

![Dubai Real Estate Dashboard](screenshots/dashboard.png)

[Download Power BI Dashboard](dashboard/dubai_real_estate_dashboard.pbix)

## Findings

- Existing properties accounted for **52.78%** of sales by count. Off-plan properties accounted for **47.22%**, a gap of 5.56 percentage points.
- The average sale was **AED 2.53 million**. The average price per square metre gives each sale equal weight, so a large villa and a small apartment contribute equally to that figure.

## From source data to dashboard

1. [Explore the source data](notebooks/01_explore.ipynb) with Python and pandas.
2. [Clean the transactions](notebooks/02_clean.ipynb). Keep sales, deduplicate transaction IDs, require positive prices and areas, and remove rows without valid dates. Retain prices per square metre between the 1st and 99th percentiles.
3. [Load the cleaned CSV](src/load.py) into PostgreSQL 16 using SQLAlchemy and Docker Compose.
4. [Analyze sales in SQL](sql/01_exploratory_analysis.sql) and compare the Power BI measures with [validation queries](sql/02_validation.sql).

The figures below cover retained records for 2000–2026. The price filter excludes both extremes, so the totals describe the cleaned sample. The 2026 data covers only part of the year.

## Automated validation and logging

To check the full cleaned CSV without connecting to PostgreSQL, run this command from the project root after installing the dependencies.

```powershell
python src/load.py --validate-only
```

The loader checks for an empty dataset, missing required columns, blank or duplicate transaction IDs, and missing or invalid dates. Sale prices, prices per square metre and property areas must be finite numbers greater than zero. If validation fails, the loader reports the problem and exits before opening a database connection.

A normal run performs the same checks, then loads batches of 1,000 rows in one transaction. Duplicate IDs within the CSV fail validation. IDs already in PostgreSQL are skipped. If a batch fails, PostgreSQL rolls back the entire load.

The terminal and `logs/load.log` show progress after the first batch, every 25,000 rows and at completion. The final messages report elapsed time and, after a successful commit, how many rows were inserted or skipped. The log stays local.

## SQL validation

| Measure | PostgreSQL result | Power BI display |
|---|---:|---:|
| Transactions | 683,797 | 684K |
| Sales value (AED) | 1,727,358,050,837.00 | 1.73T |
| Average sale price (AED) | 2,526,126.98 | 2.53M |
| Average price per m² (AED) | 15,072.65 | 15.07K |

All four measures matched at the precision displayed in Power BI. The cleaned sample contained 683,797 distinct transaction IDs. SQL checks found no null IDs, prices or areas, and no nonpositive prices, prices per square metre or areas.

## Reproduce the analysis

You need Python, Docker Compose, Google Colab and Power BI Desktop. The source CSV is external to this repository. A different Dubai Land Department export may produce different results.

1. Upload the transactions CSV to Google Drive. Open the cleaning notebook in Colab, update the input and output paths, and run the cells. Copy the cleaned CSV to `data/processed/sales_clean.csv` under the repository root.
2. From the repository root in PowerShell, prepare the local environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

3. Set `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB` in your local `.env` file. Use a dedicated project database. Keep credentials out of Git.

```powershell
docker compose up -d
```

4. Once PostgreSQL is ready, load the CSV and run the checks. The loader reads the full CSV and inserts only new transaction IDs. Existing rows remain unchanged, including when a price changes. On an empty database it creates the table with a primary key on `transaction_id`.

```powershell
.\.venv\Scripts\python.exe src/load.py
Get-Content sql/02_validation.sql | docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1'
```

5. Open the PBIX in Power BI Desktop. To refresh the report, check the PostgreSQL connection in Data source settings, point it to your database on `localhost:5432` and enter your local credentials. Compare the cards with the query output using the same year range.
