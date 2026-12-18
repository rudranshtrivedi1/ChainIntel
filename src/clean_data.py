from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

cleaning_log = []

print("=" * 65)
print("CHAININTEL - DATA CLEANING PIPELINE")
print("=" * 65)

# Load product category translations
translations = pd.read_csv(
    RAW_DIR / "product_category_name_translation.csv"
)

category_mapping = dict(zip(
    translations["product_category_name"],
    translations["product_category_name_english"]
))


# Process each dataset
for file in sorted(RAW_DIR.glob("*.csv")):

    print(f"\nProcessing: {file.name}")

    df = pd.read_csv(
        file,
        dtype={
            "customer_zip_code_prefix": "string",
            "seller_zip_code_prefix": "string",
            "geolocation_zip_code_prefix": "string"
        },
        low_memory=False
    )

    original_rows = len(df)

    # Remove identical geolocation records only
    if "geolocation" in file.name:
        df = df.drop_duplicates().copy()

    # Standardise postal codes
    for column in df.columns:

        if "zip_code_prefix" in column:
            df[column] = (
                df[column]
                .astype("string")
                .str.zfill(5)
            )

    # Clean orders and calculate delivery metrics
    if file.name == "olist_orders_dataset.csv":

        date_columns = [
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date"
        ]

        for column in date_columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

        purchase = df["order_purchase_timestamp"]
        approval = df["order_approved_at"]
        carrier = df["order_delivered_carrier_date"]
        delivery = df["order_delivered_customer_date"]
        estimated = df["order_estimated_delivery_date"]

        valid_delivery = (
            df["order_status"].eq("delivered")
            & purchase.notna()
            & delivery.notna()
            & delivery.ge(purchase)
        )

        df["delivery_eligible"] = (
            valid_delivery
            & estimated.notna()
        )

        # Total delivery duration
        df["delivery_days"] = (
            (delivery - purchase)
            .dt.total_seconds()
            .div(86400)
            .where(valid_delivery)
            .round(2)
        )

        # Approval duration
        df["approval_time_hours"] = (
            (approval - purchase)
            .dt.total_seconds()
            .div(3600)
            .where(approval.ge(purchase))
            .round(2)
        )

        # Seller processing duration
        df["processing_days"] = (
            (carrier - approval)
            .dt.total_seconds()
            .div(86400)
            .where(carrier.ge(approval))
            .round(2)
        )

        # Delivery transit duration
        df["transit_days"] = (
            (delivery - carrier)
            .dt.total_seconds()
            .div(86400)
            .where(
                valid_delivery
                & carrier.notna()
                & delivery.ge(carrier)
            )
            .round(2)
        )

        # Positive values mean late delivery
        df["delay_days"] = (
            delivery.dt.normalize()
            - estimated.dt.normalize()
        ).dt.days.where(
            df["delivery_eligible"]
        ).astype("Int64")

        # Missing means not eligible for evaluation
        df["late_delivery"] = (
            df["delay_days"]
            .gt(0)
            .astype("boolean")
        )

        # Calendar features
        df["order_date"] = purchase.dt.date
        df["order_year"] = purchase.dt.year
        df["order_month"] = purchase.dt.month

        df["order_day"] = purchase.dt.day_name()

        df["order_week"] = (
            purchase.dt.to_period("W-SUN")
            .dt.start_time
            .dt.date
        )

    # Clean product category information
    elif file.name == "olist_products_dataset.csv":

        original_category = df[
            "product_category_name"
        ]

        translated_category = (
            original_category.map(category_mapping)
        )

        df["product_category_english"] = (
            translated_category
            .fillna(original_category)
            .fillna("unknown")
        )

        df["category_translation_missing"] = (
            original_category.notna()
            & translated_category.isna()
        )

        df["product_category_name"] = (
            original_category.fillna("unknown")
        )

        # Product volume in cubic centimetres
        df["product_volume_cm3"] = (
            df["product_length_cm"]
            * df["product_height_cm"]
            * df["product_width_cm"]
        )

    # Calculate item-level freight metrics
    elif file.name == "olist_order_items_dataset.csv":

        df["item_total_value"] = (
            df["price"] + df["freight_value"]
        ).round(2)

        positive_price = df["price"].where(
            df["price"] > 0
        )

        df["freight_to_price_ratio"] = (
            df["freight_value"] / positive_price
        ).round(4)

        df["shipping_limit_date"] = pd.to_datetime(
            df["shipping_limit_date"],
            errors="coerce"
        )

    # Preserve individual review records
    elif file.name == "olist_order_reviews_dataset.csv":

        df.insert(
            0,
            "review_record_id",
            range(1, len(df) + 1)
        )

        df["review_creation_date"] = pd.to_datetime(
            df["review_creation_date"],
            errors="coerce"
        )

        df["review_answer_timestamp"] = pd.to_datetime(
            df["review_answer_timestamp"],
            errors="coerce"
        )

        df["satisfaction_category"] = (
            df["review_score"].map({
                1: "Very dissatisfied",
                2: "Dissatisfied",
                3: "Neutral",
                4: "Satisfied",
                5: "Very satisfied"
            })
        )

    # Customer repeat-purchase indicator
    elif file.name == "olist_customers_dataset.csv":

        df["customer_order_count"] = (
            df.groupby("customer_unique_id")[
                "customer_id"
            ].transform("nunique")
        )

        df["repeat_customer_flag"] = (
            df["customer_order_count"] > 1
        )

    # Save processed dataset
    output_file = PROCESSED_DIR / file.name

    df.to_csv(
        output_file,
        index=False
    )

    final_rows = len(df)

    cleaning_log.append({
        "dataset": file.name,
        "original_records": original_rows,
        "processed_records": final_rows,
        "records_removed": (
            original_rows - final_rows
        ),
        "processed_columns": len(df.columns)
    })

    print(f"Original records  : {original_rows:,}")
    print(f"Processed records : {final_rows:,}")
    print(f"Records removed   : {original_rows - final_rows:,}")
    print(f"Columns available : {len(df.columns)}")


# Generate cleaning report
report = pd.DataFrame(cleaning_log)

report.to_csv(
    REPORT_DIR / "cleaning_report.csv",
    index=False
)

print("\n" + "=" * 65)
print("DATA CLEANING COMPLETED")
print("=" * 65)

print(
    f"Original records  : "
    f"{report['original_records'].sum():,}"
)

print(
    f"Processed records : "
    f"{report['processed_records'].sum():,}"
)

print(
    f"Records removed   : "
    f"{report['records_removed'].sum():,}"
)

print("\nCleaned datasets: data/processed/")
print("Cleaning report: reports/cleaning_report.csv")