import csv
import io
import json
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.db import transaction

from core_analytics.models import (
    LandParcel,
    MilestoneTracker,
    Project,
    RiskIndicator,
)
from core_analytics.serializers import DEFAULT_STAGES
from core_analytics.services.predictor import predict_and_log_for_project


CSV_TEMPLATE_HEADERS = [
    'project_name',
    'project_type',
    'state_or_district',
    'corridor_start_location',
    'corridor_end_location',
    'latitude',
    'longitude',
    'end_latitude',
    'end_longitude',
    'corridor_length_km',
    'total_area_hectares',
    'target_completion_date',
    'budget',
    'active_court_cases',
    'protest_reported',
    'environmental_clearance_status',
    'disputed_compensation_ratio',
    'private_land_percentage',
    'total_owners',
    'primary_land_type',
]


def _normalize_project_type(raw_val: str) -> str:
    val = str(raw_val or '').strip().lower()
    if 'rail' in val or 'metro' in val or 'freight' in val:
        return Project.ProjectType.RAIL
    if 'urban' in val or 'city' in val or 'smart' in val or 'housing' in val:
        return Project.ProjectType.URBAN
    if 'industr' in val or 'port' in val or 'sez' in val or 'energy' in val or 'power' in val:
        return Project.ProjectType.INDUSTRIAL
    return Project.ProjectType.HIGHWAY


def _normalize_clearance(raw_val: str) -> str:
    val = str(raw_val or '').strip().lower()
    if val in ('approved', 'granted', 'cleared', 'yes', 'true', '1'):
        return RiskIndicator.ClearanceStatus.APPROVED
    if val in ('rejected', 'denied', 'refused'):
        return RiskIndicator.ClearanceStatus.REJECTED
    return RiskIndicator.ClearanceStatus.PENDING


def _normalize_bool(raw_val) -> bool:
    if isinstance(raw_val, bool):
        return raw_val
    return str(raw_val or '').strip().lower() in ('1', 'true', 'yes', 'y', 'reported')


def _normalize_land_type(raw_val: str) -> str:
    val = str(raw_val or '').strip().lower()
    for choice, _ in LandParcel.LandType.choices:
        if choice.lower() == val:
            return choice
    return LandParcel.LandType.AGRICULTURAL


def _safe_float(val, default: float, min_val: float | None = None, max_val: float | None = None) -> float:
    try:
        num = float(str(val).replace(',', '').strip())
    except (TypeError, ValueError):
        num = default
    if min_val is not None:
        num = max(min_val, num)
    if max_val is not None:
        num = min(max_val, num)
    return num


def _safe_int(val, default: int, min_val: int = 0) -> int:
    try:
        num = int(float(str(val).replace(',', '').strip()))
    except (TypeError, ValueError):
        num = default
    return max(min_val, num)


def _safe_date(val) -> date:
    raw = str(val or '').strip()
    if raw:
        for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%Y/%m/%d'):
            try:
                from datetime import datetime
                return datetime.strptime(raw[:10], fmt).date()
            except ValueError:
                continue
    return date.today() + timedelta(days=365)


def _pick(row: dict, keys: list[str], default=None):
    lower_map = {str(k).strip().lower(): v for k, v in row.items()}
    for key in keys:
        if key.lower() in lower_map and str(lower_map[key.lower()]).strip() != '':
            return lower_map[key.lower()]
    return default


@transaction.atomic
def ingest_normalized_records(records: list[dict]) -> dict:
    """Persist external/CSV project rows into SQLite and run ML delay predictions."""
    created_projects = []
    skipped = []

    for idx, row in enumerate(records, start=1):
        name = _pick(
            row,
            ['project_name', 'name_of_project', 'project', 'title', 'corridor_name'],
        )
        if not name:
            skipped.append({'row': idx, 'reason': 'Missing project_name'})
            continue

        project_type = _normalize_project_type(
            _pick(row, ['project_type', 'sector', 'ministry', 'category'], 'Highway')
        )
        district = str(
            _pick(
                row,
                ['state_or_district', 'district', 'state', 'location', 'state_name'],
                'India - Unspecified',
            )
        ).strip()
        area = _safe_float(
            _pick(row, ['total_area_hectares', 'land_area', 'area_hectares', 'area'], 50.0),
            default=50.0,
            min_val=0.1,
        )
        budget = _safe_float(
            _pick(row, ['budget', 'anticipated_cost', 'original_cost', 'sanctioned_cost'], 250.0),
            default=250.0,
            min_val=0.0,
        )
        target_date = _safe_date(
            _pick(row, ['target_completion_date', 'expected_completion', 'date_of_completion'], None)
        )

        court_cases = _safe_int(
            _pick(row, ['active_court_cases', 'court_cases', 'pending_cases', 'litigation_count'], 0),
            default=0,
        )
        protest = _normalize_bool(
            _pick(row, ['protest_reported', 'protest', 'agitation_flag'], False)
        )
        clearance = _normalize_clearance(
            _pick(
                row,
                ['environmental_clearance_status', 'env_clearance', 'clearance_status'],
                'Pending',
            )
        )
        dispute_ratio = _safe_float(
            _pick(
                row,
                ['disputed_compensation_ratio', 'compensation_dispute_rate', 'dispute_ratio'],
                0.15,
            ),
            default=0.15,
            min_val=0.0,
            max_val=1.0,
        )
        private_pct = _safe_float(
            _pick(row, ['private_land_percentage', 'private_land_pct'], 60.0),
            default=60.0,
            min_val=0.0,
            max_val=100.0,
        )
        total_owners = _safe_int(
            _pick(row, ['total_owners', 'num_owners', 'affected_owners'], max(5, int(area * 0.4))),
            default=max(5, int(area * 0.4)),
            min_val=1,
        )
        primary_land_type = _normalize_land_type(
            _pick(row, ['primary_land_type', 'land_type'], 'Agricultural')
        )
        start_loc = str(
            _pick(row, ['corridor_start_location', 'start_location', 'origin'], '')
        ).strip()[:150]
        end_loc = str(
            _pick(row, ['corridor_end_location', 'end_location', 'destination'], '')
        ).strip()[:150]
        raw_lat = _pick(row, ['latitude', 'lat', 'start_lat'], None)
        raw_lon = _pick(row, ['longitude', 'lon', 'lng', 'start_lon'], None)
        raw_end_lat = _pick(row, ['end_latitude', 'end_lat'], None)
        raw_end_lon = _pick(row, ['end_longitude', 'end_lon', 'end_lng'], None)
        raw_len = _pick(row, ['corridor_length_km', 'length_km'], None)

        lat = _safe_float(raw_lat, 0.0, -90.0, 90.0) if raw_lat is not None else None
        lon = _safe_float(raw_lon, 0.0, -180.0, 180.0) if raw_lon is not None else None
        end_lat = _safe_float(raw_end_lat, 0.0, -90.0, 90.0) if raw_end_lat is not None else None
        end_lon = _safe_float(raw_end_lon, 0.0, -180.0, 180.0) if raw_end_lon is not None else None
        length_km = _safe_float(raw_len, 1.0, 0.1) if raw_len is not None else None

        project = Project.objects.create(
            project_name=str(name).strip()[:255],
            project_type=project_type,
            state_or_district=district[:150],
            corridor_start_location=start_loc,
            corridor_end_location=end_loc,
            latitude=lat,
            longitude=lon,
            end_latitude=end_lat,
            end_longitude=end_lon,
            corridor_length_km=length_km,
            total_area_hectares=area,
            target_completion_date=target_date,
            budget=round(budget, 2),
        )
        RiskIndicator.objects.create(
            project=project,
            active_court_cases=court_cases,
            protest_reported=protest,
            environmental_clearance_status=clearance,
            disputed_compensation_ratio=dispute_ratio,
        )

        priv_area = round(area * (private_pct / 100.0), 2)
        govt_area = round(max(0.0, area - priv_area), 2)
        if priv_area > 0:
            LandParcel.objects.create(
                project=project,
                survey_number=f'IMP-{project.id}-PVT',
                land_type=primary_land_type,
                private_vs_government=LandParcel.OwnershipType.PRIVATE,
                number_of_owners=total_owners,
                area_hectares=priv_area,
            )
        if govt_area > 0:
            LandParcel.objects.create(
                project=project,
                survey_number=f'IMP-{project.id}-GOV',
                land_type=primary_land_type,
                private_vs_government=LandParcel.OwnershipType.GOVERNMENT,
                number_of_owners=1,
                area_hectares=govt_area,
            )

        for stage_name, planned_days in DEFAULT_STAGES:
            MilestoneTracker.objects.create(
                project=project,
                stage_name=stage_name,
                planned_days=planned_days,
                actual_days_taken=0,
                status=MilestoneTracker.Status.PENDING,
            )

        prediction = predict_and_log_for_project(project)
        created_projects.append(
            {
                'id': project.id,
                'project_name': project.project_name,
                'project_type': project.project_type,
                'state_or_district': project.state_or_district,
                'predicted_delay_months': prediction.predicted_delay_months,
                'risk_level': prediction.risk_level,
            }
        )

    return {
        'imported_count': len(created_projects),
        'skipped_count': len(skipped),
        'skipped': skipped,
        'projects': created_projects,
    }


def parse_csv_content(csv_text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(csv_text))
    return [dict(row) for row in reader]


def fetch_datagov_records(api_key: str, resource_id: str, limit: int = 20) -> list[dict]:
    """Fetch live JSON records from Open Government Data (data.gov.in) Resource API."""
    query = urlencode(
        {
            'api-key': api_key.strip(),
            'format': 'json',
            'limit': max(1, min(int(limit), 100)),
        }
    )
    url = f'https://api.data.gov.in/resource/{resource_id.strip()}?{query}'
    req = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'LandGuardAI/1.0'})

    try:
        with urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except HTTPError as exc:
        raise ValueError(f'data.gov.in API returned HTTP {exc.code}: {exc.reason}') from exc
    except URLError as exc:
        raise ValueError(f'Unable to reach data.gov.in API: {exc.reason}') from exc

    records = payload.get('records')
    if not isinstance(records, list):
        raise ValueError(
            payload.get('message')
            or payload.get('error')
            or 'Unexpected response format from data.gov.in API.'
        )
    return records


def fetch_json_feed_records(feed_url: str) -> list[dict]:
    """Fetch records from a custom JSON API endpoint (must return a list or {records/results: [...]})."""
    url = feed_url.strip()
    if not (url.startswith('https://') or url.startswith('http://')):
        raise ValueError('Feed URL must start with http:// or https://')

    req = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'LandGuardAI/1.0'})
    try:
        with urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except HTTPError as exc:
        raise ValueError(f'Feed returned HTTP {exc.code}: {exc.reason}') from exc
    except URLError as exc:
        raise ValueError(f'Unable to reach feed URL: {exc.reason}') from exc

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ('records', 'results', 'data', 'projects', 'items'):
            if isinstance(payload.get(key), list):
                return payload[key]
    raise ValueError('JSON feed must return a list of project objects or a records/results/data array.')
