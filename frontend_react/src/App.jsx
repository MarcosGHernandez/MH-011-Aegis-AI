import React, { useState, useEffect, useRef } from 'react';
import Header from './components/Header';
import CameraCard from './components/CameraCard';
import SidebarTelemetry from './components/SidebarTelemetry';
import LoginOverlay from './components/LoginOverlay';
import AddCameraModal from './components/AddCameraModal';
import EditCameraModal from './components/EditCameraModal';
import EvidenceVaultModal from './components/EvidenceVaultModal';
import RoiDrawerModal from './components/RoiDrawerModal';
import SettingsModal from './components/SettingsModal';
import { playSirenAlarm, stopSirenAlarm } from './utils/audioAlarm';
import { LayoutGrid, Square, Eye, EyeOff } from 'lucide-react';

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('sentinel_token'));
  const [isConnected, setIsConnected] = useState(false);
  const [cameras, setCameras] = useState([]);
  const [viewMode, setViewMode] = useState('grid');
  const [onlineOnly, setOnlineOnly] = useState(true);
  const [audioMuted, setAudioMuted] = useState(false);
  
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [isEvidenceModalOpen, setIsEvidenceModalOpen] = useState(false);
  const [isRoiModalOpen, setIsRoiModalOpen] = useState(false);
  const [isSettingsModalOpen, setIsSettingsModalOpen] = useState(false);
  const [editingCamera, setEditingCamera] = useState(null);

  // Telemetry state per camera
  const [telemetryByCam, setTelemetryByCam] = useState({});
  const [latestTelemetry, setLatestTelemetry] = useState(null);
  const [engineInfo, setEngineInfo] = useState('TRT FP16');
  const [logs, setLogs] = useState([]);

  const wsRef = useRef(null);

  const addLog = (text, type = 'info') => {
    const time = new Date().toISOString().split('T')[1].slice(0, 8);
    setLogs((prev) => [...prev.slice(-45), { time, text, type }]);
  };

  // Fetch active cameras from backend
  const fetchCameras = async () => {
    try {
      const res = await fetch('/api/config/cameras');
      if (res.ok) {
        const data = await res.json();
        setCameras(data);
        addLog(`Loaded ${data.length} registered cameras from DB.`);
      }
    } catch (err) {
      addLog('Failed to fetch camera config.', 'error');
    }
  };

  // Check Backend Health
  const checkHealth = async () => {
    try {
      const res = await fetch('/api/health');
      if (res.ok) {
        const data = await res.json();
        setEngineInfo(data.detector_engine.includes('TensorRT') ? 'TRT FP16' : 'PyTorch');
        addLog(`Backend Online | Engine: ${data.detector_engine}`);
      }
    } catch (e) {
      addLog('Backend connection error.', 'error');
    }
  };

  // Initialize WebSockets
  useEffect(() => {
    if (!token) return;

    checkHealth();
    fetchCameras();

    const connectWs = () => {
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsHost = window.location.host || '127.0.0.1:8000';
      const ws = new WebSocket(`${wsProtocol}//${wsHost}/ws/telemetry`);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        addLog('WebSocket Telemetry Channel Established.', 'info');
      };

      ws.onclose = () => {
        setIsConnected(false);
        addLog('WebSocket Connection dropped. Retrying in 3s...', 'warning');
        setTimeout(connectWs, 3000);
      };

      ws.onerror = () => {
        addLog('WebSocket Transport Error.', 'error');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'telemetry') {
            setLatestTelemetry(data);
            setTelemetryByCam((prev) => ({
              ...prev,
              [data.camera_id]: data
            }));
          }
        } catch (e) {
          console.error(e);
        }
      };
    };

    connectWs();

    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [token]);

  // Handle Siren Alarm Trigger
  const globalIsAlert = Object.values(telemetryByCam).some((t) => t.is_alert_triggered);

  useEffect(() => {
    if (globalIsAlert && !audioMuted) {
      playSirenAlarm();
    } else {
      stopSirenAlarm();
    }
  }, [globalIsAlert, audioMuted]);

  const handleDeleteCamera = async (id) => {
    try {
      const res = await fetch(`/api/config/cameras/${id}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        addLog(`Camera node #${id} deleted successfully.`, 'warning');
        setTelemetryByCam((prev) => {
          const updated = { ...prev };
          delete updated[id];
          return updated;
        });
        fetchCameras();
      }
    } catch (e) {
      addLog(`Failed to delete camera #${id}`, 'error');
    }
  };

  const handleLogout = () => {
    stopSirenAlarm();
    localStorage.removeItem('sentinel_token');
    setToken(null);
  };

  if (!token) {
    return <LoginOverlay onLoginSuccess={(t) => setToken(t)} />;
  }

  // Filter visible cameras
  const visibleCameras = onlineOnly ? cameras.filter(c => c.status === 'ONLINE' || c.id === 1) : cameras;

  // Calculate overall threat level across all active streams
  const globalThreatLevel = latestTelemetry?.threat_level || 0;
  const throughputFps = latestTelemetry?.fps || 0;

  return (
    <div style={styles.appContainer}>
      <Header
        isConnected={isConnected}
        engineInfo={engineInfo}
        throughputFps={throughputFps}
        threatLevel={globalThreatLevel}
        isAlert={globalIsAlert}
        cameraCount={visibleCameras.length}
        audioMuted={audioMuted}
        onToggleAudio={() => setAudioMuted(!audioMuted)}
        onOpenAddCam={() => setIsAddModalOpen(true)}
        onOpenEvidence={() => setIsEvidenceModalOpen(true)}
        onOpenRoi={() => setIsRoiModalOpen(true)}
        onOpenSettings={() => setIsSettingsModalOpen(true)}
        onLogout={handleLogout}
      />

      <div style={styles.mainLayout}>
        {/* Main Center Area: Video Wall */}
        <section style={styles.videoSection}>
          <div style={styles.toolbar}>
            <div style={styles.viewToggleGroup}>
              <button
                onClick={() => setViewMode('grid')}
                style={{ ...styles.toggleBtn, backgroundColor: viewMode === 'grid' ? '#00ff66' : 'transparent', color: viewMode === 'grid' ? '#05070a' : '#94a3b8' }}
              >
                <LayoutGrid size={14} /> GRID VIEW
              </button>
              <button
                onClick={() => setViewMode('single')}
                style={{ ...styles.toggleBtn, backgroundColor: viewMode === 'single' ? '#00ff66' : 'transparent', color: viewMode === 'single' ? '#05070a' : '#94a3b8' }}
              >
                <Square size={14} /> SINGLE VIEW
              </button>
              <button
                onClick={() => setOnlineOnly(!onlineOnly)}
                style={{ ...styles.toggleBtn, backgroundColor: onlineOnly ? 'rgba(0, 255, 102, 0.15)' : 'transparent', color: onlineOnly ? '#00ff66' : '#94a3b8', borderColor: onlineOnly ? '#00ff66' : 'rgba(255, 255, 255, 0.1)' }}
              >
                {onlineOnly ? <Eye size={14} /> : <EyeOff size={14} />}
                {onlineOnly ? 'ONLINE STREAMS ONLY' : 'SHOW ALL NODES'}
              </button>
            </div>

            <span style={styles.gridInfo}>{visibleCameras.length} STREAMS ACTIVE</span>
          </div>

          <div style={{
            ...styles.videoGrid,
            gridTemplateColumns: visibleCameras.length === 1 || viewMode === 'single' ? '1fr' : 'repeat(auto-fit, minmax(440px, 1fr))'
          }}>
            {visibleCameras.length === 0 ? (
              <div style={styles.emptyGrid}>
                No active camera streams available. Click "+ ADD CAM" or toggle "SHOW ALL NODES".
              </div>
            ) : (
              visibleCameras.map((cam) => (
                <CameraCard
                  key={cam.id}
                  camera={cam}
                  telemetryData={telemetryByCam[cam.id]}
                  onEditCam={(c) => setEditingCamera(c)}
                  onDeleteCam={handleDeleteCamera}
                />
              ))
            )}
          </div>
        </section>

        {/* Right Sidebar: Telemetry & Logs */}
        <SidebarTelemetry
          latestTelemetry={latestTelemetry}
          logs={logs}
        />
      </div>

      <AddCameraModal
        isOpen={isAddModalOpen}
        onClose={() => setIsAddModalOpen(false)}
        onAddCamera={fetchCameras}
      />

      <EditCameraModal
        isOpen={!!editingCamera}
        camera={editingCamera}
        onClose={() => setEditingCamera(null)}
        onUpdateCamera={fetchCameras}
      />

      <EvidenceVaultModal
        isOpen={isEvidenceModalOpen}
        onClose={() => setIsEvidenceModalOpen(false)}
      />

      <RoiDrawerModal
        isOpen={isRoiModalOpen}
        cameras={cameras}
        onClose={() => setIsRoiModalOpen(false)}
        onSaveSuccess={() => addLog('Restricted Zone (RoI) polygon updated successfully.', 'info')}
      />

      <SettingsModal
        isOpen={isSettingsModalOpen}
        onClose={() => setIsSettingsModalOpen(false)}
      />
    </div>
  );
}

const styles = {
  appContainer: {
    display: 'flex', flexDirection: 'column', height: '100vh',
    backgroundColor: '#07090e', overflow: 'hidden'
  },
  mainLayout: {
    display: 'flex', flex: 1, overflow: 'hidden'
  },
  videoSection: {
    flex: 1, display: 'flex', flexDirection: 'column',
    padding: '16px', gap: '12px', overflow: 'hidden'
  },
  toolbar: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    padding: '8px 12px', backgroundColor: 'rgba(15, 23, 42, 0.6)',
    border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px'
  },
  viewToggleGroup: {
    display: 'flex', gap: '8px'
  },
  toggleBtn: {
    display: 'flex', alignItems: 'center', gap: '6px',
    padding: '6px 12px', border: '1px solid rgba(0, 255, 102, 0.3)',
    borderRadius: '4px', fontFamily: 'var(--font-mono)', fontSize: '11px',
    fontWeight: 700, cursor: 'pointer', transition: 'all 0.2s ease'
  },
  gridInfo: {
    fontSize: '11px', color: '#64748b', fontFamily: 'var(--font-mono)'
  },
  videoGrid: {
    display: 'grid', gap: '16px', flex: 1, overflowY: 'auto',
    alignContent: 'start'
  },
  emptyGrid: {
    gridColumn: '1 / -1', padding: '60px', textAlign: 'center',
    color: '#64748b', fontFamily: 'var(--font-mono)', fontSize: '14px',
    border: '1px dashed rgba(0, 255, 102, 0.2)', borderRadius: '8px'
  }
};
