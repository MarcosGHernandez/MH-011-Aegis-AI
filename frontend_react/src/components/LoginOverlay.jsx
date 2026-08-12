import React, { useState } from 'react';
import { Shield, Lock, AlertTriangle } from 'lucide-react';

export default function LoginOverlay({ onLoginSuccess }) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const formData = new URLSearchParams();
      formData.append('username', username);
      formData.append('password', password);

      const res = await fetch('http://127.0.0.1:8000/api/auth/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData
      });

      if (res.ok) {
        const data = await res.json();
        localStorage.setItem('sentinel_token', data.access_token);
        onLoginSuccess(data.access_token);
      } else {
        setError('ACCESS DENIED: Invalid Operator ID or Key.');
      }
    } catch (err) {
      setError('CRITICAL ERROR: Command Center unreachable.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.card}>
        <div style={styles.header}>
          <Shield size={42} color="#00ff66" style={{ marginBottom: 10 }} />
          <h1 style={styles.title}>MH-011 AEGIS AI</h1>
          <span style={styles.subtitle}>C4 RESTRICTED ACCESS SYSTEM</span>
        </div>

        <form onSubmit={handleSubmit} style={styles.form}>
          <div style={styles.inputGroup}>
            <label style={styles.label}>OPERATOR ID</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              style={styles.input}
              placeholder="e.g. admin"
              autoComplete="off"
            />
          </div>

          <div style={styles.inputGroup}>
            <label style={styles.label}>AUTHORIZATION KEY</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              style={styles.input}
              placeholder="••••••••"
            />
          </div>

          {error && (
            <div style={styles.errorBox}>
              <AlertTriangle size={16} color="#ff2a4b" />
              <span>{error}</span>
            </div>
          )}

          <button type="submit" disabled={loading} style={styles.button}>
            <Lock size={18} />
            {loading ? 'AUTHENTICATING...' : 'AUTHENTICATE ACCESS'}
          </button>
        </form>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: 'fixed',
    top: 0, left: 0, width: '100vw', height: '100vh',
    backgroundColor: '#05070a',
    zIndex: 9999,
    display: 'flex', justifyContent: 'center', alignItems: 'center',
    backgroundImage: 'radial-gradient(circle at center, rgba(0, 255, 102, 0.05) 0%, transparent 70%)'
  },
  card: {
    backgroundColor: 'rgba(12, 16, 25, 0.95)',
    border: '1px solid rgba(0, 255, 102, 0.3)',
    borderRadius: '12px',
    padding: '40px',
    width: '420px',
    boxShadow: '0 0 40px rgba(0, 255, 102, 0.15)',
    backdropFilter: 'blur(10px)'
  },
  header: {
    textAlign: 'center',
    marginBottom: '30px',
    display: 'flex', flexDirection: 'column', alignItems: 'center'
  },
  title: {
    color: '#00ff66',
    fontSize: '28px',
    letterSpacing: '3px',
    fontFamily: 'var(--font-mono)',
    fontWeight: 700
  },
  subtitle: {
    color: '#ff2a4b',
    fontSize: '11px',
    letterSpacing: '2px',
    marginTop: '4px',
    fontWeight: 600
  },
  form: {
    display: 'flex', flexDirection: 'column', gap: '20px'
  },
  inputGroup: {
    display: 'flex', flexDirection: 'column', gap: '6px'
  },
  label: {
    fontSize: '12px',
    color: '#94a3b8',
    fontFamily: 'var(--font-mono)',
    letterSpacing: '1px'
  },
  input: {
    padding: '12px 14px',
    backgroundColor: '#080b11',
    border: '1px solid rgba(0, 255, 102, 0.2)',
    borderRadius: '6px',
    color: '#00ff66',
    fontFamily: 'var(--font-mono)',
    fontSize: '14px',
    outline: 'none',
    transition: 'all 0.2s ease'
  },
  errorBox: {
    display: 'flex', alignItems: 'center', gap: '8px',
    padding: '10px', backgroundColor: 'rgba(255, 42, 75, 0.1)',
    border: '1px solid #ff2a4b', borderRadius: '6px',
    color: '#ff2a4b', fontSize: '12px', fontFamily: 'var(--font-mono)'
  },
  button: {
    display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
    padding: '14px', backgroundColor: '#00ff66', color: '#05070a',
    border: 'none', borderRadius: '6px', fontWeight: 700,
    fontFamily: 'var(--font-mono)', fontSize: '14px',
    cursor: 'pointer', letterSpacing: '1px', marginTop: '10px',
    transition: 'all 0.2s ease'
  }
};
