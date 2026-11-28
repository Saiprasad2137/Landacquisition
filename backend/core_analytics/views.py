import csv
import io
import json
from collections import defaultdict
from pathlib import Path
from django.conf import settings
from django.contrib.auth import authenticate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core_analytics.models import (
    DelayPrediction,
    LandParcel,
    MilestoneTracker,
    Project,
    RiskIndicator,
)
from core_analytics.serializers import (
    DelayPredictionSerializer,
    LandParcelSerializer,
    MilestoneTrackerSerializer,
    PredictPreviewSerializer,
    ProjectAssessmentCreateSerializer,
    ProjectDetailSerializer,
    ProjectListSerializer,
    RegisterSerializer,
    RiskIndicatorSerializer,
    UserSerializer,
)
from core_analytics.services.ingestion import (
    CSV_TEMPLATE_HEADERS,
    fetch_datagov_records,
    fetch_json_feed_records,
    ingest_normalized_records,
    parse_csv_content,
)
from core_analytics.services.predictor import (
    predict_and_log_for_project,
    predict_delay,
)


class DashboardAPIView(APIView):
    """Aggregate KPIs, early warning alerts, bottleneck stages, and breakdown charts."""

    def get(self, request):
        projects = list(
            Project.objects.prefetch_related(
                'parcels', 'milestones', 'risk_indicators', 'predictions'
            ).all()
        )
        threshold = float(getattr(settings, 'EARLY_WARNING_THRESHOLD_MONTHS', 6.0))

        total_projects = len(projects)
        high_risk_count = 0
        medium_risk_count = 0
        low_risk_count = 0
        delay_values = []
        early_warnings = []

        by_type = {
            pt: {
                'project_type': pt,
                'total': 0,
                'High': 0,
                'Medium': 0,
                'Low': 0,
                'avg_delay_months': 0.0,
                '_delays': [],
            }
            for pt, _ in Project.ProjectType.choices
        }
        by_district = defaultdict(
            lambda: {'state_or_district': '', 'total': 0, 'high_risk': 0, '_delays': []}
        )

        for proj in projects:
            pred = proj.latest_prediction
            risk = proj.latest_risk_indicator
            pt_bucket = by_type.setdefault(
                proj.project_type,
                {
                    'project_type': proj.project_type,
                    'total': 0,
                    'High': 0,
                    'Medium': 0,
                    'Low': 0,
                    'avg_delay_months': 0.0,
                    '_delays': [],
                },
            )
            pt_bucket['total'] += 1

            dist_bucket = by_district[proj.state_or_district]
            dist_bucket['state_or_district'] = proj.state_or_district
            dist_bucket['total'] += 1

            if pred:
                delay_values.append(pred.predicted_delay_months)
                pt_bucket['_delays'].append(pred.predicted_delay_months)
                dist_bucket['_delays'].append(pred.predicted_delay_months)
                pt_bucket[pred.risk_level] = pt_bucket.get(pred.risk_level, 0) + 1

                if pred.risk_level == DelayPrediction.RiskLevel.HIGH:
                    high_risk_count += 1
                    dist_bucket['high_risk'] += 1
                elif pred.risk_level == DelayPrediction.RiskLevel.MEDIUM:
                    medium_risk_count += 1
                else:
                    low_risk_count += 1

                if pred.predicted_delay_months > threshold:
                    top_driver = (
                        pred.key_risk_drivers[0]['label']
                        if pred.key_risk_drivers
                        else 'Cumulative Acquisition Complexity'
                    )
                    early_warnings.append(
                        {
                            'project_id': proj.id,
                            'project_name': proj.project_name,
                            'project_type': proj.project_type,
                            'state_or_district': proj.state_or_district,
                            'predicted_delay_months': pred.predicted_delay_months,
                            'risk_level': pred.risk_level,
                            'top_driver': top_driver,
                            'active_court_cases': risk.active_court_cases if risk else 0,
                            'environmental_clearance_status': (
                                risk.environmental_clearance_status if risk else 'Pending'
                            ),
                        }
                    )

        early_warnings.sort(key=lambda item: item['predicted_delay_months'], reverse=True)

        risk_by_project_type = []
        for item in by_type.values():
            delays = item.pop('_delays')
            item['avg_delay_months'] = (
                round(sum(delays) / len(delays), 2) if delays else 0.0
            )
            risk_by_project_type.append(item)

        risk_by_district = []
        for item in by_district.values():
            delays = item.pop('_delays')
            item['avg_delay_months'] = (
                round(sum(delays) / len(delays), 2) if delays else 0.0
            )
            risk_by_district.append(item)
        risk_by_district.sort(key=lambda x: x['avg_delay_months'], reverse=True)

        # Stage bottleneck metrics across the 5 lifecycle stages
        stage_stats = []
        for stage_name, _ in MilestoneTracker.StageName.choices:
            milestones = list(MilestoneTracker.objects.filter(stage_name=stage_name))
            tracked = [m for m in milestones if m.actual_days_taken > 0]
            if tracked:
                avg_planned = sum(m.planned_days for m in tracked) / len(tracked)
                avg_actual = sum(m.actual_days_taken for m in tracked) / len(tracked)
                overrun_days = avg_actual - avg_planned
                overrun_pct = (overrun_days / avg_planned * 100.0) if avg_planned > 0 else 0.0
                delayed_count = sum(1 for m in tracked if m.actual_days_taken > m.planned_days)
            else:
                avg_planned = (
                    sum(m.planned_days for m in milestones) / len(milestones)
                    if milestones
                    else 0.0
                )
                avg_actual = 0.0
                overrun_days = 0.0
                overrun_pct = 0.0
                delayed_count = 0

            stage_stats.append(
                {
                    'stage_name': stage_name,
                    'avg_planned_days': round(avg_planned, 1),
                    'avg_actual_days': round(avg_actual, 1),
                    'avg_overrun_days': round(overrun_days, 1),
                    'overrun_pct': round(overrun_pct, 1),
                    'delayed_projects_count': delayed_count,
                }
            )

        avg_predicted_delay = (
            round(sum(delay_values) / len(delay_values), 2) if delay_values else 0.0
        )

        recent_preds = (
            DelayPrediction.objects.select_related('project')
            .order_by('-created_at')[:6]
        )
        recent_predictions_payload = [
            {
                'id': p.id,
                'project_id': p.project_id,
                'project_name': p.project.project_name,
                'project_type': p.project.project_type,
                'predicted_delay_months': p.predicted_delay_months,
                'risk_level': p.risk_level,
                'created_at': p.created_at,
            }
            for p in recent_preds
        ]

        return Response(
            {
                'summary': {
                    'total_projects': total_projects,
                    'high_risk_projects': high_risk_count,
                    'medium_risk_projects': medium_risk_count,
                    'low_risk_projects': low_risk_count,
                    'avg_predicted_delay_months': avg_predicted_delay,
                    'early_warning_count': len(early_warnings),
                    'early_warning_threshold_months': threshold,
                },
                'early_warning_projects': early_warnings,
                'bottleneck_stages': stage_stats,
                'risk_by_project_type': risk_by_project_type,
                'risk_by_district': risk_by_district,
                'recent_predictions': recent_predictions_payload,
            }
        )


class ProjectListCreateAPIView(APIView):
    """List tracked projects or submit a new project + risk assessment."""

    def get(self, request):
        queryset = Project.objects.prefetch_related(
            'parcels', 'milestones', 'risk_indicators', 'predictions'
        ).all()

        project_type = request.query_params.get('project_type')
        if project_type and project_type != 'All':
            queryset = queryset.filter(project_type=project_type)

        search = request.query_params.get('search', '').strip().lower()
        risk_filter = request.query_params.get('risk_level')

        projects = list(queryset)
        if search:
            projects = [
                p
                for p in projects
                if search in p.project_name.lower()
                or search in p.state_or_district.lower()
            ]

        if risk_filter and risk_filter != 'All':
            projects = [
                p
                for p in projects
                if p.latest_prediction and p.latest_prediction.risk_level == risk_filter
            ]

        serializer = ProjectListSerializer(projects, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ProjectAssessmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        detail = ProjectDetailSerializer(project)
        return Response(detail.data, status=status.HTTP_201_CREATED)


class ProjectDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Project.objects.prefetch_related(
        'parcels', 'milestones', 'risk_indicators', 'predictions'
    ).all()
    serializer_class = ProjectDetailSerializer


class ProjectPredictAPIView(APIView):
    """Re-run ML prediction for a project and log a fresh DelayPrediction."""

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        prediction = predict_and_log_for_project(project)
        return Response(
            {
                'prediction': DelayPredictionSerializer(prediction).data,
                'project': ProjectDetailSerializer(project).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ProjectRiskUpdateAPIView(APIView):
    """Update risk indicators for a project and re-run delay prediction."""

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk)

    def _update(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        risk = project.latest_risk_indicator
        if risk:
            serializer = RiskIndicatorSerializer(risk, data=request.data, partial=True)
        else:
            serializer = RiskIndicatorSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)
        serializer.save(project=project)
        prediction = predict_and_log_for_project(project)
        return Response(
            {
                'risk_indicator': serializer.data,
                'prediction': DelayPredictionSerializer(prediction).data,
            }
        )


class ProjectParcelListCreateAPIView(APIView):
    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        serializer = LandParcelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        parcel = serializer.save(project=project)
        prediction = predict_and_log_for_project(project)
        return Response(
            {
                'parcel': LandParcelSerializer(parcel).data,
                'prediction': DelayPredictionSerializer(prediction).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LandParcelDeleteAPIView(APIView):
    def delete(self, request, pk):
        parcel = get_object_or_404(LandParcel, pk=pk)
        project = parcel.project
        parcel.delete()
        prediction = predict_and_log_for_project(project)
        return Response(
            {'prediction': DelayPredictionSerializer(prediction).data},
            status=status.HTTP_200_OK,
        )


class MilestoneUpdateAPIView(APIView):
    def patch(self, request, pk):
        milestone = get_object_or_404(MilestoneTracker, pk=pk)
        serializer = MilestoneTrackerSerializer(
            milestone, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        prediction = predict_and_log_for_project(milestone.project)
        return Response(
            {
                'milestone': serializer.data,
                'prediction': DelayPredictionSerializer(prediction).data,
            }
        )


class PredictPreviewAPIView(APIView):
    """Stateless What-If delay prediction endpoint using the trained .pkl model."""

    def post(self, request):
        serializer = PredictPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = predict_delay(serializer.validated_data)
        return Response(result)


class ModelInfoAPIView(APIView):
    """Expose offline-trained ML model metrics and feature importances."""

    def get(self, request):
        metadata_path = Path(settings.ML_ENGINE_DIR) / 'model_metadata.json'
        if not metadata_path.exists():
            return Response(
                {'detail': 'Model metadata not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(json.loads(metadata_path.read_text()))


class LandingStatsAPIView(APIView):
    """Public aggregate statistics for the landing page hero and proof cards."""

    permission_classes = [AllowAny]

    def get(self, request):
        projects = Project.objects.prefetch_related('predictions').all()
        total_projects = projects.count()
        threshold = float(getattr(settings, 'EARLY_WARNING_THRESHOLD_MONTHS', 6.0))
        high_risk = 0
        early_warnings = 0
        for p in projects:
            pred = p.latest_prediction
            if pred:
                if pred.risk_level == DelayPrediction.RiskLevel.HIGH:
                    high_risk += 1
                if pred.predicted_delay_months > threshold:
                    early_warnings += 1

        metadata_path = Path(settings.ML_ENGINE_DIR) / 'model_metadata.json'
        metrics = {}
        if metadata_path.exists():
            metrics = json.loads(metadata_path.read_text()).get('metrics', {})

        return Response(
            {
                'total_projects': total_projects,
                'high_risk_projects': high_risk,
                'early_warnings': early_warnings,
                'total_parcels': LandParcel.objects.count(),
                'model_r2': metrics.get('r2_score', 0.9),
                'model_mae_days': metrics.get('mae_days', 13.6),
            }
        )


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'token': token.key,
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')
        user = authenticate(username=username, password=password)
        if not user:
            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'token': token.key,
                'user': UserSerializer(user).data,
            }
        )


class LogoutAPIView(APIView):
    def post(self, request):
        if request.auth:
            request.auth.delete()
        return Response({'detail': 'Logged out successfully.'})


class CurrentUserAPIView(APIView):
    def get(self, request):
        return Response({'user': UserSerializer(request.user).data})


class CsvTemplateDownloadAPIView(APIView):
    """Download a sample CSV template formatted for LandGuard AI ingestion."""

    def get(self, request):
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(CSV_TEMPLATE_HEADERS)
        writer.writerow([
            'Delhi-Dehradun Expressway Package II',
            'Highway',
            'Saharanpur, Uttar Pradesh',
            165.0,
            '2027-08-30',
            740.0,
            6,
            'false',
            'Pending',
            0.22,
            72.0,
            95,
            'Agricultural',
        ])
        response = HttpResponse(buf.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="landguard_import_template.csv"'
        return response


class CsvIngestAPIView(APIView):
    """Ingest CSV text or uploaded CSV file into SQLite and run ML predictions."""

    def post(self, request):
        csv_text = ''
        if 'file' in request.FILES:
            uploaded = request.FILES['file']
            csv_text = uploaded.read().decode('utf-8-sig')
        elif request.data.get('csv_text'):
            csv_text = str(request.data.get('csv_text'))
        elif isinstance(request.data.get('records'), list):
            result = ingest_normalized_records(request.data['records'])
            return Response(result, status=status.HTTP_201_CREATED)

        if not csv_text.strip():
            return Response(
                {'detail': 'Provide a CSV file, csv_text, or records array.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        records = parse_csv_content(csv_text)
        if not records:
            return Response(
                {'detail': 'No data rows found in CSV payload.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = ingest_normalized_records(records)
        return Response(result, status=status.HTTP_201_CREATED)


class DataGovIngestAPIView(APIView):
    """Fetch live records from data.gov.in OGD API, store in SQLite, and run ML inference."""

    def post(self, request):
        api_key = str(request.data.get('api_key', '')).strip()
        resource_id = str(request.data.get('resource_id', '')).strip()
        limit = request.data.get('limit', 20)

        if not api_key or not resource_id:
            return Response(
                {'detail': 'Both api_key and resource_id are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            raw_records = fetch_datagov_records(api_key=api_key, resource_id=resource_id, limit=limit)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        # Apply optional custom column mapping from user
        field_map = request.data.get('field_map') or {}
        if isinstance(field_map, dict) and field_map:
            mapped_records = []
            for row in raw_records:
                new_row = dict(row)
                for target_field, source_col in field_map.items():
                    if source_col and source_col in row:
                        new_row[target_field] = row[source_col]
                mapped_records.append(new_row)
            raw_records = mapped_records

        result = ingest_normalized_records(raw_records)
        return Response(result, status=status.HTTP_201_CREATED)


class JsonFeedIngestAPIView(APIView):
    """Sync live records from an external JSON API endpoint."""

    def post(self, request):
        feed_url = str(request.data.get('feed_url', '')).strip()
        if not feed_url:
            return Response(
                {'detail': 'feed_url is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            records = fetch_json_feed_records(feed_url)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        result = ingest_normalized_records(records)
        return Response(result, status=status.HTTP_201_CREATED)


class ExportProjectsCsvAPIView(APIView):
    """Export an executive CSV report of all tracked corridors, risks, and ML predictions."""

    def get(self, request):
        projects = Project.objects.prefetch_related(
            'parcels', 'milestones', 'risk_indicators', 'predictions'
        ).all()

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            'ID',
            'Project Name',
            'Type',
            'District / State',
            'Corridor Start',
            'Corridor End',
            'Length (km)',
            'Area (ha)',
            'Budget (INR Cr)',
            'Target Completion',
            'Active Court Cases',
            'Protest Reported',
            'Environmental Clearance',
            'Disputed Compensation (%)',
            'Predicted Delay (Months)',
            'Risk Level',
            'Top Risk Driver',
        ])

        for p in projects:
            risk = p.latest_risk_indicator
            pred = p.latest_prediction
            top_driver = (
                pred.key_risk_drivers[0]['label']
                if pred and pred.key_risk_drivers
                else ''
            )
            writer.writerow([
                p.id,
                p.project_name,
                p.project_type,
                p.state_or_district,
                p.corridor_start_location,
                p.corridor_end_location,
                p.corridor_length_km or '',
                p.total_area_hectares,
                p.budget,
                p.target_completion_date,
                risk.active_court_cases if risk else 0,
                'Yes' if (risk and risk.protest_reported) else 'No',
                risk.environmental_clearance_status if risk else 'Pending',
                round((risk.disputed_compensation_ratio * 100), 1) if risk else 0,
                pred.predicted_delay_months if pred else '',
                pred.risk_level if pred else '',
                top_driver,
            ])

        response = HttpResponse(buf.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="landguard_executive_report.csv"'
        return response



