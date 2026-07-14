import React, { useState } from 'react';
import { Info, ChevronDown, ChevronUp } from 'lucide-react';

export default function DataSummary({ modelInfo, cleanReports }) {
  const [expanded, setExpanded] = useState(false);

  if (!modelInfo || !cleanReports) return null;

  return (
    <div className="glass-card" style={{ padding: '20px', marginBottom: '32px' }}>
      <div 
        style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}
        onClick={() => setExpanded(!expanded)}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Info size={20} color="var(--accent)" />
          <h3 style={{ fontSize: '1.125rem', fontWeight: 600 }}>Data Processing Report</h3>
        </div>
        <div style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
          {expanded ? 'Hide Details' : 'See what we did behind the scenes'}
          {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </div>
      </div>

      {expanded && (
        <div style={{ marginTop: '24px', display: 'flex', gap: '32px' }}>
          
          <div style={{ flex: 1 }}>
            <h4 style={{ color: 'var(--text-secondary)', textTransform: 'uppercase', fontSize: '0.75rem', letterSpacing: '0.05em', marginBottom: '12px' }}>
              Detected Data Model
            </h4>
            <div style={{ background: 'var(--bg-primary)', padding: '16px', borderRadius: '8px', fontSize: '0.875rem' }}>
              <div style={{ marginBottom: '12px' }}>
                <strong style={{ color: 'var(--text-primary)' }}>Table Roles:</strong>
                <ul style={{ marginLeft: '20px', marginTop: '4px', color: 'var(--text-secondary)' }}>
                  {Object.entries(modelInfo.roles).map(([table, role]) => (
                    <li key={table}>{table}: <span style={{ color: 'var(--accent)' }}>{role}</span></li>
                  ))}
                </ul>
              </div>
              
              <div>
                <strong style={{ color: 'var(--text-primary)' }}>Relationships Found:</strong>
                {modelInfo.relationships.length > 0 ? (
                  <ul style={{ marginLeft: '20px', marginTop: '4px', color: 'var(--text-secondary)' }}>
                    {modelInfo.relationships.map((rel, i) => (
                      <li key={i}><span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{rel.left}</span>.{rel.left_col} ↔ <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{rel.right}</span>.{rel.right_col}</li>
                    ))}
                  </ul>
                ) : (
                  <div style={{ marginTop: '4px', color: 'var(--text-secondary)' }}>No relationships detected — tables treated independently.</div>
                )}
              </div>
            </div>
          </div>

          <div style={{ flex: 1 }}>
            <h4 style={{ color: 'var(--text-secondary)', textTransform: 'uppercase', fontSize: '0.75rem', letterSpacing: '0.05em', marginBottom: '12px' }}>
              Cleaning Actions
            </h4>
            <div style={{ background: 'var(--bg-primary)', padding: '16px', borderRadius: '8px', fontSize: '0.875rem', maxHeight: '200px', overflowY: 'auto' }}>
              {cleanReports.map((rep, i) => (
                <div key={i} style={{ marginBottom: '16px' }}>
                  <strong style={{ color: 'var(--text-primary)' }}>{rep.dataset}</strong>
                  <ul style={{ marginLeft: '20px', marginTop: '4px', color: 'var(--text-secondary)' }}>
                    {rep.actions.length > 0 ? (
                      rep.actions.map((act, j) => <li key={j}>{act}</li>)
                    ) : (
                      <li>No cleaning needed.</li>
                    )}
                  </ul>
                </div>
              ))}
            </div>
          </div>

        </div>
      )}
    </div>
  );
}
