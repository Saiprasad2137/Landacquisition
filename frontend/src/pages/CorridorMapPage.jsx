import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, MapPin, Navigation } from 'lucide-react';
import { api } from '../api/client';
import { CorridorMap } from '../components/CorridorMap';
import { RiskBadge } from '../components/RiskBadge';

export function CorridorMapPage() {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [typeFilter, setTypeFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getProjects({ project_type: typeFilter })
      .then((data) => {
        setProjects(data);
        if (data.length && !selected) {
          setSelected(data[0]);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [typeFilter]);

  const mappedProjects = projects.filter(
    (p) => p.latitude !== null && p.longitude !== null
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Proposed Corridor Locations Map</h1>
          <p className="page-subtitle">
            Geospatial view of proposed highway, rail, urban, and industrial acquisition alignments with live ML delay risk overlays.
          </p>
        </div>

        <select
          className="select"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
        >
          <option value="All">All Corridor Types</option>
          <option value="Highway">Highway</option>
          <option value="Rail">Rail</option>
          <option value="Urban">Urban</option>
          <option value="Industrial">Industrial</option>
        </select>
      </div>

      {error && <div className="error-box">{error}</div>}

      <div className="split-layout" style={{ marginBottom: 24 }}>
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">National Alignment Map ({mappedProjects.length} corridors)</h2>
              <p className="card-subtitle">Click any corridor marker or line to inspect its start/end coordinates</p>
            </div>
          </div>
          {loading ? (
            <div className="loading-state">Loading corridor coordinates...</div>
          ) : (
            <CorridorMap
              projects={mappedProjects}
              height={460}
              onSelectProject={setSelected}
            />
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <MapPin size={18} color="#2563eb" />
              <h2 className="card-title">Selected Corridor Location</h2>
            </div>
            {selected?.latest_prediction && (
              <RiskBadge level={selected.latest_prediction.risk_level} />
            )}
          </div>

          {!selected ? (
            <div style={{ color: '#64748b', fontSize: '0.88rem' }}>
              Select a corridor on the map or in the directory below.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div>
                <div style={{ fontWeight: 700, fontSize: '1.05rem' }}>{selected.project_name}</div>
                <div style={{ fontSize: '0.84rem', color: '#64748b' }}>
                  {selected.state_or_district} · {selected.project_type}
                </div>
              </div>

              <div
                style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 8,
                  padding: 12,
                  fontSize: '0.84rem',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 8,
                }}
              >
                <div>
                  <strong>Start Point:</strong>{' '}
                  {selected.corridor_start_location || 'Unspecified'}
                  {selected.latitude !== null && (
                    <div style={{ color: '#64748b', fontSize: '0.78rem' }}>
                      Lat {selected.latitude}, Lon {selected.longitude}
                    </div>
                  )}
                </div>
                <div>
                  <strong>End Point:</strong>{' '}
                  {selected.corridor_end_location || 'Unspecified'}
                  {selected.end_latitude !== null && (
                    <div style={{ color: '#64748b', fontSize: '0.78rem' }}>
                      Lat {selected.end_latitude}, Lon {selected.end_longitude}
                    </div>
                  )}
                </div>
                <div>
                  <strong>Proposed Length:</strong>{' '}
                  {selected.corridor_length_km ? `${selected.corridor_length_km} km` : '—'} ·{' '}
                  <strong>Area:</strong> {selected.total_area_hectares} ha
                </div>
                <div>
                  <strong>Predicted Delay:</strong>{' '}
                  {selected.latest_prediction
                    ? `${selected.latest_prediction.predicted_delay_months} months`
                    : '—'}
                </div>
              </div>

              <div style={{ display: 'flex', gap: 10 }}>
                <Link
                  to={`/projects/${selected.id}`}
                  className="btn btn-primary"
                  style={{ flex: 1, justifyContent: 'center' }}
                >
                  Open Full Project Dossier
                </Link>
                {selected.latitude !== null && selected.longitude !== null && (
                  <a
                    href={`https://www.openstreetmap.org/?mlat=${selected.latitude}&mlon=${selected.longitude}#map=12/${selected.latitude}/${selected.longitude}`}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-secondary"
                  >
                    <ExternalLink size={14} /> OSM
                  </a>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Proposed Corridor Alignment Directory</h2>
            <p className="card-subtitle">Start/end locations, coordinates, and delay status</p>
          </div>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Project</th>
                <th>District / State</th>
                <th>Start → End Alignment</th>
                <th>Coordinates</th>
                <th>Length</th>
                <th>Predicted Delay</th>
                <th>Inspect</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p) => (
                <tr key={p.id} onClick={() => setSelected(p)} style={{ cursor: 'pointer' }}>
                  <td style={{ fontWeight: 600 }}>{p.project_name}</td>
                  <td>{p.state_or_district}</td>
                  <td>
                    {p.corridor_start_location || '—'} → {p.corridor_end_location || '—'}
                  </td>
                  <td style={{ fontSize: '0.8rem', color: '#475569' }}>
                    {p.latitude !== null && p.longitude !== null
                      ? `${p.latitude}, ${p.longitude}`
                      : 'Not mapped'}
                  </td>
                  <td>{p.corridor_length_km ? `${p.corridor_length_km} km` : '—'}</td>
                  <td>
                    {p.latest_prediction ? (
                      <RiskBadge level={p.latest_prediction.risk_level} />
                    ) : (
                      '—'
                    )}
                  </td>
                  <td>
                    <Link
                      to={`/projects/${p.id}`}
                      className="btn btn-secondary"
                      style={{ padding: '4px 10px', fontSize: '0.78rem' }}
                    >
                      <Navigation size={13} /> View
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
