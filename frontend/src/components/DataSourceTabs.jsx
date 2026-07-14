import React, { useState, useRef } from 'react';
import { UploadCloud, Database } from 'lucide-react';

export default function DataSourceTabs({ onUpload, onConnectDB, onLoadDBTables, dbConnected, dbTables, loading }) {
  const [activeTab, setActiveTab] = useState('upload');
  
  // DB Config State
  const [host, setHost] = useState('localhost');
  const [port, setPort] = useState(3306);
  const [user, setUser] = useState('root');
  const [password, setPassword] = useState('');
  const [database, setDatabase] = useState('');
  
  // Table Selection State
  const [selectedTables, setSelectedTables] = useState({});
  const [refreshInterval, setRefreshInterval] = useState(60000); // default 60s
  
  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      onUpload(e.target.files);
    }
  };

  const handleConnect = (e) => {
    e.preventDefault();
    onConnectDB({ host, port: parseInt(port), user, password, database });
  };

  const handleLoad = () => {
    const tablesToLoad = Object.keys(selectedTables).filter(t => selectedTables[t]);
    if (tablesToLoad.length === 0) {
      alert('Please select at least one table');
      return;
    }
    onLoadDBTables(tablesToLoad, refreshInterval);
  };

  const toggleTable = (t) => {
    setSelectedTables(prev => ({ ...prev, [t]: !prev[t] }));
  };

  return (
    <div style={{ width: '100%', marginBottom: '20px' }}>
      <div style={{ display: 'flex', gap: '8px', marginBottom: '16px', borderBottom: '1px solid var(--border)' }}>
        <button 
          onClick={() => setActiveTab('upload')}
          style={{ 
            background: 'none', border: 'none', padding: '8px 16px', cursor: 'pointer',
            borderBottom: activeTab === 'upload' ? '2px solid var(--accent)' : '2px solid transparent',
            color: activeTab === 'upload' ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontWeight: activeTab === 'upload' ? 600 : 400
          }}
        >
          File Upload
        </button>
        <button 
          onClick={() => setActiveTab('mysql')}
          style={{ 
            background: 'none', border: 'none', padding: '8px 16px', cursor: 'pointer',
            borderBottom: activeTab === 'mysql' ? '2px solid var(--accent)' : '2px solid transparent',
            color: activeTab === 'mysql' ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontWeight: activeTab === 'mysql' ? 600 : 400
          }}
        >
          MySQL Connection
        </button>
      </div>

      {activeTab === 'upload' && (
        <label className="file-upload-label" style={{ padding: '24px', width: '100%', borderStyle: 'dashed' }}>
          <UploadCloud size={32} color="var(--accent)" style={{ marginBottom: '12px' }} />
          <span style={{ fontSize: '1rem', fontWeight: 600 }}>
            {loading ? 'Processing Data...' : 'Drop CSV/XLSX files here'}
          </span>
          <input 
            type="file" 
            multiple 
            accept=".csv,.xlsx,.xls" 
            onChange={handleFileChange}
            disabled={loading}
          />
        </label>
      )}

      {activeTab === 'mysql' && !dbConnected && (
        <form onSubmit={handleConnect} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ display: 'flex', gap: '12px' }}>
            <div style={{ flex: 2 }}><input required className="select-input" placeholder="Host" value={host} onChange={e => setHost(e.target.value)} /></div>
            <div style={{ flex: 1 }}><input required type="number" className="select-input" placeholder="Port" value={port} onChange={e => setPort(e.target.value)} /></div>
          </div>
          <input required className="select-input" placeholder="Username" value={user} onChange={e => setUser(e.target.value)} />
          <input required type="password" className="select-input" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} />
          <input required className="select-input" placeholder="Database" value={database} onChange={e => setDatabase(e.target.value)} />
          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Connecting...' : 'Connect to Database'}
          </button>
        </form>
      )}

      {activeTab === 'mysql' && dbConnected && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ maxHeight: '200px', overflowY: 'auto', border: '1px solid var(--border)', borderRadius: '8px', padding: '8px' }}>
            {dbTables.map(t => (
              <label key={t} style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '4px', cursor: 'pointer' }}>
                <input type="checkbox" checked={selectedTables[t] || false} onChange={() => toggleTable(t)} />
                {t}
              </label>
            ))}
          </div>
          
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '0.875rem' }}>Refresh:</span>
            <select className="select-input" value={refreshInterval} onChange={e => setRefreshInterval(Number(e.target.value))} style={{ flex: 1 }}>
              <option value={0}>Manual (No Auto-Refresh)</option>
              <option value={30000}>30 Seconds</option>
              <option value={60000}>1 Minute</option>
              <option value={300000}>5 Minutes</option>
            </select>
          </div>

          <button onClick={handleLoad} className="btn-primary" disabled={loading}>
            {loading ? 'Loading Data...' : 'Load Selected Tables'}
          </button>
        </div>
      )}
    </div>
  );
}
