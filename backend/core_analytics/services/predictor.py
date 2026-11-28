from pathlib import Path
import threading
import joblib
import numpy as np
import pandas as pd
from django.conf import settings

from core_analytics.models import DelayPrediction, Project


_MODEL_LOCK = threading.Lock()
_CACHED_BUNDLE = None


def get_model_bundle() -> dict:
    """Load and cache the serialized scikit-learn model bundle."""
    global _CACHED_BUNDLE
    if _CACHED_BUNDLE is not None:
        return _CACHED_BUNDLE

    with _MODEL_LOCK:
        if _CACHED_BUNDLE is None:
            model_path = Path(settings.ML_ENGINE_DIR) / 'delay_predictor.pkl'
            if not model_path.exists():
                raise FileNotFoundError(
                    f'Trained ML model not found at {model_path}. '
                    'Run python ml_engine/train_model.py first.'
                )
            _CACHED_BUNDLE = joblib.load(model_path)
    return _CACHED_BUNDLE


def extract_project_features(project: Project) -> dict:
    """Aggregate Project, LandParcel, MilestoneTracker, and RiskIndicator into ML features."""
    parcels = list(project.parcels.all())
    if parcels:
        total_parcel_area = sum(p.area_hectares for p in parcels)
        private_area = sum(
            p.area_hectares
            for p in parcels
            if p.private_vs_government == 'Private'
        )
        private_land_pct = (
            (private_area / total_parcel_area) * 100.0
            if total_parcel_area > 0
            else 50.0
        )
        num_owners = sum(p.number_of_owners for p in parcels)
    else:
        private_land_pct = 55.0
        num_owners = max(5, int(round(project.total_area_hectares * 0.45)))

    risk = project.latest_risk_indicator
    if risk:
        court_cases = int(risk.active_court_cases)
        comp_dispute_rate = float(risk.disputed_compensation_ratio)
        env_delayed = (
            1
            if risk.environmental_clearance_status in ('Pending', 'Rejected')
            else 0
        )
        protest_reported = 1 if risk.protest_reported else 0
    else:
        court_cases = 0
        comp_dispute_rate = 0.0
        env_delayed = 1
        protest_reported = 0

    milestones = [
        m
        for m in project.milestones.all()
        if m.planned_days > 0 and m.actual_days_taken > 0
    ]
    if milestones:
        ratios = [m.actual_days_taken / m.planned_days for m in milestones]
        avg_overrun_ratio = sum(ratios) / len(ratios)
    else:
        avg_overrun_ratio = 1.0

    return {
        'project_type': project.project_type,
        'land_area': round(float(project.total_area_hectares), 2),
        'private_land_percentage': round(float(private_land_pct), 1),
        'court_cases': court_cases,
        'compensation_dispute_rate': round(float(comp_dispute_rate), 3),
        'environmental_clearance_delayed': env_delayed,
        'protest_reported': protest_reported,
        'num_owners': int(num_owners),
        'avg_stage_overrun_ratio': round(float(avg_overrun_ratio), 2),
    }


def _format_feature_value(feature: str, value) -> str:
    if feature == 'private_land_percentage':
        return f'{float(value):.1f}%'
    if feature == 'compensation_dispute_rate':
        return f'{float(value) * 100:.0f}%'
    if feature == 'land_area':
        return f'{float(value):.1f} ha'
    if feature == 'environmental_clearance_delayed':
        return 'Pending / Delayed' if int(value) == 1 else 'Approved'
    if feature == 'protest_reported':
        return 'Reported' if int(value) == 1 else 'None'
    if feature == 'avg_stage_overrun_ratio':
        return f'{float(value):.2f}x planned'
    return str(value)


def _compute_local_drivers(
    regressor,
    feature_columns: list[str],
    feature_labels: dict[str, str],
    baseline_values: dict,
    input_row: dict,
    base_pred_days: float,
) -> list[dict]:
    """Estimate each feature's delay contribution by counterfactual baseline substitution."""
    drivers = []
    for feat in feature_columns:
        baseline_val = baseline_values.get(feat)
        current_val = input_row.get(feat)
        if current_val == baseline_val:
            continue

        # Build counterfactual row replacing only this feature with the benign baseline
        cf_row = dict(input_row)
        cf_row[feat] = baseline_val
        cf_df = pd.DataFrame([cf_row], columns=feature_columns)
        cf_pred_days = float(regressor.predict(cf_df)[0])
        impact_days = base_pred_days - cf_pred_days

        if impact_days > 1.5:
            drivers.append(
                {
                    'feature': feat,
                    'label': feature_labels.get(feat, feat),
                    'impact_days': round(impact_days, 1),
                    'impact_months': round(impact_days / 30.0, 2),
                    'value': current_val,
                    'value_display': _format_feature_value(feat, current_val),
                }
            )

    drivers.sort(key=lambda d: d['impact_days'], reverse=True)
    if not drivers:
        drivers.append(
            {
                'feature': 'baseline',
                'label': 'Baseline Statutory Processing Time',
                'impact_days': round(base_pred_days, 1),
                'impact_months': round(base_pred_days / 30.0, 2),
                'value': input_row.get('project_type'),
                'value_display': str(input_row.get('project_type')),
            }
        )
    return drivers[:5]


MITIGATION_MAP = {
    'court_cases': 'Convene special Lok Adalat / fast-track land arbitration benches to clear pending court stays.',
    'environmental_clearance_delayed': 'Escalate PARIVESH EC/FC dossier to inter-ministerial PMG / State Clearance Cell with compensatory afforestation plan.',
    'compensation_dispute_rate': 'Conduct transparent collector-rate revaluation & direct PFMS grievance camps to settle award objections.',
    'protest_reported': 'Hold Gram Sabha / stakeholder consultations and offer structured Rehabilitation & Resettlement (R&R) packages.',
    'num_owners': 'Deploy dedicated CALA camps for joint patta verification and digital title mutation across fragmented holdings.',
    'private_land_percentage': 'Prioritize negotiated consent purchases (direct acquisition) along high-density private stretches.',
    'avg_stage_overrun_ratio': 'Enforce weekly milestone SLAs on Section 19 declarations and award disbursement teams.',
    'land_area': 'Phase possession into prioritized civil work packages so non-disputed stretches can start early.',
}


def build_mitigations(drivers: list[dict]) -> list[dict]:
    """Generate actionable mitigation steps matched to the top risk drivers."""
    recommendations = []
    for drv in drivers:
        feat = drv.get('feature')
        if feat in MITIGATION_MAP:
            recommendations.append(
                {
                    'feature': feat,
                    'driver_label': drv.get('label'),
                    'potential_days_saved': drv.get('impact_days', 0),
                    'action': MITIGATION_MAP[feat],
                }
            )
    if not recommendations:
        recommendations.append(
            {
                'feature': 'baseline',
                'driver_label': 'Routine Monitoring',
                'potential_days_saved': 0,
                'action': 'Maintain fortnightly milestone reviews to keep statutory clearances on schedule.',
            }
        )
    return recommendations[:4]


def predict_delay(raw_features: dict) -> dict:
    """Run ML inference on normalized land acquisition features."""
    bundle = get_model_bundle()
    feature_columns = bundle['feature_columns']
    feature_labels = bundle['feature_labels']
    baseline_values = bundle['baseline_values']
    regressor = bundle['regressor']
    classifier = bundle['classifier']

    normalized = {
        'project_type': str(raw_features.get('project_type', 'Highway')),
        'land_area': float(raw_features.get('land_area', 50.0)),
        'private_land_percentage': float(raw_features.get('private_land_percentage', 50.0)),
        'court_cases': int(raw_features.get('court_cases', 0)),
        'compensation_dispute_rate': float(raw_features.get('compensation_dispute_rate', 0.0)),
        'environmental_clearance_delayed': int(
            bool(raw_features.get('environmental_clearance_delayed', 0))
        ),
        'protest_reported': int(bool(raw_features.get('protest_reported', 0))),
        'num_owners': int(raw_features.get('num_owners', 25)),
        'avg_stage_overrun_ratio': float(raw_features.get('avg_stage_overrun_ratio', 1.0)),
    }

    input_df = pd.DataFrame([normalized], columns=feature_columns)
    pred_days = max(0.0, float(regressor.predict(input_df)[0]))
    pred_months = round(pred_days / 30.0, 2)

    # Compute 15th-85th percentile ensemble band from individual Random Forest trees
    transformed = regressor.named_steps['preprocessor'].transform(input_df)
    tree_preds = np.array(
        [tree.predict(transformed)[0] for tree in regressor.named_steps['model'].estimators_]
    )
    low_days = max(0.0, float(np.percentile(tree_preds, 15)))
    high_days = max(pred_days, float(np.percentile(tree_preds, 85)))
    delay_low_months = round(min(pred_months, low_days / 30.0), 2)
    delay_high_months = round(max(pred_months, high_days / 30.0), 2)

    probs = classifier.predict_proba(input_df)[0]
    classes = list(classifier.classes_)
    prob_map = {cls: round(float(p), 3) for cls, p in zip(classes, probs)}

    threshold = float(getattr(settings, 'EARLY_WARNING_THRESHOLD_MONTHS', 6.0))
    if pred_months >= threshold:
        risk_level = DelayPrediction.RiskLevel.HIGH
    elif pred_months >= 3.0:
        risk_level = DelayPrediction.RiskLevel.MEDIUM
    else:
        risk_level = DelayPrediction.RiskLevel.LOW

    drivers = _compute_local_drivers(
        regressor=regressor,
        feature_columns=feature_columns,
        feature_labels=feature_labels,
        baseline_values=baseline_values,
        input_row=normalized,
        base_pred_days=pred_days,
    )
    mitigations = build_mitigations(drivers)

    return {
        'predicted_delay_days': round(pred_days, 1),
        'predicted_delay_months': pred_months,
        'delay_low_months': delay_low_months,
        'delay_high_months': delay_high_months,
        'risk_level': risk_level,
        'alert_triggered': pred_months > threshold,
        'early_warning_threshold_months': threshold,
        'severity_probabilities': prob_map,
        'key_risk_drivers': drivers,
        'recommended_mitigations': mitigations,
        'input_features': normalized,
    }


def predict_and_log_for_project(project: Project) -> DelayPrediction:
    """Extract features from a Django Project, run inference, and save DelayPrediction."""
    features = extract_project_features(project)
    result = predict_delay(features)
    return DelayPrediction.objects.create(
        project=project,
        predicted_delay_months=result['predicted_delay_months'],
        risk_level=result['risk_level'],
        key_risk_drivers=result['key_risk_drivers'],
    )
