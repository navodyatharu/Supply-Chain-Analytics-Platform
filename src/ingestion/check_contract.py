"""Check the raw file against config/data_contract.yaml."""
from pathlib import Path

import pandas as pd
import yaml

CONTRACT = Path("config/data_contract.yaml")


def main() -> None:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    src = contract["source"]
    df = pd.read_csv(src["path"], encoding=src["encoding"])

    cols = contract["columns"]
    expected = set(cols["keep"]) | set(cols["drop_pii"]) | set(cols["drop_low_value"])
    actual = set(df.columns)

    problems = []
    if df.shape[1] != src["expected_columns"]:
        problems.append(f"Column count {df.shape[1]} != {src['expected_columns']}")
    for c in sorted(expected - actual):
        problems.append(f"Missing column: {c}")
    for c in sorted(actual - expected):
        problems.append(f"Unexpected column: {c}")
    for c in contract["required_not_null"]:
        if c in df.columns and df[c].isna().any():
            problems.append(f"Nulls in required column {c}: {int(df[c].isna().sum())}")
    key = contract["unique_key"]
    if key in df.columns and not df[key].is_unique:
        problems.append(f"{key} is not unique")

    if problems:
        print("CONTRACT CHECK FAILED:")
        for p in problems:
            print(" -", p)
    else:
        print("Contract check passed: columns, required fields and key all OK.")


if __name__ == "__main__":
    main()