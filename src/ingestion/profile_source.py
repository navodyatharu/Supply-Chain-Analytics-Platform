"""Profile the raw DataCo file and save the facts to a JSON report."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RAW_FILE = Path("data/raw/DataCoSupplyChainDataset.csv")
OUT_FILE = Path("reports/data_quality/source_profile.json")
ENCODING = "latin-1"  # DataCo is not UTF-8

# Columns that identify real people. They must NOT go into analytics.
PII_COLUMNS = [
    "Customer Email", "Customer Fname", "Customer Lname",
    "Customer Password", "Customer Street",
]


def sha256_of_file(path: Path) -> str:
    """Fingerprint of the file. If one byte changes, the hash changes."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):  # read 1 MB at a time
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    df = pd.read_csv(RAW_FILE, encoding=ENCODING)

    profile = {
        "profiled_at_utc": datetime.now(timezone.utc).isoformat(),
        "file": {
            "name": RAW_FILE.name,
            "size_bytes": RAW_FILE.stat().st_size,
            "sha256": sha256_of_file(RAW_FILE),
            "encoding": ENCODING,
        },
        "shape": {"rows": len(df), "columns": df.shape[1]},
        "columns": {c: str(t) for c, t in df.dtypes.items()},
        "null_counts": {c: int(n) for c, n in df.isna().sum().items() if n > 0},
        "fully_duplicated_rows": int(df.duplicated().sum()),
        "keys": {
            "order_item_id_unique": bool(df["Order Item Id"].is_unique),
            "distinct_orders": int(df["Order Id"].nunique()),
            "distinct_customers": int(df["Customer Id"].nunique()),
            "distinct_products": int(df["Product Card Id"].nunique()),
        },
        "pii_columns_present": [c for c in PII_COLUMNS if c in df.columns],
        "order_status_counts": df["Order Status"].value_counts().to_dict(),
    }

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(profile, indent=2), encoding="utf-8")

    print(f"Rows: {profile['shape']['rows']:,}  Columns: {profile['shape']['columns']}")
    print(f"Distinct orders: {profile['keys']['distinct_orders']:,}")
    print(f"Order Item Id unique: {profile['keys']['order_item_id_unique']}")
    print(f"Duplicate rows: {profile['fully_duplicated_rows']}")
    print(f"Report saved to {OUT_FILE}")


if __name__ == "__main__":
    main()
    