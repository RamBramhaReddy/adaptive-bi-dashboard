# Adaptive BI Dashboard — Power BI Alternative with AI Insights

Self-hosted, no-license alternative to Power BI. Upload any number of
CSV/XLSX datasets → auto-cleans data → auto-detects relationships between
files → builds interactive Power BI-style dashboards → click any chart for
an AI-generated insight (Gemini or Grok, switchable).

Tested end-to-end and confirmed working (server starts, health check passes,
relationship detection verified against real multi-file datasets).

## Project Structure

```
adaptive_bi/
├── app.py                  # Main Streamlit dashboard
├── data_loader.py          # Loads any N CSV/XLSX files
├── cleaner.py               # Auto-cleaning: dedupe, type fix, whitespace, casing
├── relationship_engine.py   # Auto-detects fact/lookup tables + join keys
├── model_builder.py         # Merges lookup tables into fact tables
├── profiler.py               # Classifies columns: date/dimension/measure/id
├── llm_router.py             # Gemini/Grok vision API — switchable, auto-fallback
├── streamlit_hook.py         # "AI Insight" button widget for any chart
├── main.py                   # FastAPI backend serving /analyze endpoint
├── requirements.txt
├── .env.example               # Copy to .env, add your API keys
├── run.sh                     # One-command start (Mac/Linux)
└── run.bat                    # One-command start (Windows)
```

## Setup (5 minutes)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add API keys
cp .env.example .env
# edit .env, paste your Gemini key (https://aistudio.google.com/apikey)
# and Grok key (https://console.x.ai)
```

## Run

**Mac/Linux:**
```bash
chmod +x run.sh
./run.sh
```

**Windows:**
```
run.bat
```

**Manual (2 terminals) — if you want to see logs separately:**
```bash
# Terminal 1
uvicorn main:app --port 8000

# Terminal 2
streamlit run app.py
```

Dashboard opens at `http://localhost:8501`

## How to demo it

1. Upload 2+ related XLSX files in the sidebar (e.g. a sales fact table +
   a category lookup table)
2. Expand "Detected Data Model" in sidebar — shows auto-found relationships
3. Expand "Data Cleaning Report" — shows what was auto-fixed
4. Pick a table from "Analyze table" dropdown
5. Dashboard auto-builds: KPIs, trend chart, breakdown charts, drill-down —
   all inferred from column types, zero manual config
6. Click "AI Insight" under any chart → sends chart image to Gemini/Grok →
   returns structured insight (trend, anomalies, recommendation)
7. Switch AI model in sidebar (Gemini ↔ Grok) mid-session

## Why this replaces Power BI

- Zero per-seat licensing cost
- Self-hosted — data never leaves your infrastructure
- Auto data-model detection — faster than PBI's manual relationship setup
- Native AI insight generation per chart (PBI Copilot is a separate paid add-on)
- Fully open Python stack — team can extend without a dedicated BI-dev skillset

## Known gaps vs Power BI (be upfront about these)

- No enterprise row-level security / workspace permissions yet
- No native connectors to Salesforce/SAP/etc. — currently file-based only
  (DB connectors are a natural next phase via SQLAlchemy)
- No scheduled refresh or mobile app yet
- Universal cross-filtering (click any chart → all charts react) is partial —
  currently wired for trend/region/category, not every chart

## Extending

- **New dataset**: just upload it — relationship detection re-runs automatically
- **Database source**: swap `data_loader.py`'s file read for a SQLAlchemy query,
  rest of pipeline (clean → model → profile → dashboard) works unchanged
- **Caching**: wrap `analyze_chart()` calls with Redis, key on chart-data hash,
  to cut LLM API costs on repeat views
