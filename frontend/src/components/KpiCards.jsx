import React from 'react';

export default function KpiCards({ kpis }) {
  if (!kpis || Object.keys(kpis).length === 0) return null;

  return (
    <div className="kpi-grid">
      {Object.entries(kpis).map(([key, value]) => (
        <div key={key} className="glass-card kpi-card">
          <h3 className="kpi-title">{key}</h3>
          <p className="kpi-value">
            {value.toLocaleString(undefined, { maximumFractionDigits: 0 })}
          </p>
        </div>
      ))}
    </div>
  );
}
