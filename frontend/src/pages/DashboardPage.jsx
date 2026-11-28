import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bar } from 'react-chartjs-2';
import {
  AlertTriangle,
  Clock,
  Download,
  Eye,
  FolderKanban,
  Plus,
  Search,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';
import { ConfirmModal } from '../components/ConfirmModal';
import { CorridorMap } from '../components/CorridorMap';
import { EarlyWarningBanner } from '../components/EarlyWarningBanner';
import { RiskBadge } from '../components/RiskBadge';

export function DashboardPage() {
  const { showToast } = useToast();
  const [dashboard, setDashboard] = useState(null);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [projectTypeFilter, setProjectTypeFilter] = useState('All');
  const [riskFilter, setRiskFilter] = useState('All');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = async () => {
    try {
      setError('');
      const [dashData, projData] = await Promise.all([
        api.getDashboard(),
        api.getProjects({
          search,
          project_type: projectTypeFilter,
          risk_level: riskFilter,
        }),
      ]);
      setDashboard(dashData);
      setProjects(projData);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [projectTypeFilter, riskFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadData();
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.deleteProject(deleteTarget.id);
      showToast(`Removed "${deleteTarget.name}" from tracking.`);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      showToast(err.message || 'Delete failed.', 'error');
    } finally {
      setDeleting(false);
    }
  };

  const handleExportReport = async () => {
    try {
      await api.exportExecutiveCsv();
      showToast('Exported executive CSV report.');
    } catch (err) {
      showToast(err.message || 'Export failed.', 'error');
    }
  };

  if (loading && !dashboard) {
    return <div className="loading-state">Loading Land Acquisition Risk Dashboard...</div>;
  }

  const summary = dashboard?.summary || {};
  const stages = dashboard?.bottleneck_stages || [];
  const byType = dashboard?.risk_by_project_type || [];
  const byDistrict = (dashboard?.risk_by_district || []).slice(0, 8);

  const bottleneckChartData = {
    labels: stages.map((s) => s.stage_name),
    datasets: [
      {
        label: 'Planned Days (Avg)',
        data: stages.map((s) => s.avg_planned_days),
        backgroundColor: '#94a3b8',
        borderRadius: 6,
      },
      {
        label: 'Actual Days Taken (Avg)',
        data: stages.map((s) => s.avg_actual_days),
        backgroundColor: '#2563eb',
        borderRadius: 6,
      },
    ],
  };

  const riskByTypeData = {
    labels: byType.map((t) => t.project_type),
    datasets: [
      {
        label: 'High Risk',
        data: byType.map((t) => t.High),
        backgroundColor: '#ef4444',
        borderRadius: 4,
      },
      {
        label: 'Medium Risk',
        data: byType.map((t) => t.Medium),
        backgroundColor: '#f59e0b',
        borderRadius: 4,
      },
      {
        label: 'Low Risk',
        data: byType.map((t) => t.Low),
        backgroundColor: '#10b981',
        borderRadius: 4,
      },
    ],
  };

  const districtChartData = {
    labels: byDistrict.map((d) => d.state_or_district),
    datasets: [
      {
        label: 'Avg Predicted Delay (Months)',
        data: byDistrict.map((d) => d.avg_delay_months),
        backgroundColor: byDistrict.map((d) =>
          d.avg_delay_months > (summary.early_warning_threshold_months || 6)
            ? '#ef4444'
            : '#3b82f6'
        ),
        borderRadius: 6,
      },
    ],
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Land Acquisition Risk Dashboard</h1>
          <p className="page-subtitle">
            Predictive early-warning monitor across statutory acquisition milestones and litigation risks.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-secondary" onClick={handleExportReport}>
            <Download size={16} /> Export CSV Report
          </button>
          <Link to="/assess" className="btn btn-primary">
            <Plus size={16} /> New Risk Assessment
          </Link>
        </div>
      </div>

      {error && <div className="error-box">{error}</div>}

      <EarlyWarningBanner
        alerts={dashboard?.early_warning_projects || []}
        thresholdMonths={summary.early_warning_threshold_months || 6}
      />

      <div className="kpi-grid">
        <div className="card kpi-card">
          <div>
            <div className="kpi-label">Total Projects Tracked</div>
            <div className="kpi-value">{summary.total_projects ?? 0}</div>
            <div className="kpi-note">Active infrastructure corridors</div>
          </div>
          <div className="kpi-icon" style={{ background: '#eff6ff', color: '#2563eb' }}>
            <FolderKanban size={22} />
          </div>
        </div>

        <div className="card kpi-card">
          <div>
            <div className="kpi-label">High-Risk Projects</div>
            <div className="kpi-value" style={{ color: '#dc2626' }}>
              {summary.high_risk_projects ?? 0}
            </div>
            <div className="kpi-note">
              {summary.medium_risk_projects ?? 0} medium · {summary.low_risk_projects ?? 0} low
            </div>
          </div>
          <div className="kpi-icon" style={{ background: '#fef2f2', color: '#dc2626' }}>
            <AlertTriangle size={22} />
          </div>
        </div>

        <div className="card kpi-card">
          <div>
            <div className="kpi-label">Avg Predicted Delay</div>
            <div className="kpi-value">{summary.avg_predicted_delay_months ?? 0} mo</div>
            <div className="kpi-note">Random Forest regression estimate</div>
          </div>
          <div className="kpi-icon" style={{ background: '#fffbeb', color: '#d97706' }}>
            <Clock size={22} />
          </div>
        </div>

        <div className="card kpi-card">
          <div>
            <div className="kpi-label">Early Warnings (&gt; {summary.early_warning_threshold_months ?? 6} mo)</div>
            <div className="kpi-value" style={{ color: '#b91c1c' }}>
              {summary.early_warning_count ?? 0}
            </div>
            <div className="kpi-note">Immediate escalation required</div>
          </div>
          <div className="kpi-icon" style={{ background: '#fef2f2', color: '#b91c1c' }}>
            <ShieldAlert size={22} />
          </div>
        </div>
      </div>

      <div className="charts-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Top Bottleneck Acquisition Stages</h2>
              <p className="card-subtitle">Planned vs. actual days across statutory milestones</p>
            </div>
          </div>
          <div className="chart-box">
            <Bar
              data={bottleneckChartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'top' } },
                scales: { y: { beginAtZero: true, title: { display: true, text: 'Days' } } },
              }}
            />
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Risk Breakdown by Project Type</h2>
              <p className="card-subtitle">Severity distribution across corridor categories</p>
            </div>
          </div>
          <div className="chart-box">
            <Bar
              data={riskByTypeData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'top' } },
                scales: {
                  x: { stacked: true },
                  y: { stacked: true, beginAtZero: true, ticks: { stepSize: 1 } },
                },
              }}
            />
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Average Predicted Delay by State / District</h2>
            <p className="card-subtitle">Red bars highlight regions breaching the 6-month early warning limit</p>
          </div>
        </div>
        <div className="chart-box" style={{ height: 240 }}>
          <Bar
            data={districtChartData}
            options={{
              indexAxis: 'y',
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: {
                x: { beginAtZero: true, title: { display: true, text: 'Months' } },
              },
            }}
          />
        </div>
      </div>

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Proposed Corridor Locations</h2>
            <p className="card-subtitle">Geographic alignments of monitored infrastructure projects</p>
          </div>
          <Link to="/map" className="btn btn-secondary">
            Full Corridor Map
          </Link>
        </div>
        <CorridorMap projects={projects} height={300} />
      </div>

      <div className="card">
        <div className="card-header" style={{ flexWrap: 'wrap' }}>
          <div>
            <h2 className="card-title">Project Risk Watchlist</h2>
            <p className="card-subtitle">Click any project to manage milestones, parcels, and risk indicators</p>
          </div>

          <form className="filter-bar" onSubmit={handleSearchSubmit}>
            <div style={{ position: 'relative' }}>
              <input
                type="text"
                className="input"
                placeholder="Search project or district..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                style={{ paddingLeft: 32 }}
              />
              <Search
                size={15}
                color="#64748b"
                style={{ position: 'absolute', left: 10, top: 10 }}
              />
            </div>

            <select
              className="select"
              value={projectTypeFilter}
              onChange={(e) => setProjectTypeFilter(e.target.value)}
            >
              <option value="All">All Types</option>
              <option value="Highway">Highway</option>
              <option value="Rail">Rail</option>
              <option value="Urban">Urban</option>
              <option value="Industrial">Industrial</option>
            </select>

            <select
              className="select"
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
            >
              <option value="All">All Risk Levels</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>

            <button type="submit" className="btn btn-secondary">
              Filter
            </button>
          </form>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Project</th>
                <th>Type</th>
                <th>District / State</th>
                <th>Area (ha)</th>
                <th>Court Cases</th>
                <th>Env. Clearance</th>
                <th>Predicted Delay</th>
                <th>Risk Level</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {projects.length === 0 ? (
                <tr>
                  <td colSpan={9} style={{ textAlign: 'center', color: '#64748b', padding: 28 }}>
                    No projects match the selected filters.
                  </td>
                </tr>
              ) : (
                projects.map((proj) => {
                  const pred = proj.latest_prediction;
                  const risk = proj.latest_risk_indicator;
                  return (
                    <tr key={proj.id}>
                      <td>
                        <Link
                          to={`/projects/${proj.id}`}
                          style={{ fontWeight: 600, color: '#1d4ed8' }}
                        >
                          {proj.project_name}
                        </Link>
                      </td>
                      <td>
                        <span className="badge badge-neutral">{proj.project_type}</span>
                      </td>
                      <td>{proj.state_or_district}</td>
                      <td>{proj.total_area_hectares} ha</td>
                      <td>{risk?.active_court_cases ?? 0}</td>
                      <td>{risk?.environmental_clearance_status ?? 'Pending'}</td>
                      <td>
                        <strong>
                          {pred ? `${pred.predicted_delay_months} mo` : '—'}
                        </strong>
                      </td>
                      <td>{pred ? <RiskBadge level={pred.risk_level} /> : '—'}</td>
                      <td>
                        <div style={{ display: 'flex', gap: 6 }}>
                          <Link
                            to={`/projects/${proj.id}`}
                            className="btn btn-secondary"
                            style={{ padding: '5px 10px', fontSize: '0.78rem' }}
                          >
                            <Eye size={14} /> Inspect
                          </Link>
                          <button
                            type="button"
                            className="btn btn-danger-ghost"
                            onClick={() =>
                              setDeleteTarget({ id: proj.id, name: proj.project_name })
                            }
                            title="Delete project"
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Delete Project Record"
        message={`Are you sure you want to delete "${deleteTarget?.name}" along with all its parcels, milestones, and delay predictions? This cannot be undone.`}
        confirmLabel="Delete Project"
        busy={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </div>
  );
}
