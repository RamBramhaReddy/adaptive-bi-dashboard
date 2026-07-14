import React from 'react';
import { Database, Wand2, LineChart, UploadCloud } from 'lucide-react';
import DataSourceTabs from './DataSourceTabs';

export default function WelcomeScreen({ onUpload, onConnectDB, onLoadDBTables, dbConnected, dbTables, loading }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-primary)', textAlign: 'center', padding: '40px' }}>
      <div style={{ marginBottom: '40px' }}>
        <h1 style={{ fontSize: '3rem', fontWeight: 800, marginBottom: '16px', background: 'var(--accent-gradient)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
          Adaptive BI Dashboard
        </h1>
        <p style={{ fontSize: '1.125rem', color: 'var(--text-secondary)', maxWidth: '600px', margin: '0 auto', lineHeight: 1.6 }}>
          An intelligent BI tool that automatically cleans, joins, and visualizes your data.
          No setup required—just upload your files.
        </p>
      </div>

      <div style={{ display: 'flex', gap: '32px', marginBottom: '48px', maxWidth: '800px' }}>
        <div className="glass-card" style={{ flex: 1, padding: '24px', textAlign: 'center' }}>
          <Database size={32} color="var(--accent)" style={{ marginBottom: '16px' }} />
          <h3 style={{ fontSize: '1rem', marginBottom: '8px' }}>1. Upload Anything</h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Upload multiple CSV , Excel files or connect to MySQL Database. The system will figure out how they connect.</p>
        </div>
        <div className="glass-card" style={{ flex: 1, padding: '24px', textAlign: 'center' }}>
          <Wand2 size={32} color="#8b5cf6" style={{ marginBottom: '16px' }} />
          <h3 style={{ fontSize: '1rem', marginBottom: '8px' }}>2. Auto-Clean</h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>We automatically fix data types, remove duplicates, and map relationships.</p>
        </div>
        <div className="glass-card" style={{ flex: 1, padding: '24px', textAlign: 'center' }}>
          <LineChart size={32} color="#10b981" style={{ marginBottom: '16px' }} />
          <h3 style={{ fontSize: '1rem', marginBottom: '8px' }}>3. Instant Insights</h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Get a fully interactive dashboard with AI-generated business insights.</p>
        </div>
      </div>

      <div style={{ width: '100%', maxWidth: '600px', backgroundColor: 'var(--bg-secondary)', padding: '24px', borderRadius: '12px', border: '1px solid var(--border)' }}>
        <DataSourceTabs 
          onUpload={onUpload} 
          onConnectDB={onConnectDB}
          onLoadDBTables={onLoadDBTables}
          dbConnected={dbConnected}
          dbTables={dbTables}
          loading={loading} 
        />
      </div>
    </div>
  );
}
