import React, { useState, useEffect } from 'react';
import { Sliders, Save, X, RefreshCw, ShieldAlert, Cpu } from 'lucide-react';

export default function SettingsModal({ isOpen, onClose }) {
  const [confThreshold, setConfThreshold] = useState(0.25);
  const [alertThreshold, setAlertThreshold] = useState(0.70);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState('');

  const fetchThresholds = async () => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/config/thresholds');
      if (res.ok) {
        const data = await res.json();
        setConfThreshold(data.conf_threshold);
        setAlertThreshold(data.alert_threshold);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchThresholds();
      setMsg('');
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMsg('');

    try {
      const res = await fetch('http://127.0.0.1:8000/api/config/thresholds', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conf_threshold: parseFloat(confThreshold),
          alert_threshold: parseFloat(alertThreshold)
        })
      });

      if (res.ok) {
        setMsg('Sent-ia-nel AI Thresholds updated live in runtime!');
        setTimeout(onClose, 1200);
      }
    } catch (err) {
      setMsg('Failed to update thresholds.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.modal}>
        {/* Header */}
        <div style={styles.header}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Sliders size={20} color="#00ff66" />
            <div>
              <h2 style={styles.title}>SENT-IA-NEL AI TUNER & SENSITIVITY</h2>
              <span style={styles.subtitle}>AJUSTE EN TIEMPO REAL DE UMBRALES DE DETECCIÓN E INFERENCIA</span>
            </div>
          </div>
          <button onClick={onClose} style={styles.closeBtn}><X size={20} /></button>
        </div>

        <form onSubmit={handleSubmit} style={styles.form}>
          {/* Slider 1: Detection Confidence */}
          <div style={styles.controlCard}>
            <div style={styles.cardHeader}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Cpu size={16} color="#00ff66" />
                <span style={styles.cardTitle}>YOLO THREAT DETECTION CONFIDENCE</span>
              </div>
              <span style={styles.valueBadge}>{Math.round(confThreshold * 100)}%</span>
            </div>
            <p style={styles.desc}>
              Mínimo porcentaje de certeza requerido para marcar un objeto hostil en pantalla. (Recomendado: 25% - 45%).
            </p>
            <input
              type="range"
              min="0.10"
              max="0.85"
              step="0.05"
              value={confThreshold}
              onChange={(e) => setConfThreshold(e.target.value)}
              style={styles.slider}
            />
          </div>

          {/* Slider 2: Alert Threshold */}
          <div style={styles.controlCard}>
            <div style={styles.cardHeader}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShieldAlert size={16} color="#ff2a4b" />
                <span style={styles.cardTitle}>BEHAVIOR SIREN ALERT THRESHOLD</span>
              </div>
              <span style={{ ...styles.valueBadge, color: '#ff2a4b', borderColor: '#ff2a4b' }}>
                {Math.round(alertThreshold * 100)}%
              </span>
            </div>
            <p style={styles.desc}>
              Nivel de amenaza combinado (pose + arma + RoI) necesario para detonar la sirena sonora y guardar video evidencia.
            </p>
            <input
              type="range"
              min="0.20"
              max="0.95"
              step="0.05"
              value={alertThreshold}
              onChange={(e) => setAlertThreshold(e.target.value)}
              style={styles.slider}
            />
          </div>

          {msg && <div style={styles.msgBox}>{msg}</div>}

          <div style={styles.actions}>
            <button type="button" onClick={onClose} style={styles.cancelBtn}>CANCEL</button>
            <button type="submit" disabled={loading} style={styles.submitBtn}>
              <Save size={16} /> {loading ? 'SAVING...' : 'APPLY LIVE THRESHOLDS'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
    backgroundColor: 'rgba(5, 7, 10, 0.9)', zIndex: 9999,
    display: 'flex', justifyContent: 'center', alignItems: 'center',
    backdropFilter: 'blur(8px)'
  },
  modal: {
    backgroundColor: 'rgba(12, 16, 25, 0.98)',
    border: '1px solid rgba(0, 255, 102, 0.3)',
    borderRadius: '12px', width: '520px', padding: '24px',
    boxShadow: '0 0 40px rgba(0, 255, 102, 0.15)',
    display: 'flex', flexDirection: 'column', gap: '16px'
  },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '12px'
  },
  title: {
    fontSize: '14px', fontWeight: 800, color: '#00ff66',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px'
  },
  subtitle: {
    fontSize: '9px', color: '#64748b', fontFamily: 'var(--font-mono)'
  },
  closeBtn: {
    background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer'
  },
  form: {
    display: 'flex', flexDirection: 'column', gap: '16px'
  },
  controlCard: {
    backgroundColor: 'rgba(15, 23, 42, 0.6)',
    border: '1px solid rgba(255, 255, 255, 0.08)',
    borderRadius: '8px', padding: '16px', display: 'flex',
    flexDirection: 'column', gap: '10px'
  },
  cardHeader: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center'
  },
  cardTitle: {
    fontSize: '11px', fontWeight: 700, color: '#fff',
    fontFamily: 'var(--font-mono)', letterSpacing: '0.5px'
  },
  valueBadge: {
    fontSize: '13px', fontWeight: 800, color: '#00ff66',
    fontFamily: 'var(--font-mono)', padding: '2px 8px',
    backgroundColor: 'rgba(0, 0, 0, 0.4)', border: '1px solid #00ff66',
    borderRadius: '4px'
  },
  desc: {
    fontSize: '10px', color: '#94a3b8', fontFamily: 'var(--font-mono)'
  },
  slider: {
    width: '100%', accentColor: '#00ff66', cursor: 'pointer'
  },
  msgBox: {
    padding: '10px', backgroundColor: 'rgba(0, 255, 102, 0.1)',
    border: '1px solid #00ff66', borderRadius: '6px',
    color: '#00ff66', fontSize: '11px', fontFamily: 'var(--font-mono)',
    textAlign: 'center'
  },
  actions: {
    display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '6px'
  },
  cancelBtn: {
    padding: '10px 16px', backgroundColor: 'transparent',
    border: '1px solid #64748b', color: '#94a3b8', borderRadius: '6px',
    fontFamily: 'var(--font-mono)', fontSize: '11px', cursor: 'pointer'
  },
  submitBtn: {
    display: 'flex', alignItems: 'center', gap: '6px',
    padding: '10px 18px', backgroundColor: '#00ff66', color: '#05070a',
    border: 'none', borderRadius: '6px', fontWeight: 700,
    fontFamily: 'var(--font-mono)', fontSize: '11px', cursor: 'pointer'
  }
};
