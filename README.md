# Adaptive BI | Intelligent Data Analytics

A self-hosted, highly interactive alternative to Power BI. Upload any number of CSV/XLSX datasets → the system auto-cleans the data → auto-detects relationships between files (using a Smart Value-Overlap Engine) → and builds an interactive React dashboard with zero manual configuration. 

Includes a built-in **AI Data Assistant** powered by Google Gemini that analyzes your dashboard and chats with you about the data.

## Project Architecture & Structure

The application is built on a modern decoupled architecture (React + FastAPI).

```text
adaptive_bi_dashboard/
├── backend/                  # Python FastAPI Server
│   ├── main.py               # Core API routes & server
│   ├── data_loader.py        # Loads arbitrary CSV/XLSX files
│   ├── cleaner.py            # Auto-cleans data, handles NaNs, drops empties
│   ├── relationship_engine.py# Detects facts/lookups and foreign keys (Value-Overlap)
│   ├── model_builder.py      # Merges lookup tables into primary fact tables
│   ├── profiler.py           # Classifies columns (Dimensions vs Measures)
│   ├── chart_builder.py      # Recommends Plotly charts based on column profiles
│   ├── llm_router.py         # AI Assessment & Chat via Google Gemini
│   └── requirements.txt      # Python dependencies
└── frontend/                 # React + Vite Client
    ├── index.html            # Main HTML entry
    ├── package.json          # Node dependencies
    ├── src/
    │   ├── App.jsx                   # Main React Application
    │   ├── components/
    │   │   ├── Sidebar.jsx           # Uploads & cascading filters
    │   │   ├── KpiCards.jsx          # Dynamic summary metrics
    │   │   ├── ChartGrid.jsx         # Plotly.js interactive charts
    │   │   └── AiAssessmentPanel.jsx # AI Chat & Dashboard Analysis modal
    │   └── index.css                 # Global styling (Dark/Light themes)
```

### Core Dependencies
**Backend:**
- `FastAPI` / `Uvicorn` (High-performance web server)
- `Pandas` / `NumPy` (Data processing & cleaning)
- `Scikit-learn` (Predictive modeling & scaling)
- `httpx` (Async API calls to Google Gemini)

**Frontend:**
- `React 18` + `Vite` (Modern UI framework)
- `Plotly.js` (`react-plotly.js`) (Interactive charting)
- `Lucide React` (Beautiful UI icons)

## Setup & Installation

### 1. Backend Setup
```bash
cd backend
pip install -r requirements.txt

# Create a .env file and add your Gemini API Key:
# GEMINI_API_KEY=your_key_here

# Start the server (runs on port 8000)
uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install

# Start the Vite development server (runs on port 5173)
npm run dev
```

## Why this replaces Power BI
- **Zero licensing cost:** No per-seat fees.
- **Data Privacy:** Fully self-hosted; your data never leaves your infrastructure.
- **Auto Data-Modeling:** Significantly faster than Power BI's manual drag-and-drop relationship setup.
- **Built-in AI:** Native AI insight generation is included out-of-the-box (unlike PBI Copilot which is a paid add-on).
- **Customizable:** Fully open React/Python stack allows any engineering team to extend it without needing proprietary DAX/PowerQuery skills.
