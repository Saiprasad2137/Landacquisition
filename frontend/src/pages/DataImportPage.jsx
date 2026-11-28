import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  Database,
  Download,
  ExternalLink,
  FileSpreadsheet,
  Globe,
  RefreshCw,
  UploadCloud,
} from 'lucide-react';
import { api } from '../api/client';
import { RiskBadge } from '../components/RiskBadge';

const DATA_SOURCES = [
  {
    name: 'Open Government Data (data.gov.in)',
    access: 'Open REST API (Free API Key)',
    url: 'https://www.data.gov.in',
    details:
      'Provides MoRTH highway, road, and ministry project datasets as JSON/CSV via https://api.data.gov.in/resource/{resource_id}.',
  },
  {
    name: 'MoSPI IPMD / PAIMANA Portal',
    access: 'Public Flash Reports & Sector Tables',
    url: 'https://paimana-proj.mospi.gov.in/ReportPage',
    details:
      'Tracks 1,800+ central sector infrastructure projects (>= ₹150 Cr) including time/cost overruns and land acquisition bottlenecks.',
  },
  {
    name: 'BhoomiRashi Portal (MoRTH)',
    access: 'Official Portal / Gazette Disclosures',
    url: 'https://bhoomirashi.gov.in',
    details:
      'Tracks National Highways Act 3a/3A/3D land acquisition notifications, district land areas, and PFMS compensation.',
  },
  {
    name: 'PARIVESH (MoEFCC)',
    access: 'Portal Tracking / Clearance Records',
    url: 'https://parivesh.nic.in',
    details:
      'Tracks Environmental, Forest, Wildlife, and CRZ clearance statuses for infrastructure corridors.',
  },
  {
    name: 'eCourts / National Judicial Data Grid (NJDG)',
    access: 'Public Portal / Departmental APIs',
    url: 'https://njdg.ecourts.gov.in',
    details:
      'Provides district/high court civil case pendency and aging statistics relevant to land litigation delays.',
  },
];

export function DataImportPage() {
  const [activeTab, setActiveTab] = useState('datagov');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  // data.gov.in state
  const [apiKey, setApiKey] = useState('');
  const [resourceId, setResourceId] = useState('');
  const [limit, setLimit] = useState(15);
  const [nameCol, setNameCol] = useState('');
  const [districtCol, setDistrictCol] = useState('');
  const [areaCol, setAreaCol] = useState('');

  // CSV state
  const [csvFile, setCsvFile] = useState(null);
  const [csvText, setCsvText] = useState('');

  // Custom JSON Feed state
  const [feedUrl, setFeedUrl] = useState('');

  const handleDataGovSync = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setResult(null);
    try {
      const fieldMap = {};
      if (nameCol.trim()) fieldMap.project_name = nameCol.trim();
      if (districtCol.trim()) fieldMap.state_or_district = districtCol.trim();
      if (areaCol.trim()) fieldMap.total_area_hectares = areaCol.trim();

      const res = await api.ingestDataGov({
        api_key: apiKey,
        resource_id: resourceId,
        limit: Number(limit),
        field_map: fieldMap,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCsvSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setResult(null);
    try {
      const res = csvFile
        ? await api.ingestCsvFile(csvFile)
        : await api.ingestCsvText(csvText);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleFeedSync = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setResult(null);
    try {
      const res = await api.ingestJsonFeed(feedUrl);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Live Data &amp; Portal Sync</h1>
          <p className="page-subtitle">
            Connect Open Government Data (data.gov.in), upload portal CSV exports, or sync live JSON feeds into SQLite and run ML delay forecasts automatically.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => api.downloadCsvTemplate().catch((err) => setError(err.message))}
        >
          <Download size={16} /> Download CSV Template
        </button>
      </div>

      {error && <div className="error-box">{error}</div>}

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="auth-tabs" style={{ maxWidth: 640, gridTemplateColumns: '1fr 1fr 1fr' }}>
          <button
            type="button"
            className={`auth-tab ${activeTab === 'datagov' ? 'active' : ''}`}
            onClick={() => setActiveTab('datagov')}
          >
            <Database size={15} /> data.gov.in API
          </button>
          <button
            type="button"
            className={`auth-tab ${activeTab === 'csv' ? 'active' : ''}`}
            onClick={() => setActiveTab('csv')}
          >
            <FileSpreadsheet size={15} /> CSV Upload / Paste
          </button>
          <button
            type="button"
            className={`auth-tab ${activeTab === 'feed' ? 'active' : ''}`}
            onClick={() => setActiveTab('feed')}
          >
            <Globe size={15} /> Live JSON Feed
          </button>
        </div>

        {activeTab === 'datagov' && (
          <form onSubmit={handleDataGovSync}>
            <div className="form-grid">
              <div className="form-field">
                <label>data.gov.in API Key</label>
                <input
                  required
                  className="input"
                  placeholder="Enter your OGD API key"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Dataset Resource ID</label>
                <input
                  required
                  className="input"
                  placeholder="e.g., 9ef84268-d588-465a-a308-a864a43d0070"
                  value={resourceId}
                  onChange={(e) => setResourceId(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Record Limit (1–100)</label>
                <input
                  type="number"
                  min="1"
                  max="100"
                  className="input"
                  value={limit}
                  onChange={(e) => setLimit(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Source Column for Project Name (optional)</label>
                <input
                  className="input"
                  placeholder="e.g., work_name or name_of_project"
                  value={nameCol}
                  onChange={(e) => setNameCol(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Source Column for State / District (optional)</label>
                <input
                  className="input"
                  placeholder="e.g., state_name or district"
                  value={districtCol}
                  onChange={(e) => setDistrictCol(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label>Source Column for Area in Hectares (optional)</label>
                <input
                  className="input"
                  placeholder="e.g., area_ha"
                  value={areaCol}
                  onChange={(e) => setAreaCol(e.target.value)}
                />
              </div>
            </div>
            <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <RefreshCw size={15} /> {busy ? 'Syncing & Predicting...' : 'Fetch & Ingest Live Records'}
              </button>
            </div>
          </form>
        )}

        {activeTab === 'csv' && (
          <form onSubmit={handleCsvSubmit}>
            <div className="form-field" style={{ marginBottom: 14 }}>
              <label>Upload CSV File (exported from MoSPI PAIMANA, BhoomiRashi, or Excel)</label>
              <input
                type="file"
                accept=".csv,text/csv"
                className="input"
                onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
              />
            </div>
            <div className="form-field">
              <label>Or Paste CSV Rows Directly</label>
              <textarea
                rows={6}
                className="input"
                placeholder="project_name,project_type,state_or_district,total_area_hectares,target_completion_date,budget,active_court_cases,protest_reported,environmental_clearance_status,disputed_compensation_ratio,private_land_percentage,total_owners,primary_land_type"
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
              />
            </div>
            <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={busy || (!csvFile && !csvText.trim())}
              >
                <UploadCloud size={15} /> {busy ? 'Importing & Predicting...' : 'Import CSV & Run ML'}
              </button>
            </div>
          </form>
        )}

        {activeTab === 'feed' && (
          <form onSubmit={handleFeedSync}>
            <div className="form-field">
              <label>External JSON Endpoint URL</label>
              <input
                required
                type="url"
                className="input"
                placeholder="https://example.org/api/infrastructure-projects.json"
                value={feedUrl}
                onChange={(e) => setFeedUrl(e.target.value)}
              />
            </div>
            <p style={{ fontSize: '0.82rem', color: '#64748b', marginTop: 8 }}>
              Expects a JSON array of project objects or an object containing a <code>records</code>, <code>results</code>, or <code>data</code> array.
            </p>
            <div style={{ marginTop: 14, display: 'flex', justifyContent: 'flex-end' }}>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <RefreshCw size={15} /> {busy ? 'Syncing Feed...' : 'Sync JSON Feed'}
              </button>
            </div>
          </form>
        )}
      </div>

      {result && (
        <div className="card" style={{ marginBottom: 24, borderColor: '#a7f3d0' }}>
          <div className="card-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#047857' }}>
              <CheckCircle2 size={20} />
              <h2 className="card-title">
                Ingested {result.imported_count} project{result.imported_count === 1 ? '' : 's'} &amp; generated ML predictions
              </h2>
            </div>
            {result.skipped_count > 0 && (
              <span className="badge badge-medium">{result.skipped_count} skipped</span>
            )}
          </div>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Project</th>
                  <th>Type</th>
                  <th>District / State</th>
                  <th>Predicted Delay</th>
                  <th>Risk</th>
                </tr>
              </thead>
              <tbody>
                {(result.projects || []).map((p) => (
                  <tr key={p.id}>
                    <td>
                      <Link to={`/projects/${p.id}`} style={{ color: '#1d4ed8', fontWeight: 600 }}>
                        {p.project_name}
                      </Link>
                    </td>
                    <td>{p.project_type}</td>
                    <td>{p.state_or_district}</td>
                    <td>
                      <strong>{p.predicted_delay_months} mo</strong>
                    </td>
                    <td>
                      <RiskBadge level={p.risk_level} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Official Real-Time &amp; Open Data Sources</h2>
            <p className="card-subtitle">
              Where to pull authentic land acquisition, infrastructure, clearance, and litigation data
            </p>
          </div>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Portal / Source</th>
                <th>Access Mode</th>
                <th>What It Provides</th>
                <th>Link</th>
              </tr>
            </thead>
            <tbody>
              {DATA_SOURCES.map((src) => (
                <tr key={src.name}>
                  <td style={{ fontWeight: 700 }}>{src.name}</td>
                  <td>
                    <span className="badge badge-neutral">{src.access}</span>
                  </td>
                  <td style={{ color: '#475569' }}>{src.details}</td>
                  <td>
                    <a
                      href={src.url}
                      target="_blank"
                      rel="noreferrer"
                      className="btn btn-secondary"
                      style={{ padding: '5px 10px', fontSize: '0.78rem' }}
                    >
                      Open <ExternalLink size={13} />
                    </a>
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
