from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from core_analytics.models import (
    DelayPrediction,
    MilestoneTracker,
    Project,
)
from core_analytics.services.predictor import predict_delay


class PredictorServiceTests(TestCase):
    def test_high_risk_inputs_trigger_early_warning(self):
        result = predict_delay(
            {
                'project_type': 'Rail',
                'land_area': 300.0,
                'private_land_percentage': 85.0,
                'court_cases': 18,
                'compensation_dispute_rate': 0.45,
                'environmental_clearance_delayed': 1,
                'protest_reported': 1,
                'num_owners': 220,
                'avg_stage_overrun_ratio': 1.6,
            }
        )
        self.assertGreater(result['predicted_delay_months'], 6.0)
        self.assertLessEqual(result['delay_low_months'], result['predicted_delay_months'])
        self.assertGreaterEqual(result['delay_high_months'], result['predicted_delay_months'])
        self.assertEqual(result['risk_level'], 'High')
        self.assertTrue(result['alert_triggered'])
        self.assertGreater(len(result['key_risk_drivers']), 0)
        self.assertGreater(len(result['recommended_mitigations']), 0)

    def test_low_risk_inputs_yield_low_or_medium_delay(self):
        result = predict_delay(
            {
                'project_type': 'Industrial',
                'land_area': 20.0,
                'private_land_percentage': 15.0,
                'court_cases': 0,
                'compensation_dispute_rate': 0.02,
                'environmental_clearance_delayed': 0,
                'protest_reported': 0,
                'num_owners': 4,
                'avg_stage_overrun_ratio': 0.9,
            }
        )
        self.assertLess(result['predicted_delay_months'], 3.0)
        self.assertEqual(result['risk_level'], 'Low')
        self.assertFalse(result['alert_triggered'])


class AuthAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_protected_routes_require_auth_and_landing_stats_is_public(self):
        unauth_dash = self.client.get(reverse('dashboard'))
        self.assertEqual(unauth_dash.status_code, status.HTTP_401_UNAUTHORIZED)

        landing_resp = self.client.get(reverse('landing-stats'))
        self.assertEqual(landing_resp.status_code, status.HTTP_200_OK)
        self.assertIn('model_r2', landing_resp.data)

    def test_register_login_and_me_flow(self):
        reg_resp = self.client.post(
            reverse('auth-register'),
            {
                'username': 'planner1',
                'email': 'planner@example.com',
                'full_name': 'Priya Nair',
                'password': 'Password123',
            },
            format='json',
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', reg_resp.data)
        self.assertEqual(reg_resp.data['user']['first_name'], 'Priya')

        login_resp = self.client.post(
            reverse('auth-login'),
            {'username': 'planner1', 'password': 'Password123'},
            format='json',
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        token = login_resp.data['token']

        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        me_resp = self.client.get(reverse('auth-me'))
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data['user']['username'], 'planner1')


class LandDelayAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='tester', password='TestPassword123'
        )
        self.client.force_authenticate(user=self.user)

    def test_create_project_runs_ml_prediction_and_populates_dashboard(self):
        payload = {
            'project_name': 'Test Coastal Expressway',
            'project_type': 'Highway',
            'state_or_district': 'Raigad, Maharashtra',
            'corridor_start_location': 'Panvel Interchange',
            'corridor_end_location': 'Pen Bypass Node',
            'latitude': 18.9894,
            'longitude': 73.1175,
            'end_latitude': 18.7376,
            'end_longitude': 73.0962,
            'corridor_length_km': 28.5,
            'total_area_hectares': 180.0,
            'target_completion_date': '2027-08-15',
            'budget': '620.00',
            'active_court_cases': 12,
            'protest_reported': True,
            'environmental_clearance_status': 'Pending',
            'disputed_compensation_ratio': 0.35,
            'private_land_percentage': 75.0,
            'total_owners': 95,
            'primary_land_type': 'Agricultural',
        }
        resp = self.client.post(
            reverse('project-list-create'), payload, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        project_id = resp.data['id']
        self.assertEqual(Project.objects.count(), 1)
        self.assertEqual(MilestoneTracker.objects.filter(project_id=project_id).count(), 5)
        self.assertEqual(DelayPrediction.objects.filter(project_id=project_id).count(), 1)
        self.assertEqual(resp.data['latest_prediction']['risk_level'], 'High')
        self.assertTrue(resp.data['early_warning_active'])
        self.assertEqual(resp.data['corridor_start_location'], 'Panvel Interchange')
        self.assertAlmostEqual(resp.data['latitude'], 18.9894)

        dash_resp = self.client.get(reverse('dashboard'))
        self.assertEqual(dash_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_resp.data['summary']['total_projects'], 1)
        self.assertEqual(dash_resp.data['summary']['high_risk_projects'], 1)
        self.assertEqual(dash_resp.data['summary']['early_warning_count'], 1)

        risk_resp = self.client.patch(
            reverse('project-risk-update', kwargs={'pk': project_id}),
            {
                'active_court_cases': 0,
                'protest_reported': False,
                'environmental_clearance_status': 'Approved',
                'disputed_compensation_ratio': 0.05,
            },
            format='json',
        )
        self.assertEqual(risk_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(DelayPrediction.objects.filter(project_id=project_id).count(), 2)
        self.assertLess(
            risk_resp.data['prediction']['predicted_delay_months'],
            resp.data['latest_prediction']['predicted_delay_months'],
        )

    def test_predict_preview_and_model_info_endpoints(self):
        preview_resp = self.client.post(
            reverse('predict-preview'),
            {
                'project_type': 'Urban',
                'land_area': 55.0,
                'private_land_percentage': 65.0,
                'court_cases': 4,
                'compensation_dispute_rate': 0.2,
                'environmental_clearance_delayed': True,
                'protest_reported': False,
                'num_owners': 40,
                'avg_stage_overrun_ratio': 1.25,
            },
            format='json',
        )
        self.assertEqual(preview_resp.status_code, status.HTTP_200_OK)
        self.assertIn('predicted_delay_months', preview_resp.data)
        self.assertIn('key_risk_drivers', preview_resp.data)

        info_resp = self.client.get(reverse('model-info'))
        self.assertEqual(info_resp.status_code, status.HTTP_200_OK)
        self.assertIn('metrics', info_resp.data)
        self.assertIn('feature_importances', info_resp.data)

    def test_csv_template_and_csv_ingestion(self):
        tmpl_resp = self.client.get(reverse('ingest-template'))
        self.assertEqual(tmpl_resp.status_code, status.HTTP_200_OK)
        self.assertIn('project_name', tmpl_resp.content.decode('utf-8'))

        csv_payload = (
            'project_name,project_type,state_or_district,total_area_hectares,'
            'target_completion_date,budget,active_court_cases,protest_reported,'
            'environmental_clearance_status,disputed_compensation_ratio,'
            'private_land_percentage,total_owners,primary_land_type\n'
            'Mumbai-Ahmedabad Feeder Line,Rail,Palghar Maharashtra,140,2027-10-15,'
            '580,10,true,Pending,0.3,80,110,Agricultural\n'
        )
        ingest_resp = self.client.post(
            reverse('ingest-csv'), {'csv_text': csv_payload}, format='json'
        )
        self.assertEqual(ingest_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ingest_resp.data['imported_count'], 1)
        self.assertEqual(Project.objects.count(), 1)
        self.assertEqual(DelayPrediction.objects.count(), 1)

    @patch('core_analytics.views.fetch_datagov_records')
    def test_datagov_ingestion_with_field_mapping(self, mock_fetch):
        mock_fetch.return_value = [
            {
                'work_name': 'NH-66 Four-Laning Section',
                'state_name': 'Ratnagiri, Maharashtra',
                'sector': 'Road Transport & Highways',
                'area_ha': '95.5',
                'sanctioned_cost': '420',
                'court_cases': '7',
                'env_clearance': 'Pending',
            }
        ]
        resp = self.client.post(
            reverse('ingest-datagov'),
            {
                'api_key': 'demo-key',
                'resource_id': 'res-1234',
                'limit': 5,
                'field_map': {
                    'project_name': 'work_name',
                    'total_area_hectares': 'area_ha',
                },
            },
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['imported_count'], 1)
        self.assertEqual(
            resp.data['projects'][0]['project_name'],
            'NH-66 Four-Laning Section',
        )

        export_resp = self.client.get(reverse('export-csv'))
        self.assertEqual(export_resp.status_code, status.HTTP_200_OK)
        self.assertIn('NH-66 Four-Laning Section', export_resp.content.decode('utf-8'))

