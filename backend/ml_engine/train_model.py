"""Offline model training pipeline for land acquisition delay prediction."""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


CATEGORICAL_FEATURES = ['project_type']
NUMERIC_FEATURES = [
    'land_area',
    'private_land_percentage',
    'court_cases',
    'compensation_dispute_rate',
    'environmental_clearance_delayed',
    'protest_reported',
    'num_owners',
    'avg_stage_overrun_ratio',
]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES

FEATURE_LABELS = {
    'project_type': 'Project Type Complexity',
    'land_area': 'Total Land Area (Hectares)',
    'private_land_percentage': 'Private Land Share (%)',
    'court_cases': 'Active Court Litigation',
    'compensation_dispute_rate': 'Compensation Dispute Rate',
    'environmental_clearance_delayed': 'Environmental Clearance Bottleneck',
    'protest_reported': 'Local Protest / Resistance',
    'num_owners': 'Fragmented Land Ownership',
    'avg_stage_overrun_ratio': 'Milestone Stage Overrun',
}


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_FEATURES),
            ('num', StandardScaler(), NUMERIC_FEATURES),
        ]
    )


def aggregate_feature_importances(pipeline: Pipeline) -> list[dict]:
    preprocessor = pipeline.named_steps['preprocessor']
    model = pipeline.named_steps['model']
    raw_names = preprocessor.get_feature_names_out()
    importances = model.feature_importances_

    grouped = {col: 0.0 for col in FEATURE_COLUMNS}
    for name, score in zip(raw_names, importances):
        if name.startswith('cat__project_type_'):
            grouped['project_type'] += float(score)
        elif name.startswith('num__'):
            col_name = name.replace('num__', '', 1)
            if col_name in grouped:
                grouped[col_name] += float(score)

    ranked = sorted(grouped.items(), key=lambda x: x[1], reverse=True)
    return [
        {
            'feature': feat,
            'label': FEATURE_LABELS.get(feat, feat),
            'importance': round(val, 4),
        }
        for feat, val in ranked
    ]


def train():
    base_dir = Path(__file__).resolve().parent
    dataset_path = base_dir / 'dataset.csv'
    if not dataset_path.exists():
        from generate_dataset import generate_dataset
        generate_dataset().to_csv(dataset_path, index=False)

    df = pd.read_csv(dataset_path)
    X = df[FEATURE_COLUMNS]
    y_reg = df['delay_days']
    y_clf = df['delay_severity']

    X_train, X_test, y_reg_train, y_reg_test, y_clf_train, y_clf_test = train_test_split(
        X, y_reg, y_clf, test_size=0.2, random_state=42, stratify=y_clf
    )

    reg_pipeline = Pipeline(
        steps=[
            ('preprocessor', build_preprocessor()),
            (
                'model',
                RandomForestRegressor(
                    n_estimators=220,
                    max_depth=14,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    reg_pipeline.fit(X_train, y_reg_train)
    reg_preds = reg_pipeline.predict(X_test)

    clf_pipeline = Pipeline(
        steps=[
            ('preprocessor', build_preprocessor()),
            (
                'model',
                RandomForestClassifier(
                    n_estimators=220,
                    max_depth=14,
                    min_samples_leaf=2,
                    class_weight='balanced',
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    clf_pipeline.fit(X_train, y_clf_train)
    clf_preds = clf_pipeline.predict(X_test)

    metrics = {
        'dataset_rows': int(len(df)),
        'train_rows': int(len(X_train)),
        'test_rows': int(len(X_test)),
        'r2_score': round(float(r2_score(y_reg_test, reg_preds)), 4),
        'mae_days': round(float(mean_absolute_error(y_reg_test, reg_preds)), 2),
        'rmse_days': round(float(root_mean_squared_error(y_reg_test, reg_preds)), 2),
        'severity_accuracy': round(float(accuracy_score(y_clf_test, clf_preds)), 4),
    }

    # Baseline benign reference values used to compute local per-project driver attribution
    baseline_values = {
        'project_type': 'Industrial',
        'land_area': float(df['land_area'].quantile(0.25)),
        'private_land_percentage': float(df['private_land_percentage'].quantile(0.25)),
        'court_cases': 0,
        'compensation_dispute_rate': 0.05,
        'environmental_clearance_delayed': 0,
        'protest_reported': 0,
        'num_owners': int(df['num_owners'].quantile(0.25)),
        'avg_stage_overrun_ratio': 1.0,
    }

    feature_importances = aggregate_feature_importances(reg_pipeline)

    bundle = {
        'regressor': reg_pipeline,
        'classifier': clf_pipeline,
        'feature_columns': FEATURE_COLUMNS,
        'feature_labels': FEATURE_LABELS,
        'baseline_values': baseline_values,
        'feature_importances': feature_importances,
        'metrics': metrics,
    }

    model_path = base_dir / 'delay_predictor.pkl'
    joblib.dump(bundle, model_path)

    metadata_path = base_dir / 'model_metadata.json'
    metadata_path.write_text(
        json.dumps(
            {
                'model_type': 'RandomForestRegressor + RandomForestClassifier',
                'metrics': metrics,
                'feature_importances': feature_importances,
                'baseline_values': baseline_values,
            },
            indent=2,
        )
    )

    print(f'Saved model bundle to {model_path}')
    print('Evaluation metrics:', json.dumps(metrics, indent=2))


if __name__ == '__main__':
    train()
