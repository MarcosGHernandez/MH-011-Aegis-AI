import React from 'react';
import { Shield, Cpu, Activity, AlertOctagon, Video, LogOut, Plus, Film, Volume2, VolumeX, Target, Sliders } from 'lucide-react';

export default function Header({
  isConnected,
  engineInfo,
  throughputFps,
  threatLevel,
  isAlert,
  cameraCount,
  audioMuted,
  onToggleAudio,
  onOpenAddCam,
  onOpenEvidence,
  onOpenRoi,
  onOpenSettings,
  onLogout
}) {
  const threatPct = Math.round(threatLevel * 100);

  return (
    <header style={styles.header}>
      <div style={styles.brandGroup}>
        <div style={{ ...styles.statusDot, backgroundColor: isConnected ? '#00ff66' : '#ff2a4b' }} />
        <Shield size={24} color="#00ff66" />
        <div style={styles.brandTitle}>
          MH-011 <span style={styles.brandSub}>AEGIS AI | C4 SOC</span>
        </div>
      </div>

      <div style={styles.metricsGroup}>
        <div style={styles.metricItem}>
          <Cpu size={16} color="#94a3b8" />
          <div>
            <span style={styles.metricLabel}>ENGINE</span>
            <span style={styles.metricValue}>{engineInfo || 'TENSORRT FP16'}</span>
          </div>
        </div>

        <div style={styles.metricItem}>
          <Activity size={16} color="#94a3b8" />
          <div>
            <span style={styles.metricLabel}>THROUGHPUT</span>
            <span style={styles.metricValue}>{throughputFps ? `${throughputFps.toFixed(1)} FPS` : '0 FPS'}</span>
          </div>
        </div>

        <div style={styles.metricItem}>
          <Video size={16} color="#94a3b8" />
          <div>
            <span style={styles.metricLabel}>CAMERAS</span>
            <span style={styles.metricValue}>{cameraCount} ACTIVE</span>
          </div>
        </div>

        <div style={{ ...styles.metricItem, ...styles.threatItem, borderColor: isAlert ? '#ff2a4b' : 'rgba(0, 255, 102, 0.2)' }}>
          <AlertOctagon size={18} color={isAlert ? '#ff2a4b' : '#00ff66'} className={isAlert ? 'flash-danger' : ''} />
          <div>
            <span style={styles.metricLabel}>THREAT LEVEL</span>
            <span style={{ ...styles.metricValue, color: isAlert ? '#ff2a4b' : '#00ff66' }}>{threatPct}%</span>
          </div>
        </div>

        <button onClick={onOpenEvidence} style={styles.headerBtn} title="Evidence Vault & Incident Records">
          <Film size={15} /> VAULT
        </button>

        <button onClick={onOpenRoi} style={styles.headerBtn} title="Draw Restricted Zones (RoI)">
          <Target size={15} color="#ff2a4b" /> RoI ZONES
        </button>

        <button onClick={onOpenSettings} style={styles.headerBtn} title="Adjust AI Sensitivity & Thresholds">
          <Sliders size={15} /> TUNER
        </button>

        <button onClick={onOpenAddCam} style={styles.addCamBtn}>
          <Plus size={15} /> ADD CAM
        </button>

        <button onClick={onToggleAudio} style={styles.audioBtn} title={audioMuted ? 'Unmute Siren Alarm' : 'Mute Siren Alarm'}>
          {audioMuted ? <VolumeX size={15} color="#ff2a4b" /> : <Volume2 size={15} color="#00ff66" />}
        </button>

        <button onClick={onLogout} style={styles.logoutBtn} title="Sign Out">
          <LogOut size={15} />
        </button>
      </div>
    </header>
  );
}

const styles = {
  header: {
    height: '64px',
    backgroundColor: 'rgba(10, 14, 22, 0.95)',
    borderBottom: '1px solid rgba(0, 255, 102, 0.2)',
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
    padding: '0 24px', backdropFilter: 'blur(10px)', zIndex: 100
  },
  brandGroup: {
    display: 'flex', alignItems: 'center', gap: '12px'
  },
  statusDot: {
    width: '10px', height: '10px', borderRadius: '50%',
    boxShadow: '0 0 10px currentColor'
  },
  brandTitle: {
    fontSize: '18px', fontWeight: 800, letterSpacing: '2px', color: '#fff',
    fontFamily: 'var(--font-mono)'
  },
  brandSub: {
    color: '#00ff66', fontSize: '13px', fontWeight: 600, marginLeft: '6px'
  },
  metricsGroup: {
    display: 'flex', alignItems: 'center', gap: '10px'
  },
  metricItem: {
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '6px 12px', backgroundColor: 'rgba(15, 23, 42, 0.6)',
    border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '6px'
  },
  metricLabel: {
    display: 'block', fontSize: '9px', color: '#64748b',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px', fontWeight: 700
  },
  metricValue: {
    display: 'block', fontSize: '12px', color: '#00ff66',
    fontFamily: 'var(--font-mono)', fontWeight: 700
  },
  threatItem: {
    backgroundColor: 'rgba(0, 0, 0, 0.4)',
    minWidth: '120px'
  },
  headerBtn: {
    display: 'flex', alignItems: 'center', gap: '5px',
    padding: '7px 11px', backgroundColor: 'rgba(0, 255, 102, 0.08)',
    color: '#00ff66', border: '1px solid rgba(0, 255, 102, 0.3)',
    borderRadius: '6px', fontFamily: 'var(--font-mono)', fontSize: '11px',
    fontWeight: 700, cursor: 'pointer', transition: 'all 0.2s ease'
  },
  addCamBtn: {
    display: 'flex', alignItems: 'center', gap: '5px',
    padding: '7px 12px', backgroundColor: '#00ff66',
    color: '#05070a', border: 'none',
    borderRadius: '6px', fontFamily: 'var(--font-mono)', fontSize: '11px',
    fontWeight: 700, cursor: 'pointer', transition: 'all 0.2s ease'
  },
  audioBtn: {
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    padding: '7px', backgroundColor: 'rgba(15, 23, 42, 0.8)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    borderRadius: '6px', cursor: 'pointer', transition: 'all 0.2s ease'
  },
  logoutBtn: {
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    padding: '7px', backgroundColor: 'rgba(255, 42, 75, 0.1)',
    color: '#ff2a4b', border: '1px solid rgba(255, 42, 75, 0.3)',
    borderRadius: '6px', cursor: 'pointer', transition: 'all 0.2s ease'
  }
};
