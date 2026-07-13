import React from 'react';
import { Database, Wand2, LineChart, UploadCloud } from 'lucide-react';

export default function WelcomeScreen({ onUpload, loading }) {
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
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Upload multiple CSV or Excel files. The system will figure out how they connect.</p>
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

      <label className="file-upload-label" style={{ padding: '48px 64px', width: '100%', maxWidth: '600px', borderStyle: 'dashed' }}>
        <UploadCloud size={48} color="var(--accent)" style={{ marginBottom: '16px' }} />
        <span style={{ fontSize: '1.25rem', fontWeight: 600 }}>
          {loading ? 'Processing Data...' : 'Drop CSV/XLSX files here to start'}
        </span>
        <input 
          type="file" 
          multiple 
          accept=".csv,.xlsx,.xls" 
          onChange={(e) => onUpload(e.target.files)}
          disabled={loading}
        />
      </label>
    </div>
  );
}
