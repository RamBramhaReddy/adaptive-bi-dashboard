import React from 'react';
import Plot from 'react-plotly.js';

function ChartCard({ chart, columnSources }) {
  const divId = `chart-${chart.key}`;

  const colSources = chart.columns?.map(col => {
    return {
      col,
      source: columnSources?.[col] || 'unknown'
    };
  }) || [];

  const uniqueSources = [...new Set(colSources.map(cs => cs.source).filter(s => s !== 'unknown'))];
  const isMultiTable = uniqueSources.length > 1;

  return (
    <div className="glass-card chart-card">
      <div className="chart-header" style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: '4px', borderBottom: '1px solid var(--border-color)', paddingBottom: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', width: '100%', alignItems: 'center' }}>
          <h3 className="chart-title" style={{ fontSize: '1rem', fontWeight: 600 }}>{chart.title}</h3>
          
          {isMultiTable ? (
            <span style={{
              background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
              color: '#fff',
              fontSize: '0.7rem',
              fontWeight: 600,
              padding: '3px 8px',
              borderRadius: '20px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              boxShadow: '0 2px 4px rgba(16, 185, 129, 0.2)'
            }}>
              🔗 Multi-Table
            </span>
          ) : uniqueSources.length === 1 ? (
            <span style={{
              background: 'rgba(255, 255, 255, 0.05)',
              color: 'var(--text-secondary)',
              fontSize: '0.7rem',
              fontWeight: 500,
              padding: '2px 6px',
              borderRadius: '4px',
              border: '1px solid var(--border-color)'
            }}>
              Table: {uniqueSources[0]}
            </span>
          ) : null}
        </div>
        
        {colSources.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 12px', marginTop: '4px' }}>
            {colSources.map((cs, i) => (
              <span key={i} style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', display: 'inline-flex', gap: '4px' }}>
                <span style={{ color: 'var(--text-primary)' }}>{cs.col}</span>
                <span style={{ opacity: 0.6 }}>({cs.source})</span>
              </span>
            ))}
          </div>
        )}
      </div>
      
      <div className="chart-body" style={{ marginTop: '12px' }}>
        <Plot
          divId={divId}
          data={chart.fig.data}
          layout={{
            ...chart.fig.layout,
            xaxis: {
              ...chart.fig.layout?.xaxis,
              automargin: true
            },
            yaxis: {
              ...chart.fig.layout?.yaxis,
              automargin: true
            },
            autosize: true,
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent'
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={{ displayModeBar: false }}
        />
      </div>
    </div>
  );
}

export default function ChartGrid({ charts, columnSources }) {
  if (!charts || charts.length === 0) return null;

  return (
    <div className="chart-grid">
      {charts.map((c) => (
        <ChartCard key={c.key} chart={c} columnSources={columnSources} />
      ))}
    </div>
  );
}
