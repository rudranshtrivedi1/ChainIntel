from pathlib import Path
import pandas as pd

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Find all CSV datasets
csv_files = sorted(RAW_DIR.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError(
        "No CSV files found in data/raw"
    )

summary = []
column_details = []

print("=" * 70)
print("CHAININTEL - DATA PROFILING SYSTEM")
print("=" * 70)

for file in csv_files:

    print(f"\nAnalysing: {file.name}")

    # Preserve postal codes as strings
    df = pd.read_csv(
        file,
        dtype={
            "customer_zip_code_prefix": "string",
            "seller_zip_code_prefix": "string",
            "geolocation_zip_code_prefix": "string"
        },
        low_memory=False
    )

    rows, columns = df.shape
    duplicates = df.duplicated().sum()
    missing_values = df.isna().sum().sum()

    missing_percentage = (
        missing_values / df.size * 100
        if df.size else 0
    )

    print(f"Records          : {rows:,}")
    print(f"Columns          : {columns}")
    print(f"Duplicate rows   : {duplicates:,}")
    print(f"Missing values   : {missing_values:,}")
    print(f"Missing percent  : {missing_percentage:.2f}%")

    summary.append({
        "dataset": file.name,
        "total_records": rows,
        "total_columns": columns,
        "duplicate_rows": duplicates,
        "missing_values": missing_values,
        "missing_percentage": round(missing_percentage, 2)
    })

    # Column-level analysis
    for column in df.columns:

        null_count = df[column].isna().sum()

        null_percentage = (
            null_count / rows * 100
            if rows else 0
        )

        column_details.append({
            "dataset": file.name,
            "column": column,
            "data_type": str(df[column].dtype),
            "unique_values": df[column].nunique(),
            "missing_values": null_count,
            "missing_percentage": round(null_percentage, 2)
        })

# Convert results into DataFrames
summary_df = pd.DataFrame(summary)
columns_df = pd.DataFrame(column_details)

# Export reports
summary_df.to_csv(
    REPORT_DIR / "dataset_summary.csv",
    index=False
)

columns_df.to_csv(
    REPORT_DIR / "column_quality_report.csv",
    index=False
)

# Final summary
print("\n" + "=" * 70)
print("DATA PROFILING COMPLETED")
print("=" * 70)

print(f"Datasets analysed : {len(csv_files)}")
print(
    f"Total records     : "
    f"{summary_df['total_records'].sum():,}"
)
print(
    f"Total duplicates  : "
    f"{summary_df['duplicate_rows'].sum():,}"
)

print("\nReports generated:")

print("1. reports/dataset_summary.csv")
print("2. reports/column_quality_report.csv")