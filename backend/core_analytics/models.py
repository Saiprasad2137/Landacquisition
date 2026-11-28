from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Project(models.Model):
    """Overall land acquisition infrastructure project metadata."""

    class ProjectType(models.TextChoices):
        HIGHWAY = 'Highway', 'Highway'
        RAIL = 'Rail', 'Rail'
        URBAN = 'Urban', 'Urban'
        INDUSTRIAL = 'Industrial', 'Industrial'

    project_name = models.CharField(max_length=255)
    project_type = models.CharField(
        max_length=32,
        choices=ProjectType.choices,
        default=ProjectType.HIGHWAY,
    )
    state_or_district = models.CharField(max_length=150)
    corridor_start_location = models.CharField(max_length=150, blank=True, default='')
    corridor_end_location = models.CharField(max_length=150, blank=True, default='')
    latitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-90.0), MaxValueValidator(90.0)],
    )
    longitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-180.0), MaxValueValidator(180.0)],
    )
    end_latitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-90.0), MaxValueValidator(90.0)],
    )
    end_longitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-180.0), MaxValueValidator(180.0)],
    )
    corridor_length_km = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.1)],
    )
    total_area_hectares = models.FloatField(validators=[MinValueValidator(0.1)])
    target_completion_date = models.DateField()
    budget = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text='Allocated acquisition budget in INR Crores',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.project_name} ({self.project_type})'

    @property
    def latest_prediction(self):
        return self.predictions.order_by('-created_at').first()

    @property
    def latest_risk_indicator(self):
        return self.risk_indicators.order_by('-updated_at').first()


class LandParcel(models.Model):
    """Granular plot or survey unit under an acquisition project."""

    class LandType(models.TextChoices):
        AGRICULTURAL = 'Agricultural', 'Agricultural'
        COMMERCIAL = 'Commercial', 'Commercial'
        FOREST = 'Forest', 'Forest'
        RESIDENTIAL = 'Residential', 'Residential'

    class OwnershipType(models.TextChoices):
        PRIVATE = 'Private', 'Private'
        GOVERNMENT = 'Government', 'Government'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='parcels',
    )
    survey_number = models.CharField(max_length=100)
    land_type = models.CharField(
        max_length=32,
        choices=LandType.choices,
        default=LandType.AGRICULTURAL,
    )
    private_vs_government = models.CharField(
        max_length=20,
        choices=OwnershipType.choices,
        default=OwnershipType.PRIVATE,
    )
    number_of_owners = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    area_hectares = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.01)],
    )

    class Meta:
        ordering = ['survey_number']

    def __str__(self):
        return f'{self.survey_number} - {self.project.project_name}'


class MilestoneTracker(models.Model):
    """Stages of the statutory land acquisition lifecycle."""

    class StageName(models.TextChoices):
        SECTION_4 = 'Section 4 Notification', 'Section 4 Notification'
        SIA = 'Social Impact Assessment', 'Social Impact Assessment'
        SECTION_19 = 'Section 19 Declaration', 'Section 19 Declaration'
        COMPENSATION = 'Compensation Award', 'Compensation Award'
        POSSESSION = 'Possession', 'Possession'

    class Status(models.TextChoices):
        COMPLETED = 'Completed', 'Completed'
        IN_PROGRESS = 'In-Progress', 'In-Progress'
        PENDING = 'Pending', 'Pending'

    STAGE_ORDER = {
        StageName.SECTION_4: 1,
        StageName.SIA: 2,
        StageName.SECTION_19: 3,
        StageName.COMPENSATION: 4,
        StageName.POSSESSION: 5,
    }

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='milestones',
    )
    stage_name = models.CharField(
        max_length=64,
        choices=StageName.choices,
    )
    planned_days = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    actual_days_taken = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.project.project_name} - {self.stage_name} ({self.status})'


class RiskIndicator(models.Model):
    """Litigation, social, environmental, and compensation risk factors."""

    class ClearanceStatus(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        APPROVED = 'Approved', 'Approved'
        REJECTED = 'Rejected', 'Rejected'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='risk_indicators',
    )
    active_court_cases = models.PositiveIntegerField(default=0)
    protest_reported = models.BooleanField(default=False)
    environmental_clearance_status = models.CharField(
        max_length=20,
        choices=ClearanceStatus.choices,
        default=ClearanceStatus.PENDING,
    )
    disputed_compensation_ratio = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text='Fraction of compensation awards under dispute (0.0 to 1.0)',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'Risk({self.project.project_name}: cases={self.active_court_cases})'


class DelayPrediction(models.Model):
    """Logged ML inference results for project delay risk."""

    class RiskLevel(models.TextChoices):
        LOW = 'Low', 'Low'
        MEDIUM = 'Medium', 'Medium'
        HIGH = 'High', 'High'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='predictions',
    )
    predicted_delay_months = models.FloatField()
    risk_level = models.CharField(
        max_length=16,
        choices=RiskLevel.choices,
    )
    key_risk_drivers = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (
            f'{self.project.project_name}: '
            f'{self.predicted_delay_months:.1f} mo ({self.risk_level})'
        )
