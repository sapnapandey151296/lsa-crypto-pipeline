import json, glob
import pandas as pd

files = sorted(glob.glob("data/raw/*.json"))
frames = []
for f in files:
    payload = json.load(open(f, encoding="utf-8"))
    df = pd.DataFrame(payload["data"])
    df["extracted_at"] = payload["extracted_at"]
    frames.append(df)
raw = pd.concat(frames, ignore_index=True)
print (raw)

print(f"Shape of the raw DataFrame: {raw.shape[0]} rows, {raw.shape[1]} columns")
print(f"Data types of each column:")
print(raw.dtypes)
print(f"Count of missing values per column (sorted descending):")
print(raw.isna().sum().sort_values(ascending=False).head(10))
print(f"Value counts for the 'id' column:")
print(raw["id"].value_counts().head())