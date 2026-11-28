import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  KeyRound,
  Landmark,
  LogIn,
  ShieldCheck,
  UserPlus,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function LoginPage() {
  const { login, register, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  const [mode, setMode] = useState(
    searchParams.get('mode') === 'register' ? 'register' : 'login'
  );
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const destination = location.state?.from?.pathname || '/dashboard';

  useEffect(() => {
    if (isAuthenticated) {
      navigate(destination, { replace: true });
    }
  }, [isAuthenticated, destination, navigate]);

  const fillDemoOfficer = () => {
    setMode('login');
    setUsername('officer');
    setPassword('LandGuard@2026');
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      if (mode === 'login') {
        await login({ username, password });
      } else {
        await register({
          username,
          full_name: fullName,
          email,
          password,
        });
      }
      navigate(destination, { replace: true });
    } catch (err) {
      setError(err.message || 'Authentication failed.');
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-aside">
        <div>
          <Link to="/" className="auth-back-link">
            <ArrowLeft size={15} /> Back to Overview
          </Link>

          <div className="brand" style={{ padding: 0, marginTop: 28 }}>
            <div className="brand-icon">
              <Landmark size={20} />
            </div>
            <div>
              <div className="brand-title" style={{ fontSize: '1.15rem' }}>
                LandGuard AI
              </div>
              <div className="brand-subtitle">
                Early Delay Detection Portal
              </div>
            </div>
          </div>

          <h1 className="auth-aside-title">
            Infrastructure Corridor Intelligence &amp; Early Warning Console
          </h1>
          <p className="auth-aside-copy">
            Authenticate to manage land parcels, update statutory milestone progress,
            log litigation flags, and run Random Forest schedule-delay forecasts.
          </p>

          <div className="auth-highlights">
            <div className="auth-highlight-item">
              <ShieldCheck size={18} color="#38bdf8" />
              <span>Token-authenticated Django REST API backed by SQLite</span>
            </div>
            <div className="auth-highlight-item">
              <CheckCircle2 size={18} color="#34d399" />
              <span>Automated &gt;6-month high-severity early warning escalation</span>
            </div>
            <div className="auth-highlight-item">
              <CheckCircle2 size={18} color="#34d399" />
              <span>Per-project risk driver explainability &amp; What-If simulator</span>
            </div>
          </div>
        </div>

        <div className="auth-demo-box">
          <div style={{ fontWeight: 700, color: '#ffffff', marginBottom: 4 }}>
            Demo Acquisition Officer Account
          </div>
          <div style={{ fontSize: '0.82rem', color: '#cbd5e1', marginBottom: 10 }}>
            Username: <code>officer</code> · Password: <code>LandGuard@2026</code>
          </div>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ width: '100%', justifyContent: 'center' }}
            onClick={fillDemoOfficer}
          >
            <KeyRound size={15} /> Fill Demo Officer Credentials
          </button>
        </div>
      </div>

      <div className="auth-main">
        <div className="card auth-card">
          <div className="auth-tabs">
            <button
              type="button"
              className={`auth-tab ${mode === 'login' ? 'active' : ''}`}
              onClick={() => {
                setMode('login');
                setError('');
              }}
            >
              <LogIn size={15} /> Sign In
            </button>
            <button
              type="button"
              className={`auth-tab ${mode === 'register' ? 'active' : ''}`}
              onClick={() => {
                setMode('register');
                setError('');
              }}
            >
              <UserPlus size={15} /> Create Account
            </button>
          </div>

          <h2 style={{ margin: '0 0 6px', fontSize: '1.35rem' }}>
            {mode === 'login' ? 'Welcome back' : 'Create planner account'}
          </h2>
          <p style={{ margin: '0 0 20px', color: '#64748b', fontSize: '0.88rem' }}>
            {mode === 'login'
              ? 'Enter your credentials to access the LandGuard AI dashboard.'
              : 'Register a new officer account to track projects and predictions.'}
          </p>

          {error && <div className="error-box">{error}</div>}

          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {mode === 'register' && (
              <>
                <div className="form-field">
                  <label>Full Name</label>
                  <input
                    className="input"
                    placeholder="e.g., Arjun Mehta"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                  />
                </div>
                <div className="form-field">
                  <label>Work Email</label>
                  <input
                    type="email"
                    className="input"
                    placeholder="officer@agency.gov.in"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
              </>
            )}

            <div className="form-field">
              <label>Username</label>
              <input
                required
                className="input"
                placeholder="Enter username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>

            <div className="form-field">
              <label>Password</label>
              <input
                required
                type="password"
                minLength={6}
                className="input"
                placeholder="Minimum 6 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ justifyContent: 'center', padding: '11px 16px', marginTop: 4 }}
            >
              {submitting
                ? 'Authenticating...'
                : mode === 'login'
                ? 'Sign In to Dashboard'
                : 'Create Account & Continue'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
