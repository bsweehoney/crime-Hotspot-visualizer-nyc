# src/maps.py
import folium
from folium.plugins import HeatMap, MarkerCluster

def make_folium_heatmap(df, lat_col="Latitude", lon_col="Longitude",
                        radius=8, zoom_start=11, tiles="cartodbpositron"):
    df = df.dropna(subset=[lat_col, lon_col])
    m = folium.Map(location=[df[lat_col].mean(), df[lon_col].mean()],
                   zoom_start=zoom_start, tiles=tiles)
    HeatMap(df[[lat_col, lon_col]].values.tolist(), radius=radius).add_to(m)
    return m

def make_cluster_map(df, lat_col="Latitude", lon_col="Longitude",
                     cluster_col=None, zoom_start=11, tiles="cartodbpositron"):
    df = df.dropna(subset=[lat_col, lon_col])
    m = folium.Map(location=[df[lat_col].mean(), df[lon_col].mean()],
                   zoom_start=zoom_start, tiles=tiles)
    mc = MarkerCluster().add_to(m)
    for _, r in df.iterrows():
        popup = str(r[cluster_col]) if cluster_col and cluster_col in df.columns else ""
        folium.Marker([r[lat_col], r[lon_col]], popup=popup).add_to(mc)
    return m
