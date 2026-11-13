from pathlib import Path

import pandas as pd


# Locate the project directory containing this script.
project_dir = Path(__file__).resolve().parent

# Build the dataset path relative to the project directory.
data_path = (
    project_dir
    / "data"
    / "raw"
    / "swift_umdac_datathon_2026_fictitious_payment_data.zip"
)

# Check that the dataset exists before reading it.
if not data_path.is_file():
    raise FileNotFoundError(
        "Dataset not found.\n"
        "Place the inner dataset ZIP in the project's data/raw/ directory.\n"
        f"Expected path: {data_path}"
    )

# Read only the first 1,000 records for an initial inspection.
# Preserve empty strings, including blank anomaly labels.
# Read account and bank identifiers as text to preserve their formatting.
df = pd.read_csv(
    data_path,
    nrows=1000,
    keep_default_na=False,
    dtype={
        "ORDERING_ACCOUNT": str,
        "BENEFICIARY_ACCOUNT": str,
        "ORDERING_BIC8": str,
        "BENEFICIARY_BIC8": str,
    },
)

print("=== Dataset loaded successfully ===")
print(f"Records loaded: {df.shape[0]:,}")
print(f"Number of columns: {df.shape[1]}")

print("\n=== Column names ===")

for number, column in enumerate(df.columns, start=1):
    print(f"{number}. {column}")

# Display selected columns to keep the preview readable.
preview_columns = [
    "EPOCH_SECONDS",
    "CURRENCY_CODE",
    "USD_AMOUNT",
    "TRANSACTION_TYPE_CODE",
    "TOTAL_DURATION",
    "ORDERING_TYPE",
    "BENEFICIARY_TYPE",
    "ANOMALY_TYPE",
]

print("\n=== First five records: selected columns ===")
print(df[preview_columns].head().to_string(index=False))

print("\nNote: Only the first 1,000 records were loaded.")
print("This preview does not represent the full dataset.")