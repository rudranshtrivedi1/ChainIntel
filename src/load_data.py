from pathlib import Path
import csv
import pandas as pd
import psycopg2
from psycopg2 import sql

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

# Table loading order respects foreign keys
TABLES = {
    "olist_customers_dataset.csv":
        "dim_customer",

    "olist_sellers_dataset.csv":
        "dim_seller",

    "olist_products_dataset.csv":
        "dim_product",

    "olist_orders_dataset.csv":
        "fact_orders",

    "olist_order_items_dataset.csv":
        "fact_order_items",

    "olist_order_payments_dataset.csv":
        "fact_payments",

    "olist_order_reviews_dataset.csv":
        "fact_reviews",

    "olist_geolocation_dataset.csv":
        "dim_geolocation",

    "product_category_name_translation.csv":
        "category_translation"
}

# Expected row counts from cleaning report
cleaning_report = pd.read_csv(
    REPORT_DIR / "cleaning_report.csv"
)

expected_counts = dict(zip(
    cleaning_report["dataset"],
    cleaning_report["processed_records"]
))

print("=" * 65)
print("CHAININTEL - DATABASE LOADING SYSTEM")
print("=" * 65)

connection = psycopg2.connect(
    dbname="chainintel",
    host="/tmp"
)

load_results = []

try:

    with connection.cursor() as cursor:

        for filename, table in TABLES.items():

            file_path = DATA_DIR / filename

            print(f"\nLoading: {table}")

            # Prevent accidental duplicate imports
            cursor.execute(
                sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                    sql.Identifier("warehouse"),
                    sql.Identifier(table)
                )
            )

            existing_rows = cursor.fetchone()[0]

            if existing_rows != 0:
                raise RuntimeError(
                    f"{table} already contains data. "
                    "Import stopped to prevent duplication."
                )

            # Read CSV header
            with file_path.open(
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                columns = next(csv.reader(file))

            # Load using PostgreSQL COPY
            copy_query = sql.SQL(
                "COPY {}.{} ({}) "
                "FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
            ).format(
                sql.Identifier("warehouse"),
                sql.Identifier(table),
                sql.SQL(", ").join(
                    sql.Identifier(c)
                    for c in columns
                )
            )

            with file_path.open(
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                cursor.copy_expert(
                    copy_query.as_string(connection),
                    file
                )

            # Validate database row count
            cursor.execute(
                sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                    sql.Identifier("warehouse"),
                    sql.Identifier(table)
                )
            )

            actual = cursor.fetchone()[0]
            expected = int(expected_counts[filename])

            if actual != expected:
                raise ValueError(
                    f"Row count mismatch in {table}. "
                    f"Expected {expected}, got {actual}."
                )

            load_results.append({
                "table": table,
                "expected_records": expected,
                "loaded_records": actual,
                "status": "PASS"
            })

            print(f"Expected rows : {expected:,}")
            print(f"Loaded rows   : {actual:,}")
            print("Status        : PASS")

    connection.commit()

except Exception as error:

    connection.rollback()

    print("\nDATABASE LOADING FAILED")
    print(error)

    raise

finally:

    connection.close()


# Export loading validation report
report = pd.DataFrame(load_results)

report.to_csv(
    REPORT_DIR / "database_load_report.csv",
    index=False
)

print("\n" + "=" * 65)
print("DATABASE LOADING COMPLETED")
print("=" * 65)

print(f"Tables loaded : {len(report)}")

print(
    f"Total records : "
    f"{report['loaded_records'].sum():,}"
)

print("\nReport saved:")
print("reports/database_load_report.csv")