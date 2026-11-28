# LandGuard AI — Predictive Analytics System for Early Detection of Land Acquisition Delays

Full-stack predictive analytics platform built with **Django + Django REST Framework** (backend), **SQLite** (database), **scikit-learn / pandas / joblib** (ML inference), and **React + Vite + Chart.js + Leaflet** (frontend).

## Key Capabilities

- **Public Landing Page & Token Authentication**: Overview portal (`/`) with live database/ML stats, Sign In & Registration (`/login`), and pre-seeded demo officer credentials (`officer` / `LandGuard@2026`).
- **Predictive ML Engine**: Offline-trained `RandomForestRegressor` + `RandomForestClassifier` (`R² = 0.9093`, `MAE = 13.61 days`) generating delay forecasts (months/days), 15th–85th percentile ensemble intervals, counterfactual risk drivers, and recommended mitigations.
- **Early Warning System & Executive Exports**: Flags corridors exceeding 6.0 months predicted delay, exports executive CSV reports (`/api/reports/export-csv/`), and supports printable PDF project dossiers.
- **Proposed Corridor Maps & Geocoding**: Interactive OpenStreetMap (Leaflet) alignment maps plotting risk-colored Start → End corridor polylines, city lookup via Nominatim, and clickable map pins.
- **Live Data & Portal Sync**: Ingests external records from `data.gov.in` Resource APIs, CSV uploads/templates, and live JSON feeds straight into SQLite with instant ML forecasting.
- **SRS Project Reports**: Academic Software Requirement Specifications reports in `docs/LandGuard_AI_Project_Report.docx` and `docs/LandGuard_AI_Project_Report.pdf`.

## Project Structure

```text
Landacquisition/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── db.sqlite3
│   ├── land_delay_system/
│   │   ├── settings.py
│   │   └── urls.py
│   ├── ml_engine/
│   │   ├── generate_dataset.py
│   │   ├── dataset.csv
│   │   ├── train_model.py
│   │   ├── delay_predictor.pkl
│   │   └── model_metadata.json
│   └── core_analytics/
│       ├── models.py
│       ├── serializers.py
│       ├── views.py
│       ├── urls.py
│       ├── admin.py
│       ├── tests.py
│       ├── services/
│       │   ├── predictor.py
│       │   └── ingestion.py
│       └── management/commands/
│           └── seed_data.py
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── api/client.js
│       ├── context/
│       │   ├── AuthContext.jsx
│       │   └── ToastContext.jsx
│       ├── components/
│       │   ├── ConfirmModal.jsx
│       │   ├── CorridorMap.jsx
│       │   ├── EarlyWarningBanner.jsx
│       │   └── RiskBadge.jsx
│       └── pages/
│           ├── LandingPage.jsx
│           ├── LoginPage.jsx
│           ├── DashboardPage.jsx
│           ├── AssessProjectPage.jsx
│           ├── ProjectDetailPage.jsx
│           ├── CorridorMapPage.jsx
│           ├── SimulatorModelPage.jsx
│           └── DataImportPage.jsx
└── docs/
    ├── build_reports.py
    ├── LandGuard_AI_Project_Report.docx
    └── LandGuard_AI_Project_Report.pdf
```

## Running Locally (No Virtual Environment)

### 1. Backend (Django + SQLite + scikit-learn)

```powershell
cd backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver 8000
```

### 2. Frontend (React + Vite)

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser and sign in with demo credentials `officer` / `LandGuard@2026`.
