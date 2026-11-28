from django.contrib import admin

from .models import (
    DelayPrediction,
    LandParcel,
    MilestoneTracker,
    Project,
    RiskIndicator,
)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'project_name',
        'project_type',
        'state_or_district',
        'total_area_hectares',
        'target_completion_date',
        'budget',
    )
    list_filter = ('project_type', 'state_or_district')
    search_fields = ('project_name', 'state_or_district')


@admin.register(LandParcel)
class LandParcelAdmin(admin.ModelAdmin):
    list_display = (
        'survey_number',
        'project',
        'land_type',
        'private_vs_government',
        'number_of_owners',
        'area_hectares',
    )
    list_filter = ('land_type', 'private_vs_government')


@admin.register(MilestoneTracker)
class MilestoneTrackerAdmin(admin.ModelAdmin):
    list_display = (
        'project',
        'stage_name',
        'planned_days',
        'actual_days_taken',
        'status',
    )
    list_filter = ('stage_name', 'status')


@admin.register(RiskIndicator)
class RiskIndicatorAdmin(admin.ModelAdmin):
    list_display = (
        'project',
        'active_court_cases',
        'protest_reported',
        'environmental_clearance_status',
        'disputed_compensation_ratio',
        'updated_at',
    )
    list_filter = ('environmental_clearance_status', 'protest_reported')


@admin.register(DelayPrediction)
class DelayPredictionAdmin(admin.ModelAdmin):
    list_display = (
        'project',
        'predicted_delay_months',
        'risk_level',
        'created_at',
    )
    list_filter = ('risk_level',)
