import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import KpiCards from './components/KpiCards';
import ChartGrid from './components/ChartGrid';
import WelcomeScreen from './components/WelcomeScreen';
import DataSummary from './components/DataSummary';
import AiAssessmentPanel from './components/AiAssessmentPanel';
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

  return (
    <div className={`app-container ${dashboardTheme !== 'neon' ? 'theme-light' : ''}`}>
      {dashboardData && (
        <Sidebar 
          onUpload={handleUpload}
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
              <h2>Dashboard {selectedTable ? `- ${selectedTable}` : ''}</h2>
              <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                {loading && <span style={{ color: 'var(--accent)' }}>Loading...</span>}
                <button className="btn-primary" onClick={() => setShowAiModal(true)} style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 16px' }}>
                  Ask AI Assistant
                </button>
              </div>
            </div>
            
            <DataSummary modelInfo={modelInfo} cleanReports={cleanReports} />
            
            <KpiCards kpis={dashboardData.kpis} />
            <ChartGrid charts={dashboardData.charts} aiProvider={aiProvider} />
          </>
        ) : (
          <WelcomeScreen onUpload={handleUpload} loading={loading} />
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
