import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Cpu,
  FileSearch,
  Landmark,
  ShieldAlert,
  SlidersHorizontal,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

const STAGES = [
  { step: '01', name: 'Section 4 Notification', desc: 'Preliminary notice & corridor gazette tracking' },
  { step: '02', name: 'Social Impact Assessment', desc: 'Public hearings & SIA delay variance scoring' },
  { step: '03', name: 'Section 19 Declaration', desc: 'Final acquisition declaration & objection logs' },
  { step: '04', name: 'Compensation Award', desc: 'Dispute ratio & award disbursement bottlenecks' },
  { step: '05', name: 'Possession', desc: 'Physical handover & encumbrance clearance' },
];

export function LandingPage() {
  const { isAuthenticated, user } = useAuth();
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.getLandingStats().then(setStats).catch(() => null);
  }, []);

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <div className="landing-container landing-nav-inner">
          <Link to="/" className="landing-brand">
            <div className="brand-icon">
              <Landmark size={20} />
            </div>
            <div>
              <div style={{ fontWeight: 800, fontSize: '1.05rem', color: '#0f172a' }}>
                LandGuard AI
              </div>
              <div style={{ fontSize: '0.72rem', color: '#64748b' }}>
                Infrastructure Delay Intelligence
              </div>
            </div>
          </Link>

          <nav className="landing-nav-links">
            <a href="#capabilities">Capabilities</a>
            <a href="#stages">Lifecycle Stages</a>
            <a href="#workflow">How It Works</a>
          </nav>

          <div className="landing-nav-actions">
            {isAuthenticated ? (
              <Link to="/dashboard" className="btn btn-primary">
                Open Dashboard ({user?.username}) <ArrowRight size={15} />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn btn-secondary">
                  Sign In
                </Link>
                <Link to="/login?mode=register" className="btn btn-primary">
                  Get Started <ArrowRight size={15} />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="landing-hero">
        <div className="landing-container landing-hero-grid">
          <div>
            <div className="hero-eyebrow">
              <Activity size={14} /> Predictive Land Acquisition Governance
            </div>
            <h1 className="hero-title">
              Detect Land Acquisition Delays Months Before Schedule Slippage.
            </h1>
            <p className="hero-description">
              Unify parcel registries, statutory milestones, court litigation, and
              environmental clearances in one Django + SQLite platform—powered by an
              explainable Random Forest engine that flags high-risk corridors early.
            </p>

            <div className="hero-actions">
              <Link
                to={isAuthenticated ? '/dashboard' : '/login'}
                className="btn btn-primary"
                style={{ padding: '12px 22px', fontSize: '0.95rem' }}
              >
                {isAuthenticated ? 'Go to Risk Console' : 'Sign In to Risk Console'}
                <ArrowRight size={16} />
              </Link>
              <a
                href="#capabilities"
                className="btn btn-secondary"
                style={{ padding: '12px 20px', fontSize: '0.95rem' }}
              >
                Explore Architecture
              </a>
            </div>

            <div className="hero-metrics-strip">
              <div className="hero-metric">
                <strong>{stats?.total_projects ?? 8}</strong>
                <span>Corridors Monitored</span>
              </div>
              <div className="hero-metric">
                <strong>{stats?.early_warnings ?? 4}</strong>
                <span>&gt;6 Mo Early Warnings</span>
              </div>
              <div className="hero-metric">
                <strong>{stats ? `${Math.round(stats.model_r2 * 100)}%` : '91%'}</strong>
                <span>Model Variance (R²)</span>
              </div>
              <div className="hero-metric">
                <strong>±{stats?.model_mae_days ?? 13.6} d</strong>
                <span>Mean Abs. Error</span>
              </div>
            </div>
          </div>

          <div className="hero-preview-card">
            <div className="preview-card-top">
              <div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600 }}>
                  SAMPLE CORRIDOR RISK DOSSIER
                </div>
                <div style={{ fontSize: '1.05rem', fontWeight: 700, color: '#ffffff', marginTop: 2 }}>
                  NH-48 Six-Lane Bypass Corridor
                </div>
              </div>
              <span className="badge badge-high">
                <AlertTriangle size={12} /> +10.6 mo Delay
              </span>
            </div>

            <div className="preview-driver-list">
              <div className="preview-driver-row">
                <span>Active Court Litigation (14 cases)</span>
                <strong>+129 days</strong>
              </div>
              <div className="preview-driver-row">
                <span>Environmental Clearance (Pending)</span>
                <strong>+58 days</strong>
              </div>
              <div className="preview-driver-row">
                <span>Compensation Dispute Rate (38%)</span>
                <strong>+44 days</strong>
              </div>
              <div className="preview-driver-row">
                <span>Milestone Overrun (SIA &amp; Award)</span>
                <strong>+31 days</strong>
              </div>
            </div>

            <div className="preview-card-footer">
              <ShieldAlert size={16} color="#fca5a5" />
              <span>
                Early Warning triggered automatically when predicted delay exceeds 6.0 months.
              </span>
            </div>
          </div>
        </div>
      </section>

      <section id="capabilities" className="landing-section">
        <div className="landing-container">
          <div className="section-heading">
            <h2>Built for Infrastructure Planners &amp; Land Officers</h2>
            <p>
              Every project submission persists structured records in SQLite and triggers
              real-time ML inference with actionable risk driver attribution.
            </p>
          </div>

          <div className="feature-grid">
            <div className="card feature-card">
              <div className="kpi-icon" style={{ background: '#eff6ff', color: '#2563eb' }}>
                <Cpu size={22} />
              </div>
              <h3>Offline-Trained ML Core</h3>
              <p>
                Random Forest regressor &amp; classifier trained on 900 synthetic Indian
                corridor profiles and serialized via joblib for millisecond inference.
              </p>
            </div>

            <div className="card feature-card">
              <div className="kpi-icon" style={{ background: '#fef2f2', color: '#dc2626' }}>
                <ShieldAlert size={22} />
              </div>
              <h3>Early Warning Alerts</h3>
              <p>
                Corridors crossing the 6-month delay threshold automatically surface on the
                governance banner with top contributing bottlenecks.
              </p>
            </div>

            <div className="card feature-card">
              <div className="kpi-icon" style={{ background: '#ecfdf5', color: '#059669' }}>
                <BarChart3 size={22} />
              </div>
              <h3>Chart.js Bottleneck Analytics</h3>
              <p>
                Compare planned vs. actual stage durations across corridors, project types
                (Highway, Rail, Urban, Industrial), and hotspot districts.
              </p>
            </div>

            <div className="card feature-card">
              <div className="kpi-icon" style={{ background: '#fffbeb', color: '#d97706' }}>
                <SlidersHorizontal size={22} />
              </div>
              <h3>What-If Mitigation Lab</h3>
              <p>
                Simulate settling court cases, approving environmental clearances, or reducing
                compensation disputes before committing policy interventions.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section id="stages" className="landing-section landing-section-alt">
        <div className="landing-container">
          <div className="section-heading">
            <h2>End-to-End Statutory Lifecycle Tracking</h2>
            <p>
              Monitor planned vs. actual elapsed days across all five mandatory land
              acquisition stages.
            </p>
          </div>

          <div className="stages-strip">
            {STAGES.map((stage) => (
              <div key={stage.step} className="card stage-card">
                <div className="stage-num">{stage.step}</div>
                <h3>{stage.name}</h3>
                <p>{stage.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="workflow" className="landing-section">
        <div className="landing-container">
          <div className="cta-panel">
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#93c5fd', fontWeight: 600, fontSize: '0.85rem', marginBottom: 8 }}>
                <FileSearch size={16} /> READY TO INSPECT LIVE CORRIDORS
              </div>
              <h2 style={{ margin: 0, color: '#ffffff', fontSize: '1.7rem' }}>
                Sign in to launch the LandGuard AI Risk Dashboard
              </h2>
              <p style={{ color: '#cbd5e1', marginTop: 8, maxWidth: 620 }}>
                Use the pre-configured Demo Officer account on the login page or register a
                new planner account to submit projects and run ML forecasts.
              </p>
              <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginTop: 14, color: '#e2e8f0', fontSize: '0.85rem' }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  <CheckCircle2 size={15} color="#34d399" /> Django Token Auth
                </span>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  <CheckCircle2 size={15} color="#34d399" /> SQLite Persistence
                </span>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  <CheckCircle2 size={15} color="#34d399" /> 8 Seeded Projects
                </span>
              </div>
            </div>
            <Link
              to={isAuthenticated ? '/dashboard' : '/login'}
              className="btn btn-primary"
              style={{ padding: '12px 24px', fontSize: '0.95rem', whiteSpace: 'nowrap' }}
            >
              {isAuthenticated ? 'Open Dashboard' : 'Proceed to Login'} <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </section>

      <footer
        style={{
          borderTop: '1px solid #e2e8f0',
          background: '#ffffff',
          padding: '24px 0',
          fontSize: '0.82rem',
          color: '#64748b',
        }}
      >
        <div
          className="landing-container"
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 12,
          }}
        >
          <div>
            <strong style={{ color: '#0f172a' }}>LandGuard AI</strong> — Predictive Analytics
            System for Early Detection of Land Acquisition Delays
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span className="badge badge-neutral">Django + DRF</span>
            <span className="badge badge-neutral">SQLite</span>
            <span className="badge badge-neutral">scikit-learn RF</span>
            <span className="badge badge-neutral">React + Chart.js + Leaflet</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
