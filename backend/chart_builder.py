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

PALETTES = {
    "neon": ["#0ea5e9", "#6366f1", "#8b5cf6", "#d946ef", "#ec4899", "#f43f5e"],
    "high_contrast": ["#16a34a", "#1e3a8a", "#dc2626", "#15803d", "#1e40af", "#b91c1c"],
    "sunset": ["#c084fc", "#f97316", "#312e81", "#a855f7", "#ea580c", "#1e1b4b"],
    "twilight": ["#0d9488", "#f97316", "#1e3a8a", "#0f766e", "#ea580c", "#1e40af"]
}

CONT_SCALES = {
    "neon": ["#0ea5e9", "#6366f1", "#8b5cf6", "#d946ef", "#ec4899"],
    "high_contrast": ["#dcfce7", "#86efac", "#22c55e", "#16a34a", "#15803d"],
    "sunset": ["#f3e8ff", "#d8b4fe", "#c084fc", "#a855f7", "#7e22ce"],
    "twilight": ["#ccfbf1", "#5eead4", "#14b8a6", "#0d9488", "#0f766e"]
}

def apply_premium_layout(fig, theme="neon"):
    is_light = theme != "neon"
    text_color = "#0f172a" if is_light else "#E2E8F0"
    grid_color = "#e2e8f0" if is_light else "rgba(255,255,255,0.05)"
    
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=text_color),
        margin=dict(t=20, b=40, l=40, r=40),
        colorway=PALETTES.get(theme, PALETTES["neon"])
    )
    fig.update_xaxes(
        showgrid=True, gridwidth=1, gridcolor=grid_color,
        zeroline=False, showline=False
    )
    fig.update_yaxes(
        showgrid=True, gridwidth=1, gridcolor=grid_color,
        zeroline=False, showline=False
    )
    return fig

def build_pie(df, dim, measure, theme="neon"):
    agg = df.groupby(dim, as_index=False)[measure].sum()
    colors = PALETTES.get(theme, PALETTES["neon"])
    fig = px.pie(agg, names=dim, values=measure, hole=0.5, color_discrete_sequence=colors)
    fig.update_traces(textinfo='percent+label', textposition='inside')
    fig.update_layout(showlegend=False)
    return apply_premium_layout(fig, theme=theme)

def build_scatter(df, x_measure, y_measure, color_dim=None, theme="neon"):
    colors = PALETTES.get(theme, PALETTES["neon"])
    scale = CONT_SCALES.get(theme, CONT_SCALES["neon"])
    
    if color_dim:
        fig = px.scatter(df, x=x_measure, y=y_measure, color=color_dim, 
                         color_continuous_scale=scale, opacity=0.8, color_discrete_sequence=colors)
    else:
        fig = px.scatter(df, x=x_measure, y=y_measure, 
                         opacity=0.8, color_discrete_sequence=[colors[1]])
    
    line_color = '#ffffff' if theme != "neon" else 'rgba(255,255,255,0.2)'
    fig.update_traces(marker=dict(size=10, line=dict(width=1, color=line_color)))
    return apply_premium_layout(fig, theme=theme)

def build_matrix(df, dim1, dim2, measure, theme="neon"):
    # It's not a plotly figure, just a styled pandas dataframe 
    pt = pd.pivot_table(df, values=measure, index=dim1, columns=dim2, aggfunc='sum')
    return pt.style.background_gradient(cmap='Blues')

def build_combo(df, x_col, bar_measure, line_measure, theme="neon"):
    colors = PALETTES.get(theme, PALETTES["neon"])
    agg_df = df.copy()
    
    if pd.api.types.is_datetime64_any_dtype(agg_df[x_col]):
        agg_df[x_col] = agg_df[x_col].dt.to_period("M").dt.to_timestamp()
        
    agg_df = agg_df.groupby(x_col, as_index=False)[[bar_measure, line_measure]].sum()
    agg_df = agg_df.sort_values(x_col)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    fig.add_trace(
        go.Bar(x=agg_df[x_col], y=agg_df[bar_measure], name=bar_measure, marker_color=colors[0]),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=agg_df[x_col], y=agg_df[line_measure], name=line_measure, mode='lines+markers', line=dict(color=colors[2], width=4)),
        secondary_y=True,
    )
    
    fig.update_yaxes(title_text=bar_measure, secondary_y=False)
    fig.update_yaxes(title_text=line_measure, secondary_y=True)
    
    return apply_premium_layout(fig, theme=theme)

def build_heatmap(df, dim1, dim2, measure, theme="neon"):
    scale = CONT_SCALES.get(theme, CONT_SCALES["neon"])
    fig = px.density_heatmap(
        df, x=dim1, y=dim2, z=measure, 
        color_continuous_scale=scale
    )
    return apply_premium_layout(fig, theme=theme)

def build_geo(df, geo_col, measure, theme="neon"):
    loc_data = df.groupby(geo_col, as_index=False)[measure].sum()
    scale = CONT_SCALES.get(theme, CONT_SCALES["neon"])
    
    is_country = "country" in geo_col.lower()
    if is_country:
        fig = px.choropleth(
            loc_data,
            locations=geo_col,
            locationmode="country names",
            color=measure,
            color_continuous_scale=scale
        )
    else:
        # Fallback to a general map for regions/cities/states
        fig = px.choropleth(
            loc_data,
            locations=geo_col,
            locationmode="USA-states" if "state" in geo_col.lower() else "country names", # Plotly's choropleth is limited without geojson
            color=measure,
            color_continuous_scale=scale
        )
    return apply_premium_layout(fig, theme=theme)

def build_gauge(value, target, title, theme="neon"):
    colors = PALETTES.get(theme, PALETTES["neon"])
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        gauge={'axis': {'range': [0, target]},
               'bar': {'color': colors[2]},
               'bgcolor': "#e2e8f0" if theme != "neon" else "rgba(255,255,255,0.05)"}
    ))
    return apply_premium_layout(fig, theme=theme)

def build_funnel(df, stage_dim, measure, theme="neon"):
    stages = df.groupby(stage_dim, as_index=False)[measure].sum()
    stages = stages.sort_values(measure, ascending=False)
    colors = PALETTES.get(theme, PALETTES["neon"])
    
    fig = px.funnel(stages, x=measure, y=stage_dim, color=stage_dim, color_discrete_sequence=colors)
    fig.update_layout(showlegend=False)
    return apply_premium_layout(fig, theme=theme)

def build_treemap(df, dim_list, measure, theme="neon"):
    clean_df = df.copy()
    for d in dim_list:
        clean_df[d] = clean_df[d].fillna("Unknown")
        
    colors = PALETTES.get(theme, PALETTES["neon"])
    fig = px.treemap(clean_df, path=dim_list, values=measure, 
                     color=dim_list[0], color_discrete_sequence=colors)
    
    border_color = '#ffffff' if theme != "neon" else '#09090b'
    
    fig.update_traces(
        root_color="rgba(0,0,0,0)", 
        marker=dict(line=dict(color=border_color, width=2))
    )
    fig.update_layout(margin=dict(t=20, l=10, r=10, b=10))
    return apply_premium_layout(fig, theme=theme)

def recommend_chart_types(df, profiled_cols, theme="neon"):
    dates = profiled_cols.get("date_cols", [])
    dims = profiled_cols.get("dimension_cols", [])
    measures = profiled_cols.get("measure_cols", [])
    recs = []
    
    if not measures:
        return recs
        
    m_len = len(measures)
    d_len = len(dims)
    
    m0 = measures[0]
    m1 = measures[1 % m_len]
    m2 = measures[2 % m_len]
    m3 = measures[3 % m_len]
    
    if d_len > 0:
        first_dim = dims[0]
        # Check if the measure doesn't contain negative values and has a positive sum
        if df[first_dim].nunique(dropna=True) <= 8 and df[m0].min() >= 0 and df[m0].sum() > 0:
            recs.append({"type": "pie", "dim": first_dim, "measure": m0, "columns": [first_dim, m0]})
            
    if m_len >= 2:
        color_by = dims[0] if d_len > 0 else None
        recs.append({
            "type": "scatter", 
            "x": m0, 
            "y": m1, 
            "color": color_by,
            "columns": [m0, m1] + ([color_by] if color_by else [])
        })
        
    if d_len >= 2:
        recs.append({
            "type": "matrix", 
            "dim1": dims[0], 
            "dim2": dims[1], 
            "measure": m2,
            "columns": [dims[0], dims[1], m2]
        })
        
    x_axis_col = dates[0] if dates else (dims[0] if d_len > 0 else None)
    if x_axis_col and m_len >= 2:
        recs.append({
            "type": "combo", 
            "x": x_axis_col, 
            "bar": m0, 
            "line": m1,
            "columns": [x_axis_col, m0, m1]
        })
        
    if d_len >= 2:
        recs.append({
            "type": "heatmap", 
            "dim1": dims[0], 
            "dim2": dims[1], 
            "measure": m3,
            "columns": [dims[0], dims[1], m3]
        })
        
    geo_flags = {"country", "state", "region", "city", "latitude", "longitude"}
    location_col = None
    
    for col in df.columns:
        if col.lower() in geo_flags:
            location_col = col
            break
            
    if location_col:
        recs.append({"type": "geo", "geo_col": location_col, "measure": m1, "columns": [location_col, m1]})
        
    current_val = df[m0].sum()
    fake_target = current_val * 1.2 if current_val > 0 else 100
    recs.append({
        "type": "gauge", 
        "value": current_val, 
        "target": fake_target, 
        "title": f"Total {m0}",
        "columns": [m0]
    })
    
    funnel_hints = {"stage", "status", "step", "funnel"}
    funnel_dim = None
    if d_len > 0:
        for d in dims:
            if any(h in d.lower() for h in funnel_hints):
                funnel_dim = d
                break
        if not funnel_dim:
            funnel_dim = dims[0]
        recs.append({"type": "funnel", "dim": funnel_dim, "measure": m2, "columns": [funnel_dim, m2]})
        
    if d_len >= 2 and df[m3].min() >= 0 and df[m3].sum() > 0:
        recs.append({
            "type": "treemap", 
            "dims": [dims[0], dims[1]], 
            "measure": m3,
            "columns": [dims[0], dims[1], m3]
        })
        
    return recs
