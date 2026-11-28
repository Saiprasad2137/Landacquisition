import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Bar } from 'react-chartjs-2';
import {
  AlertOctagon,
  ArrowLeft,
  CheckCircle2,
  ExternalLink,
  MapPin,
  Plus,
  Printer,
  RefreshCw,
  Save,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';
import { CorridorMap } from '../components/CorridorMap';
import { RiskBadge } from '../components/RiskBadge';

export function ProjectDetailPage() {
  const { id } = useParams();
  const { showToast } = useToast();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const [riskForm, setRiskForm] = useState({
    active_court_cases: 0,
    protest_reported: false,
    environmental_clearance_status: 'Pending',
    disputed_compensation_ratio: 0,
  });

  const [parcelForm, setParcelForm] = useState({
    survey_number: '',
    land_type: 'Agricultural',
    private_vs_government: 'Private',
    number_of_owners: 10,
    area_hectares: 12,
  });

  const [milestoneEdits, setMilestoneEdits] = useState({});

  const loadProject = async () => {
    try {
      setError('');
      const data = await api.getProjectDetail(id);
      setProject(data);
      if (data.latest_risk_indicator) {
        setRiskForm({
          active_court_cases: data.latest_risk_indicator.active_court_cases,
          protest_reported: data.latest_risk_indicator.protest_reported,
          environmental_clearance_status:
            data.latest_risk_indicator.environmental_clearance_status,
          disputed_compensation_ratio:
            data.latest_risk_indicator.disputed_compensation_ratio,
        });
      }
      const mMap = {};
      (data.milestones || []).forEach((m) => {
        mMap[m.id] = {
          actual_days_taken: m.actual_days_taken,
          status: m.status,
        };
      });
      setMilestoneEdits(mMap);
    } catch (err) {
      setError(err.message || 'Unable to load project.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProject();
  }, [id]);

  const handleRerunPrediction = async () => {
    setBusy(true);
    try {
      const res = await api.rerunPrediction(id);
      await loadProject();
      showToast(
        `ML forecast updated: ${res.prediction.predicted_delay_months} mo (${res.prediction.risk_level} Risk)`
      );
    } catch (err) {
      setError(err.message);
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleSaveRisk = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await api.updateRisk(id, {
        ...riskForm,
        active_court_cases: Number(riskForm.active_court_cases),
        disputed_compensation_ratio: Number(riskForm.disputed_compensation_ratio),
      });
      await loadProject();
      showToast(
        `Risk saved. New forecast: ${res.prediction.predicted_delay_months} mo (${res.prediction.risk_level})`
      );
    } catch (err) {
      setError(err.message);
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateMilestone = async (milestoneId) => {
    setBusy(true);
    try {
      const edit = milestoneEdits[milestoneId];
      const res = await api.updateMilestone(milestoneId, {
        actual_days_taken: Number(edit.actual_days_taken),
        status: edit.status,
      });
      await loadProject();
      showToast(
        `Milestone updated. Delay forecast: ${res.prediction.predicted_delay_months} mo`
      );
    } catch (err) {
      setError(err.message);
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleAddParcel = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.addParcel(id, {
        ...parcelForm,
        number_of_owners: Number(parcelForm.number_of_owners),
        area_hectares: Number(parcelForm.area_hectares),
      });
      setParcelForm({
        survey_number: '',
        land_type: 'Agricultural',
        private_vs_government: 'Private',
        number_of_owners: 10,
        area_hectares: 12,
      });
      await loadProject();
      showToast('Land parcel added and prediction refreshed.');
    } catch (err) {
      setError(err.message);
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteParcel = async (parcelId) => {
    setBusy(true);
    try {
      await api.deleteParcel(parcelId);
      await loadProject();
      showToast('Land parcel removed and prediction refreshed.');
    } catch (err) {
      setError(err.message);
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <div className="loading-state">Loading project dossier...</div>;
  }

  if (!project) {
    return <div className="error-box">Project not found.</div>;
  }

  const latestPred = project.latest_prediction;
  const drivers = latestPred?.key_risk_drivers || [];

  const driverChartData = {
    labels: drivers.map((d) => d.label),
    datasets: [
      {
        label: 'Estimated Delay Impact (Days)',
        data: drivers.map((d) => d.impact_days),
        backgroundColor: '#ef4444',
        borderRadius: 6,
      },
    ],
  };

  return (
    <div>
      <div style={{ marginBottom: 14 }}>
        <Link to="/dashboard" className="btn btn-secondary" style={{ padding: '6px 12px' }}>
          <ArrowLeft size={15} /> Back to Dashboard
        </Link>
      </div>

      <div className="page-header">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <h1 className="page-title">{project.project_name}</h1>
            <span className="badge badge-neutral">{project.project_type}</span>
            {latestPred && <RiskBadge level={latestPred.risk_level} />}
          </div>
          <p className="page-subtitle">
            {project.state_or_district} · {project.total_area_hectares} ha · Budget: ₹{project.budget} Cr · Target: {project.target_completion_date}
          </p>
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => window.print()}
          >
            <Printer size={16} /> Print Executive Dossier
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleRerunPrediction}
            disabled={busy}
          >
            <RefreshCw size={16} /> Re-run ML Prediction
          </button>
        </div>
      </div>

      {error && <div className="error-box">{error}</div>}

      {project.early_warning_active && latestPred && (
        <div className="alert-banner">
          <div className="alert-banner-header">
            <AlertOctagon size={20} color="#dc2626" />
            <span>
              High-Severity Early Warning: Predicted delay of{' '}
              {latestPred.predicted_delay_months} months exceeds the 6.0-month governance threshold.
            </span>
          </div>
        </div>
      )}

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <MapPin size={18} color="#2563eb" />
            <div>
              <h2 className="card-title">Proposed Corridor Location &amp; Alignment</h2>
              <p className="card-subtitle">
                {project.corridor_start_location || 'Start'} → {project.corridor_end_location || 'End'}
                {project.corridor_length_km ? ` · ${project.corridor_length_km} km` : ''}
                {project.latitude !== null && project.longitude !== null
                  ? ` · Start (${project.latitude}, ${project.longitude})`
                  : ''}
              </p>
            </div>
          </div>
          {project.latitude !== null && project.longitude !== null && (
            <a
              href={`https://www.openstreetmap.org/?mlat=${project.latitude}&mlon=${project.longitude}#map=12/${project.latitude}/${project.longitude}`}
              target="_blank"
              rel="noreferrer"
              className="btn btn-secondary"
            >
              <ExternalLink size={14} /> Open in OpenStreetMap
            </a>
          )}
        </div>
        {project.latitude !== null && project.longitude !== null ? (
          <CorridorMap projects={[project]} height={280} />
        ) : (
          <div style={{ color: '#64748b', fontSize: '0.88rem' }}>
            No coordinates recorded for this corridor yet.
          </div>
        )}
      </div>

      <div className="charts-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Predicted Delay &amp; Risk Drivers</h2>
              <p className="card-subtitle">
                Forecast: <strong>{latestPred?.predicted_delay_months ?? 0} months</strong>
                {project.confidence_band
                  ? ` (Ensemble band: ${project.confidence_band.low_months}–${project.confidence_band.high_months} mo)`
                  : ''}
              </p>
            </div>
          </div>
          <div className="chart-box" style={{ height: 240 }}>
            <Bar
              data={driverChartData}
              options={{
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                  x: { beginAtZero: true, title: { display: true, text: 'Impact (Days)' } },
                },
              }}
            />
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Risk Indicators &amp; Litigation Controls</h2>
              <p className="card-subtitle">Update parameters to immediately recalculate delay risk</p>
            </div>
          </div>
          <form onSubmit={handleSaveRisk} className="form-grid">
            <div className="form-field">
              <label>Active Court Cases</label>
              <input
                type="number"
                min="0"
                className="input"
                value={riskForm.active_court_cases}
                onChange={(e) =>
                  setRiskForm((p) => ({ ...p, active_court_cases: e.target.value }))
                }
              />
            </div>
            <div className="form-field">
              <label>Environmental Clearance</label>
              <select
                className="select"
                value={riskForm.environmental_clearance_status}
                onChange={(e) =>
                  setRiskForm((p) => ({
                    ...p,
                    environmental_clearance_status: e.target.value,
                  }))
                }
              >
                <option value="Pending">Pending</option>
                <option value="Approved">Approved</option>
                <option value="Rejected">Rejected</option>
              </select>
            </div>
            <div className="form-field">
              <label>
                Disputed Compensation ({Math.round(riskForm.disputed_compensation_ratio * 100)}%)
              </label>
              <input
                type="range"
                min="0"
                max="1"
                step="0.01"
                value={riskForm.disputed_compensation_ratio}
                onChange={(e) =>
                  setRiskForm((p) => ({
                    ...p,
                    disputed_compensation_ratio: parseFloat(e.target.value),
                  }))
                }
              />
            </div>
            <div className="form-field" style={{ justifyContent: 'center' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <input
                  type="checkbox"
                  checked={riskForm.protest_reported}
                  onChange={(e) =>
                    setRiskForm((p) => ({ ...p, protest_reported: e.target.checked }))
                  }
                />
                Protest Reported
              </label>
            </div>
            <div style={{ gridColumn: '1 / -1', display: 'flex', justifyContent: 'flex-end' }}>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <Save size={15} /> Save Risk &amp; Re-predict
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Recommended Risk Mitigations</h2>
            <p className="card-subtitle">Targeted administrative actions ranked by estimated schedule days recoverable</p>
          </div>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 12 }}>
          {(project.recommended_mitigations || []).map((rec) => (
            <div
              key={rec.feature}
              style={{
                padding: 14,
                borderRadius: 10,
                background: '#f8fafc',
                border: '1px solid #e2e8f0',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: '0.86rem', color: '#0f172a' }}>
                  <CheckCircle2 size={15} color="#059669" /> {rec.driver_label}
                </span>
                {rec.potential_days_saved > 0 && (
                  <span className="badge badge-low">Save ~{rec.potential_days_saved} d</span>
                )}
              </div>
              <p style={{ margin: 0, fontSize: '0.83rem', color: '#475569', lineHeight: 1.5 }}>
                {rec.action}
              </p>
            </div>
          ))}
        </div>
      </div>

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Acquisition Lifecycle Milestone Tracker</h2>
            <p className="card-subtitle">Track stage-wise schedule adherence ({project.milestone_completion_pct}% complete)</p>
          </div>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Stage</th>
                <th>Planned Days</th>
                <th>Actual Days Taken</th>
                <th>Variance</th>
                <th>Status</th>
                <th>Save</th>
              </tr>
            </thead>
            <tbody>
              {(project.milestones || []).map((m) => {
                const edit = milestoneEdits[m.id] || {
                  actual_days_taken: m.actual_days_taken,
                  status: m.status,
                };
                const variance =
                  Number(edit.actual_days_taken) > 0
                    ? Number(edit.actual_days_taken) - m.planned_days
                    : 0;
                return (
                  <tr key={m.id}>
                    <td style={{ fontWeight: 600 }}>{m.stage_name}</td>
                    <td>{m.planned_days} d</td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        className="input"
                        style={{ width: 95 }}
                        value={edit.actual_days_taken}
                        onChange={(e) =>
                          setMilestoneEdits((prev) => ({
                            ...prev,
                            [m.id]: { ...edit, actual_days_taken: e.target.value },
                          }))
                        }
                      />
                    </td>
                    <td style={{ color: variance > 0 ? '#dc2626' : '#059669', fontWeight: 600 }}>
                      {variance > 0 ? `+${variance} d` : `${variance} d`}
                    </td>
                    <td>
                      <select
                        className="select"
                        value={edit.status}
                        onChange={(e) =>
                          setMilestoneEdits((prev) => ({
                            ...prev,
                            [m.id]: { ...edit, status: e.target.value },
                          }))
                        }
                      >
                        <option value="Pending">Pending</option>
                        <option value="In-Progress">In-Progress</option>
                        <option value="Completed">Completed</option>
                      </select>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ padding: '5px 10px', fontSize: '0.78rem' }}
                        disabled={busy}
                        onClick={() => handleUpdateMilestone(m.id)}
                      >
                        Update
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="charts-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Land Parcels ({project.parcels?.length || 0})</h2>
              <p className="card-subtitle">
                Private share: {project.private_land_percentage}% · Total owners: {project.total_owners}
              </p>
            </div>
          </div>

          <form
            onSubmit={handleAddParcel}
            style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 14 }}
          >
            <input
              required
              className="input"
              placeholder="Survey No."
              style={{ width: 120 }}
              value={parcelForm.survey_number}
              onChange={(e) =>
                setParcelForm((p) => ({ ...p, survey_number: e.target.value }))
              }
            />
            <select
              className="select"
              value={parcelForm.land_type}
              onChange={(e) => setParcelForm((p) => ({ ...p, land_type: e.target.value }))}
            >
              <option value="Agricultural">Agricultural</option>
              <option value="Commercial">Commercial</option>
              <option value="Forest">Forest</option>
              <option value="Residential">Residential</option>
            </select>
            <select
              className="select"
              value={parcelForm.private_vs_government}
              onChange={(e) =>
                setParcelForm((p) => ({ ...p, private_vs_government: e.target.value }))
              }
            >
              <option value="Private">Private</option>
              <option value="Government">Government</option>
            </select>
            <input
              type="number"
              min="1"
              className="input"
              style={{ width: 85 }}
              title="Owners"
              value={parcelForm.number_of_owners}
              onChange={(e) =>
                setParcelForm((p) => ({ ...p, number_of_owners: e.target.value }))
              }
            />
            <input
              type="number"
              step="0.1"
              min="0.1"
              className="input"
              style={{ width: 85 }}
              title="Area (ha)"
              value={parcelForm.area_hectares}
              onChange={(e) =>
                setParcelForm((p) => ({ ...p, area_hectares: e.target.value }))
              }
            />
            <button type="submit" className="btn btn-primary" disabled={busy}>
              <Plus size={14} /> Add
            </button>
          </form>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Survey No.</th>
                  <th>Type</th>
                  <th>Ownership</th>
                  <th>Owners</th>
                  <th>Area</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {(project.parcels || []).map((p) => (
                  <tr key={p.id}>
                    <td style={{ fontWeight: 600 }}>{p.survey_number}</td>
                    <td>{p.land_type}</td>
                    <td>{p.private_vs_government}</td>
                    <td>{p.number_of_owners}</td>
                    <td>{p.area_hectares} ha</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger-ghost"
                        onClick={() => handleDeleteParcel(p.id)}
                        disabled={busy}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Prediction Audit Log</h2>
              <p className="card-subtitle">Historical ML inference runs stored in SQLite</p>
            </div>
          </div>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Predicted Delay</th>
                  <th>Risk</th>
                  <th>Primary Driver</th>
                </tr>
              </thead>
              <tbody>
                {(project.predictions || []).map((pred) => (
                  <tr key={pred.id}>
                    <td style={{ fontSize: '0.8rem', color: '#64748b' }}>
                      {new Date(pred.created_at).toLocaleString()}
                    </td>
                    <td>
                      <strong>{pred.predicted_delay_months} mo</strong>
                    </td>
                    <td>
                      <RiskBadge level={pred.risk_level} />
                    </td>
                    <td style={{ fontSize: '0.82rem' }}>
                      {pred.key_risk_drivers?.[0]?.label || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
