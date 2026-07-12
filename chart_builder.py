"""
chart_builder.py
Handles the generation of all the extra plotly charts for the dashboard.
It also contains the logic to figure out which charts actually make sense to show
based on the columns we have (so we don't try to plot a map without a country column).
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

def apply_premium_layout(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#94A3B8"),
        margin=dict(t=40, b=40, l=40, r=40)
    )
    fig.update_xaxes(
        showgrid=True, gridwidth=1, gridcolor="rgba(255,255,255,0.05)",
        zeroline=False, showline=False
    )
    fig.update_yaxes(
        showgrid=True, gridwidth=1, gridcolor="rgba(255,255,255,0.05)",
        zeroline=False, showline=False
    )
    return fig

def build_pie(df, dim, measure):
    # Donut chart usually looks a bit cleaner than a full pie
    fig = px.pie(df, names=dim, values=measure, hole=0.5, title=f"{measure} by {dim}", color_discrete_sequence=px.colors.sequential.Blues_r)
    fig.update_traces(textinfo='percent+label', textposition='inside')
    fig.update_layout(showlegend=False)
    return apply_premium_layout(fig)

def build_scatter(df, x_measure, y_measure, color_dim=None):
    title = f"{y_measure} vs {x_measure}"
    if color_dim:
        title += f" (colored by {color_dim})"
        
    fig = px.scatter(df, x=x_measure, y=y_measure, color=color_dim, title=title, 
                     color_continuous_scale="Blues", opacity=0.7)
    return apply_premium_layout(fig)

def build_matrix(df, dim1, dim2, measure):
    # It's not a plotly figure, just a styled pandas dataframe 
    # but we'll return it so app.py can render it with st.dataframe
    pt = pd.pivot_table(df, values=measure, index=dim1, columns=dim2, aggfunc='sum')
    return pt.style.background_gradient(cmap='Blues')

def build_combo(df, x_col, bar_measure, line_measure):
    # Group the data first so we don't get messy overlaps
    agg_df = df.copy()
    
    # If the x_col is a datetime, aggregate to month to avoid over-plotting
    if pd.api.types.is_datetime64_any_dtype(agg_df[x_col]):
        agg_df[x_col] = agg_df[x_col].dt.to_period("M").dt.to_timestamp()
        
    agg_df = agg_df.groupby(x_col, as_index=False)[[bar_measure, line_measure]].sum()
    
    # Sort for safety
    agg_df = agg_df.sort_values(x_col)

    
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Bars for the primary metric
    fig.add_trace(
        go.Bar(x=agg_df[x_col], y=agg_df[bar_measure], name=bar_measure, marker_color="#3B82F6"),
        secondary_y=False,
    )
    # Line for the secondary metric
    fig.add_trace(
        go.Scatter(x=agg_df[x_col], y=agg_df[line_measure], name=line_measure, mode='lines+markers', line=dict(color="#F59E0B", width=3)),
        secondary_y=True,
    )
    
    fig.update_layout(title_text=f"{bar_measure} and {line_measure} over {x_col}")
    fig.update_yaxes(title_text=bar_measure, secondary_y=False)
    fig.update_yaxes(title_text=line_measure, secondary_y=True)
    
    
    return apply_premium_layout(fig)

def build_heatmap(df, dim1, dim2, measure):
    fig = px.density_heatmap(
        df, x=dim1, y=dim2, z=measure, 
        color_continuous_scale='Blues', 
        title=f"Density of {measure}"
    )
    return apply_premium_layout(fig)

def build_geo(df, geo_col, measure):
    # Group by the location to get totals
    loc_data = df.groupby(geo_col, as_index=False)[measure].sum()
    
    
    # Assuming country names for now. If it's states or cities, this might get weird.
    # TODO: add better detection for US states vs countries
    fig = px.choropleth(
        loc_data,
        locations=geo_col,
        locationmode="country names",
        color=measure,
        title=f"{measure} Map"
    )
    return apply_premium_layout(fig)

def build_gauge(value, target, title):
    # Simple KPI dial
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={'text': title},
        gauge={'axis': {'range': [0, target]}}
    ))
    return apply_premium_layout(fig)

def build_funnel(df, stage_dim, measure):
    # Sort by the measure so the funnel looks right (biggest at top)
    stages = df.groupby(stage_dim, as_index=False)[measure].sum()
    stages = stages.sort_values(measure, ascending=False)
    
    fig = px.funnel(stages, x=measure, y=stage_dim, title=f"{measure} Funnel")
    return apply_premium_layout(fig)

def build_treemap(df, dim_list, measure):
    # Treemaps break if there are NaNs in the hierarchy path, so fill them
    clean_df = df.copy()
    for d in dim_list:
        clean_df[d] = clean_df[d].fillna("Unknown")
        
    fig = px.treemap(clean_df, path=dim_list, values=measure, title=f"{measure} Treemap", 
                     color=measure, color_continuous_scale="Blues")
    fig.update_layout(margin=dict(t=50, l=10, r=10, b=10))
    return apply_premium_layout(fig)


def recommend_chart_types(df, profiled_cols):
    """
    Looks at the available columns and decides which charts we can actually build.
    Returns a list of dicts that app.py uses to loop through and render.
    """
    dates = profiled_cols.get("date_cols", [])
    dims = profiled_cols.get("dimension_cols", [])
    measures = profiled_cols.get("measure_cols", [])
    
    recs = []
    
    # Need at least one metric to plot anything meaningful
    if not measures:
        return recs
        
    primary_metric = measures[0]
    
    # 1. Pie chart
    if len(dims) > 0:
        first_dim = dims[0]
        # Only suggest a pie if it won't be a crowded mess (<8 slices)
        if df[first_dim].nunique(dropna=True) <= 8:
            recs.append({"type": "pie", "dim": first_dim, "measure": primary_metric})
            
    # 2. Scatter plot
    if len(measures) >= 2:
        sec_metric = measures[1]
        color_by = dims[0] if dims else None
        recs.append({
            "type": "scatter", 
            "x": primary_metric, 
            "y": sec_metric, 
            "color": color_by
        })
        
    # 3. Matrix (Cross-tab)
    if len(dims) >= 2:
        recs.append({
            "type": "matrix", 
            "dim1": dims[0], 
            "dim2": dims[1], 
            "measure": primary_metric
        })
        
    # 4. Combo chart
    # Prefer time on the X axis if we have it, otherwise fallback to a dimension
    x_axis_col = dates[0] if dates else (dims[0] if dims else None)
    if x_axis_col and len(measures) >= 2:
        recs.append({
            "type": "combo", 
            "x": x_axis_col, 
            "bar": measures[0], 
            "line": measures[1]
        })
        
    # 5. Heatmap
    if len(dims) >= 2:
        recs.append({
            "type": "heatmap", 
            "dim1": dims[0], 
            "dim2": dims[1], 
            "measure": primary_metric
        })
        
    # 6. Geo Map
    # Look for obvious location columns
    geo_flags = {"country", "state", "region", "city", "latitude", "longitude"}
    location_col = None
    
    for col in df.columns:
        if col.lower() in geo_flags:
            location_col = col
            break
            
    if location_col:
        recs.append({"type": "geo", "geo_col": location_col, "measure": primary_metric})
        
    # 7. KPI Gauge
    current_val = df[primary_metric].sum()
    # If we don't have a real target, just fake one by adding 20% so the dial looks good
    fake_target = current_val * 1.2 if current_val > 0 else 100
    recs.append({
        "type": "gauge", 
        "value": current_val, 
        "target": fake_target, 
        "title": f"Total {primary_metric}"
    })
    
    # 8. Funnel
    funnel_hints = {"stage", "status", "step", "funnel"}
    stage_col = None
    
    for col in dims:
        if any(hint in col.lower() for hint in funnel_hints):
            stage_col = col
            break
            
    if stage_col:
        recs.append({"type": "funnel", "dim": stage_col, "measure": primary_metric})
        
    # 9. Treemap
    if len(dims) >= 2:
        recs.append({
            "type": "treemap", 
            "dims": dims[:3], # only grab up to 3 levels deep
            "measure": primary_metric
        })
        
    return recs
