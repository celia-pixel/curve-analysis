import os
import requests
import pandas as pd
from pathlib import Path

# OIS curve -- SOFR curve 
# Treasury curve -- 1m, 3m, 6m, 1y, 2y, 3y, 5y, 7y, 10y, 20y, 30y


# --------------------------------------------------
# Config
# --------------------------------------------------

START_DATE = "2015-01-01"
END_DATE = "2025-12-31"

FRED_API_KEY = os.getenv("FRED_API_KEY")
if FRED_API_KEY is None:
    raise ValueError("FRED_API_KEY environment variable not set.")

# Map FRED series IDs to nice column names
SERIES_MAP = {
    # OIS-ish / front-end policy side
    "SOFR": "sofr",
    "DFF": "fed_funds_effective",

    # Treasury constant maturity yields (daily, %)
    "DGS1MO": "ust_1m",
    "DGS3MO": "ust_3m",
    "DGS6MO": "ust_6m",
    "DGS1": "ust_1y",
    "DGS2": "ust_2y",
    "DGS3": "ust_3y",
    "DGS5": "ust_5y",
    "DGS7": "ust_7y",
    "DGS10": "ust_10y",
    "DGS20": "ust_20y",
    "DGS30": "ust_30y",
}


# --------------------------------------------------
# Helper function to fetch one FRED series
# --------------------------------------------------

def fetch_fred_series(series_id, start_date=START_DATE, end_date=END_DATE):
    """
    Fetch a single FRED series as a pandas Series indexed by date.
    Values are converted to float, NaNs for missing.
    """
    url = (
        "https://api.stlouisfed.org/fred/series/observations"
        f"?series_id={series_id}"
        f"&api_key={FRED_API_KEY}"
        f"&file_type=json"
        f"&observation_start={start_date}"
        f"&observation_end={end_date}"
    )

    resp = requests.get(url)
    resp.raise_for_status()
    data = resp.json()

    obs = data.get("observations", [])
    if not obs:
        print(f"Warning: no observations returned for {series_id}")
        return pd.Series(dtype=float)

    df = pd.DataFrame(obs)
    # 'date' and 'value' fields
    df["date"] = pd.to_datetime(df["date"])
    # Some values are "." for missing -> coerce to NaN
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    s = df.set_index("date")["value"]
    s.name = SERIES_MAP.get(series_id, series_id)
    return s


# --------------------------------------------------
# Main: fetch all series and save to CSV
# --------------------------------------------------

def main():
    series_list = list(SERIES_MAP.keys())
    series_data = []

    print("Fetching FRED series for curve analysis...\n")

    for fred_id in series_list:
        print(f"  → Fetching {fred_id} ...")
        s = fetch_fred_series(fred_id)
        series_data.append(s)

    # Combine into single DataFrame
    df = pd.concat(series_data, axis=1)

    # Sort index just in case
    df = df.sort_index()

    # Optional: drop rows where everything is NaN
    df = df.dropna(how="all")

    # Create data/ folder if not exist
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)

    out_path = data_dir / "curve_base_data.csv"
    df.to_csv(out_path, index_label="date")

    print("\n✅ Saved curve base data to:", out_path.resolve())
    print("Columns:", list(df.columns))


if __name__ == "__main__":
    main()