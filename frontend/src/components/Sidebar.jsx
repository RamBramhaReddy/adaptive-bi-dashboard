import React, { useRef } from 'react';
import { UploadCloud, Filter } from 'lucide-react';
import DataSourceTabs from './DataSourceTabs';

export default function Sidebar({
  onUpload,
  onConnectDB,
  onLoadDBTables,
  dbConnected,
  dbTables,
  factTables,
  selectedTable,
  onTableSelect,
  schema,
  dynamicFilterOptions,
  filters,
  onFilterChange,
  loading,
  aiProvider,
  onProviderChange,
  dashboardTheme,
  onThemeChange
}) {
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      onUpload(e.target.files);
    }
  };

  const handleFilterChange = (col, value) => {
    onFilterChange({
      ...filters,
      [col]: [value] // For now, single select logic for simplicity
    });
  };
  
  const handleFilterClear = (col) => {
    const newFilters = { ...filters };
    delete newFilters[col];
    onFilterChange(newFilters);
  };

  return (
    <aside className="sidebar">
      <h1>Adaptive BI</h1>
      
      <div style={{ marginBottom: '16px' }}>
        <DataSourceTabs 
          onUpload={onUpload} 
          onConnectDB={onConnectDB}
          onLoadDBTables={onLoadDBTables}
          dbConnected={dbConnected}
          dbTables={dbTables}
          loading={loading} 
        />
      </div>

      {factTables.length > 0 && (
        <div className="filter-section">
          <h3>Analyze Data Model (Auto-joined)</h3>
          <select 
            className="select-input"
            value={selectedTable}
            onChange={(e) => onTableSelect(e.target.value)}
            title="This data model is automatically joined with related lookup tables."
          >
            {factTables.map(t => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
        </div>
      )}

      {factTables.length > 0 && (
        <div className="sidebar-section">
          <h3 className="section-title">DASHBOARD THEME</h3>
          <select 
            value={dashboardTheme} 
            onChange={(e) => onThemeChange(e.target.value)}
            className="select-input"
          >
            <option value="neon">Tech Neon (Dark)</option>
            <option value="high_contrast">High Contrast (Light)</option>
            <option value="sunset">Sunset (Light)</option>
            <option value="twilight">Twilight (Light)</option>
          </select>
        </div>
      )}

      {factTables.length > 0 && (
        <div className="filter-section">
          <h3>AI Provider</h3>
          <select 
            className="select-input"
            value={aiProvider}
            onChange={(e) => onProviderChange(e.target.value)}
          >
            <option value="gemini">Google Gemini</option>
          </select>
        </div>
      )}

      {schema && schema.filter_options && (
        <div className="filter-section">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Filter size={14} />
            Filters
          </h3>
          
          {Object.entries(schema.filter_options).slice(0, 3).map(([col, allOptions]) => {
            let options = dynamicFilterOptions?.[col] || allOptions;
            const currentSelected = filters[col] ? filters[col][0] : null;
            if (currentSelected && !options.includes(currentSelected)) {
              options = [...options, currentSelected];
            }

            return (
            <div key={col} style={{ marginBottom: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginBottom: '4px' }}>
                <span>{col}</span>
                {filters[col] && (
                  <span 
                    style={{ color: 'var(--accent)', cursor: 'pointer' }}
                    onClick={() => handleFilterClear(col)}
                  >
                    Clear
                  </span>
                )}
              </div>
              <select
                className="select-input"
                value={filters[col] ? filters[col][0] : ''}
                onChange={(e) => {
                  if (e.target.value) {
                    handleFilterChange(col, e.target.value);
                  } else {
                    handleFilterClear(col);
                  }
                }}
              >
                <option value="">All {col}</option>
                {options.map(opt => (
                  <option key={opt} value={opt}>{opt}</option>
                ))}
              </select>
            </div>
          )})}
        </div>
      )}
    </aside>
  );
}
