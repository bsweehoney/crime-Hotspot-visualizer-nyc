import pandas as pd

def load_and_clean(filepath, time_col, lat_col, lon_col, type_col, block_col):
    """
    Load and clean the NYC Arrest dataset.
    """
    # Load CSV from the provided path (do NOT hard-code)
    df = pd.read_csv(filepath)

    # Parse datetime
    df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Drop rows missing required coords or timestamp
    df = df.dropna(subset=[lat_col, lon_col, time_col])

    # Optional: basic column sanity (no-op if already present)
    for col in [type_col, block_col]:
        if col not in df.columns:
            df[col] = pd.NA

    # Add features
    df["hour"] = df[time_col].dt.hour
    df["dayofweek"] = df[time_col].dt.day_name()
    df["month"] = df[time_col].dt.month_name()

    return df
