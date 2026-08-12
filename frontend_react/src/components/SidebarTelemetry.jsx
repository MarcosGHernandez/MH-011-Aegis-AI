import React, { useRef, useEffect } from 'react';
import { Shield, Eye, AlertOctagon, Terminal, User, Car } from 'lucide-react';

export default function SidebarTelemetry({ latestTelemetry, logs }) {
  const logContainerRef = useRef(null);

  useEffect(() => {
    if (logContainerRef.current) {
      logContainerRef.current.scrollTop = logContainerRef.current.scrollHeight;
    }
  }, [logs]);

  // Aggregate active detections across telemetry
  const activeDetections = latestTelemetry?.detections || [];
  const armsDetected = latestTelemetry?.extended_arms_detected || false;
  const roiViolation = latestTelemetry?.roi_violation || false;

  const personCount = latestTelemetry?.person_count ?? activeDetections.filter(d => (d.category || d.label) === 'person').length;
  const vehicleCount = latestTelemetry?.vehicle_count ?? activeDetections.filter(d => (d.category || d.label) === 'vehicle').length;
  const weaponCount = latestTelemetry?.weapon_count ?? activeDetections.filter(d => (d.category || d.label) === 'weapon').length;

  return (
    <aside style={styles.sidebar}>
      {/* Target Counts Summary Panel */}
      <div style={styles.panel}>
        <div style={styles.panelHeader}>
          <Shield size={16} color="#00ff66" />
          <h2 style={styles.panelTitle}>MH-011 AEGIS TARGET COUNTS</h2>
        </div>
        <div style={styles.countsGrid}>
          <div style={{ ...styles.countCard, borderColor: 'rgba(0, 229, 255, 0.4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <User size={14} color="#00e5ff" />
              <span style={{ ...styles.countLabel, color: '#00e5ff' }}>PERSONS</span>
            </div>
            <span style={{ ...styles.countVal, color: '#00e5ff' }}>{personCount}</span>
          </div>

          <div style={{ ...styles.countCard, borderColor: 'rgba(255, 183, 0, 0.4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Car size={14} color="#ffb700" />
              <span style={{ ...styles.countLabel, color: '#ffb700' }}>VEHICLES</span>
            </div>
            <span style={{ ...styles.countVal, color: '#ffb700' }}>{vehicleCount}</span>
          </div>

          <div style={{ ...styles.countCard, borderColor: weaponCount > 0 ? '#ff2a4b' : 'rgba(255, 255, 255, 0.1)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <AlertOctagon size={14} color={weaponCount > 0 ? '#ff2a4b' : '#64748b'} />
              <span style={{ ...styles.countLabel, color: weaponCount > 0 ? '#ff2a4b' : '#64748b' }}>WEAPONS</span>
            </div>
            <span style={{ ...styles.countVal, color: weaponCount > 0 ? '#ff2a4b' : '#64748b' }}>{weaponCount}</span>
          </div>
        </div>
      </div>

      {/* Behavior Analysis Panel */}
      <div style={styles.panel}>
        <div style={styles.panelHeader}>
          <Eye size={16} color="#00ff66" />
          <h2 style={styles.panelTitle}>BEHAVIORAL ANALYSIS</h2>
        </div>
        <div style={styles.behaviorList}>
          <div style={{ ...styles.behaviorCard, borderColor: armsDetected ? '#ff2a4b' : 'rgba(255, 255, 255, 0.08)' }}>
            <span style={{ color: armsDetected ? '#ff2a4b' : '#94a3b8' }}>EXTENDED ARMS (WEAPON AIMING)</span>
            <span style={{ ...styles.tag, backgroundColor: armsDetected ? 'rgba(255, 42, 75, 0.2)' : 'rgba(255, 255, 255, 0.05)', color: armsDetected ? '#ff2a4b' : '#64748b' }}>
              {armsDetected ? 'ACTIVE' : 'SAFE'}
            </span>
          </div>

          <div style={{ ...styles.behaviorCard, borderColor: roiViolation ? '#ff2a4b' : 'rgba(255, 255, 255, 0.08)' }}>
            <span style={{ color: roiViolation ? '#ff2a4b' : '#94a3b8' }}>RESTRICTED ZONE INTRUSION</span>
            <span style={{ ...styles.tag, backgroundColor: roiViolation ? 'rgba(255, 42, 75, 0.2)' : 'rgba(255, 255, 255, 0.05)', color: roiViolation ? '#ff2a4b' : '#64748b' }}>
              {roiViolation ? 'VIOLATION' : 'CLEAR'}
            </span>
          </div>
        </div>
      </div>

      {/* Live Detections Panel */}
      <div style={{ ...styles.panel, flex: 1 }}>
        <div style={styles.panelHeader}>
          <AlertOctagon size={16} color="#00ff66" />
          <h2 style={styles.panelTitle}>LIVE DETECTIONS</h2>
        </div>
        <div style={styles.detectionList}>
          {activeDetections.length === 0 ? (
            <div style={styles.emptyState}>No threat or object detected in view</div>
          ) : (
            activeDetections.map((det, idx) => {
              const cat = det.category || 'weapon';
              let badgeColor = '#00ff66';
              if (cat === 'person') badgeColor = '#00e5ff';
              else if (cat === 'vehicle') badgeColor = '#ffb700';
              else if (cat === 'weapon') badgeColor = '#ff2a4b';

              return (
                <div key={idx} style={{ ...styles.detectionItem, borderColor: badgeColor }}>
                  <div>
                    <span style={{ ...styles.detClass, color: badgeColor }}>{det.label.toUpperCase()}</span>
                    <span style={styles.detCam}>{latestTelemetry?.camera_name || `CAM ${latestTelemetry?.camera_id}`}</span>
                  </div>
                  <span style={{ ...styles.detConf, color: badgeColor }}>
                    {Math.round(det.confidence * 100)}%
                  </span>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* System Logs Panel */}
      <div style={{ ...styles.panel, height: '180px' }}>
        <div style={styles.panelHeader}>
          <Terminal size={16} color="#00ff66" />
          <h2 style={styles.panelTitle}>SYSTEM AUDIT LOGS</h2>
        </div>
        <div ref={logContainerRef} style={styles.logBox}>
          {logs.length === 0 ? (
            <div style={styles.emptyState}>Initializing system log stream...</div>
          ) : (
            logs.map((log, index) => (
              <div key={index} style={styles.logLine}>
                <span style={styles.logTime}>[{log.time}]</span>
                <span style={{
                  color: log.type === 'error' ? '#ff2a4b' : log.type === 'warning' ? '#ffb700' : '#00ff66'
                }}>
                  {log.text}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </aside>
  );
}

const styles = {
  sidebar: {
    width: '340px', backgroundColor: 'rgba(10, 14, 22, 0.95)',
    borderLeft: '1px solid rgba(0, 255, 102, 0.2)', padding: '16px',
    display: 'flex', flexDirection: 'column', gap: '14px',
    backdropFilter: 'blur(10px)', overflowY: 'auto'
  },
  panel: {
    backgroundColor: 'rgba(15, 23, 42, 0.6)', border: '1px solid rgba(255, 255, 255, 0.08)',
    borderRadius: '8px', padding: '12px', display: 'flex', flexDirection: 'column', gap: '10px'
  },
  panelHeader: {
    display: 'flex', alignItems: 'center', gap: '8px', borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
    paddingBottom: '8px'
  },
  panelTitle: {
    fontSize: '11px', fontWeight: 800, color: '#fff', fontFamily: 'var(--font-mono)',
    letterSpacing: '1px'
  },
  countsGrid: {
    display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px'
  },
  countCard: {
    backgroundColor: 'rgba(0, 0, 0, 0.4)', border: '1px solid',
    borderRadius: '6px', padding: '8px 6px', display: 'flex',
    flexDirection: 'column', alignItems: 'center', gap: '4px'
  },
  countLabel: {
    fontSize: '8px', fontFamily: 'var(--font-mono)', fontWeight: 800, letterSpacing: '0.5px'
  },
  countVal: {
    fontSize: '16px', fontFamily: 'var(--font-mono)', fontWeight: 800
  },
  behaviorList: {
    display: 'flex', flexDirection: 'column', gap: '8px'
  },
  behaviorCard: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    padding: '8px 10px', backgroundColor: 'rgba(0, 0, 0, 0.3)',
    border: '1px solid', borderRadius: '6px', fontSize: '10px',
    fontFamily: 'var(--font-mono)', fontWeight: 700
  },
  tag: {
    fontSize: '9px', padding: '2px 6px', borderRadius: '4px', fontWeight: 800
  },
  detectionList: {
    display: 'flex', flexDirection: 'column', gap: '8px', flex: 1,
    overflowY: 'auto', maxHeight: '180px'
  },
  detectionItem: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    padding: '8px 10px', backgroundColor: 'rgba(0, 0, 0, 0.4)',
    borderLeft: '3px solid', borderRadius: '4px'
  },
  detClass: {
    display: 'block', fontSize: '11px', fontWeight: 700,
    fontFamily: 'var(--font-mono)'
  },
  detCam: {
    display: 'block', fontSize: '9px', color: '#64748b',
    fontFamily: 'var(--font-mono)'
  },
  detConf: {
    fontSize: '12px', fontWeight: 800, fontFamily: 'var(--font-mono)'
  },
  logBox: {
    flex: 1, backgroundColor: 'rgba(5, 7, 10, 0.8)',
    borderRadius: '6px', padding: '8px', overflowY: 'auto',
    display: 'flex', flexDirection: 'column', gap: '4px',
    fontFamily: 'var(--font-mono)', fontSize: '10px'
  },
  logLine: {
    display: 'flex', gap: '6px', lineHeight: '1.4'
  },
  logTime: {
    color: '#64748b'
  },
  emptyState: {
    fontSize: '10px', color: '#64748b', fontFamily: 'var(--font-mono)',
    textAlign: 'center', padding: '20px 0'
  }
};
