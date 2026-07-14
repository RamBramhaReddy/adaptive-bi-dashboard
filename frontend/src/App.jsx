import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import KpiCards from './components/KpiCards';
import ChartGrid from './components/ChartGrid';
import WelcomeScreen from './components/WelcomeScreen';
import DataSummary from './components/DataSummary';
import AiAssessmentPanel from './components/AiAssessmentPanel';
import SchemaView from './components/SchemaView';
import './index.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [modelInfo, setModelInfo] = useState(null);
  const [cleanReports, setCleanReports] = useState(null);
  const [factTables, setFactTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState('');
  const [schema, setSchema] = useState(null);
  const [filters, setFilters] = useState({});
  const [aiProvider, setAiProvider] = useState('gemini');
  
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showAiModal, setShowAiModal] = useState(false);
  const [dashboardTheme, setDashboardTheme] = useState('high_contrast');
  const [currentView, setCurrentView] = useState('dashboard');

  // DB Connection State
  const [dbTables, setDbTables] = useState([]);
  const [selectedDbTables, setSelectedDbTables] = useState([]);
  const [dbConnected, setDbConnected] = useState(false);
  const [refreshInterval, setRefreshInterval] = useState(0); 
  const [isPolling, setIsPolling] = useState(false);

  // Upload handler
  const handleUpload = async (files) => {
    setLoading(true);
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append('files', files[i]);
    }

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (res.ok) {
        setModelInfo(data.model_info);
        setCleanReports(data.clean_reports);
        setFactTables(data.fact_tables);
        if (data.fact_tables.length > 0) {
          setSelectedTable(data.fact_tables[0]);
        }
      } else {
        alert('Upload failed: ' + data.detail);
      }
    } catch (e) {
      alert('Error uploading files');
    }
    setLoading(false);
  };

  const handleConnectDB = async (config) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/connect_db`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      const data = await res.json();
      if (res.ok) {
        setDbTables(data.tables);
        setDbConnected(true);
      } else {
        alert('DB Connect failed: ' + data.detail);
      }
    } catch (e) {
      alert('Error connecting to DB');
    }
    setLoading(false);
  };

  const handleLoadDBTables = async (tables, rInterval) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/load_table`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tables })
      });
      const data = await res.json();
      if (res.ok) {
        setModelInfo(data.model_info);
        setCleanReports(data.clean_reports);
        setFactTables(data.fact_tables);
        setSelectedDbTables(tables);
        if (data.fact_tables.length > 0) {
          setSelectedTable(data.fact_tables[0]);
        }
        
        if (rInterval > 0) {
            setRefreshInterval(rInterval);
            setIsPolling(true);
        } else {
            setIsPolling(false);
        }
      } else {
        alert('Load tables failed: ' + data.detail);
      }
    } catch (e) {
      alert('Error loading DB tables');
    }
    setLoading(false);
  };

  // Fetch schema when table changes
  useEffect(() => {
    if (!selectedTable) return;
    const fetchSchema = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/schema/${selectedTable}`);
        const data = await res.json();
        setSchema(data);
        setFilters({}); // Reset filters on table change
      } catch (e) {
        console.error(e);
      }
    };
    fetchSchema();
  }, [selectedTable]);

  // Fetch data when filters or table change
  useEffect(() => {
    if (!selectedTable || !schema) return;
    
    const fetchData = async () => {
      setLoading(true);
      try {
        const res = await fetch(`${API_BASE}/api/data/${selectedTable}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ filters, theme: dashboardTheme }),
        });
        const data = await res.json();
        setDashboardData(data);
      } catch (e) {
        console.error(e);
      }
      setLoading(false);
    };
    fetchData();
  }, [selectedTable, schema, filters, dashboardTheme]);

  const handleFilterChange = (newFilters) => {
    setFilters(newFilters);
  };

  // Polling Effect
  useEffect(() => {
    if (!isPolling || selectedDbTables.length === 0 || refreshInterval <= 0) return;
    
    const intervalId = setInterval(async () => {
      try {
        console.log("Polling database...");
        const res = await fetch(`${API_BASE}/api/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ tables: selectedDbTables })
        });
        const data = await res.json();
        if (res.ok) {
          setModelInfo(data.model_info);
          setCleanReports(data.clean_reports);
          setFactTables(data.fact_tables);
          
          // Re-fetch data for currently selected table
          if (selectedTable) {
            const dataRes = await fetch(`${API_BASE}/api/data/${selectedTable}`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ filters, theme: dashboardTheme }),
            });
            const dbData = await dataRes.json();
            setDashboardData(dbData);
          }
        }
      } catch (e) {
        console.error("Polling failed", e);
      }
    }, refreshInterval);

    return () => clearInterval(intervalId);
  }, [isPolling, selectedDbTables, refreshInterval, selectedTable, filters, dashboardTheme]);

  return (
    <div className={`app-container ${dashboardTheme !== 'neon' ? 'theme-light' : ''}`}>
      {dashboardData && (
        <Sidebar 
          onUpload={handleUpload}
          onConnectDB={handleConnectDB}
          onLoadDBTables={handleLoadDBTables}
          dbConnected={dbConnected}
          dbTables={dbTables}
          factTables={factTables}
          selectedTable={selectedTable}
          onTableSelect={setSelectedTable}
          schema={schema}
          dynamicFilterOptions={dashboardData.filter_options}
          filters={filters}
          onFilterChange={handleFilterChange}
          loading={loading}
          aiProvider={aiProvider}
          onProviderChange={setAiProvider}
          dashboardTheme={dashboardTheme}
          onThemeChange={setDashboardTheme}
        />
      )}
      
      <main className="main-content" style={{ width: '100%', padding: dashboardData ? '32px' : '0' }}>
        
        {dashboardData ? (
          <>
            <div className="header-actions">
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <h2>Dashboard {selectedTable ? `- ${selectedTable}` : ''}</h2>
                <div className="view-toggle-container" style={{ display: 'flex', background: 'var(--bg-secondary)', padding: '4px', borderRadius: '8px', border: '1px solid var(--border-color)', gap: '4px' }}>
                  <button 
                    onClick={() => setCurrentView('dashboard')}
                    style={{
                      background: currentView === 'dashboard' ? 'var(--accent)' : 'transparent',
                      color: currentView === 'dashboard' ? '#fff' : 'var(--text-primary)',
                      border: 'none',
                      padding: '6px 12px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '0.875rem',
                      fontWeight: 600,
                      opacity: currentView === 'dashboard' ? 1 : 0.6,
                      transition: 'all 0.2s'
                    }}
                  >
                    Dashboard View
                  </button>
                  <button 
                    onClick={() => setCurrentView('model')}
                    style={{
                      background: currentView === 'model' ? 'var(--accent)' : 'transparent',
                      color: currentView === 'model' ? '#fff' : 'var(--text-primary)',
                      border: 'none',
                      padding: '6px 12px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '0.875rem',
                      fontWeight: 600,
                      opacity: currentView === 'model' ? 1 : 0.6,
                      transition: 'all 0.2s'
                    }}
                  >
                    Data Model Schema
                  </button>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                {loading && <span style={{ color: 'var(--accent)' }}>Loading...</span>}
                <button className="btn-primary" onClick={() => setShowAiModal(true)} style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 16px' }}>
                  Ask AI Assistant
                </button>
              </div>
            </div>
            
            {currentView === 'dashboard' ? (
              <>
                <DataSummary modelInfo={modelInfo} cleanReports={cleanReports} />
                <KpiCards kpis={dashboardData.kpis} />
                <ChartGrid 
                  charts={dashboardData.charts} 
                  aiProvider={aiProvider} 
                  columnSources={modelInfo?.column_sources?.[selectedTable]}
                />
              </>
            ) : (
              <SchemaView modelInfo={modelInfo} selectedTable={selectedTable} />
            )}
          </>
        ) : (
          <WelcomeScreen 
            onUpload={handleUpload} 
            onConnectDB={handleConnectDB}
            onLoadDBTables={handleLoadDBTables}
            dbConnected={dbConnected}
            dbTables={dbTables}
            loading={loading} 
          />
        )}
      </main>

      {dashboardData && showAiModal && (
        <AiAssessmentPanel 
          dashboardData={dashboardData} 
          aiProvider={aiProvider} 
          selectedTable={selectedTable}
          onClose={() => setShowAiModal(false)}
        />
      )}
    </div>
  );
}

export default App;
