import pandas as pd

def load_and_clean(filepath, time_col, lat_col, lon_col, type_col, block_col):
    """
    Load and clean the NYC Arrest dataset.

    Args:
        filepath (str): Path to CSV file
        time_col (str): Column name for datetime
        lat_col (str): Column name for latitude
        lon_col (str): Column name for longitude
        type_col (str): Column name for offense type
        block_col (str): Column name for borough/block

    Returns:
        pd.DataFrame: Cleaned dataframe with new features
    """
    # Load CSV
    df = pd.read_csv("NYPD_Arrest_Data_2023.csv")

    # Parse datetime
    df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Drop missing lat/lon
    df = df.dropna(subset=[lat_col, lon_col])

    # Add features
    df["hour"] = df[time_col].dt.hour
    df["dayofweek"] = df[time_col].dt.day_name()
    df["month"] = df[time_col].dt.month_name()

    return df
