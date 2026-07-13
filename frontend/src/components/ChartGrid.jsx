import React from 'react';
import Plot from 'react-plotly.js';

function ChartCard({ chart }) {
  const divId = `chart-${chart.key}`;

  return (
    <div className="glass-card chart-card">
      <div className="chart-header">
        <h3 className="chart-title">{chart.title}</h3>
      </div>
      
      <div className="chart-body">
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
            margin: { t: 30, r: 20, b: 80, l: 80 },
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent',
            font: { color: '#94a3b8' }
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={{ displayModeBar: false }}
        />
      </div>
    </div>
  );
}

export default function ChartGrid({ charts }) {
  if (!charts || charts.length === 0) return null;

  return (
    <div className="chart-grid">
      {charts.map((c) => (
        <ChartCard key={c.key} chart={c} />
      ))}
    </div>
  );
}
