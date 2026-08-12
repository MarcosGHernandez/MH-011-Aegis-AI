import React, { useState, useRef, useEffect } from 'react';
import { Target, Save, Trash2, X, AlertTriangle } from 'lucide-react';

export default function RoiDrawerModal({ isOpen, cameras, onClose, onSaveSuccess }) {
  const [selectedCamId, setSelectedCamId] = useState(cameras[0]?.id || 1);
  const [polygonPts, setPolygonPts] = useState([]);
  const [savedPolygons, setSavedPolygons] = useState([]);
  const [loading, setLoading] = useState(false);

  const canvasRef = useRef(null);
  const imgRef = useRef(null);

  const selectedCam = cameras.find(c => String(c.id) === String(selectedCamId)) || cameras[0];
  const streamUrl = selectedCam ? `http://127.0.0.1:8000/api/video_feed/${selectedCam.id}` : '';

  // Fetch current RoI config
  const fetchRoi = async () => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/config/roi');
      if (res.ok) {
        const data = await res.json();
        setSavedPolygons(data.roi_polygons || []);
      }
    } catch (e) {
      console.error('Failed to load RoI config:', e);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchRoi();
      setPolygonPts([]);
    }
  }, [isOpen]);

  // Handle canvas click to add polygon vertex
  const handleCanvasClick = (e) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const rect = canvas.getBoundingClientRect();
    const xClick = e.clientX - rect.left;
    const yClick = e.clientY - rect.top;

    // Normalize coordinates [0..1]
    const normX = Math.max(0, Math.min(1, xClick / canvas.width));
    const normY = Math.max(0, Math.min(1, yClick / canvas.height));

    setPolygonPts(prev => [...prev, [normX, normY]]);
  };

  // Render polygons on Canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;

    const ctx = canvas.getContext('2d');
    const rect = img.getBoundingClientRect();

    if (rect.width > 0 && rect.height > 0) {
      canvas.width = rect.width;
      canvas.height = rect.height;
    }

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw saved polygons (Green fill, dashed border)
    savedPolygons.forEach(poly => {
      if (!poly || poly.length < 3) return;
      ctx.beginPath();
      ctx.moveTo(poly[0][0] * canvas.width, poly[0][1] * canvas.height);
      for (let i = 1; i < poly.length; i++) {
        ctx.lineTo(poly[i][0] * canvas.width, poly[i][1] * canvas.height);
      }
      ctx.closePath();
      ctx.fillStyle = 'rgba(0, 255, 102, 0.15)';
      ctx.fill();
      ctx.strokeStyle = '#00ff66';
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 6]);
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // Draw polygon currently being edited (Red fill, solid border)
    if (polygonPts.length > 0) {
      ctx.beginPath();
      ctx.moveTo(polygonPts[0][0] * canvas.width, polygonPts[0][1] * canvas.height);
      for (let i = 1; i < polygonPts.length; i++) {
        ctx.lineTo(polygonPts[i][0] * canvas.width, polygonPts[i][1] * canvas.height);
      }
      ctx.fillStyle = 'rgba(255, 42, 75, 0.25)';
      ctx.fill();
      ctx.strokeStyle = '#ff2a4b';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Draw red vertices
      polygonPts.forEach(([nx, ny]) => {
        ctx.fillStyle = '#ff2a4b';
        ctx.beginPath();
        ctx.arc(nx * canvas.width, ny * canvas.height, 5, 0, Math.PI * 2);
        ctx.fill();
      });
    }
  }, [polygonPts, savedPolygons, selectedCamId]);

  if (!isOpen) return null;

  const handleSave = async () => {
    if (polygonPts.length < 3) {
      alert('Debes definir al menos 3 vértices para formar un polígono de zona restringida.');
      return;
    }

    const newPolygons = [...savedPolygons, polygonPts];
    setLoading(true);

    try {
      const res = await fetch('http://127.0.0.1:8000/api/config/roi', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ roi_polygons: newPolygons })
      });

      if (res.ok) {
        setSavedPolygons(newPolygons);
        setPolygonPts([]);
        if (onSaveSuccess) onSaveSuccess();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleClearAll = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://127.0.0.1:8000/api/config/roi', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ roi_polygons: [] })
      });

      if (res.ok) {
        setSavedPolygons([]);
        setPolygonPts([]);
        if (onSaveSuccess) onSaveSuccess();
      }
    } catch (e) {
      console.error(e);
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
            <Target size={20} color="#ff2a4b" />
            <div>
              <h2 style={styles.title}>RESTRICTED ZONE (RoI) DRAWER</h2>
              <span style={styles.subtitle}>HAZ CLICS SOBRE EL VIDEO PARA DELIMITAR ZONAS DE ALERTA DE INTRUSIÓN</span>
            </div>
          </div>
          <button onClick={onClose} style={styles.closeBtn}><X size={20} /></button>
        </div>

        {/* Toolbar */}
        <div style={styles.toolbar}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={styles.label}>TARGET CAMERA:</span>
            <select
              value={selectedCamId}
              onChange={(e) => {
                setSelectedCamId(e.target.value);
                setPolygonPts([]);
              }}
              style={styles.select}
            >
              {cameras.map(c => (
                <option key={c.id} value={c.id}>{c.name} ({c.location})</option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', gap: '8px' }}>
            <button onClick={() => setPolygonPts([])} style={styles.secondaryBtn}>
              RESET CURRENT POINTS ({polygonPts.length})
            </button>
            <button onClick={handleClearAll} style={styles.dangerBtn}>
              <Trash2 size={14} /> CLEAR ALL ZONES
            </button>
            <button onClick={handleSave} disabled={loading || polygonPts.length < 3} style={styles.saveBtn}>
              <Save size={14} /> SAVE RESTRICTED ZONE
            </button>
          </div>
        </div>

        {/* Stream Canvas Viewport */}
        <div style={styles.viewportContainer}>
          {selectedCam ? (
            <>
              <img
                ref={imgRef}
                src={streamUrl}
                alt="Stream RoI View"
                style={styles.videoImg}
              />
              <canvas
                ref={canvasRef}
                onClick={handleCanvasClick}
                style={styles.drawingCanvas}
              />
            </>
          ) : (
            <div style={styles.emptyView}>No active camera selected</div>
          )}
        </div>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
    backgroundColor: 'rgba(5, 7, 10, 0.92)', zIndex: 9999,
    display: 'flex', justifyContent: 'center', alignItems: 'center',
    backdropFilter: 'blur(8px)'
  },
  modal: {
    backgroundColor: 'rgba(12, 16, 25, 0.98)',
    border: '1px solid rgba(255, 42, 75, 0.4)',
    borderRadius: '12px', width: '920px', padding: '24px',
    boxShadow: '0 0 50px rgba(255, 42, 75, 0.15)',
    display: 'flex', flexDirection: 'column', gap: '16px'
  },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '12px'
  },
  title: {
    fontSize: '15px', fontWeight: 800, color: '#ff2a4b',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px'
  },
  subtitle: {
    fontSize: '10px', color: '#64748b', fontFamily: 'var(--font-mono)'
  },
  closeBtn: {
    background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer'
  },
  toolbar: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    backgroundColor: 'rgba(15, 23, 42, 0.6)', padding: '10px 14px',
    borderRadius: '8px', border: '1px solid rgba(255, 255, 255, 0.08)'
  },
  label: {
    fontSize: '11px', color: '#94a3b8', fontFamily: 'var(--font-mono)', fontWeight: 700
  },
  select: {
    backgroundColor: '#080b11', border: '1px solid rgba(0, 255, 102, 0.2)',
    color: '#00ff66', borderRadius: '4px', padding: '6px 10px',
    fontFamily: 'var(--font-mono)', fontSize: '11px', outline: 'none'
  },
  secondaryBtn: {
    padding: '6px 12px', backgroundColor: 'transparent',
    border: '1px solid #64748b', color: '#94a3b8', borderRadius: '4px',
    fontFamily: 'var(--font-mono)', fontSize: '11px', cursor: 'pointer'
  },
  dangerBtn: {
    display: 'flex', alignItems: 'center', gap: '4px',
    padding: '6px 12px', backgroundColor: 'rgba(255, 42, 75, 0.15)',
    border: '1px solid #ff2a4b', color: '#ff2a4b', borderRadius: '4px',
    fontFamily: 'var(--font-mono)', fontSize: '11px', fontWeight: 700, cursor: 'pointer'
  },
  saveBtn: {
    display: 'flex', alignItems: 'center', gap: '4px',
    padding: '6px 14px', backgroundColor: '#00ff66', color: '#05070a',
    border: 'none', borderRadius: '4px', fontFamily: 'var(--font-mono)',
    fontSize: '11px', fontWeight: 700, cursor: 'pointer'
  },
  viewportContainer: {
    position: 'relative', width: '100%', aspectRatio: '16/9',
    backgroundColor: '#000', borderRadius: '8px', overflow: 'hidden',
    border: '1px solid rgba(255, 42, 75, 0.3)', cursor: 'crosshair'
  },
  videoImg: {
    width: '100%', height: '100%', objectFit: 'fill',
    position: 'absolute', top: 0, left: 0
  },
  drawingCanvas: {
    position: 'absolute', top: 0, left: 0,
    width: '100%', height: '100%', zIndex: 2
  },
  emptyView: {
    width: '100%', height: '100%', display: 'flex',
    alignItems: 'center', justifyContent: 'center', color: '#64748b',
    fontFamily: 'var(--font-mono)'
  }
};
