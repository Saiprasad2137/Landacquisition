import React, { useEffect, useState } from 'react';
import { Bar, Doughnut } from 'react-chartjs-2';
import { SlidersHorizontal } from 'lucide-react';
import { api } from '../api/client';
import { RiskBadge } from '../components/RiskBadge';

export function SimulatorModelPage() {
  const [params, setParams] = useState({
    project_type: 'Highway',
    land_area: 150,
    private_land_percentage: 70,
    court_cases: 6,
    compensation_dispute_rate: 0.25,
    environmental_clearance_delayed: true,
    protest_reported: false,
    num_owners: 85,
    avg_stage_overrun_ratio: 1.2,
  });
  const [prediction, setPrediction] = useState(null);
  const [modelInfo, setModelInfo] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.getModelInfo().then(setModelInfo).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      api
        .predictPreview(params)
        .then(setPrediction)
        .catch((e) => setError(e.message));
    }, 150);
    return () => clearTimeout(timer);
  }, [params]);

  const featureImpChart = modelInfo
    ? {
        labels: modelInfo.feature_importances.map((f) => f.label),
        datasets: [
          {
            label: 'Feature Importance',
            data: modelInfo.feature_importances.map((f) =>
              Number((f.importance * 100).toFixed(1))
            ),
            backgroundColor: '#2563eb',
            borderRadius: 6,
          },
        ],
      }
    : null;

  const probChart = prediction
    ? {
        labels: ['Low', 'Medium', 'High'],
        datasets: [
          {
            data: [
              Math.round((prediction.severity_probabilities.Low || 0) * 100),
              Math.round((prediction.severity_probabilities.Medium || 0) * 100),
              Math.round((prediction.severity_probabilities.High || 0) * 100),
            ],
            backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
          },
        ],
      }
    : null;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">What-If Simulator &amp; ML Model Diagnostics</h1>
          <p className="page-subtitle">
            Test mitigation scenarios in real time against the offline-trained scikit-learn Random Forest bundle.
          </p>
        </div>
      </div>

      {error && <div className="error-box">{error}</div>}

      <div className="split-layout" style={{ marginBottom: 24 }}>
        <div className="card">
          <div className="card-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <SlidersHorizontal size={18} color="#2563eb" />
              <h2 className="card-title">Scenario Parameters</h2>
            </div>
          </div>
          <div className="form-grid">
            <div className="form-field">
              <label>Project Type</label>
              <select
                className="select"
                value={params.project_type}
                onChange={(e) =>
                  setParams((p) => ({ ...p, project_type: e.target.value }))
                }
              >
                <option value="Highway">Highway</option>
                <option value="Rail">Rail</option>
                <option value="Urban">Urban</option>
                <option value="Industrial">Industrial</option>
              </select>
            </div>
            <div className="form-field">
              <label>Land Area: {params.land_area} ha</label>
              <input
                type="range"
                min="10"
                max="500"
                step="5"
                value={params.land_area}
                onChange={(e) =>
                  setParams((p) => ({ ...p, land_area: Number(e.target.value) }))
                }
              />
            </div>
            <div className="form-field">
              <label>Private Land Share: {params.private_land_percentage}%</label>
              <input
                type="range"
                min="0"
                max="100"
                step="1"
                value={params.private_land_percentage}
                onChange={(e) =>
                  setParams((p) => ({
                    ...p,
                    private_land_percentage: Number(e.target.value),
                  }))
                }
              />
            </div>
            <div className="form-field">
              <label>Active Court Cases: {params.court_cases}</label>
              <input
                type="range"
                min="0"
                max="30"
                step="1"
                value={params.court_cases}
                onChange={(e) =>
                  setParams((p) => ({ ...p, court_cases: Number(e.target.value) }))
                }
              />
            </div>
            <div className="form-field">
              <label>
                Compensation Dispute Rate:{' '}
                {Math.round(params.compensation_dispute_rate * 100)}%
              </label>
              <input
                type="range"
                min="0"
                max="1"
                step="0.02"
                value={params.compensation_dispute_rate}
                onChange={(e) =>
                  setParams((p) => ({
                    ...p,
                    compensation_dispute_rate: Number(e.target.value),
                  }))
                }
              />
            </div>
            <div className="form-field">
              <label>Affected Landowners: {params.num_owners}</label>
              <input
                type="range"
                min="5"
                max="400"
                step="5"
                value={params.num_owners}
                onChange={(e) =>
                  setParams((p) => ({ ...p, num_owners: Number(e.target.value) }))
                }
              />
            </div>
            <div className="form-field">
              <label>Stage Overrun Ratio: {params.avg_stage_overrun_ratio}x</label>
              <input
                type="range"
                min="0.8"
                max="2.2"
                step="0.05"
                value={params.avg_stage_overrun_ratio}
                onChange={(e) =>
                  setParams((p) => ({
                    ...p,
                    avg_stage_overrun_ratio: Number(e.target.value),
                  }))
                }
              />
            </div>
            <div className="form-field" style={{ gap: 10 }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <input
                  type="checkbox"
                  checked={params.environmental_clearance_delayed}
                  onChange={(e) =>
                    setParams((p) => ({
                      ...p,
                      environmental_clearance_delayed: e.target.checked,
                    }))
                  }
                />
                Env. Clearance Delayed / Pending
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <input
                  type="checkbox"
                  checked={params.protest_reported}
                  onChange={(e) =>
                    setParams((p) => ({ ...p, protest_reported: e.target.checked }))
                  }
                />
                Local Protest Reported
              </label>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Simulated ML Outcome</h2>
            {prediction && <RiskBadge level={prediction.risk_level} />}
          </div>
          {prediction ? (
            <div>
              <div style={{ fontSize: '2.2rem', fontWeight: 800 }}>
                {prediction.predicted_delay_months} months
              </div>
              <div style={{ color: '#64748b', fontSize: '0.85rem', marginBottom: 16 }}>
                {prediction.predicted_delay_days} predicted delay days
              </div>
              {probChart && (
                <div style={{ height: 190, marginBottom: 16 }}>
                  <Doughnut
                    data={probChart}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: { legend: { position: 'bottom' } },
                    }}
                  />
                </div>
              )}
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {prediction.key_risk_drivers.slice(0, 3).map((d) => (
                  <div
                    key={d.feature}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: '0.83rem',
                      padding: '6px 10px',
                      background: '#f8fafc',
                      borderRadius: 6,
                    }}
                  >
                    <span>{d.label}</span>
                    <strong style={{ color: '#dc2626' }}>+{d.impact_days} d</strong>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="loading-state">Running inference...</div>
          )}
        </div>
      </div>

      {modelInfo && (
        <div className="charts-grid">
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">Global Feature Importances</h2>
                <p className="card-subtitle">Random Forest regression weights (%)</p>
              </div>
            </div>
            <div className="chart-box">
              <Bar
                data={featureImpChart}
                options={{
                  indexAxis: 'y',
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: { x: { beginAtZero: true } },
                }}
              />
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">Offline Model Benchmark Metrics</h2>
                <p className="card-subtitle">{modelInfo.model_type}</p>
              </div>
            </div>
            <table>
              <tbody>
                <tr>
                  <td>Training / Test Dataset</td>
                  <td>
                    <strong>{modelInfo.metrics.dataset_rows} rows</strong> (
                    {modelInfo.metrics.train_rows} train / {modelInfo.metrics.test_rows} test)
                  </td>
                </tr>
                <tr>
                  <td>Regression R² Score</td>
                  <td>
                    <strong>{modelInfo.metrics.r2_score}</strong>
                  </td>
                </tr>
                <tr>
                  <td>Mean Absolute Error (MAE)</td>
                  <td>
                    <strong>{modelInfo.metrics.mae_days} days</strong>
                  </td>
                </tr>
                <tr>
                  <td>Root Mean Squared Error (RMSE)</td>
                  <td>
                    <strong>{modelInfo.metrics.rmse_days} days</strong>
                  </td>
                </tr>
                <tr>
                  <td>Severity Classification Accuracy</td>
                  <td>
                    <strong>
                      {Math.round(modelInfo.metrics.severity_accuracy * 100)}%
                    </strong>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
