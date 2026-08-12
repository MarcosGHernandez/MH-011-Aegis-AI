import React, { useState, useEffect } from 'react';
import { Film, Download, Trash2, X, Calendar, Camera, AlertTriangle, Play, FileText } from 'lucide-react';

export default function EvidenceVaultModal({ isOpen, onClose }) {
  const [clips, setClips] = useState([]);
  const [selectedClip, setSelectedClip] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filterCam, setFilterCam] = useState('ALL');

  const fetchEvidence = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://127.0.0.1:8000/api/evidence');
      if (res.ok) {
        const data = await res.json();
        setClips(data);
        if (data.length > 0 && !selectedClip) {
          setSelectedClip(data[0]);
        }
      }
    } catch (e) {
      console.error('Failed to load evidence clips:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchEvidence();
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleDelete = async (filename, e) => {
    e.stopPropagation();
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/evidence/${filename}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        if (selectedClip?.filename === filename) {
          setSelectedClip(null);
        }
        fetchEvidence();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const filteredClips = filterCam === 'ALL'
    ? clips
    : clips.filter(c => String(c.camera_id) === String(filterCam));

  const formatTime = (ts) => {
    try {
      return new Date(ts * 1000).toLocaleString('es-MX', {
        dateStyle: 'short',
        timeStyle: 'medium'
      });
    } catch (e) {
      return 'N/A';
    }
  };

  const formatSize = (bytes) => {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.modal}>
        {/* Modal Header */}
        <div style={styles.header}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Film size={22} color="#00ff66" />
            <div>
              <h2 style={styles.title}>EVIDENCE VAULT & INCIDENT AUDIT</h2>
              <span style={styles.subtitle}>HISTORIAL DE CLIPS MP4 DE SEGURIDAD</span>
            </div>
          </div>
          <button onClick={onClose} style={styles.closeBtn}><X size={20} /></button>
        </div>

        {/* Modal Body */}
        <div style={styles.body}>
          {/* Left Column: Clips List */}
          <div style={styles.listColumn}>
            <div style={styles.filterBar}>
              <select
                value={filterCam}
                onChange={(e) => setFilterCam(e.target.value)}
                style={styles.select}
              >
                <option value="ALL">ALL CAMERAS</option>
                {Array.from(new Set(clips.map(c => c.camera_id))).map(camId => (
                  <option key={camId} value={camId}>CAM #{camId}</option>
                ))}
              </select>

              <a
                href="http://127.0.0.1:8000/api/reports/export"
                download="sent_ia_nel_audit_report.csv"
                target="_blank"
                rel="noreferrer"
                style={styles.exportBtn}
                title="Export Incident Audit Log as CSV"
              >
                <FileText size={13} /> AUDIT CSV
              </a>
            </div>

            <div style={styles.clipList}>
              {loading ? (
                <div style={styles.emptyText}>Loading evidence vault...</div>
              ) : filteredClips.length === 0 ? (
                <div style={styles.emptyText}>No recorded incident clips found.</div>
              ) : (
                filteredClips.map((clip) => {
                  const isSelected = selectedClip?.filename === clip.filename;
                  return (
                    <div
                      key={clip.filename}
                      onClick={() => setSelectedClip(clip)}
                      style={{
                        ...styles.clipCard,
                        borderColor: isSelected ? '#00ff66' : 'rgba(255, 255, 255, 0.08)',
                        backgroundColor: isSelected ? 'rgba(0, 255, 102, 0.1)' : 'rgba(15, 23, 42, 0.6)'
                      }}
                    >
                      <div style={styles.clipCardHeader}>
                        <span style={styles.clipCam}>{clip.camera_name || `CAM ${clip.camera_id}`}</span>
                        <span style={styles.clipTime}>{formatTime(clip.timestamp)}</span>
                      </div>
                      <div style={styles.clipReasons}>
                        <AlertTriangle size={12} color="#ff2a4b" />
                        <span>{(clip.reasons || []).join(', ')}</span>
                      </div>
                      <div style={styles.clipFooter}>
                        <span style={styles.clipSize}>{formatSize(clip.size_bytes)}</span>
                        <button
                          onClick={(e) => handleDelete(clip.filename, e)}
                          style={styles.deleteBtn}
                          title="Delete Evidence"
                        >
                          <Trash2 size={13} color="#ff2a4b" />
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* Right Column: Video Player & Inspector */}
          <div style={styles.playerColumn}>
            {selectedClip ? (
              <>
                <div style={styles.videoWrapper}>
                  <video
                    key={selectedClip.filename}
                    controls
                    autoPlay
                    style={styles.videoPlayer}
                    src={`http://127.0.0.1:8000${selectedClip.video_url}`}
                  />
                </div>

                <div style={styles.inspectorCard}>
                  <h3 style={styles.inspectorTitle}>INCIDENT REPORT & METADATA</h3>
                  <div style={styles.metaRow}>
                    <span style={styles.metaLabel}><Camera size={14} /> SOURCE:</span>
                    <span style={styles.metaVal}>{selectedClip.camera_name} (ID: {selectedClip.camera_id})</span>
                  </div>
                  <div style={styles.metaRow}>
                    <span style={styles.metaLabel}><Calendar size={14} /> TIMESTAMP:</span>
                    <span style={styles.metaVal}>{formatTime(selectedClip.timestamp)}</span>
                  </div>
                  <div style={styles.metaRow}>
                    <span style={styles.metaLabel}><AlertTriangle size={14} color="#ff2a4b" /> THREAT CAUSE:</span>
                    <span style={{ ...styles.metaVal, color: '#ff2a4b' }}>{(selectedClip.reasons || []).join(' | ')}</span>
                  </div>

                  <a
                    href={`http://127.0.0.1:8000${selectedClip.video_url}`}
                    download={selectedClip.filename}
                    target="_blank"
                    rel="noreferrer"
                    style={styles.downloadBtn}
                  >
                    <Download size={16} /> DOWNLOAD MP4 EVIDENCE
                  </a>
                </div>
              </>
            ) : (
              <div style={styles.noSelection}>
                <Film size={48} color="#64748b" style={{ marginBottom: 12 }} />
                <span>Select an incident clip from the left list to inspect evidence</span>
              </div>
            )}
          </div>
        </div>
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
    borderRadius: '12px', width: '920px', height: '620px',
    display: 'flex', flexDirection: 'column', padding: '24px',
    boxShadow: '0 0 50px rgba(0, 255, 102, 0.15)'
  },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    marginBottom: '20px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
    paddingBottom: '14px'
  },
  title: {
    fontSize: '16px', fontWeight: 800, color: '#00ff66',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px'
  },
  subtitle: {
    fontSize: '10px', color: '#64748b', fontFamily: 'var(--font-mono)'
  },
  closeBtn: {
    background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer'
  },
  body: {
    display: 'flex', gap: '20px', flex: 1, overflow: 'hidden'
  },
  listColumn: {
    width: '320px', display: 'flex', flexDirection: 'column', gap: '12px'
  },
  filterBar: {
    display: 'flex', alignItems: 'center', justifyContent: 'space-between'
  },
  exportBtn: {
    display: 'flex', alignItems: 'center', gap: '4px',
    padding: '4px 10px', backgroundColor: 'rgba(0, 255, 102, 0.1)',
    color: '#00ff66', border: '1px solid rgba(0, 255, 102, 0.3)',
    borderRadius: '4px', fontFamily: 'var(--font-mono)', fontSize: '10px',
    fontWeight: 700, textDecoration: 'none', transition: 'all 0.2s ease'
  },
  filterLabel: {
    fontSize: '10px', color: '#94a3b8', fontFamily: 'var(--font-mono)', fontWeight: 700
  },
  select: {
    backgroundColor: '#080b11', border: '1px solid rgba(0, 255, 102, 0.2)',
    color: '#00ff66', borderRadius: '4px', padding: '4px 8px',
    fontFamily: 'var(--font-mono)', fontSize: '11px', outline: 'none'
  },
  clipList: {
    display: 'flex', flexDirection: 'column', gap: '10px',
    flex: 1, overflowY: 'auto', paddingRight: '4px'
  },
  clipCard: {
    border: '1px solid', borderRadius: '6px', padding: '10px',
    cursor: 'pointer', transition: 'all 0.2s ease', display: 'flex',
    flexDirection: 'column', gap: '6px'
  },
  clipCardHeader: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center'
  },
  clipCam: {
    fontSize: '12px', fontWeight: 700, color: '#fff', fontFamily: 'var(--font-mono)'
  },
  clipTime: {
    fontSize: '10px', color: '#94a3b8', fontFamily: 'var(--font-mono)'
  },
  clipReasons: {
    display: 'flex', alignItems: 'center', gap: '6px',
    fontSize: '10px', color: '#ff2a4b', fontFamily: 'var(--font-mono)'
  },
  clipFooter: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '4px'
  },
  clipSize: {
    fontSize: '9px', color: '#64748b', fontFamily: 'var(--font-mono)'
  },
  deleteBtn: {
    background: 'none', border: 'none', cursor: 'pointer', padding: '2px'
  },
  playerColumn: {
    flex: 1, display: 'flex', flexDirection: 'column', gap: '16px',
    backgroundColor: 'rgba(5, 7, 10, 0.8)', border: '1px solid rgba(255, 255, 255, 0.08)',
    borderRadius: '8px', padding: '16px'
  },
  videoWrapper: {
    width: '100%', aspectRatio: '16/9', backgroundColor: '#000',
    borderRadius: '6px', overflow: 'hidden', border: '1px solid rgba(0, 255, 102, 0.2)'
  },
  videoPlayer: {
    width: '100%', height: '100%', objectFit: 'contain'
  },
  inspectorCard: {
    display: 'flex', flexDirection: 'column', gap: '10px'
  },
  inspectorTitle: {
    fontSize: '12px', fontWeight: 700, color: '#00ff66',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px'
  },
  metaRow: {
    display: 'flex', alignItems: 'center', gap: '8px', fontSize: '11px',
    fontFamily: 'var(--font-mono)'
  },
  metaLabel: {
    color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '4px', width: '140px'
  },
  metaVal: {
    color: '#fff', fontWeight: 600
  },
  downloadBtn: {
    display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
    padding: '12px', backgroundColor: '#00ff66', color: '#05070a',
    border: 'none', borderRadius: '6px', fontWeight: 700,
    fontFamily: 'var(--font-mono)', fontSize: '12px', cursor: 'pointer',
    textDecoration: 'none', marginTop: '10px'
  },
  noSelection: {
    flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center',
    justifyContent: 'center', color: '#64748b', fontFamily: 'var(--font-mono)', fontSize: '12px'
  },
  emptyText: {
    color: '#64748b', fontSize: '11px', textAlign: 'center',
    padding: '30px 0', fontFamily: 'var(--font-mono)'
  }
};
