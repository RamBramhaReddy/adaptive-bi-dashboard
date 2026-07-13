import React, { useState } from 'react';
import { Sparkles, X, AlertCircle, TrendingUp, Lightbulb } from 'lucide-react';

const API_BASE = 'http://localhost:8000';

export default function AiAssessmentPanel({ dashboardData, aiProvider, selectedTable, onClose }) {
  const [loading, setLoading] = useState(false);
  const [assessment, setAssessment] = useState(null);
  const [chatHistory, setChatHistory] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  const handleAnalyze = async () => {
    if (!dashboardData) return;
    setLoading(true);
    setAssessment(null);
    
    try {
      // Build context from dashboard data
      const context = {
        table_name: selectedTable,
        kpis: dashboardData.kpis,
        total_rows: dashboardData.total_rows,
        // We only send a tiny preview and basic schema to keep the payload small
        preview: dashboardData.preview ? dashboardData.preview.slice(0, 5) : []
      };

      const res = await fetch(`${API_BASE}/analyze_dashboard`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider: aiProvider,
          context: context,
          question: "Provide a comprehensive business assessment of this dashboard data."
        })
      });

      const data = await res.json();
      if (res.ok && !data.error && !data.parse_error) {
        setAssessment(data);
      } else {
        alert('Failed to get assessment: ' + (data.error || 'Unknown error'));
      }
    } catch (e) {
      console.error(e);
      alert('Error analyzing dashboard');
    }
    setLoading(false);
  };

  const handleSendMessage = async () => {
    if (!chatInput.trim() || !dashboardData) return;
    
    const newMsg = { role: "user", text: chatInput };
    const updatedHistory = [...chatHistory, newMsg];
    setChatHistory(updatedHistory);
    setChatInput("");
    setChatLoading(true);

    try {
      const context = {
        table_name: selectedTable,
        kpis: dashboardData.kpis,
        total_rows: dashboardData.total_rows,
        preview: dashboardData.preview ? dashboardData.preview.slice(0, 5) : []
      };

      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider: aiProvider,
          context: context,
          chat_history: chatHistory,
          question: newMsg.text
        })
      });

      const data = await res.json();
      if (res.ok && data.response) {
        setChatHistory([...updatedHistory, { role: "ai", text: data.response }]);
      } else {
        alert('Failed to get answer: ' + (data.error || 'Unknown error'));
      }
    } catch (e) {
      console.error(e);
    }
    setChatLoading(false);
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-content glass-card" onClick={e => e.stopPropagation()}>
        <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3><Sparkles size={18} style={{ color: 'var(--accent)', marginRight: '8px' }} /> AI Assistant</h3>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer' }}>
            <X size={20} />
          </button>
        </div>

        <button className="btn-primary" onClick={handleAnalyze} disabled={loading || !dashboardData} style={{ marginBottom: '24px' }}>
          {loading ? 'Analyzing Data...' : 'Analyze Dashboard'}
        </button>

        {assessment && (
          <div className="assessment-results">
            <div className="result-section">
              <h4><TrendingUp size={16} /> Overall Summary</h4>
              <p>{assessment.overall_summary}</p>
            </div>
            
            {Array.isArray(assessment.key_trends) && assessment.key_trends.length > 0 && (
              <div className="result-section">
                <h4><TrendingUp size={16} /> Key Trends</h4>
                <ul>
                  {assessment.key_trends.map((t, i) => <li key={i}>{t}</li>)}
                </ul>
              </div>
            )}

            {Array.isArray(assessment.anomalies) && assessment.anomalies.length > 0 && (
              <div className="result-section">
                <h4><AlertCircle size={16} color="#f43f5e" /> Anomalies</h4>
                <ul>
                  {assessment.anomalies.map((a, i) => <li key={i}>{a}</li>)}
                </ul>
              </div>
            )}

            {Array.isArray(assessment.recommendations) && assessment.recommendations.length > 0 && (
              <div className="result-section">
                <h4><Lightbulb size={16} color="#f59e0b" /> Recommendations</h4>
                <ul>
                  {assessment.recommendations.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            )}
          </div>
        )}
        
        {!assessment && !loading && (
          <div className="empty-state">
            <p style={{ color: 'var(--text-secondary)', textAlign: 'center', marginTop: '20px', fontSize: '0.875rem' }}>
              Click the button above to generate a full holistic business assessment of the entire dashboard using Google Gemini.
            </p>
          </div>
        )}

        {/* Chat Section */}
        <div style={{ marginTop: '32px', borderTop: '1px solid var(--border-color)', paddingTop: '24px' }}>
          <h4 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sparkles size={16} /> Ask Questions
          </h4>
          
          <div className="chat-history" style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '16px', maxHeight: '200px', overflowY: 'auto' }}>
            {chatHistory.map((msg, idx) => (
              <div key={idx} style={{
                alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                background: msg.role === 'user' ? 'var(--accent)' : 'rgba(255,255,255,0.1)',
                color: '#fff',
                padding: '8px 12px',
                borderRadius: '12px',
                maxWidth: '85%',
                fontSize: '0.875rem'
              }}>
                {msg.text}
              </div>
            ))}
            {chatLoading && (
              <div style={{ alignSelf: 'flex-start', color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
                AI is typing...
              </div>
            )}
          </div>

          <div style={{ display: 'flex', gap: '8px' }}>
            <input 
              type="text" 
              value={chatInput}
              onChange={e => setChatInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSendMessage()}
              placeholder="Ask about the data..."
              style={{
                flex: 1,
                padding: '10px 12px',
                background: 'var(--bg-primary)',
                border: '1px solid var(--border-color)',
                color: 'white',
                borderRadius: '8px',
                outline: 'none'
              }}
            />
            <button 
              onClick={handleSendMessage} 
              disabled={chatLoading || !chatInput.trim()}
              style={{
                padding: '10px 16px',
                background: 'var(--accent)',
                color: 'white',
                border: 'none',
                borderRadius: '8px',
                cursor: chatLoading || !chatInput.trim() ? 'not-allowed' : 'pointer',
                opacity: chatLoading || !chatInput.trim() ? 0.5 : 1
              }}
            >
              Send
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
