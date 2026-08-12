import React, { useState, useEffect } from 'react';
import { Edit3, Save, X } from 'lucide-react';

export default function EditCameraModal({ isOpen, camera, onClose, onUpdateCamera }) {
  const [name, setName] = useState('');
  const [location, setLocation] = useState('');
  const [rtspUrl, setRtspUrl] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (camera) {
      setName(camera.name || '');
      setLocation(camera.location || '');
      setRtspUrl(camera.rtsp_url || '');
    }
  }, [camera]);

  if (!isOpen || !camera) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      const res = await fetch(`http://127.0.0.1:8000/api/config/cameras/${camera.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          location,
          rtsp_url: rtspUrl
        })
      });

      if (res.ok) {
        onUpdateCamera();
        onClose();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.modal}>
        <div style={styles.header}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Edit3 size={18} color="#00ff66" />
            <h2 style={styles.title}>CUSTOMIZE CAMERA NODE #{camera.id}</h2>
          </div>
          <button onClick={onClose} style={styles.closeBtn}><X size={18} /></button>
        </div>

        <form onSubmit={handleSubmit} style={styles.form}>
          <div style={styles.inputGroup}>
            <label style={styles.label}>CAMERA NAME / IDENTIFIER</label>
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
            <label style={styles.label}>SECTOR / LOCATION NAME</label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g. Sector Norte - Entrada"
              style={styles.input}
            />
          </div>

          <div style={styles.inputGroup}>
            <label style={styles.label}>RTSP STREAM URL OR DEVICE INDEX</label>
            <input
              type="text"
              value={rtspUrl}
              onChange={(e) => setRtspUrl(e.target.value)}
              placeholder="0, 1, or rtsp://..."
              required
              style={styles.input}
            />
          </div>

          <div style={styles.actions}>
            <button type="button" onClick={onClose} style={styles.cancelBtn}>CANCEL</button>
            <button type="submit" disabled={loading} style={styles.submitBtn}>
              <Save size={16} /> {loading ? 'SAVING...' : 'SAVE CHANGES'}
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
