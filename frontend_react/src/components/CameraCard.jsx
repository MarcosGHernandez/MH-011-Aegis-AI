import React, { useRef, useEffect, useState } from 'react';
import { ShieldAlert, ShieldCheck, Trash2, Edit3, Video, RefreshCw, AlertTriangle } from 'lucide-react';

export default function CameraCard({ camera, telemetryData, onEditCam, onDeleteCam }) {
  const containerRef = useRef(null);
  const canvasRef = useRef(null);
  const imgRef = useRef(null);
  const [streamError, setStreamError] = useState(false);
  const [retryKey, setRetryKey] = useState(Date.now());

  const streamUrl = `/api/video_feed/${camera.id}?t=${retryKey}`;

  const isAlert = telemetryData?.is_alert_triggered || false;
  const detections = telemetryData?.detections || [];
  const poses = telemetryData?.poses || [];
  const fps = telemetryData?.fps || 0;

  const handleRetry = () => {
    setStreamError(false);
    setRetryKey(Date.now());
  };

  // COCO 17 Skeleton Connection Pairs
  const SKELETON_PAIRS = [
    [5, 6],   // Shoulders
    [5, 7],   // L Shoulder -> L Elbow
    [7, 9],   // L Elbow -> L Wrist
    [6, 8],   // R Shoulder -> R Elbow
    [8, 10],  // R Elbow -> R Wrist
    [5, 11],  // L Shoulder -> L Hip
    [6, 12],  // R Shoulder -> R Hip
    [11, 12], // Hips
    [11, 13], // L Hip -> L Knee
    [13, 15], // L Knee -> L Ankle
    [12, 14], // R Hip -> R Knee
    [14, 16]  // R Knee -> R Ankle
  ];

  // Render bounding boxes & skeletal pose overlays on Canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img || streamError) return;

    const ctx = canvas.getContext('2d');
    
    // Sync canvas pixel dimensions with actual displayed image size
    const rect = img.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      if (canvas.width !== rect.width || canvas.height !== rect.height) {
        canvas.width = rect.width;
        canvas.height = rect.height;
      }
    }

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 1. Draw Persons & Skeletal Poses
    poses.forEach((pose) => {
      const [normX1, normY1, normX2, normY2] = pose.box;
      const x1 = normX1 * canvas.width;
      const y1 = normY1 * canvas.height;
      const x2 = normX2 * canvas.width;
      const y2 = normY2 * canvas.height;
      const w = x2 - x1;
      const h = y2 - y1;

      const personColor = '#00e5ff'; // Cyan for Persons

      // Person Bounding Box
      ctx.strokeStyle = personColor;
      ctx.lineWidth = 2;
      ctx.strokeRect(x1, y1, w, h);

      // Corner Markers
      const lineLen = Math.min(12, w / 4, h / 4);
      ctx.fillStyle = personColor;
      ctx.fillRect(x1, y1, lineLen, 3);
      ctx.fillRect(x1, y1, 3, lineLen);
      ctx.fillRect(x2 - lineLen, y1, lineLen, 3);
      ctx.fillRect(x2 - 3, y1, 3, lineLen);
      ctx.fillRect(x1, y2 - 3, lineLen, 3);
      ctx.fillRect(x1, y2 - lineLen, 3, lineLen);
      ctx.fillRect(x2 - lineLen, y2 - 3, lineLen, 3);
      ctx.fillRect(x2 - 3, y2 - lineLen, 3, lineLen);

      // Label Badge
      const labelText = `PERSON ${(pose.confidence * 100).toFixed(0)}%`;
      ctx.font = '700 11px "JetBrains Mono", monospace';
      const textWidth = ctx.measureText(labelText).width;
      ctx.fillRect(x1, y1 > 22 ? y1 - 22 : y1, textWidth + 10, 20);
      ctx.fillStyle = '#05070a';
      ctx.fillText(labelText, x1 + 5, y1 > 22 ? y1 - 8 : y1 + 14);

      // Draw Skeleton Lines
      if (pose.keypoints && pose.keypoints.length === 17) {
        ctx.strokeStyle = '#00ff66'; // Glowing Green Skeleton
        ctx.lineWidth = 2;
        SKELETON_PAIRS.forEach(([p1, p2]) => {
          const kp1 = pose.keypoints[p1];
          const kp2 = pose.keypoints[p2];
          if (kp1 && kp2 && kp1[2] > 0.3 && kp2[2] > 0.3) {
            ctx.beginPath();
            ctx.moveTo(kp1[0] * canvas.width, kp1[1] * canvas.height);
            ctx.lineTo(kp2[0] * canvas.width, kp2[1] * canvas.height);
            ctx.stroke();
          }
        });

        // Keypoint Dots
        pose.keypoints.forEach((kp) => {
          if (kp[2] > 0.3) {
            ctx.fillStyle = '#00e5ff';
            ctx.beginPath();
            ctx.arc(kp[0] * canvas.width, kp[1] * canvas.height, 3, 0, 2 * Math.PI);
            ctx.fill();
          }
        });
      }
    });

    // 2. Draw Object Detections (Weapons & Vehicles)
    detections.forEach((det) => {
      const [normX1, normY1, normX2, normY2] = det.box;
      const x1 = normX1 * canvas.width;
      const y1 = normY1 * canvas.height;
      const x2 = normX2 * canvas.width;
      const y2 = normY2 * canvas.height;
      const w = x2 - x1;
      const h = y2 - y1;

      const cat = det.category || (
        ['car', 'truck', 'bus', 'moto', 'auto'].some(k => det.label.toLowerCase().includes(k)) ? 'vehicle' :
        ['person', 'persona'].some(k => det.label.toLowerCase().includes(k)) ? 'person' : 'weapon'
      );

      const subType = det.sub_type || (det.label.toLowerCase().includes('knife') || det.label.toLowerCase().includes('cuchillo') ? 'bladed' : 'firearm');
      const isHeld = det.is_held || false;

      let boxColor = '#00ff66';
      let typeLabel = det.label.toUpperCase();

      if (cat === 'person') {
        boxColor = '#00e5ff';
        typeLabel = 'PERSON';
      } else if (cat === 'vehicle') {
        boxColor = '#ffb700'; // Amber/Yellow for Vehicles
        typeLabel = 'VEHICLE';
      } else if (cat === 'weapon') {
        if (subType === 'bladed') {
          boxColor = '#ff6b35'; // Bright Orange-Red for Bladed Weapons
          typeLabel = isHeld ? 'HELD BLADED WEAPON' : 'BLADED WEAPON';
        } else {
          boxColor = '#ff2a4b'; // Threat Red for Firearms
          typeLabel = isHeld ? 'HELD FIREARM' : 'FIREARM';
        }
      }

      // Draw Box
      ctx.strokeStyle = boxColor;
      ctx.lineWidth = isHeld ? 3.0 : 2.0;
      ctx.strokeRect(x1, y1, w, h);

      // Corner Markers
      const lineLen = Math.min(12, w / 4, h / 4);
      ctx.fillStyle = boxColor;
      ctx.fillRect(x1, y1, lineLen, 3);
      ctx.fillRect(x1, y1, 3, lineLen);
      ctx.fillRect(x2 - lineLen, y1, lineLen, 3);
      ctx.fillRect(x2 - 3, y1, 3, lineLen);
      ctx.fillRect(x1, y2 - 3, lineLen, 3);
      ctx.fillRect(x1, y2 - lineLen, 3, lineLen);
      ctx.fillRect(x2 - lineLen, y2 - 3, lineLen, 3);
      ctx.fillRect(x2 - 3, y2 - lineLen, 3, lineLen);

      // Label Badge
      ctx.fillStyle = boxColor;
      const labelText = `${typeLabel} ${(det.confidence * 100).toFixed(0)}%`;
      ctx.font = '700 11px "JetBrains Mono", monospace';
      const textWidth = ctx.measureText(labelText).width;
      ctx.fillRect(x1, y1 > 22 ? y1 - 22 : y1, textWidth + 10, 20);
      ctx.fillStyle = '#05070a';
      ctx.fillText(labelText, x1 + 5, y1 > 22 ? y1 - 8 : y1 + 14);
    });
  }, [telemetryData, streamError]);

  return (
    <div ref={containerRef} style={{ ...styles.card, borderColor: isAlert ? '#ff2a4b' : 'rgba(0, 255, 102, 0.25)' }}>
      {/* Header Bar */}
      <div style={styles.cardHeader}>
        <div style={styles.camInfo}>
          <Video size={16} color={isAlert ? '#ff2a4b' : '#00ff66'} />
          <div>
            <span style={styles.camName}>{camera.name || `CAM ${camera.id}`}</span>
            <span style={styles.camLoc}>{camera.location || 'SECTOR NO ESPECIFICADO'}</span>
          </div>
        </div>

        <div style={styles.badgeGroup}>
          <span style={styles.fpsText}>{fps > 0 ? `${fps.toFixed(0)} FPS` : 'LIVE'}</span>
          <div style={{ ...styles.alertBadge, backgroundColor: isAlert ? 'rgba(255, 42, 75, 0.2)' : 'rgba(0, 255, 102, 0.1)', color: isAlert ? '#ff2a4b' : '#00ff66', borderColor: isAlert ? '#ff2a4b' : 'rgba(0, 255, 102, 0.4)' }}>
            {isAlert ? <ShieldAlert size={14} /> : <ShieldCheck size={14} />}
            <span>{isAlert ? 'THREAT DETECTED' : 'SECURE'}</span>
          </div>
          <button onClick={() => onEditCam(camera)} style={styles.iconBtn} title="Customize Sector / Camera">
            <Edit3 size={14} />
          </button>
          <button onClick={() => onDeleteCam(camera.id)} style={{ ...styles.iconBtn, color: '#ff2a4b' }} title="Remove Camera">
            <Trash2 size={14} />
          </button>
        </div>
      </div>

      {/* Video Stream Container */}
      <div style={styles.mediaContainer}>
        {streamError ? (
          <div style={styles.offlineBox}>
            <AlertTriangle size={32} color="#ffb703" style={{ marginBottom: 8 }} />
            <span style={styles.offlineTitle}>NO SIGNAL / STREAM OFFLINE</span>
            <span style={styles.offlineSub}>{camera.rtsp_url}</span>
            <button onClick={handleRetry} style={styles.retryBtn}>
              <RefreshCw size={14} /> RECONNECT STREAM
            </button>
          </div>
        ) : (
          <>
            <img
              ref={imgRef}
              src={streamUrl}
              alt={`Feed Camera ${camera.id}`}
              style={styles.videoImg}
              onLoad={() => setStreamError(false)}
              onError={() => {
                console.warn(`Stream load retry on Camera ${camera.id}`);
                setTimeout(() => setRetryKey(Date.now()), 2500);
              }}
            />
            <canvas ref={canvasRef} style={styles.overlayCanvas} />
            <div style={styles.crosshair} />
          </>
        )}
      </div>
    </div>
  );
}

const styles = {
  card: {
    backgroundColor: 'rgba(10, 14, 22, 0.9)',
    border: '1px solid rgba(0, 255, 102, 0.25)',
    borderRadius: '10px',
    overflow: 'hidden',
    display: 'flex', flexDirection: 'column',
    boxShadow: '0 4px 20px rgba(0, 0, 0, 0.5)',
    transition: 'all 0.3s ease'
  },
  cardHeader: {
    padding: '10px 14px',
    backgroundColor: 'rgba(15, 23, 42, 0.95)',
    borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
    display: 'flex', alignItems: 'center', justifyContent: 'space-between'
  },
  camInfo: {
    display: 'flex', alignItems: 'center', gap: '10px'
  },
  camName: {
    display: 'block', fontSize: '13px', fontWeight: 700, color: '#fff',
    fontFamily: 'var(--font-mono)'
  },
  camLoc: {
    display: 'block', fontSize: '10px', color: '#64748b', fontFamily: 'var(--font-mono)',
    fontWeight: 600, letterSpacing: '0.5px'
  },
  badgeGroup: {
    display: 'flex', alignItems: 'center', gap: '8px'
  },
  fpsText: {
    fontSize: '10px', color: '#94a3b8', fontFamily: 'var(--font-mono)'
  },
  alertBadge: {
    display: 'flex', alignItems: 'center', gap: '4px',
    padding: '3px 8px', borderRadius: '4px', border: '1px solid',
    fontSize: '10px', fontWeight: 700, fontFamily: 'var(--font-mono)',
    letterSpacing: '0.5px'
  },
  iconBtn: {
    background: 'none', border: 'none', color: '#94a3b8',
    cursor: 'pointer', padding: '4px', display: 'flex', alignItems: 'center',
    transition: 'color 0.2s ease'
  },
  mediaContainer: {
    position: 'relative',
    width: '100%',
    aspectRatio: '16/9',
    backgroundColor: '#05070a',
    overflow: 'hidden'
  },
  videoImg: {
    width: '100%', height: '100%',
    objectFit: 'cover',
    position: 'absolute', top: 0, left: 0,
    display: 'block',
    zIndex: 1
  },
  overlayCanvas: {
    position: 'absolute', top: 0, left: 0,
    width: '100%', height: '100%',
    pointerEvents: 'none',
    zIndex: 3
  },
  crosshair: {
    position: 'absolute', top: '50%', left: '50%',
    width: '20px', height: '20px',
    transform: 'translate(-50%, -50%)',
    border: '1px solid rgba(0, 255, 102, 0.15)',
    borderRadius: '50%',
    pointerEvents: 'none'
  },
  offlineBox: {
    width: '100%', height: '100%',
    display: 'flex', flexDirection: 'column',
    alignItems: 'center', justifyContent: 'center',
    backgroundColor: 'rgba(5, 7, 10, 0.95)',
    border: '1px dashed rgba(255, 183, 3, 0.3)',
    borderRadius: '6px'
  },
  offlineTitle: {
    fontSize: '12px', fontWeight: 700, color: '#ffb703',
    fontFamily: 'var(--font-mono)', letterSpacing: '1px'
  },
  offlineSub: {
    fontSize: '10px', color: '#64748b', fontFamily: 'var(--font-mono)',
    marginBottom: '12px'
  },
  retryBtn: {
    display: 'flex', alignItems: 'center', gap: '6px',
    padding: '6px 12px', backgroundColor: 'rgba(255, 183, 3, 0.1)',
    color: '#ffb703', border: '1px solid rgba(255, 183, 3, 0.3)',
    borderRadius: '4px', fontFamily: 'var(--font-mono)', fontSize: '11px',
    fontWeight: 700, cursor: 'pointer'
  }
};
