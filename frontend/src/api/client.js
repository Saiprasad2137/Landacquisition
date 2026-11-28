const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';
const TOKEN_KEY = 'landguard_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token && !options.skipAuth) {
    headers.Authorization = `Token ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && !options.skipAuth) {
    setStoredToken(null);
    window.dispatchEvent(new Event('landguard:unauthorized'));
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errData = await response.json();
      if (errData.detail) {
        message = errData.detail;
      } else if (typeof errData === 'object') {
        const firstVal = Object.values(errData)[0];
        message = Array.isArray(firstVal) ? firstVal[0] : JSON.stringify(errData);
      }
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}

export const api = {
  getLandingStats: () => request('/landing-stats/', { skipAuth: true }),
  login: (payload) =>
    request('/auth/login/', {
      method: 'POST',
      body: JSON.stringify(payload),
      skipAuth: true,
    }),
  register: (payload) =>
    request('/auth/register/', {
      method: 'POST',
      body: JSON.stringify(payload),
      skipAuth: true,
    }),
  logout: () => request('/auth/logout/', { method: 'POST', body: '{}' }),
  getMe: () => request('/auth/me/'),
  getDashboard: () => request('/dashboard/'),
  getProjects: (params = {}) => {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.project_type && params.project_type !== 'All') {
      query.set('project_type', params.project_type);
    }
    if (params.risk_level && params.risk_level !== 'All') {
      query.set('risk_level', params.risk_level);
    }
    const qs = query.toString();
    return request(`/projects/${qs ? `?${qs}` : ''}`);
  },
  getProjectDetail: (id) => request(`/projects/${id}/`),
  createProject: (payload) =>
    request('/projects/', { method: 'POST', body: JSON.stringify(payload) }),
  deleteProject: (id) =>
    request(`/projects/${id}/`, { method: 'DELETE' }),
  rerunPrediction: (id) =>
    request(`/projects/${id}/predict/`, { method: 'POST', body: '{}' }),
  updateRisk: (projectId, payload) =>
    request(`/projects/${projectId}/risk/`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  updateMilestone: (milestoneId, payload) =>
    request(`/milestones/${milestoneId}/`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  addParcel: (projectId, payload) =>
    request(`/projects/${projectId}/parcels/`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteParcel: (parcelId) =>
    request(`/parcels/${parcelId}/`, { method: 'DELETE' }),
  predictPreview: (payload) =>
    request('/predict-preview/', { method: 'POST', body: JSON.stringify(payload) }),
  getModelInfo: () => request('/model-info/'),
  ingestCsvText: (csv_text) =>
    request('/ingest/csv/', { method: 'POST', body: JSON.stringify({ csv_text }) }),
  ingestCsvFile: async (file) => {
    const token = getStoredToken();
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(`${API_BASE}/ingest/csv/`, {
      method: 'POST',
      headers: token ? { Authorization: `Token ${token}` } : {},
      body: formData,
    });
    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.detail || `Upload failed (${response.status})`);
    }
    return response.json();
  },
  ingestDataGov: (payload) =>
    request('/ingest/datagov/', { method: 'POST', body: JSON.stringify(payload) }),
  ingestJsonFeed: (feed_url) =>
    request('/ingest/feed/', { method: 'POST', body: JSON.stringify({ feed_url }) }),
  downloadCsvTemplate: async () => {
    const token = getStoredToken();
    const response = await fetch(`${API_BASE}/ingest/template/`, {
      headers: token ? { Authorization: `Token ${token}` } : {},
    });
    if (!response.ok) throw new Error('Unable to download CSV template.');
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'landguard_import_template.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  exportExecutiveCsv: async () => {
    const token = getStoredToken();
    const response = await fetch(`${API_BASE}/reports/export-csv/`, {
      headers: token ? { Authorization: `Token ${token}` } : {},
    });
    if (!response.ok) throw new Error('Unable to export executive CSV report.');
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'landguard_executive_report.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
