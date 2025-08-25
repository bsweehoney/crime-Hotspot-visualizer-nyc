# src/visualize.py

# use relative imports so it works whether you run as a module or import from notebooks
from .preprocess import load_and_clean
from .cluster import make_clusters
from .maps import make_folium_heatmap, make_cluster_map
from pathlib import Path

def main():
    # 0) ensure outputs/ exists
    Path("outputs").mkdir(exist_ok=True)

    # 1) Load data (adjust path if your CSV is elsewhere)
    df = load_and_clean(
        "NYPD_Arrest_Data_2023.csv",
        time_col="ARREST_DATE",
        lat_col="Latitude",
        lon_col="Longitude",
        type_col="OFNS_DESC",
        block_col="ARREST_BORO"
    )

    # 2) Cluster
    df_clusters = make_clusters(df, n_clusters=10)

    # 3) Visualize
    m1 = make_folium_heatmap(df_clusters)
    m1.save("outputs/nyc_heatmap.html")

    m2 = make_cluster_map(df_clusters, cluster_col="cluster_id")
    m2.save("outputs/nyc_clusters.html")

if __name__ == "__main__":
    main()
