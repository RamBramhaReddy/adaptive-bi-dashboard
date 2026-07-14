import React, { useState } from 'react';
import { Database, Key, ArrowRight, Table } from 'lucide-react';

export default function SchemaView({ modelInfo, selectedTable }) {
  const [hoveredRelation, setHoveredRelation] = useState(null);
  const [selectedTableNode, setSelectedTableNode] = useState(null);

  if (!modelInfo) return null;

  const { roles, relationships, column_sources } = modelInfo;
  const tables = Object.keys(roles);

  // Group columns by table based on column_sources for the selected table, or guess from active datasets
  const getTableColumns = (tableName) => {
    // If selectedTable's sources are available, use them to find columns
    if (selectedTable && column_sources?.[selectedTable]) {
      const cols = [];
      Object.entries(column_sources[selectedTable]).forEach(([col, src]) => {
        if (src === tableName) {
          cols.push(col);
        }
      });
      if (cols.length > 0) return cols;
    }
    
    // Fallback: If not merged, we can't easily get the columns unless we look at the active schema.
    // In this BI tool, the merged tables are in state, but we can list keys from relationships too.
    const relKeys = new Set();
    relationships.forEach(rel => {
      if (rel.left === tableName) relKeys.add(rel.left_col);
      if (rel.right === tableName) relKeys.add(rel.right_col);
    });
    return Array.from(relKeys);
  };

  const getTableKeys = (tableName) => {
    const keys = new Set();
    relationships.forEach(rel => {
      if (rel.left === tableName) keys.add(rel.left_col);
      if (rel.right === tableName) keys.add(rel.right_col);
    });
    return Array.from(keys);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="glass-card" style={{ padding: '24px' }}>
        <h3 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Database size={20} color="var(--accent)" />
          Interactive Schema Diagram
        </h3>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', marginBottom: '24px' }}>
          Hover over connections or click tables to highlight their relationships.
        </p>

        {/* ERD Nodes Grid */}
        <div style={{ 
          display: 'flex', 
          flexWrap: 'wrap', 
          gap: '32px', 
          justifyContent: 'center',
          alignItems: 'flex-start',
          position: 'relative',
          padding: '20px 0'
        }}>
          {tables.map(tableName => {
            const role = roles[tableName];
            const isSelected = selectedTable === tableName;
            const isHighlighted = selectedTableNode === tableName || 
              (selectedTableNode && relationships.some(r => 
                (r.left === tableName && r.right === selectedTableNode) ||
                (r.right === tableName && r.left === selectedTableNode)
              ));
            
            const columns = getTableColumns(tableName);
            const keys = getTableKeys(tableName);

            return (
              <div 
                key={tableName}
                className="glass-card"
                onClick={() => setSelectedTableNode(selectedTableNode === tableName ? null : tableName)}
                style={{
                  width: '260px',
                  border: isSelected 
                    ? '2px solid var(--accent)' 
                    : isHighlighted 
                      ? '1px solid rgba(16, 185, 129, 0.6)'
                      : '1px solid var(--border-color)',
                  boxShadow: isSelected 
                    ? '0 0 20px rgba(139, 92, 246, 0.25)' 
                    : isHighlighted
                      ? '0 0 15px rgba(16, 185, 129, 0.15)'
                      : 'none',
                  cursor: 'pointer',
                  transform: isSelected || isHighlighted ? 'translateY(-4px)' : 'none',
                  transition: 'all 0.3s ease',
                  overflow: 'hidden'
                }}
              >
                {/* Node Header */}
                <div style={{
                  padding: '16px',
                  background: role === 'fact' 
                    ? 'rgba(139, 92, 246, 0.15)' 
                    : 'rgba(59, 130, 246, 0.15)',
                  borderBottom: '1px solid var(--border-color)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Table size={16} color={role === 'fact' ? 'var(--accent)' : '#3b82f6'} />
                    <span style={{ fontWeight: 600, fontSize: '0.95rem' }}>{tableName}</span>
                  </div>
                  <span style={{
                    fontSize: '0.65rem',
                    textTransform: 'uppercase',
                    fontWeight: 700,
                    padding: '2px 6px',
                    borderRadius: '4px',
                    color: role === 'fact' ? 'var(--accent)' : '#3b82f6',
                    background: role === 'fact' ? 'rgba(139, 92, 246, 0.1)' : 'rgba(59, 130, 246, 0.1)',
                    border: `1px solid ${role === 'fact' ? 'rgba(139, 92, 246, 0.2)' : 'rgba(59, 130, 246, 0.2)'}`
                  }}>
                    {role}
                  </span>
                </div>

                {/* Node Columns */}
                <div style={{ padding: '12px 16px', display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '200px', overflowY: 'auto' }}>
                  {columns.map(col => {
                    const isKey = keys.includes(col);
                    return (
                      <div 
                        key={col} 
                        style={{ 
                          display: 'flex', 
                          justifyContent: 'space-between', 
                          alignItems: 'center',
                          fontSize: '0.8rem',
                          color: isKey ? 'var(--text-primary)' : 'var(--text-secondary)'
                        }}
                      >
                        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          {isKey && <Key size={12} color="var(--accent)" />}
                          {col}
                        </span>
                        {isKey && (
                          <span style={{ fontSize: '0.65rem', opacity: 0.6, fontStyle: 'italic' }}>
                            FK / Key
                          </span>
                        )}
                      </div>
                    );
                  })}
                  {columns.length === 0 && (
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>
                      No visible schema details
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Relationships Table */}
      <div className="glass-card" style={{ padding: '24px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '16px' }}>
          Relationship Mapping Details
        </h3>
        
        {relationships.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {relationships.map((rel, idx) => {
              const isHovered = hoveredRelation === idx;
              const isRelatedToSelection = selectedTableNode === rel.left || selectedTableNode === rel.right;

              return (
                <div 
                  key={idx}
                  onMouseEnter={() => setHoveredRelation(idx)}
                  onMouseLeave={() => setHoveredRelation(null)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '12px 20px',
                    borderRadius: '8px',
                    background: isHovered || isRelatedToSelection 
                      ? 'rgba(139, 92, 246, 0.08)' 
                      : 'var(--bg-primary)',
                    border: isHovered || isRelatedToSelection 
                      ? '1px solid rgba(139, 92, 246, 0.3)' 
                      : '1px solid var(--border-color)',
                    transition: 'all 0.2s ease'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flex: 1 }}>
                    <div style={{ textAlign: 'right', flex: 1 }}>
                      <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{rel.left}</span>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginLeft: '8px', background: 'rgba(255,255,255,0.05)', padding: '2px 6px', borderRadius: '4px' }}>
                        {rel.left_col}
                      </span>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '2px' }}>
                      <span style={{ fontSize: '0.65rem', color: 'var(--accent)', fontWeight: 600 }}>
                        {Math.round(rel.confidence * 100)}% Match
                      </span>
                      <ArrowRight size={16} color="var(--accent)" />
                    </div>

                    <div style={{ textAlign: 'left', flex: 1 }}>
                      <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{rel.right}</span>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginLeft: '8px', background: 'rgba(255,255,255,0.05)', padding: '2px 6px', borderRadius: '4px' }}>
                        {rel.right_col}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', textAlign: 'center', padding: '20px 0' }}>
            No connections found. Tables are loaded as independent datasets.
          </div>
        )}
      </div>
    </div>
  );
}
