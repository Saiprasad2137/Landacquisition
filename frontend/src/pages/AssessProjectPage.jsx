import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, MapPin, Search, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';
import { CorridorMap } from '../components/CorridorMap';
import { RiskBadge } from '../components/RiskBadge';

const INITIAL_STAGES = [
  { stage_name: 'Section 4 Notification', planned_days: 45, actual_days_taken: 0, status: 'Pending' },
  { stage_name: 'Social Impact Assessment', planned_days: 90, actual_days_taken: 0, status: 'Pending' },
  { stage_name: 'Section 19 Declaration', planned_days: 60, actual_days_taken: 0, status: 'Pending' },
  { stage_name: 'Compensation Award', planned_days: 75, actual_days_taken: 0, status: 'Pending' },
  { stage_name: 'Possession', planned_days: 60, actual_days_taken: 0, status: 'Pending' },
];

export function AssessProjectPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [geoQuery, setGeoQuery] = useState('');
  const [geoLoading, setGeoLoading] = useState(false);
  const [form, setForm] = useState({
    project_name: '',
    project_type: 'Highway',
    state_or_district: '',
    corridor_start_location: '',
    corridor_end_location: '',
    latitude: '21.1458',
    longitude: '79.0882',
    end_latitude: '21.2458',
    end_longitude: '79.2882',
    corridor_length_km: 24,
    total_area_hectares: 120,
    target_completion_date: '2027-09-30',
    budget: 450,
    primary_land_type: 'Agricultural',
    private_land_percentage: 68,
    total_owners: 75,
    active_court_cases: 4,
    protest_reported: false,
    environmental_clearance_status: 'Pending',
    disputed_compensation_ratio: 0.2,
  });
  const [pickTarget, setPickTarget] = useState('start');
  const [milestones, setMilestones] = useState(INITIAL_STAGES);
  const [preview, setPreview] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [error, setError] = useState('');

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const updateMilestoneRow = (idx, key, value) => {
    setMilestones((prev) =>
      prev.map((row, i) => (i === idx ? { ...row, [key]: value } : row))
    );
  };

  const computeAvgStageOverrun = () => {
    const tracked = milestones.filter(
      (m) => Number(m.planned_days) > 0 && Number(m.actual_days_taken) > 0
    );
    if (!tracked.length) return 1.0;
    const sum = tracked.reduce(
      (acc, m) => acc + Number(m.actual_days_taken) / Number(m.planned_days),
      0
    );
    return Number((sum / tracked.length).toFixed(2));
  };

  const handlePreview = async () => {
    setPreviewLoading(true);
    setError('');
    try {
      const result = await api.predictPreview({
        project_type: form.project_type,
        land_area: Number(form.total_area_hectares),
        private_land_percentage: Number(form.private_land_percentage),
        court_cases: Number(form.active_court_cases),
        compensation_dispute_rate: Number(form.disputed_compensation_ratio),
        environmental_clearance_delayed:
          form.environmental_clearance_status !== 'Approved',
        protest_reported: Boolean(form.protest_reported),
        num_owners: Number(form.total_owners),
        avg_stage_overrun_ratio: computeAvgStageOverrun(),
      });
      setPreview(result);
    } catch (err) {
      setError(err.message || 'Failed to generate prediction preview.');
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const created = await api.createProject({
        ...form,
        latitude: form.latitude !== '' ? Number(form.latitude) : null,
        longitude: form.longitude !== '' ? Number(form.longitude) : null,
        end_latitude: form.end_latitude !== '' ? Number(form.end_latitude) : null,
        end_longitude: form.end_longitude !== '' ? Number(form.end_longitude) : null,
        corridor_length_km: form.corridor_length_km !== '' ? Number(form.corridor_length_km) : null,
        total_area_hectares: Number(form.total_area_hectares),
        budget: Number(form.budget),
        private_land_percentage: Number(form.private_land_percentage),
        total_owners: Number(form.total_owners),
        active_court_cases: Number(form.active_court_cases),
        disputed_compensation_ratio: Number(form.disputed_compensation_ratio),
        milestones: milestones.map((m) => ({
          ...m,
          planned_days: Number(m.planned_days),
          actual_days_taken: Number(m.actual_days_taken),
        })),
      });
      showToast(`Saved "${created.project_name}" and logged ML forecast.`);
      navigate(`/projects/${created.id}`);
    } catch (err) {
      setError(err.message || 'Failed to save project assessment.');
      setSubmitting(false);
    }
  };

  const handleGeocodeCity = async () => {
    const query = (geoQuery || form.state_or_district).trim();
    if (!query) {
      showToast('Enter a city or district name first.', 'info');
      return;
    }
    setGeoLoading(true);
    try {
      const resp = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(query)}`
      );
      const data = await resp.json();
      if (!Array.isArray(data) || !data.length) {
        showToast(`No coordinates found for "${query}". Click on the map to place pins manually.`, 'info');
        return;
      }
      const lat = Number(parseFloat(data[0].lat).toFixed(4));
      const lon = Number(parseFloat(data[0].lon).toFixed(4));
      if (pickTarget === 'start') {
        setForm((p) => ({
          ...p,
          latitude: lat,
          longitude: lon,
          corridor_start_location: p.corridor_start_location || query,
        }));
      } else {
        setForm((p) => ({
          ...p,
          end_latitude: lat,
          end_longitude: lon,
          corridor_end_location: p.corridor_end_location || query,
        }));
      }
      showToast(`Placed ${pickTarget} pin near ${query} (${lat}, ${lon})`);
    } catch {
      showToast('Geocoding unavailable; click directly on the map to set coordinates.', 'info');
    } finally {
      setGeoLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Project Input &amp; Risk Assessment</h1>
          <p className="page-subtitle">
            Submit acquisition parameters to store records in SQLite and run the trained ML delay predictor.
          </p>
        </div>
      </div>

      {error && <div className="error-box">{error}</div>}

      <div className="split-layout">
        <form onSubmit={handleSubmit}>
          <div className="card form-section">
            <div className="card-header">
              <h2 className="card-title">1. Project Metadata</h2>
            </div>
            <div className="form-grid">
              <div className="form-field" style={{ gridColumn: '1 / -1' }}>
                <label>Project Name</label>
                <input
                  required
                  className="input"
                  placeholder="e.g., Delhi-Mumbai Freight Connector Package III"
                  value={form.project_name}
                  onChange={(e) => updateField('project_name', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Project Type</label>
                <select
                  className="select"
                  value={form.project_type}
                  onChange={(e) => updateField('project_type', e.target.value)}
                >
                  <option value="Highway">Highway</option>
                  <option value="Rail">Rail</option>
                  <option value="Urban">Urban</option>
                  <option value="Industrial">Industrial</option>
                </select>
              </div>
              <div className="form-field">
                <label>State / District</label>
                <input
                  required
                  className="input"
                  placeholder="e.g., Nagpur, Maharashtra"
                  value={form.state_or_district}
                  onChange={(e) => updateField('state_or_district', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Total Area (Hectares)</label>
                <input
                  required
                  type="number"
                  step="0.1"
                  min="0.1"
                  className="input"
                  value={form.total_area_hectares}
                  onChange={(e) => updateField('total_area_hectares', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Target Completion Date</label>
                <input
                  required
                  type="date"
                  className="input"
                  value={form.target_completion_date}
                  onChange={(e) => updateField('target_completion_date', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Budget (INR Crores)</label>
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0"
                  className="input"
                  value={form.budget}
                  onChange={(e) => updateField('budget', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Primary Land Type</label>
                <select
                  className="select"
                  value={form.primary_land_type}
                  onChange={(e) => updateField('primary_land_type', e.target.value)}
                >
                  <option value="Agricultural">Agricultural</option>
                  <option value="Commercial">Commercial</option>
                  <option value="Forest">Forest</option>
                  <option value="Residential">Residential</option>
                </select>
              </div>
              <div className="form-field">
                <label>Private Land Share (%)</label>
                <input
                  required
                  type="number"
                  min="0"
                  max="100"
                  step="0.5"
                  className="input"
                  value={form.private_land_percentage}
                  onChange={(e) => updateField('private_land_percentage', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Total Affected Landowners</label>
                <input
                  required
                  type="number"
                  min="1"
                  className="input"
                  value={form.total_owners}
                  onChange={(e) => updateField('total_owners', e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="card form-section">
            <div className="card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <MapPin size={18} color="#2563eb" />
                <div>
                  <h2 className="card-title">1b. Proposed Corridor Location &amp; Map Picker</h2>
                  <p className="card-subtitle">
                    Click the map below to set Start or End coordinates for the proposed corridor
                  </p>
                </div>
              </div>
              <div style={{ display: 'flex', gap: 6 }}>
                <button
                  type="button"
                  className={`btn ${pickTarget === 'start' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '6px 10px', fontSize: '0.78rem' }}
                  onClick={() => setPickTarget('start')}
                >
                  Pick Start Pin
                </button>
                <button
                  type="button"
                  className={`btn ${pickTarget === 'end' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '6px 10px', fontSize: '0.78rem' }}
                  onClick={() => setPickTarget('end')}
                >
                  Pick End Pin
                </button>
              </div>
            </div>

            <div className="form-grid" style={{ marginBottom: 14 }}>
              <div className="form-field" style={{ gridColumn: '1 / -1' }}>
                <label>Find City / District on Map (OpenStreetMap Lookup)</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    className="input"
                    style={{ flex: 1 }}
                    placeholder="e.g., Nagpur, Maharashtra"
                    value={geoQuery}
                    onChange={(e) => setGeoQuery(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={handleGeocodeCity}
                    disabled={geoLoading}
                  >
                    <Search size={15} /> {geoLoading ? 'Locating...' : `Locate ${pickTarget === 'start' ? 'Start' : 'End'}`}
                  </button>
                </div>
              </div>
              <div className="form-field">
                <label>Corridor Start Location</label>
                <input
                  className="input"
                  placeholder="e.g., Wardha Highway Junction"
                  value={form.corridor_start_location}
                  onChange={(e) => updateField('corridor_start_location', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Corridor End Location</label>
                <input
                  className="input"
                  placeholder="e.g., Butibori Logistics Node"
                  value={form.corridor_end_location}
                  onChange={(e) => updateField('corridor_end_location', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Start Latitude / Longitude</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    type="number"
                    step="0.0001"
                    className="input"
                    placeholder="Lat"
                    value={form.latitude}
                    onChange={(e) => updateField('latitude', e.target.value)}
                  />
                  <input
                    type="number"
                    step="0.0001"
                    className="input"
                    placeholder="Lon"
                    value={form.longitude}
                    onChange={(e) => updateField('longitude', e.target.value)}
                  />
                </div>
              </div>
              <div className="form-field">
                <label>End Latitude / Longitude</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    type="number"
                    step="0.0001"
                    className="input"
                    placeholder="End Lat"
                    value={form.end_latitude}
                    onChange={(e) => updateField('end_latitude', e.target.value)}
                  />
                  <input
                    type="number"
                    step="0.0001"
                    className="input"
                    placeholder="End Lon"
                    value={form.end_longitude}
                    onChange={(e) => updateField('end_longitude', e.target.value)}
                  />
                </div>
              </div>
              <div className="form-field">
                <label>Proposed Corridor Length (km)</label>
                <input
                  type="number"
                  step="0.1"
                  min="0.1"
                  className="input"
                  value={form.corridor_length_km}
                  onChange={(e) => updateField('corridor_length_km', e.target.value)}
                />
              </div>
            </div>

            <CorridorMap
              height={250}
              interactivePick
              pickTarget={pickTarget}
              draftCorridor={{
                project_name: form.project_name || 'Proposed Corridor',
                state_or_district: form.state_or_district,
                corridor_start_location: form.corridor_start_location,
                corridor_end_location: form.corridor_end_location,
                corridor_length_km: form.corridor_length_km,
                latitude: form.latitude,
                longitude: form.longitude,
                end_latitude: form.end_latitude,
                end_longitude: form.end_longitude,
              }}
              onPickPoint={({ lat, lng, target }) => {
                if (target === 'start') {
                  setForm((p) => ({ ...p, latitude: lat, longitude: lng }));
                } else {
                  setForm((p) => ({ ...p, end_latitude: lat, end_longitude: lng }));
                }
              }}
            />
          </div>

          <div className="card form-section">
            <div className="card-header">
              <h2 className="card-title">2. Litigation &amp; Risk Indicators</h2>
            </div>
            <div className="form-grid">
              <div className="form-field">
                <label>Active Court Cases</label>
                <input
                  required
                  type="number"
                  min="0"
                  className="input"
                  value={form.active_court_cases}
                  onChange={(e) => updateField('active_court_cases', e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Environmental Clearance Status</label>
                <select
                  className="select"
                  value={form.environmental_clearance_status}
                  onChange={(e) =>
                    updateField('environmental_clearance_status', e.target.value)
                  }
                >
                  <option value="Pending">Pending</option>
                  <option value="Approved">Approved</option>
                  <option value="Rejected">Rejected</option>
                </select>
              </div>
              <div className="form-field">
                <label>
                  Disputed Compensation Ratio ({Math.round(form.disputed_compensation_ratio * 100)}%)
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  value={form.disputed_compensation_ratio}
                  onChange={(e) =>
                    updateField('disputed_compensation_ratio', parseFloat(e.target.value))
                  }
                />
              </div>
              <div className="form-field" style={{ justifyContent: 'center' }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={form.protest_reported}
                    onChange={(e) => updateField('protest_reported', e.target.checked)}
                  />
                  Local Protest / Agitation Reported
                </label>
              </div>
            </div>
          </div>

          <div className="card form-section">
            <div className="card-header">
              <div>
                <h2 className="card-title">3. Statutory Lifecycle Milestones</h2>
                <p className="card-subtitle">Optionally log days elapsed on completed or in-progress stages</p>
              </div>
            </div>
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Stage</th>
                    <th>Planned Days</th>
                    <th>Actual Days</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {milestones.map((m, idx) => (
                    <tr key={m.stage_name}>
                      <td style={{ fontWeight: 600 }}>{m.stage_name}</td>
                      <td>
                        <input
                          type="number"
                          min="1"
                          className="input"
                          style={{ width: 90 }}
                          value={m.planned_days}
                          onChange={(e) =>
                            updateMilestoneRow(idx, 'planned_days', e.target.value)
                          }
                        />
                      </td>
                      <td>
                        <input
                          type="number"
                          min="0"
                          className="input"
                          style={{ width: 90 }}
                          value={m.actual_days_taken}
                          onChange={(e) =>
                            updateMilestoneRow(idx, 'actual_days_taken', e.target.value)
                          }
                        />
                      </td>
                      <td>
                        <select
                          className="select"
                          value={m.status}
                          onChange={(e) =>
                            updateMilestoneRow(idx, 'status', e.target.value)
                          }
                        >
                          <option value="Pending">Pending</option>
                          <option value="In-Progress">In-Progress</option>
                          <option value="Completed">Completed</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handlePreview}
              disabled={previewLoading}
            >
              <Sparkles size={16} />
              {previewLoading ? 'Running ML Model...' : 'Preview Delay Risk'}
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving & Predicting...' : 'Submit & Save Assessment'}
              <ArrowRight size={16} />
            </button>
          </div>
        </form>

        <div className="card" style={{ position: 'sticky', top: 24 }}>
          <div className="card-header">
            <div>
              <h2 className="card-title">Live ML Risk Preview</h2>
              <p className="card-subtitle">Preview predicted delay before saving to SQLite</p>
            </div>
          </div>
          {!preview ? (
            <div style={{ color: '#64748b', fontSize: '0.88rem', lineHeight: 1.6 }}>
              Fill in the project and litigation indicators on the left, then click{' '}
              <strong>Preview Delay Risk</strong> to inspect the Random Forest estimate and key risk drivers.
            </div>
          ) : (
            <div>
              <div
                style={{
                  padding: 16,
                  borderRadius: 10,
                  background: preview.alert_triggered ? '#fef2f2' : '#f8fafc',
                  border: `1px solid ${preview.alert_triggered ? '#fecaca' : '#e2e8f0'}`,
                  marginBottom: 16,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.82rem', color: '#475569', fontWeight: 600 }}>
                    Predicted Schedule Delay
                  </span>
                  <RiskBadge level={preview.risk_level} />
                </div>
                <div style={{ fontSize: '2rem', fontWeight: 800, marginTop: 6 }}>
                  {preview.predicted_delay_months} months
                </div>
                <div style={{ fontSize: '0.82rem', color: '#64748b' }}>
                  ~{preview.predicted_delay_days} days · Ensemble band:{' '}
                  {preview.delay_low_months}–{preview.delay_high_months} mo
                  {preview.alert_triggered ? ' · Triggers >6 mo Early Warning Alert' : ''}
                </div>
              </div>

              <h3 style={{ fontSize: '0.88rem', marginBottom: 10 }}>Top Key Risk Drivers</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {preview.key_risk_drivers.map((drv) => (
                  <div
                    key={drv.feature}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: '0.84rem',
                      padding: '8px 10px',
                      background: '#f8fafc',
                      borderRadius: 8,
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600 }}>{drv.label}</div>
                      <div style={{ fontSize: '0.76rem', color: '#64748b' }}>
                        Observed: {drv.value_display}
                      </div>
                    </div>
                    <strong style={{ color: '#dc2626' }}>+{drv.impact_days} d</strong>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
