# app/streamlit_app.py
import os, sys
from pathlib import Path

import streamlit as st
import pandas as pd

# Try to import st_folium; show helpful error if missing
try:
    from streamlit_folium import st_folium
    HAVE_ST_FOLIUM = True
except ModuleNotFoundError:
    HAVE_ST_FOLIUM = False

from folium import Map, LayerControl
from folium.plugins import HeatMap
import folium
import streamlit.components.v1 as components

# repo-root on sys.path (so `src/...` works anywhere)
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# --- your modules ---
from src.preprocess import load_and_clean
from src.cluster import make_clusters

st.set_page_config(page_title="NYC Crime Hotspots", layout="wide")

# Sidebar inputs
st.sidebar.header("Data")
csv_rel = st.sidebar.text_input("CSV path (relative to repo root)", "data/NYPD_Arrest_Data_2023.csv")

st.sidebar.header("Map Options")
tiles_map = {
    "Carto Positron (light)": "cartodbpositron",
    "Carto DarkMatter": "cartodbdark_matter",
    "OpenStreetMap": "openstreetmap",
}
tiles_name = st.sidebar.selectbox("Basemap", list(tiles_map.keys()), index=0)

show_heat = st.sidebar.checkbox("Show heatmap", value=True)
show_clusters = st.sidebar.checkbox("Show cluster markers", value=False)

n_clusters = st.sidebar.slider("Number of clusters", 3, 30, 10, 1)
heat_radius = st.sidebar.slider("Heatmap point radius", 3, 25, 8, 1)
heat_blur = st.sidebar.slider("Heatmap blur", 5, 35, 15, 1)
heat_opacity = st.sidebar.slider("Heatmap min opacity", 0.0, 1.0, 0.3, 0.05)

st.sidebar.header("Performance")
sample_n = st.sidebar.number_input("Sample rows (0 = all)", min_value=0, step=5000, value=0)

# Resolve path
csv_path = (REPO_ROOT / csv_rel).resolve()
st.sidebar.caption(f"Resolved: `{csv_path}`")

# --- Diagnostics panel ---
with st.expander("🔎 Diagnostics", expanded=True):
    if not csv_path.exists():
        st.error("❌ CSV not found at that path. Fix the path in the sidebar.")
        st.stop()
    else:
        try:
            size_mb = csv_path.stat().st_size / (1024 * 1024)
            st.write(f"✅ File found. Size: **{size_mb:.2f} MB**")
        except Exception as e:
            st.warning(f"Could not read file size: {e}")

# Load and clean
with st.spinner("Loading & cleaning data…"):
    df = load_and_clean(
        str(csv_path),
        time_col="ARREST_DATE",
        lat_col="Latitude",
        lon_col="Longitude",
        type_col="OFNS_DESC",
        block_col="ARREST_BORO",
    )

with st.expander("🧱 Data preview & columns", expanded=False):
    st.write(df.head(10))
    st.code(f"Columns: {list(df.columns)}", language="text")
    # Ensure numeric coords
    before_nulls = df["Latitude"].isna().sum() + df["Longitude"].isna().sum() if "Latitude" in df and "Longitude" in df else None
    if "Latitude" in df and "Longitude" in df:
        df["Latitude"] = pd.to_numeric(df["Latitude"], errors="coerce")
        df["Longitude"] = pd.to_numeric(df["Longitude"], errors="coerce")
        after_nulls = df["Latitude"].isna().sum() + df["Longitude"].isna().sum()
        st.write(f"Nulls in coords — before: **{before_nulls}**, after coercion: **{after_nulls}**")

# Filters
st.sidebar.header("Filters")
sel_boros = None
if "ARREST_BORO" in df.columns:
    boros = sorted([b for b in df["ARREST_BORO"].dropna().unique()])
    sel_boros = st.sidebar.multiselect("Borough(s)", options=boros, default=boros)

# Offense filter
sel_offenses = None
if "OFNS_DESC" in df.columns:
    offenses = sorted([o for o in df["OFNS_DESC"].dropna().unique()])
    sel_offenses = st.sidebar.multiselect("Offense(s)", options=offenses, default=offenses)  # all by default

# Hour-of-day filter
if "hour" in df.columns:
    hour_vals = sorted(df["hour"].dropna().unique().tolist())
    informative = len(hour_vals) > 1  # more than one hour present?
    if informative:
        hr_min, hr_max = st.sidebar.select_slider(
            "Hour of day range",
            options=list(range(24)),
            value=(min(hour_vals), max(hour_vals)),
        )
    else:
        st.sidebar.caption("No time-of-day in dataset (all hours = 0). Showing all hours.")
        hr_min, hr_max = (0, 23)
else:
    hr_min, hr_max = (0, 23)

# Build mask
mask = pd.Series(True, index=df.index)
if sel_boros is not None:
    mask &= df["ARREST_BORO"].isin(sel_boros)
if sel_offenses is not None and len(sel_offenses) > 0:
    mask &= df["OFNS_DESC"].isin(sel_offenses)
if "hour" in df.columns:
    mask &= (df["hour"] >= hr_min) & (df["hour"] <= hr_max)

df_filt = df[mask].dropna(subset=["Latitude", "Longitude"]).copy()

# Optional sample
if sample_n and sample_n > 0 and len(df_filt) > sample_n:
    df_filt = df_filt.sample(sample_n, random_state=42).copy()

# KPIs
col1, col2, col3 = st.columns(3)
col1.metric("Rows after filter", f"{len(df_filt):,}")
col2.metric("Unique offenses", f"{df_filt['OFNS_DESC'].nunique() if 'OFNS_DESC' in df_filt else 0:,}")
col3.metric("Boroughs shown", f"{df_filt['ARREST_BORO'].nunique() if 'ARREST_BORO' in df_filt else 0:,}")

if df_filt.empty:
    st.warning("⚠️ No rows after filters (or no valid Latitude/Longitude). Try clearing filters and confirm column names match exactly 'Latitude' and 'Longitude'.")
    st.stop()

# Clustering (optional)
if show_clusters:
    try:
        df_filt = make_clusters(df_filt, n_clusters=n_clusters, random_state=42)
    except Exception as e:
        st.error(f"Clustering failed: {e}")
        show_clusters = False  # continue with heatmap

# Build map
center_lat = float(df_filt["Latitude"].mean())
center_lon = float(df_filt["Longitude"].mean())
m = Map(location=[center_lat, center_lon], zoom_start=11, tiles=tiles_map[tiles_name])

if show_heat:
    HeatMap(
        df_filt[["Latitude", "Longitude"]].dropna().values.tolist(),
        radius=heat_radius, blur=heat_blur, min_opacity=heat_opacity, name="Heatmap", show=True,
    ).add_to(m)

if show_clusters and "cluster_id" in df_filt:
    # simple colored dots by cluster
    for _, r in df_filt.iterrows():
        folium.CircleMarker(
            [r["Latitude"], r["Longitude"]],
            radius=3, color="blue", fill=True, fill_opacity=0.7,
        ).add_to(m)

LayerControl().add_to(m)

# Show map: primary method
rendered = False
if HAVE_ST_FOLIUM:
    try:
        st_folium(m, width=None, height=650)
        rendered = True
    except Exception as e:
        st.warning(f"st_folium failed, falling back to HTML embed. Error: {e}")

# Fallback renderer (works even if st_folium is buggy)
if not rendered:
    html = m.get_root().render()
    components.html(html, height=650, scrolling=False)

# Export buttons
st.subheader("Export")
export_path = REPO_ROOT / "outputs" / "nyc_map_current.html"
export_path.parent.mkdir(parents=True, exist_ok=True)
m.save(str(export_path))
st.download_button("Download current map as HTML", data=open(export_path, "rb").read(),
                   file_name="nyc_map.html", mime="text/html")
