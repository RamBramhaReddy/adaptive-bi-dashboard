from fastapi import FastAPI, UploadFile, File, Form, Body, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
import pandas as pd
import json
import db_connector
from pydantic import BaseModel

from cleaner import clean_all
from model_builder import build_model, describe_model
from profiler import profile_columns
from llm_router import analyze_chart, analyze_dashboard_data, Provider
from chart_builder import (
    build_pie, build_scatter, build_combo, build_heatmap, 
    build_geo, build_gauge, build_funnel, build_treemap, recommend_chart_types,
    PALETTES, apply_premium_layout
)

app = FastAPI(title="Adaptive BI Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global in-memory state for simplicity in this prototype
CURRENT_STATE = {
    "datasets": {},
    "merged_tables": {},
    "model_info": {},
    "column_sources": {}
}

class ConnectDBRequest(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str

class LoadTableRequest(BaseModel):
    tables: List[str]

class RefreshRequest(BaseModel):
    tables: List[str]

@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    global CURRENT_STATE
    datasets = {}
    for f in files:
        name = f.filename.rsplit(".", 1)[0]
        if f.filename.lower().endswith("csv"):
            df = pd.read_csv(f.file)
            df.columns = [str(c).strip() for c in df.columns]
            datasets[name] = df
        else:
            # Read all sheets
            xls = pd.read_excel(f.file, sheet_name=None)
            for sheet_name, df in xls.items():
                df.columns = [str(c).strip() for c in df.columns]
                if len(xls) == 1:
                    datasets[name] = df
                else:
                    datasets[sheet_name] = df

    # Auto-clean
    datasets, clean_reports = clean_all(datasets)
    
    # Build model
    model_info = describe_model(datasets)
    merged_tables, column_sources = build_model(datasets)
    model_info["column_sources"] = column_sources
    
    CURRENT_STATE["datasets"] = datasets
    CURRENT_STATE["merged_tables"] = merged_tables
    CURRENT_STATE["model_info"] = model_info
    CURRENT_STATE["column_sources"] = column_sources

    # Provide initial schema for the default fact table
    fact_tables = list(merged_tables.keys())
    if not fact_tables:
        raise HTTPException(status_code=400, detail="No fact tables could be built.")
        
    return {
        "status": "success",
        "fact_tables": fact_tables,
        "clean_reports": clean_reports,
        "model_info": model_info
    }

@app.post("/api/connect_db")
async def connect_db(req: ConnectDBRequest):
    try:
        db_connector.connect(req.host, req.port, req.user, req.password, req.database)
        tables = db_connector.list_tables()
        return {"status": "success", "tables": tables}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/load_table")
async def load_table(req: LoadTableRequest):
    global CURRENT_STATE
    try:
        datasets = db_connector.fetch_multiple_tables(req.tables)
        
        # Pull explicit relationships from DB schema
        explicit_relationships = []
        for table in req.tables:
            fks = db_connector.get_foreign_keys(table)
            for fk in fks:
                if fk['referred_table'] in req.tables:
                    explicit_relationships.append({
                        "left": table,
                        "right": fk['referred_table'],
                        "left_col": fk['constrained_columns'][0],
                        "right_col": fk['referred_columns'][0],
                        "confidence": 1.0
                    })
        
        # Auto-clean
        datasets, clean_reports = clean_all(datasets)
        
        # Build model using real FKs
        model_info = describe_model(datasets, explicit_relationships=explicit_relationships)
        merged_tables, column_sources = build_model(datasets, explicit_relationships=explicit_relationships)
        model_info["column_sources"] = column_sources
        
        CURRENT_STATE["datasets"] = datasets
        CURRENT_STATE["merged_tables"] = merged_tables
        CURRENT_STATE["model_info"] = model_info
        CURRENT_STATE["column_sources"] = column_sources

        fact_tables = list(merged_tables.keys())
        if not fact_tables:
            raise HTTPException(status_code=400, detail="No fact tables could be built.")
            
        return {
            "status": "success",
            "fact_tables": fact_tables,
            "clean_reports": clean_reports,
            "model_info": model_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/refresh")
async def refresh_data(req: RefreshRequest):
    # Same logic as load_table but meant for polling
    return await load_table(LoadTableRequest(tables=req.tables))

@app.get("/api/schema/{table_name}")
async def get_schema(table_name: str):
    if table_name not in CURRENT_STATE["merged_tables"]:
        raise HTTPException(status_code=404, detail="Table not found")
        
    df = CURRENT_STATE["merged_tables"][table_name]
    cols = profile_columns(df)
    
    # Need to send dimension options for filters
    filter_options = {}
    for dcol in cols["dimension_cols"]:
        filter_options[dcol] = sorted([x for x in df[dcol].unique() if pd.notna(x)])
        
    date_range = {}
    if cols["date_cols"]:
        dcol = cols["date_cols"][0]
        # Ensure it's datetime
        temp_date = pd.to_datetime(df[dcol], errors="coerce")
        if not temp_date.dropna().empty:
            date_range = {
                "col": dcol,
                "min": temp_date.min().isoformat(),
                "max": temp_date.max().isoformat()
            }
        
    return {
        "profiled_cols": cols,
        "filter_options": filter_options,
        "date_range": date_range
    }

@app.post("/api/data/{table_name}")
async def get_data(table_name: str, payload: dict = Body(...)):
    if table_name not in CURRENT_STATE["merged_tables"]:
        raise HTTPException(status_code=404, detail="Table not found")
    
    theme = payload.get("theme", "plotly")
    df = CURRENT_STATE["merged_tables"][table_name].copy()
    
    # Apply filters
    filters = payload.get("filters", {})
    mask = pd.Series(True, index=df.index)
    
    for dcol, values in filters.items():
        if isinstance(values, list) and len(values) > 0:
            mask &= df[dcol].isin(values)
        elif isinstance(values, dict) and "start" in values and "end" in values:
            df[dcol] = pd.to_datetime(df[dcol], errors="coerce")
            mask &= df[dcol].between(pd.to_datetime(values["start"]), pd.to_datetime(values["end"]))
            
    fdf = df[mask]
    
    # Compute KPIs
    # MUST run profiler on the full df so column classification (e.g. measure vs dimension)
    # is stable, even if the filter reduces fdf to 1 row!
    cols = profile_columns(df)
    kpis = {}
    for m in cols["measure_cols"][:5]:
        kpis[m] = float(fdf[m].sum())
        
    # Calculate cascading filter options
    filter_options = {}
    for dcol in cols["dimension_cols"]:
        col_mask = pd.Series(True, index=df.index)
        for dcol_other, values in filters.items():
            if dcol_other == dcol:
                continue
            if isinstance(values, list) and len(values) > 0:
                col_mask &= df[dcol_other].isin(values)
            elif isinstance(values, dict) and "start" in values and "end" in values:
                df[dcol_other] = pd.to_datetime(df[dcol_other], errors="coerce")
                col_mask &= df[dcol_other].between(pd.to_datetime(values["start"]), pd.to_datetime(values["end"]))
        
        valid_values = df[col_mask][dcol].dropna().unique().tolist()
        filter_options[dcol] = sorted(valid_values)

    # We won't return all rows to prevent payload bloat, maybe just 100 for preview
    preview = fdf.head(100).fillna("").to_dict(orient="records")
    
    # Also generate the charts based on recommendations
    charts = []
    recs = recommend_chart_types(fdf, cols, theme=theme)
    primary_measure = cols["measure_cols"][0] if cols["measure_cols"] else None
    
    if primary_measure and cols["date_cols"]:
        dcol = cols["date_cols"][0]
        trend_df = fdf.copy()
        trend_df["Period"] = pd.to_datetime(trend_df[dcol], errors="coerce").dt.to_period("M").dt.to_timestamp()
        trend = trend_df.groupby("Period", as_index=False)[cols["measure_cols"][:3]].sum()
        
        import plotly.express as px
        colors = PALETTES.get(theme, PALETTES["neon"])
        
        if len(cols["measure_cols"][:3]) == 1:
            fig_trend = px.area(trend, x="Period", y=cols["measure_cols"][0], markers=True, color_discrete_sequence=colors)
            fig_trend.update_traces(line_color=colors[0])
        else:
            fig_trend = px.line(trend, x="Period", y=cols["measure_cols"][:3], markers=True, color_discrete_sequence=colors)
        fig_trend = apply_premium_layout(fig_trend, theme=theme)
        
        col_sources = CURRENT_STATE["column_sources"].get(table_name, {})
        trend_cols = [dcol] + cols["measure_cols"][:3]
        trend_sources = {c: col_sources.get(c, table_name) for c in trend_cols}
        
        charts.append({
            "key": "trend", 
            "title": f"{primary_measure} Trend", 
            "fig": json.loads(fig_trend.to_json()),
            "columns": trend_cols,
            "source_tables": trend_sources
        })

    for i, rec in enumerate(recs):
        ctype = rec["type"]
        fig = None
        title = ""
        if ctype == "pie":
            fig = build_pie(fdf, rec["dim"], rec["measure"], theme=theme)
            title = f"{rec['measure']} by {rec['dim']}"
        elif ctype == "scatter":
            fig = build_scatter(fdf, rec["x"], rec["y"], rec["color"], theme=theme)
            title = f"{rec['y']} vs {rec['x']}"
        elif ctype == "combo":
            fig = build_combo(fdf, rec["x"], rec["bar"], rec["line"], theme=theme)
            title = f"Combo: {rec['bar']} & {rec['line']}"
        elif ctype == "heatmap":
            fig = build_heatmap(fdf, rec["dim1"], rec["dim2"], rec["measure"], theme=theme)
            title = f"Density: {rec['measure']}"
        elif ctype == "geo":
            fig = build_geo(fdf, rec["geo_col"], rec["measure"], theme=theme)
            title = f"Geo Map: {rec['measure']}"
        elif ctype == "gauge":
            fig = build_gauge(rec["value"], rec["target"], rec["title"], theme=theme)
            title = rec["title"]
        elif ctype == "funnel":
            fig = build_funnel(fdf, rec["dim"], rec["measure"], theme=theme)
            title = f"Funnel: {rec['measure']}"
        elif ctype == "treemap":
            fig = build_treemap(fdf, rec["dims"], rec["measure"], theme=theme)
            title = f"Treemap: {rec['measure']}"
            
        if fig:
            col_sources = CURRENT_STATE["column_sources"].get(table_name, {})
            rec_cols = rec.get("columns", [])
            chart_sources = {c: col_sources.get(c, table_name) for c in rec_cols}
            
            charts.append({
                "key": f"{ctype}_{i}", 
                "title": title, 
                "fig": json.loads(fig.to_json()),
                "columns": rec_cols,
                "source_tables": chart_sources
            })
            
    # For Gemini explicitly stating it's a sample vs total rows
    total_rows = len(fdf)
    is_sample = False
    
    # If the table came from DB, we want true full table count for context
    try:
        # Check if table exists in SQL
        db_tables = db_connector.list_tables()
        if table_name in db_tables:
            true_total = db_connector.get_table_total_rows(table_name)
            if total_rows < true_total:
                is_sample = True
                total_rows = true_total
    except Exception:
        pass # Not connected to DB or error

    return {
        "kpis": kpis,
        "charts": charts,
        "preview": preview,
        "filter_options": filter_options,
        "total_rows": total_rows,
        "is_sample": is_sample
    }

@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    question: str = Form("Analyze this chart and give business insights."),
    provider: str = Form("gemini"),
):
    image_bytes = await file.read()
    prov = Provider.GEMINI if provider == "gemini" else Provider.GROK
    result = await analyze_chart(image_bytes, question=question, provider=prov, fallback=False)
    return result

@app.post("/analyze_dashboard")
async def analyze_dashboard(payload: dict = Body(...)):
    provider = payload.get("provider", "gemini")
    context = payload.get("context", {})
    question = payload.get("question", "Provide a comprehensive business assessment of this dashboard data.")
    
    prov = Provider.GEMINI if provider == "gemini" else Provider.GROK
    result = await analyze_dashboard_data(context, question, provider=prov)
    return result

@app.post("/api/chat")
async def chat_dashboard(payload: dict = Body(...)):
    provider = payload.get("provider", "gemini")
    context = payload.get("context", {})
    chat_history = payload.get("chat_history", [])
    question = payload.get("question", "")
    
    from llm_router import chat_dashboard_data
    prov = Provider.GEMINI if provider == "gemini" else Provider.GROK
    result = await chat_dashboard_data(context, chat_history, question, provider=prov)
    return result

@app.get("/health")
async def health():
    return {"status": "ok"}
