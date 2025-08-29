# src/cluster.py
import pandas as pd
from sklearn.cluster import KMeans

def make_clusters(
    df: pd.DataFrame,
    n_clusters: int = 10,
    lat_col: str = "Latitude",
    lon_col: str = "Longitude",
    random_state: int = 42,
) -> pd.DataFrame:
    """
    Run KMeans on latitude/longitude and return a copy with 'cluster_id' column.
    Rows with missing coords are dropped for clustering, then merged back.
    """
    if not {lat_col, lon_col}.issubset(df.columns):
        raise ValueError(f"Expected columns {lat_col!r} and {lon_col!r} in df")

    work = df[[lat_col, lon_col]].dropna().copy()
    if work.empty:
        out = df.copy()
        out["cluster_id"] = pd.NA
        return out

    km = KMeans(n_clusters=n_clusters, n_init="auto", random_state=random_state)
    labels = km.fit_predict(work[[lat_col, lon_col]])

    out = df.copy()
    out.loc[work.index, "cluster_id"] = labels
    out["cluster_id"] = out["cluster_id"].astype("Int64")
    return out
