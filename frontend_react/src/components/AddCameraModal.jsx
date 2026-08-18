import React, { useState } from 'react';
import { Video, Plus, X } from 'lucide-react';

export default function AddCameraModal({ isOpen, onClose, onAddCamera }) {
  const [name, setName] = useState('');
  const [location, setLocation] = useState('Sector Norte');
  const [rtspUrl, setRtspUrl] = useState('0');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    let finalUrl = rtspUrl.trim();
    // Auto-normalize IP entries to DroidCam HTTP video stream format
    if (!finalUrl.startsWith('http') && !finalUrl.startsWith('rtsp') && !/^\d+$/.test(finalUrl)) {
      if (finalUrl.includes(':')) {
        finalUrl = `http://${finalUrl}/video`;
      } else {
        finalUrl = `http://${finalUrl}:4747/video`;
      }
    }

    try {
      const res = await fetch('/api/config/cameras', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name || `Cámara ${Date.now().toString().slice(-4)}`,
          location: location || 'Sector General',
          rtsp_url: finalUrl,
          is_active: true
        })
      });

      if (res.ok) {
        onAddCamera();
        onClose();
        setName('');
        setRtspUrl('0');
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const applyPreset = (presetType) => {
    if (presetType === 'droidcam') {
      setName('Celular DroidCam');
      setLocation('Acceso Móvil Wi-Fi');
      setRtspUrl('http://192.168.0.106:4747/video');
    } else if (presetType === 'webcam0') {
      setName('Webcam Principal (USB 0)');
      setLocation('Control C4 Principal');
      setRtspUrl('0');
    } else if (presetType === 'webcam1') {
      setName('Webcam Secundaria (USB 1)');
      setLocation('Sector Acceso 2');
      setRtspUrl('1');
    } else if (presetType === 'rtsp') {
      setName('Cámara IP Perimetral');
      setLocation('Barda Perimetral');
      setRtspUrl('rtsp://192.168.1.100:554/live');
    }
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.modal}>
        <div style={styles.header}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Video size={18} color="#00ff66" />
            <h2 style={styles.title}>REGISTER RTSP / LOCAL CAMERA</h2>
          </div>
          <button onClick={onClose} style={styles.closeBtn}><X size={18} /></button>
        </div>

        {/* Preset Quick Selector */}
        <div style={{ marginBottom: '16px' }}>
          <label style={{ fontSize: '11px', color: '#64748b', fontFamily: 'var(--font-mono)', display: 'block', marginBottom: '6px' }}>
            QUICK SOURCE PRESETS:
          </label>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <button
              type="button"
              onClick={() => applyPreset('droidcam')}
              style={{ padding: '6px 8px', fontSize: '11px', backgroundColor: 'rgba(0, 229, 255, 0.1)', color: '#00e5ff', border: '1px solid rgba(0, 229, 255, 0.3)', borderRadius: '4px', cursor: 'pointer', textAlign: 'left' }}
            >
              📱 DroidCam (192.168.0.106)
            </button>
            <button
              type="button"
              onClick={() => applyPreset('webcam0')}
              style={{ padding: '6px 8px', fontSize: '11px', backgroundColor: 'rgba(0, 255, 102, 0.1)', color: '#00ff66', border: '1px solid rgba(0, 255, 102, 0.3)', borderRadius: '4px', cursor: 'pointer', textAlign: 'left' }}
            >
              📹 USB Webcam (0)
            </button>
            <button
              type="button"
              onClick={() => applyPreset('webcam1')}
              style={{ padding: '6px 8px', fontSize: '11px', backgroundColor: 'rgba(255, 183, 0, 0.1)', color: '#ffb700', border: '1px solid rgba(255, 183, 0, 0.3)', borderRadius: '4px', cursor: 'pointer', textAlign: 'left' }}
            >
              📹 USB Webcam (1)
            </button>
            <button
              type="button"
              onClick={() => applyPreset('rtsp')}
              style={{ padding: '6px 8px', fontSize: '11px', backgroundColor: 'rgba(148, 163, 184, 0.1)', color: '#94a3b8', border: '1px solid rgba(148, 163, 184, 0.3)', borderRadius: '4px', cursor: 'pointer', textAlign: 'left' }}
            >
              🌐 RTSP IP Camera
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit} style={styles.form}>
          <div style={styles.inputGroup}>
            <label style={styles.label}>CAMERA IDENTIFIER / NAME</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Cámara Acceso Principal"
              required
              style={styles.input}
            />
          </div>

          <div style={styles.inputGroup}>
            <label style={styles.label}>LOCATION / ZONE</label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g. Entrada Norte"
              style={styles.input}
            />
          </div>

          <div style={styles.inputGroup}>
            <label style={styles.label}>RTSP STREAM URL / IP / WEBCAM INDEX</label>
            <input
              type="text"
              value={rtspUrl}
              onChange={(e) => setRtspUrl(e.target.value)}
              placeholder="e.g. 192.168.0.106:4747 o 0 o rtsp://..."
              required
              style={styles.input}
            />
          </div>

          <div style={styles.actions}>
            <button type="button" onClick={onClose} style={styles.cancelBtn}>CANCEL</button>
            <button type="submit" disabled={loading} style={styles.submitBtn}>
              <Plus size={16} /> {loading ? 'ADDING...' : 'REGISTER CAMERA'}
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
    backgroundColor: 'rgba(5, 7, 10, 0.85)', zIndex: 9999,
    display: 'flex', justifyContent: 'center', alignItems: 'center',
    backdropFilter: 'blur(6px)'
  },
  modal: {
    backgroundColor: 'rgba(12, 16, 25, 0.95)',
    border: '1px solid rgba(0, 255, 102, 0.3)',
    borderRadius: '10px', width: '450px', padding: '24px',
    boxShadow: '0 0 30px rgba(0, 255, 102, 0.15)'
  },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    marginBottom: '20px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
    paddingBottom: '12px'
  },
  title: {
    fontSize: '14px', fontWeight: 700, color: '#00ff66',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px'
  },
  closeBtn: {
    background: 'none', border: 'none', color: '#64748b', cursor: 'pointer'
  },
  form: {
    display: 'flex', flexDirection: 'column', gap: '16px'
  },
  inputGroup: {
    display: 'flex', flexDirection: 'column', gap: '6px'
  },
  label: {
    fontSize: '10px', color: '#94a3b8', fontFamily: 'var(--font-mono)', fontWeight: 700
  },
  input: {
    padding: '10px 12px', backgroundColor: '#080b11',
    border: '1px solid rgba(0, 255, 102, 0.2)', borderRadius: '6px',
    color: '#00ff66', fontFamily: 'var(--font-mono)', fontSize: '13px', outline: 'none'
  },
  actions: {
    display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '10px'
  },
  cancelBtn: {
    padding: '10px 16px', backgroundColor: 'transparent',
    border: '1px solid #64748b', color: '#94a3b8', borderRadius: '6px',
    fontFamily: 'var(--font-mono)', cursor: 'pointer'
  },
  submitBtn: {
    display: 'flex', alignItems: 'center', gap: '6px',
    padding: '10px 18px', backgroundColor: '#00ff66', color: '#05070a',
    border: 'none', borderRadius: '6px', fontWeight: 700,
    fontFamily: 'var(--font-mono)', cursor: 'pointer'
  }
};
