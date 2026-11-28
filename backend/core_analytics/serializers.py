from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers

from core_analytics.models import (
    DelayPrediction,
    LandParcel,
    MilestoneTracker,
    Project,
    RiskIndicator,
)
from core_analytics.services.predictor import (
    build_mitigations,
    extract_project_features,
    predict_and_log_for_project,
    predict_delay,
)


DEFAULT_STAGES = [
    ('Section 4 Notification', 45),
    ('Social Impact Assessment', 90),
    ('Section 19 Declaration', 60),
    ('Compensation Award', 75),
    ('Possession', 60),
]


class LandParcelSerializer(serializers.ModelSerializer):
    class Meta:
        model = LandParcel
        fields = [
            'id',
            'project',
            'survey_number',
            'land_type',
            'private_vs_government',
            'number_of_owners',
            'area_hectares',
        ]
        read_only_fields = ['id', 'project']


class MilestoneTrackerSerializer(serializers.ModelSerializer):
    overrun_days = serializers.SerializerMethodField()

    class Meta:
        model = MilestoneTracker
        fields = [
            'id',
            'project',
            'stage_name',
            'planned_days',
            'actual_days_taken',
            'status',
            'overrun_days',
        ]
        read_only_fields = ['id', 'project']

    def get_overrun_days(self, obj):
        if obj.actual_days_taken <= 0:
            return 0
        return obj.actual_days_taken - obj.planned_days


class RiskIndicatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskIndicator
        fields = [
            'id',
            'project',
            'active_court_cases',
            'protest_reported',
            'environmental_clearance_status',
            'disputed_compensation_ratio',
            'updated_at',
        ]
        read_only_fields = ['id', 'project', 'updated_at']


class DelayPredictionSerializer(serializers.ModelSerializer):
    alert_triggered = serializers.SerializerMethodField()

    class Meta:
        model = DelayPrediction
        fields = [
            'id',
            'project',
            'predicted_delay_months',
            'risk_level',
            'key_risk_drivers',
            'alert_triggered',
            'created_at',
        ]
        read_only_fields = ['id', 'project', 'created_at']

    def get_alert_triggered(self, obj):
        threshold = float(getattr(settings, 'EARLY_WARNING_THRESHOLD_MONTHS', 6.0))
        return obj.predicted_delay_months > threshold


class ProjectListSerializer(serializers.ModelSerializer):
    latest_prediction = DelayPredictionSerializer(read_only=True)
    latest_risk_indicator = RiskIndicatorSerializer(read_only=True)
    parcel_count = serializers.SerializerMethodField()
    private_land_percentage = serializers.SerializerMethodField()
    total_owners = serializers.SerializerMethodField()
    milestone_completion_pct = serializers.SerializerMethodField()
    early_warning_active = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'id',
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
            'created_at',
            'updated_at',
            'parcel_count',
            'private_land_percentage',
            'total_owners',
            'milestone_completion_pct',
            'early_warning_active',
            'latest_prediction',
            'latest_risk_indicator',
        ]

    def get_parcel_count(self, obj):
        return obj.parcels.count()

    def get_private_land_percentage(self, obj):
        parcels = list(obj.parcels.all())
        if not parcels:
            return 0.0
        total_area = sum(p.area_hectares for p in parcels)
        if total_area <= 0:
            return 0.0
        priv_area = sum(
            p.area_hectares for p in parcels if p.private_vs_government == 'Private'
        )
        return round((priv_area / total_area) * 100.0, 1)

    def get_total_owners(self, obj):
        return sum(p.number_of_owners for p in obj.parcels.all())

    def get_milestone_completion_pct(self, obj):
        milestones = list(obj.milestones.all())
        if not milestones:
            return 0
        completed = sum(1 for m in milestones if m.status == MilestoneTracker.Status.COMPLETED)
        return round((completed / len(milestones)) * 100)

    def get_early_warning_active(self, obj):
        pred = obj.latest_prediction
        if not pred:
            return False
        threshold = float(getattr(settings, 'EARLY_WARNING_THRESHOLD_MONTHS', 6.0))
        return pred.predicted_delay_months > threshold


class ProjectDetailSerializer(ProjectListSerializer):
    parcels = LandParcelSerializer(many=True, read_only=True)
    milestones = MilestoneTrackerSerializer(many=True, read_only=True)
    risk_indicators = RiskIndicatorSerializer(many=True, read_only=True)
    predictions = DelayPredictionSerializer(many=True, read_only=True)
    recommended_mitigations = serializers.SerializerMethodField()
    confidence_band = serializers.SerializerMethodField()

    class Meta(ProjectListSerializer.Meta):
        fields = ProjectListSerializer.Meta.fields + [
            'parcels',
            'milestones',
            'risk_indicators',
            'predictions',
            'recommended_mitigations',
            'confidence_band',
        ]

    def get_recommended_mitigations(self, obj):
        pred = obj.latest_prediction
        drivers = pred.key_risk_drivers if pred else []
        return build_mitigations(drivers)

    def get_confidence_band(self, obj):
        features = extract_project_features(obj)
        result = predict_delay(features)
        return {
            'low_months': result['delay_low_months'],
            'high_months': result['delay_high_months'],
        }


class ProjectMilestoneInputSerializer(serializers.Serializer):
    stage_name = serializers.ChoiceField(choices=MilestoneTracker.StageName.choices)
    planned_days = serializers.IntegerField(min_value=1)
    actual_days_taken = serializers.IntegerField(min_value=0, default=0)
    status = serializers.ChoiceField(
        choices=MilestoneTracker.Status.choices,
        default=MilestoneTracker.Status.PENDING,
    )


class ProjectParcelInputSerializer(serializers.Serializer):
    survey_number = serializers.CharField(max_length=100)
    land_type = serializers.ChoiceField(
        choices=LandParcel.LandType.choices,
        default=LandParcel.LandType.AGRICULTURAL,
    )
    private_vs_government = serializers.ChoiceField(
        choices=LandParcel.OwnershipType.choices,
        default=LandParcel.OwnershipType.PRIVATE,
    )
    number_of_owners = serializers.IntegerField(min_value=1, default=1)
    area_hectares = serializers.FloatField(min_value=0.01, default=1.0)


class ProjectAssessmentCreateSerializer(serializers.Serializer):
    """Unified payload for creating a project with risk profile, parcels, milestones, and ML prediction."""

    project_name = serializers.CharField(max_length=255)
    project_type = serializers.ChoiceField(choices=Project.ProjectType.choices)
    state_or_district = serializers.CharField(max_length=150)
    corridor_start_location = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    corridor_end_location = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    latitude = serializers.FloatField(min_value=-90.0, max_value=90.0, required=False, allow_null=True, default=None)
    longitude = serializers.FloatField(min_value=-180.0, max_value=180.0, required=False, allow_null=True, default=None)
    end_latitude = serializers.FloatField(min_value=-90.0, max_value=90.0, required=False, allow_null=True, default=None)
    end_longitude = serializers.FloatField(min_value=-180.0, max_value=180.0, required=False, allow_null=True, default=None)
    corridor_length_km = serializers.FloatField(min_value=0.1, required=False, allow_null=True, default=None)
    total_area_hectares = serializers.FloatField(min_value=0.1)
    target_completion_date = serializers.DateField()
    budget = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0)

    # Risk indicators
    active_court_cases = serializers.IntegerField(min_value=0, default=0)
    protest_reported = serializers.BooleanField(default=False)
    environmental_clearance_status = serializers.ChoiceField(
        choices=RiskIndicator.ClearanceStatus.choices,
        default=RiskIndicator.ClearanceStatus.PENDING,
    )
    disputed_compensation_ratio = serializers.FloatField(min_value=0.0, max_value=1.0, default=0.0)

    # Land summary fallback when individual parcels are not enumerated
    private_land_percentage = serializers.FloatField(
        min_value=0.0, max_value=100.0, required=False, default=60.0
    )
    total_owners = serializers.IntegerField(min_value=1, required=False, default=20)
    primary_land_type = serializers.ChoiceField(
        choices=LandParcel.LandType.choices,
        required=False,
        default=LandParcel.LandType.AGRICULTURAL,
    )

    # Optional granular children
    parcels = ProjectParcelInputSerializer(many=True, required=False)
    milestones = ProjectMilestoneInputSerializer(many=True, required=False)

    @transaction.atomic
    def create(self, validated_data):
        parcels_data = validated_data.pop('parcels', [])
        milestones_data = validated_data.pop('milestones', [])
        private_pct = validated_data.pop('private_land_percentage', 60.0)
        total_owners = validated_data.pop('total_owners', 20)
        primary_land_type = validated_data.pop(
            'primary_land_type', LandParcel.LandType.AGRICULTURAL
        )

        risk_fields = {
            'active_court_cases': validated_data.pop('active_court_cases', 0),
            'protest_reported': validated_data.pop('protest_reported', False),
            'environmental_clearance_status': validated_data.pop(
                'environmental_clearance_status',
                RiskIndicator.ClearanceStatus.PENDING,
            ),
            'disputed_compensation_ratio': validated_data.pop(
                'disputed_compensation_ratio', 0.0
            ),
        }

        project = Project.objects.create(**validated_data)
        RiskIndicator.objects.create(project=project, **risk_fields)

        if parcels_data:
            for item in parcels_data:
                LandParcel.objects.create(project=project, **item)
        else:
            total_area = float(project.total_area_hectares)
            priv_area = round(total_area * (private_pct / 100.0), 2)
            govt_area = round(max(0.0, total_area - priv_area), 2)
            if priv_area > 0:
                LandParcel.objects.create(
                    project=project,
                    survey_number='SYN-PVT-01',
                    land_type=primary_land_type,
                    private_vs_government=LandParcel.OwnershipType.PRIVATE,
                    number_of_owners=max(1, int(total_owners)),
                    area_hectares=priv_area,
                )
            if govt_area > 0:
                LandParcel.objects.create(
                    project=project,
                    survey_number='SYN-GOV-01',
                    land_type=LandParcel.LandType.AGRICULTURAL
                    if primary_land_type != LandParcel.LandType.FOREST
                    else LandParcel.LandType.FOREST,
                    private_vs_government=LandParcel.OwnershipType.GOVERNMENT,
                    number_of_owners=1,
                    area_hectares=govt_area,
                )

        if milestones_data:
            for item in milestones_data:
                MilestoneTracker.objects.create(project=project, **item)
        else:
            for stage_name, planned_days in DEFAULT_STAGES:
                MilestoneTracker.objects.create(
                    project=project,
                    stage_name=stage_name,
                    planned_days=planned_days,
                    actual_days_taken=0,
                    status=MilestoneTracker.Status.PENDING,
                )

        predict_and_log_for_project(project)
        return project


class PredictPreviewSerializer(serializers.Serializer):
    project_type = serializers.ChoiceField(
        choices=Project.ProjectType.choices, default='Highway'
    )
    land_area = serializers.FloatField(min_value=0.1, default=50.0)
    private_land_percentage = serializers.FloatField(min_value=0.0, max_value=100.0, default=60.0)
    court_cases = serializers.IntegerField(min_value=0, default=2)
    compensation_dispute_rate = serializers.FloatField(min_value=0.0, max_value=1.0, default=0.15)
    environmental_clearance_delayed = serializers.BooleanField(default=True)
    protest_reported = serializers.BooleanField(default=False)
    num_owners = serializers.IntegerField(min_value=1, default=40)
    avg_stage_overrun_ratio = serializers.FloatField(min_value=0.5, max_value=4.0, default=1.1)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff']


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True, default='')
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('A user with this username already exists.')
        return value

    def create(self, validated_data):
        full_name = validated_data.pop('full_name', '').strip()
        parts = full_name.split(' ', 1) if full_name else []
        first_name = parts[0] if parts else ''
        last_name = parts[1] if len(parts) > 1 else ''
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            first_name=first_name,
            last_name=last_name,
        )

