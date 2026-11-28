from datetime import date
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from core_analytics.models import (
    LandParcel,
    MilestoneTracker,
    Project,
    RiskIndicator,
)
from core_analytics.services.predictor import predict_and_log_for_project


SEED_PROJECTS = [
    {
        'project_name': 'NH-48 Six-Lane Bypass Corridor',
        'project_type': 'Highway',
        'state_or_district': 'Pune, Maharashtra',
        'corridor_start_location': 'Dehu Road Junction, Pune',
        'corridor_end_location': 'Khed Shivapur Plaza, Pune',
        'latitude': 18.6758,
        'longitude': 73.7335,
        'end_latitude': 18.3489,
        'end_longitude': 73.8511,
        'corridor_length_km': 42.5,
        'total_area_hectares': 240.0,
        'target_completion_date': date(2027, 6, 30),
        'budget': 840.50,
        'risk': {
            'active_court_cases': 14,
            'protest_reported': True,
            'environmental_clearance_status': 'Pending',
            'disputed_compensation_ratio': 0.38,
        },
        'parcels': [
            ('SY-104/A', 'Agricultural', 'Private', 86, 130.0),
            ('SY-118/B', 'Commercial', 'Private', 28, 45.0),
            ('SY-129/C', 'Forest', 'Government', 1, 65.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 52, 'Completed'),
            ('Social Impact Assessment', 90, 148, 'Completed'),
            ('Section 19 Declaration', 60, 95, 'Completed'),
            ('Compensation Award', 75, 132, 'In-Progress'),
            ('Possession', 60, 0, 'Pending'),
        ],
    },
    {
        'project_name': 'Western Dedicated Freight Spur Phase II',
        'project_type': 'Rail',
        'state_or_district': 'Surat, Gujarat',
        'corridor_start_location': 'Udhna Rail Yard, Surat',
        'corridor_end_location': 'Hazira Port Terminal, Surat',
        'latitude': 21.1695,
        'longitude': 72.8479,
        'end_latitude': 21.1161,
        'end_longitude': 72.6489,
        'corridor_length_km': 28.4,
        'total_area_hectares': 310.0,
        'target_completion_date': date(2027, 11, 15),
        'budget': 1120.00,
        'risk': {
            'active_court_cases': 19,
            'protest_reported': True,
            'environmental_clearance_status': 'Rejected',
            'disputed_compensation_ratio': 0.44,
        },
        'parcels': [
            ('SRT-210/1', 'Agricultural', 'Private', 142, 195.0),
            ('SRT-215/4', 'Residential', 'Private', 64, 55.0),
            ('SRT-222/G', 'Agricultural', 'Government', 1, 60.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 64, 'Completed'),
            ('Social Impact Assessment', 90, 165, 'Completed'),
            ('Section 19 Declaration', 60, 110, 'In-Progress'),
            ('Compensation Award', 75, 145, 'In-Progress'),
            ('Possession', 60, 0, 'Pending'),
        ],
    },
    {
        'project_name': 'Metro Blue Line Multimodal Depot',
        'project_type': 'Urban',
        'state_or_district': 'Bengaluru, Karnataka',
        'corridor_start_location': 'KR Puram Interchange',
        'corridor_end_location': 'Hebbal Outer Ring Node',
        'latitude': 13.0079,
        'longitude': 77.6959,
        'end_latitude': 13.0358,
        'end_longitude': 77.5970,
        'corridor_length_km': 16.8,
        'total_area_hectares': 64.0,
        'target_completion_date': date(2026, 12, 20),
        'budget': 690.00,
        'risk': {
            'active_court_cases': 5,
            'protest_reported': False,
            'environmental_clearance_status': 'Approved',
            'disputed_compensation_ratio': 0.21,
        },
        'parcels': [
            ('BLR-45/2', 'Commercial', 'Private', 34, 28.0),
            ('BLR-48/1', 'Residential', 'Private', 48, 22.0),
            ('BLR-52/G', 'Commercial', 'Government', 1, 14.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 44, 'Completed'),
            ('Social Impact Assessment', 90, 108, 'Completed'),
            ('Section 19 Declaration', 60, 68, 'Completed'),
            ('Compensation Award', 75, 92, 'Completed'),
            ('Possession', 60, 48, 'In-Progress'),
        ],
    },
    {
        'project_name': 'Sri City Integrated Logistics Park',
        'project_type': 'Industrial',
        'state_or_district': 'Tirupati, Andhra Pradesh',
        'corridor_start_location': 'Tada NH-16 Spur',
        'corridor_end_location': 'Sri City SEZ Phase III',
        'latitude': 13.5530,
        'longitude': 80.0255,
        'end_latitude': 13.6288,
        'end_longitude': 79.9412,
        'corridor_length_km': 14.2,
        'total_area_hectares': 185.0,
        'target_completion_date': date(2027, 3, 10),
        'budget': 415.75,
        'risk': {
            'active_court_cases': 1,
            'protest_reported': False,
            'environmental_clearance_status': 'Approved',
            'disputed_compensation_ratio': 0.06,
        },
        'parcels': [
            ('AP-88/A', 'Agricultural', 'Government', 1, 130.0),
            ('AP-90/B', 'Agricultural', 'Private', 22, 55.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 38, 'Completed'),
            ('Social Impact Assessment', 90, 82, 'Completed'),
            ('Section 19 Declaration', 60, 54, 'Completed'),
            ('Compensation Award', 75, 68, 'Completed'),
            ('Possession', 60, 45, 'Completed'),
        ],
    },
    {
        'project_name': 'Ganga Expressway Eastern Link Package IV',
        'project_type': 'Highway',
        'state_or_district': 'Prayagraj, Uttar Pradesh',
        'corridor_start_location': 'Phaphamau Crossing, Prayagraj',
        'corridor_end_location': 'Soraon Bypass Terminal',
        'latitude': 25.5094,
        'longitude': 81.8685,
        'end_latitude': 25.6052,
        'end_longitude': 81.8427,
        'corridor_length_km': 36.0,
        'total_area_hectares': 290.0,
        'target_completion_date': date(2027, 9, 1),
        'budget': 975.00,
        'risk': {
            'active_court_cases': 8,
            'protest_reported': False,
            'environmental_clearance_status': 'Pending',
            'disputed_compensation_ratio': 0.24,
        },
        'parcels': [
            ('UP-301/1', 'Agricultural', 'Private', 165, 225.0),
            ('UP-309/G', 'Agricultural', 'Government', 1, 65.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 49, 'Completed'),
            ('Social Impact Assessment', 90, 124, 'Completed'),
            ('Section 19 Declaration', 60, 78, 'In-Progress'),
            ('Compensation Award', 75, 110, 'Pending'),
            ('Possession', 60, 0, 'Pending'),
        ],
    },
    {
        'project_name': 'Semi-High-Speed Regional Rail Extension',
        'project_type': 'Rail',
        'state_or_district': 'Jaipur, Rajasthan',
        'corridor_start_location': 'Gandhinagar Jaipur Junction',
        'corridor_end_location': 'Bagru Industrial Hub',
        'latitude': 26.8742,
        'longitude': 75.7988,
        'end_latitude': 26.8142,
        'end_longitude': 75.5488,
        'corridor_length_km': 31.5,
        'total_area_hectares': 142.0,
        'target_completion_date': date(2027, 5, 18),
        'budget': 530.25,
        'risk': {
            'active_court_cases': 3,
            'protest_reported': False,
            'environmental_clearance_status': 'Approved',
            'disputed_compensation_ratio': 0.14,
        },
        'parcels': [
            ('RJ-12/A', 'Agricultural', 'Private', 54, 92.0),
            ('RJ-15/G', 'Agricultural', 'Government', 1, 50.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 46, 'Completed'),
            ('Social Impact Assessment', 90, 96, 'Completed'),
            ('Section 19 Declaration', 60, 62, 'Completed'),
            ('Compensation Award', 75, 88, 'In-Progress'),
            ('Possession', 60, 0, 'Pending'),
        ],
    },
    {
        'project_name': 'Smart Township Ring Road Phase I',
        'project_type': 'Urban',
        'state_or_district': 'Indore, Madhya Pradesh',
        'corridor_start_location': 'Super Corridor Square, Indore',
        'corridor_end_location': 'Rau Bypass Interchange',
        'latitude': 22.7712,
        'longitude': 75.8165,
        'end_latitude': 22.6345,
        'end_longitude': 75.8114,
        'corridor_length_km': 19.6,
        'total_area_hectares': 78.0,
        'target_completion_date': date(2026, 10, 30),
        'budget': 340.00,
        'risk': {
            'active_court_cases': 0,
            'protest_reported': False,
            'environmental_clearance_status': 'Approved',
            'disputed_compensation_ratio': 0.04,
        },
        'parcels': [
            ('MP-74/1', 'Residential', 'Private', 18, 30.0),
            ('MP-79/G', 'Agricultural', 'Government', 1, 48.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 40, 'Completed'),
            ('Social Impact Assessment', 90, 76, 'Completed'),
            ('Section 19 Declaration', 60, 50, 'Completed'),
            ('Compensation Award', 75, 64, 'Completed'),
            ('Possession', 60, 42, 'In-Progress'),
        ],
    },
    {
        'project_name': 'Green Hydrogen Port Industrial Zone',
        'project_type': 'Industrial',
        'state_or_district': 'Thoothukudi, Tamil Nadu',
        'corridor_start_location': 'V.O.C. Port Outer Gate',
        'corridor_end_location': 'Ottapidaram Energy Park',
        'latitude': 8.7547,
        'longitude': 78.1872,
        'end_latitude': 8.8981,
        'end_longitude': 78.0205,
        'corridor_length_km': 27.9,
        'total_area_hectares': 410.0,
        'target_completion_date': date(2028, 2, 15),
        'budget': 1290.00,
        'risk': {
            'active_court_cases': 11,
            'protest_reported': True,
            'environmental_clearance_status': 'Pending',
            'disputed_compensation_ratio': 0.31,
        },
        'parcels': [
            ('TN-501/A', 'Agricultural', 'Private', 112, 210.0),
            ('TN-508/F', 'Forest', 'Government', 1, 90.0),
            ('TN-512/C', 'Commercial', 'Private', 19, 110.0),
        ],
        'milestones': [
            ('Section 4 Notification', 45, 58, 'Completed'),
            ('Social Impact Assessment', 90, 154, 'Completed'),
            ('Section 19 Declaration', 60, 88, 'In-Progress'),
            ('Compensation Award', 75, 118, 'Pending'),
            ('Possession', 60, 0, 'Pending'),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed realistic land acquisition projects, parcels, milestones, risks, and ML predictions.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete existing projects before seeding.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not User.objects.filter(username='officer').exists():
            User.objects.create_user(
                username='officer',
                email='officer@landguard.gov.in',
                password='LandGuard@2026',
                first_name='Arjun',
                last_name='Mehta',
            )
            self.stdout.write(
                self.style.SUCCESS(
                    'Created demo user: officer / LandGuard@2026'
                )
            )

        if options['reset']:
            Project.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared existing project records.'))

        if Project.objects.exists():
            self.stdout.write(
                self.style.NOTICE(
                    'Projects already exist in SQLite. Pass --reset to re-seed.'
                )
            )
            return

        created_count = 0
        for item in SEED_PROJECTS:
            project = Project.objects.create(
                project_name=item['project_name'],
                project_type=item['project_type'],
                state_or_district=item['state_or_district'],
                corridor_start_location=item.get('corridor_start_location', ''),
                corridor_end_location=item.get('corridor_end_location', ''),
                latitude=item.get('latitude'),
                longitude=item.get('longitude'),
                end_latitude=item.get('end_latitude'),
                end_longitude=item.get('end_longitude'),
                corridor_length_km=item.get('corridor_length_km'),
                total_area_hectares=item['total_area_hectares'],
                target_completion_date=item['target_completion_date'],
                budget=item['budget'],
            )
            RiskIndicator.objects.create(project=project, **item['risk'])
            for survey_no, land_type, ownership, owners, area in item['parcels']:
                LandParcel.objects.create(
                    project=project,
                    survey_number=survey_no,
                    land_type=land_type,
                    private_vs_government=ownership,
                    number_of_owners=owners,
                    area_hectares=area,
                )
            for stage_name, planned, actual, status in item['milestones']:
                MilestoneTracker.objects.create(
                    project=project,
                    stage_name=stage_name,
                    planned_days=planned,
                    actual_days_taken=actual,
                    status=status,
                )
            pred = predict_and_log_for_project(project)
            created_count += 1
            self.stdout.write(
                f'  Seeded: {project.project_name} -> '
                f'{pred.predicted_delay_months} mo ({pred.risk_level})'
            )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully seeded {created_count} projects.')
        )
