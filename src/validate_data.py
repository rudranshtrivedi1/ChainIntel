from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("CHAININTEL - DATA VALIDATION SYSTEM")
print("=" * 65)

# Load core datasets
orders = pd.read_csv(
    RAW_DIR / "olist_orders_dataset.csv"
)

items = pd.read_csv(
    RAW_DIR / "olist_order_items_dataset.csv"
)

customers = pd.read_csv(
    RAW_DIR / "olist_customers_dataset.csv"
)

products = pd.read_csv(
    RAW_DIR / "olist_products_dataset.csv"
)

sellers = pd.read_csv(
    RAW_DIR / "olist_sellers_dataset.csv"
)

payments = pd.read_csv(
    RAW_DIR / "olist_order_payments_dataset.csv"
)

reviews = pd.read_csv(
    RAW_DIR / "olist_order_reviews_dataset.csv"
)

results = []


def record_check(name, issues, severity="ERROR"):

    issues = int(issues)

    status = (
        "PASS" if issues == 0
        else "WARNING" if severity == "WARNING"
        else "FAIL"
    )

    print(f"{status:8} | {name}: {issues:,}")

    results.append({
        "validation_check": name,
        "issues_found": issues,
        "status": status
    })


# Primary key validation
print("\n1. PRIMARY KEY VALIDATION\n")

record_check(
    "Duplicate order IDs",
    orders["order_id"].duplicated().sum()
)

record_check(
    "Duplicate customer IDs",
    customers["customer_id"].duplicated().sum()
)

record_check(
    "Duplicate product IDs",
    products["product_id"].duplicated().sum()
)

record_check(
    "Duplicate seller IDs",
    sellers["seller_id"].duplicated().sum()
)

record_check(
    "Duplicate order item keys",
    items.duplicated(
        ["order_id", "order_item_id"]
    ).sum()
)

record_check(
    "Duplicate payment keys",
    payments.duplicated(
        ["order_id", "payment_sequential"]
    ).sum()
)

record_check(
    "Repeated review IDs",
    reviews["review_id"].duplicated().sum(),
    severity="WARNING"
)


# Foreign key validation
print("\n2. RELATIONSHIP VALIDATION\n")

record_check(
    "Orders with unknown customers",
    (~orders["customer_id"].isin(
        customers["customer_id"]
    )).sum()
)

record_check(
    "Items with unknown orders",
    (~items["order_id"].isin(
        orders["order_id"]
    )).sum()
)

record_check(
    "Items with unknown products",
    (~items["product_id"].isin(
        products["product_id"]
    )).sum()
)

record_check(
    "Items with unknown sellers",
    (~items["seller_id"].isin(
        sellers["seller_id"]
    )).sum()
)

record_check(
    "Payments with unknown orders",
    (~payments["order_id"].isin(
        orders["order_id"]
    )).sum()
)

record_check(
    "Reviews with unknown orders",
    (~reviews["order_id"].isin(
        orders["order_id"]
    )).sum()
)

record_check(
    "Orders without items",
    (~orders["order_id"].isin(
        items["order_id"]
    )).sum(),
    severity="WARNING"
)


# Financial data validation
print("\n3. FINANCIAL VALIDATION\n")

record_check(
    "Missing or negative product prices",
    (items["price"].isna()
     | (items["price"] < 0)).sum()
)

record_check(
    "Missing or negative freight values",
    (items["freight_value"].isna()
     | (items["freight_value"] < 0)).sum()
)

record_check(
    "Missing or negative payment values",
    (payments["payment_value"].isna()
     | (payments["payment_value"] < 0)).sum()
)


# Delivery date validation
print("\n4. DELIVERY DATE VALIDATION\n")

purchase_date = pd.to_datetime(
    orders["order_purchase_timestamp"],
    errors="coerce"
)

delivery_date = pd.to_datetime(
    orders["order_delivered_customer_date"],
    errors="coerce"
)

record_check(
    "Missing or invalid purchase dates",
    purchase_date.isna().sum()
)

record_check(
    "Delivery before purchase",
    (delivery_date < purchase_date).sum()
)

record_check(
    "Delivered orders without delivery dates",
    (
        (orders["order_status"] == "delivered")
        & delivery_date.isna()
    ).sum(),
    severity="WARNING"
)


# Customer review validation
print("\n5. CUSTOMER REVIEW VALIDATION\n")

record_check(
    "Invalid review scores",
    (~reviews["review_score"].isin(
        [1, 2, 3, 4, 5]
    )).sum()
)


# Export validation report
report = pd.DataFrame(results)

report.to_csv(
    REPORT_DIR / "validation_report.csv",
    index=False
)

print("\n" + "=" * 65)
print("VALIDATION COMPLETED")
print("=" * 65)

print(f"Total checks : {len(report)}")
print(f"Passed       : {(report['status'] == 'PASS').sum()}")
print(f"Warnings     : {(report['status'] == 'WARNING').sum()}")
print(f"Failed       : {(report['status'] == 'FAIL').sum()}")

print("\nReport saved: reports/validation_report.csv")