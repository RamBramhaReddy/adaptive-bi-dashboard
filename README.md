# Adaptive BI | Intelligent Data Analytics

A self-hosted, highly interactive alternative to Power BI. Upload any number of CSV/XLSX datasets or connect to a MySQL database → the system auto-cleans the data → auto-detects relationships between files (using a Smart Value-Overlap Engine or database FK constraints) → and builds an interactive React dashboard with zero manual configuration. 

Includes a built-in **AI Data Assistant** powered by Google Gemini that analyzes your dashboard and chats with you about the data.

## New Features
- **MySQL Database Integration:** Directly connect to MySQL databases to pull raw tables.
- **Auto Data-Modeling & Relationships:** Automatically extracts database Foreign Key (FK) schemas, falling back to a Smart Value-Overlap Engine for raw CSV/XLSX file connections.
- **Dynamic Polling & Refresh:** Configure real-time auto-refresh intervals (e.g. 30s, 1m, 5m) to poll database changes and stream updates dynamically onto your charts.
- **Interactive Schema Visualizer:** Inspect automatic or explicit relationships via a visual schema graph tool.

---

## Project Architecture & Structure

The application is built on a modern decoupled architecture (React + FastAPI).

```text
adaptive_bi_dashboard/
├── backend/                  # Python FastAPI Server
│   ├── main.py               # Core API routes & server
│   ├── data_loader.py        # Loads arbitrary CSV/XLSX files
│   ├── db_connector.py       # Handles MySQL connections & schema/metadata extraction
│   ├── cleaner.py            # Auto-cleans data, handles NaNs, drops empties
│   ├── relationship_engine.py# Detects facts/lookups and foreign keys (Value-Overlap)
│   ├── model_builder.py      # Merges lookup tables into primary fact tables
│   ├── profiler.py           # Classifies columns (Dimensions vs Measures)
│   ├── chart_builder.py      # Recommends Plotly charts based on column profiles
│   ├── llm_router.py         # AI Assessment & Chat via Google Gemini (w/ fallback redundancy)
│   └── requirements.txt      # Python dependencies
└── frontend/                 # React + Vite Client
    ├── index.html            # Main HTML entry
    ├── package.json          # Node dependencies
    ├── src/
    │   ├── App.jsx                   # Main React Application
    │   ├── components/
    │   │   ├── Sidebar.jsx           # Uploads, database config & cascading filters
    │   │   ├── DataSourceTabs.jsx    # Tab interface for File Upload vs MySQL connections
    │   │   ├── KpiCards.jsx          # Dynamic summary metrics
    │   │   ├── ChartGrid.jsx         # Plotly.js interactive charts
    │   │   ├── SchemaView.jsx        # Data relationship/schema topology visualizer
    │   │   └── AiAssessmentPanel.jsx # AI Chat & Dashboard Analysis modal
    │   └── index.css                 # Global styling (Dark/Light themes)
```

### Core Dependencies
**Backend:**
- `FastAPI` / `Uvicorn` (High-performance web server)
- `Pandas` / `NumPy` (Data processing & cleaning)
- `SQLAlchemy` / `PyMySQL` (Database connection, polling, and metadata reflection)
- `httpx` (Async API calls to Google Gemini with automatic model fallbacks)

**Frontend:**
- `React 18` + `Vite` (Modern UI framework)
- `Plotly.js` (`react-plotly.js`) (Interactive charting)
- `Lucide React` (Beautiful UI icons)

---

## Setup & Installation

### 1. Backend Setup
1. Navigate to the backend directory and install dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
2. Create a `.env` file inside the `backend` directory and add your Gemini API Key:
   ```env
   GEMINI_API_KEY=your_key_here
   ```
3. Start the FastAPI server (runs on port `8000`):
   ```bash
   uvicorn main:app --reload --port 8000
   ```

### 2. Frontend Setup
1. Navigate to the frontend directory and install dependencies:
   ```bash
   cd frontend
   npm install
   ```
2. Start the Vite development server (runs on port `5173` or `5174`):
   ```bash
   npm run dev
   ```

---

## Why this replaces Power BI
- **Zero licensing cost:** No per-seat developer or premium viewer fees.
- **Data Privacy:** Fully self-hosted; your database credentials and files never leave your infrastructure.
- **Auto Data-Modeling:** Significantly faster than Power BI's manual drag-and-drop relationship setup.
- **Built-in AI Assistant:** Native AI insight generation and contextual data chat is included out-of-the-box (unlike PBI Copilot which is a paid add-on).
- **Customizable:** Fully open React/Python stack allows any engineering team to extend it without needing proprietary DAX/PowerQuery skills.
