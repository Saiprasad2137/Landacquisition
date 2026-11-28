import React, { Suspense, lazy, useState } from 'react';
import { Navigate, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  Database,
  FilePlus2,
  Home,
  Landmark,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  SlidersHorizontal,
  UserCheck,
  X,
} from 'lucide-react';
import './chartSetup';
import { useAuth } from './context/AuthContext';

const LandingPage = lazy(() =>
  import('./pages/LandingPage').then((m) => ({ default: m.LandingPage }))
);
const LoginPage = lazy(() =>
  import('./pages/LoginPage').then((m) => ({ default: m.LoginPage }))
);
const DashboardPage = lazy(() =>
  import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage }))
);
const AssessProjectPage = lazy(() =>
  import('./pages/AssessProjectPage').then((m) => ({ default: m.AssessProjectPage }))
);
const ProjectDetailPage = lazy(() =>
  import('./pages/ProjectDetailPage').then((m) => ({ default: m.ProjectDetailPage }))
);
const SimulatorModelPage = lazy(() =>
  import('./pages/SimulatorModelPage').then((m) => ({ default: m.SimulatorModelPage }))
);
const DataImportPage = lazy(() =>
  import('./pages/DataImportPage').then((m) => ({ default: m.DataImportPage }))
);
const CorridorMapPage = lazy(() =>
  import('./pages/CorridorMapPage').then((m) => ({ default: m.CorridorMapPage }))
);

function RequireAuth({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="loading-state">Verifying session...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}

function AppShell({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const closeMenu = () => setMobileMenuOpen(false);

  return (
    <div className="app-shell">
      <div className="mobile-topbar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <Landmark size={18} color="#38bdf8" />
          <strong>LandGuard AI</strong>
        </div>
        <button
          type="button"
          className="btn btn-secondary"
          style={{ padding: '6px 10px', background: 'rgba(255,255,255,0.1)', color: '#fff', borderColor: 'rgba(255,255,255,0.2)' }}
          onClick={() => setMobileMenuOpen((v) => !v)}
          aria-label="Toggle navigation menu"
        >
          {mobileMenuOpen ? <X size={18} /> : <Menu size={18} />}
        </button>
      </div>

      <aside className={`sidebar ${mobileMenuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-icon">
            <Landmark size={20} />
          </div>
          <div>
            <div className="brand-title">LandGuard AI</div>
            <div className="brand-subtitle">Acquisition Delay Analytics</div>
          </div>
        </div>

        <nav className="nav-links">
          <NavLink
            to="/dashboard"
            onClick={closeMenu}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <LayoutDashboard size={18} />
            Risk Dashboard
          </NavLink>
          <NavLink
            to="/assess"
            onClick={closeMenu}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <FilePlus2 size={18} />
            New Risk Assessment
          </NavLink>
          <NavLink
            to="/simulator"
            onClick={closeMenu}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <SlidersHorizontal size={18} />
            What-If &amp; ML Model
          </NavLink>
          <NavLink
            to="/map"
            onClick={closeMenu}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <MapPin size={18} />
            Proposed Corridors Map
          </NavLink>
          <NavLink
            to="/ingest"
            onClick={closeMenu}
            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
          >
            <Database size={18} />
            Live Data &amp; Sync
          </NavLink>
          <NavLink to="/" onClick={closeMenu} className="nav-link">
            <Home size={18} />
            Public Overview
          </NavLink>
        </nav>

        <div className="sidebar-footer">
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#e2e8f0', fontWeight: 600, marginBottom: 6 }}>
            <UserCheck size={14} color="#34d399" />
            <span>{user?.first_name || user?.username}</span>
          </div>
          <div style={{ fontSize: '0.73rem', color: '#94a3b8', marginBottom: 10 }}>
            <Activity size={12} style={{ verticalAlign: 'middle', marginRight: 4 }} />
            Early Warning threshold: &gt; 6.0 mo
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="btn btn-secondary"
            style={{
              width: '100%',
              justifyContent: 'center',
              background: 'rgba(255,255,255,0.08)',
              color: '#f8fafc',
              borderColor: 'rgba(255,255,255,0.14)',
              padding: '7px 12px',
              fontSize: '0.8rem',
            }}
          >
            <LogOut size={14} /> Sign Out
          </button>
        </div>
      </aside>

      <main className="main-content">{children}</main>
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<div className="loading-state">Loading workspace...</div>}>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/dashboard"
          element={
            <RequireAuth>
              <AppShell>
                <DashboardPage />
              </AppShell>
            </RequireAuth>
          }
        />
        <Route
          path="/assess"
          element={
            <RequireAuth>
              <AppShell>
                <AssessProjectPage />
              </AppShell>
            </RequireAuth>
          }
        />
        <Route
          path="/projects/:id"
          element={
            <RequireAuth>
              <AppShell>
                <ProjectDetailPage />
              </AppShell>
            </RequireAuth>
          }
        />
        <Route
          path="/simulator"
          element={
            <RequireAuth>
              <AppShell>
                <SimulatorModelPage />
              </AppShell>
            </RequireAuth>
          }
        />
        <Route
          path="/map"
          element={
            <RequireAuth>
              <AppShell>
                <CorridorMapPage />
              </AppShell>
            </RequireAuth>
          }
        />
        <Route
          path="/ingest"
          element={
            <RequireAuth>
              <AppShell>
                <DataImportPage />
              </AppShell>
            </RequireAuth>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
