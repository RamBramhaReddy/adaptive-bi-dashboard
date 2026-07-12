"""
Adaptive BI Dashboard — works with ANY number of connected datasets.
Upload N files -> auto-detect fact/lookup tables -> auto-join -> auto-build
KPIs/charts based on column types -> click chart -> AI vision insight
(Gemini/Grok, switchable).

Run:
    streamlit run app.py
"""
import streamlit as st
import pandas as pd
import plotly.express as px

from data_loader import load_datasets
from cleaner import clean_all
from model_builder import build_model, describe_model
from profiler import profile_columns
from streamlit_hook import get_ai_insight  # from vision_insight/ package
from chart_builder import (
    build_pie, build_scatter, build_matrix, build_combo, build_heatmap, 
    build_geo, build_gauge, build_funnel, build_treemap, recommend_chart_types,
    apply_premium_layout
)

st.set_page_config(page_title="Adaptive BI Dashboard", page_icon="\U0001F4CA", layout="wide")

# Inject Custom CSS for premium aesthetics
st.markdown("""
<style>
    @import url('https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css');
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Sleek gradient title */
    .stApp header {
        background-color: transparent !important;
    }
    
    h1 {
        background: -webkit-linear-gradient(45deg, #3B82F6, #8B5CF6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700 !important;
        margin-bottom: 0px !important;
        padding-bottom: 0px !important;
    }
    
    /* Ensure Streamlit containers don't collapse */
    .element-container { margin-bottom: 1rem; }
    
    /* Style Streamlit Bordered Containers to look like Tailwind Cards */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #1F2937 !important; /* bg-gray-800 */
        border: 1px solid #374151 !important; /* border-gray-700 */
        border-radius: 0.75rem !important; /* rounded-xl */
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05) !important; /* shadow-lg */
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        padding: 1rem !important;
    }
    
    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25) !important; /* shadow-2xl */
        transform: translateY(-2px);
    }
</style>
""", unsafe_allow_html=True)

st.title("\U0001F4CA Adaptive BI Dashboard")
st.caption("Upload any number of related datasets. Auto-detects relationships, builds visuals, gives AI insights.")

# ----------------------------------------------------------------------------
# 1. UPLOAD — any number of files
# ----------------------------------------------------------------------------
uploaded = st.sidebar.file_uploader(
    "Upload datasets (CSV/XLSX)", type=["csv", "xlsx", "xls"], accept_multiple_files=True
)

if not uploaded:
    st.info("Upload 1+ related datasets in the sidebar to begin.")
    st.stop()

datasets = {}
for f in uploaded:
    name = f.name.rsplit(".", 1)[0]
    df = pd.read_csv(f) if f.name.lower().endswith("csv") else pd.read_excel(f)
    df.columns = [str(c).strip() for c in df.columns]
    datasets[name] = df

# ----------------------------------------------------------------------------
# 1b. AUTO-CLEAN — trim whitespace, fix types, dedupe, flag missing/outliers
# ----------------------------------------------------------------------------
datasets, clean_reports = clean_all(datasets)

with st.sidebar.expander("\U0001F9F9 Data Cleaning Report", expanded=False):
    for rep in clean_reports:
        st.write(f"**{rep['dataset']}**")
        if rep["actions"]:
            for a in rep["actions"]:
                st.write(f"- {a}")
        else:
            st.write("- No cleaning needed")
        if rep["warnings"]:
            for w in rep["warnings"]:
                st.caption(f"\u26A0\uFE0F {w}")

# ----------------------------------------------------------------------------
# 2. AUTO-DETECT RELATIONSHIPS + BUILD MODEL
# ----------------------------------------------------------------------------
with st.sidebar.expander("\U0001F517 Detected Data Model", expanded=False):
    model_info = describe_model(datasets)
    st.write("**Table roles:**")
    st.json(model_info["roles"])
    st.write("**Relationships found:**")
    if model_info["relationships"]:
        st.dataframe(pd.DataFrame(model_info["relationships"]), use_container_width=True)
    else:
        st.write("No relationships detected — tables treated independently.")

merged_tables = build_model(datasets)

fact_options = list(merged_tables.keys())
selected_fact = st.sidebar.selectbox("Analyze table", fact_options)
df = merged_tables[selected_fact]

# ----------------------------------------------------------------------------
# 3. PROFILE COLUMNS
# ----------------------------------------------------------------------------
cols = profile_columns(df)
date_cols = cols["date_cols"]
dim_cols = cols["dimension_cols"]
measure_cols = cols["measure_cols"]

if not measure_cols:
    st.warning("No numeric measures detected in this table.")
    st.stop()

# ----------------------------------------------------------------------------
# 4. SIDEBAR FILTERS (slicers) — on detected dimensions
# ----------------------------------------------------------------------------
st.sidebar.divider()
st.sidebar.subheader("\U0001F50E Filters")
mask = pd.Series(True, index=df.index)

if date_cols:
    dcol = date_cols[0]
    df[dcol] = pd.to_datetime(df[dcol], errors="coerce")
    min_d, max_d = df[dcol].min(), df[dcol].max()
    dr = st.sidebar.date_input(f"{dcol} range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    if isinstance(dr, tuple) and len(dr) == 2:
        mask &= df[dcol].between(pd.to_datetime(dr[0]), pd.to_datetime(dr[1]))

for dcol in dim_cols[:4]:  # limit to first 4 dims to avoid clutter
    opts = sorted(df[dcol].dropna().unique().tolist())
    sel = st.sidebar.multiselect(dcol, opts, placeholder=f"All {dcol}")
    if sel:
        mask &= df[dcol].isin(sel)

fdf = df[mask].copy()

provider = st.sidebar.radio("AI Model for insights", ["gemini", "grok"], horizontal=True)

if fdf.empty:
    st.warning("No data matches filters.")
    st.stop()

# ----------------------------------------------------------------------------
# 5. KPI CARDS — one per detected measure (cap at 5)
# ----------------------------------------------------------------------------
st.subheader("Key Metrics")
kpi_cols = st.columns(min(len(measure_cols), 5))
for i, m in enumerate(measure_cols[:5]):
    val = f"{fdf[m].sum():,.0f}"
    card_html = f"""
    <div class="bg-gray-800 border border-gray-700 rounded-xl p-5 shadow-lg hover:shadow-2xl hover:-translate-y-1 transition-all duration-300">
        <h3 class="text-gray-400 text-sm font-semibold uppercase tracking-wider mb-2">{m}</h3>
        <p class="text-white text-3xl font-bold">{val}</p>
    </div>
    """
    kpi_cols[i].markdown(card_html, unsafe_allow_html=True)

st.divider()

# ----------------------------------------------------------------------------
# 6. TREND CHART (if a date column exists)
# ----------------------------------------------------------------------------
primary_measure = measure_cols[0]

if date_cols:
    st.subheader(f"{primary_measure} Trend")
    with st.container(border=True):
        dcol = date_cols[0]
        trend_df = fdf.copy()
        trend_df["Period"] = trend_df[dcol].dt.to_period("M").dt.to_timestamp()
        trend = trend_df.groupby("Period", as_index=False)[measure_cols[:3]].sum()
    
    # Use area chart for the primary measure for a more premium look
    if len(measure_cols[:3]) == 1:
        fig_trend = px.area(trend, x="Period", y=measure_cols[0], markers=True)
        fig_trend.update_traces(line_color="#3B82F6", fillcolor="rgba(59, 130, 246, 0.2)")
    else:
        fig_trend = px.line(trend, x="Period", y=measure_cols[:3], markers=True)
        fig_trend = apply_premium_layout(fig_trend)
        st.plotly_chart(fig_trend, use_container_width=True, key="trend_chart")
        get_ai_insight(fig_trend, key="trend", provider=provider,
                        question=f"Analyze the {primary_measure} trend over time. Note any spikes, drops, seasonality.")

st.divider()

# ----------------------------------------------------------------------------
# 7. BREAKDOWN CHARTS — one per detected dimension (cap at 4)
# ----------------------------------------------------------------------------
st.subheader("Breakdowns")
n_charts = min(len(dim_cols), 4)
if n_charts:
    chart_cols = st.columns(2)
    for i, dcol in enumerate(dim_cols[:n_charts]):
        with chart_cols[i % 2]:
            with st.container(border=True):
                st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>{primary_measure} by {dcol}</h3>", unsafe_allow_html=True)
                # Limit to 10 for cleaner display
                grp = fdf.groupby(dcol, as_index=False)[primary_measure].sum().sort_values(primary_measure, ascending=False).head(10)
                
                fig = px.bar(grp, x=primary_measure, y=dcol, orientation="h", color=primary_measure, color_continuous_scale="Blues")
                fig.update_layout(
                    yaxis={"categoryorder": "total ascending"}, 
                    coloraxis_showscale=False,
                    margin=dict(l=100)  # Add left margin for labels
                )
                fig = apply_premium_layout(fig)
                st.plotly_chart(fig, use_container_width=True, key=f"chart_{dcol}")
                get_ai_insight(fig, key=f"breakdown_{dcol}", provider=provider,
                                question=f"Analyze {primary_measure} by {dcol}. Call out top/bottom performers and any anomalies.")
else:
    st.write("No categorical dimensions detected for breakdown charts.")

st.divider()

# ----------------------------------------------------------------------------
# 8. DRILL-DOWN — cascading through first 2-3 dimensions (if available)
# ----------------------------------------------------------------------------
if len(dim_cols) >= 2:
    st.subheader("\U0001F50D Drill-Down")
    d_cols = st.columns(len(dim_cols[:3]))
    level_df = fdf
    for i, dcol in enumerate(dim_cols[:3]):
        with d_cols[i]:
            opts = ["(All)"] + sorted(level_df[dcol].dropna().unique().tolist())
            sel = st.selectbox(dcol, opts, key=f"drill_{dcol}")
            if sel != "(All)":
                level_df = level_df[level_df[dcol] == sel]

    dd1, dd2 = st.columns([1, 2])
    with dd1:
        for m in measure_cols[:3]:
            val = f"{level_df[m].sum():,.0f}"
            card_html = f"""
            <div class="bg-gray-800 border border-gray-700 rounded-xl p-4 shadow mb-4">
                <h3 class="text-gray-400 text-xs font-semibold uppercase tracking-wider mb-1">{m} (level)</h3>
                <p class="text-white text-2xl font-bold">{val}</p>
            </div>
            """
            st.markdown(card_html, unsafe_allow_html=True)
    with dd2:
        with st.container(border=True):
            last_dim = dim_cols[min(2, len(dim_cols) - 1)]
            st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>{primary_measure} by {last_dim}</h3>", unsafe_allow_html=True)
            gdf = level_df.groupby(last_dim, as_index=False)[primary_measure].sum().sort_values(primary_measure, ascending=False)
            fig_dd = px.bar(gdf, x=last_dim, y=primary_measure, color=primary_measure, color_continuous_scale="Purples")
            fig_dd.update_layout(coloraxis_showscale=False)
            fig_dd = apply_premium_layout(fig_dd)
            st.plotly_chart(fig_dd, use_container_width=True, key="drilldown_chart")

st.divider()

# ----------------------------------------------------------------------------
# 8b. MORE VISUALS
# ----------------------------------------------------------------------------
st.subheader("More Visuals")
recommendations = recommend_chart_types(fdf, cols)

if recommendations:
    grid_cols = st.columns(2)
    for i, rec in enumerate(recommendations):
        ctype = rec["type"]
        with grid_cols[i % 2]:
            with st.container(border=True):
                if ctype == "pie":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>{rec['measure']} by {rec['dim']}</h3>", unsafe_allow_html=True)
                    fig = build_pie(fdf, rec["dim"], rec["measure"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_pie_{i}")
                    get_ai_insight(fig, key=f"ai_pie_{i}", provider=provider)
                elif ctype == "scatter":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>{rec['y']} vs {rec['x']}</h3>", unsafe_allow_html=True)
                    fig = build_scatter(fdf, rec["x"], rec["y"], rec["color"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_scatter_{i}")
                    get_ai_insight(fig, key=f"ai_scatter_{i}", provider=provider)
                elif ctype == "matrix":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>Matrix: {rec['measure']}</h3>", unsafe_allow_html=True)
                    styled_df = build_matrix(fdf, rec["dim1"], rec["dim2"], rec["measure"])
                    st.dataframe(styled_df, use_container_width=True)
                elif ctype == "combo":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>Combo: {rec['bar']} & {rec['line']}</h3>", unsafe_allow_html=True)
                    fig = build_combo(fdf, rec["x"], rec["bar"], rec["line"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_combo_{i}")
                    get_ai_insight(fig, key=f"ai_combo_{i}", provider=provider)
                elif ctype == "heatmap":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>Density: {rec['measure']}</h3>", unsafe_allow_html=True)
                    fig = build_heatmap(fdf, rec["dim1"], rec["dim2"], rec["measure"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_heatmap_{i}")
                    get_ai_insight(fig, key=f"ai_heatmap_{i}", provider=provider)
                elif ctype == "geo":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>Geo Map: {rec['measure']}</h3>", unsafe_allow_html=True)
                    fig = build_geo(fdf, rec["geo_col"], rec["measure"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_geo_{i}")
                    get_ai_insight(fig, key=f"ai_geo_{i}", provider=provider)
                elif ctype == "gauge":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>{rec['title']}</h3>", unsafe_allow_html=True)
                    fig = build_gauge(rec["value"], rec["target"], rec["title"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_gauge_{i}")
                    get_ai_insight(fig, key=f"ai_gauge_{i}", provider=provider)
                elif ctype == "funnel":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>Funnel: {rec['measure']}</h3>", unsafe_allow_html=True)
                    fig = build_funnel(fdf, rec["dim"], rec["measure"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_funnel_{i}")
                    get_ai_insight(fig, key=f"ai_funnel_{i}", provider=provider)
                elif ctype == "treemap":
                    st.markdown(f"<h3 class='text-lg font-semibold text-gray-200 mb-2 text-center'>Treemap: {rec['measure']}</h3>", unsafe_allow_html=True)
                    fig = build_treemap(fdf, rec["dims"], rec["measure"])
                    st.plotly_chart(fig, use_container_width=True, key=f"more_treemap_{i}")
                    get_ai_insight(fig, key=f"ai_treemap_{i}", provider=provider)

st.divider()

# ----------------------------------------------------------------------------
# 9. RAW DATA + EXPORT
# ----------------------------------------------------------------------------
with st.expander("\U0001F4C4 View & export filtered data"):
    st.dataframe(fdf, use_container_width=True, height=350)
    st.download_button("Download CSV", fdf.to_csv(index=False).encode("utf-8"), "filtered_data.csv", "text/csv")
