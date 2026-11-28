"""Generate a balanced synthetic dataset for land acquisition delay prediction."""

from pathlib import Path
import numpy as np
import pandas as pd


PROJECT_TYPES = ['Highway', 'Rail', 'Urban', 'Industrial']
PROJECT_TYPE_BASE_DELAY = {
    'Highway': 16.0,
    'Rail': 26.0,
    'Urban': 22.0,
    'Industrial': 12.0,
}


def generate_dataset(n_samples: int = 900, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    project_types = rng.choice(PROJECT_TYPES, size=n_samples, p=[0.34, 0.24, 0.22, 0.20])
    land_area = np.round(rng.lognormal(mean=3.8, sigma=0.85, size=n_samples).clip(5, 1200), 1)
    private_land_pct = np.round(rng.beta(a=1.8, b=2.0, size=n_samples) * 100.0, 1)

    owner_lambda = (land_area * (0.25 + private_land_pct / 130.0)).clip(3, 1200)
    num_owners = rng.poisson(lam=owner_lambda).clip(2, 1500)

    # Mix of low-litigation and high-litigation corridors
    has_litigation = rng.binomial(1, p=0.58, size=n_samples)
    court_cases = has_litigation * rng.negative_binomial(n=1.3, p=0.25, size=n_samples).clip(0, 40)

    comp_dispute_rate = np.round(
        (0.03 + 0.25 * (private_land_pct / 100.0) + rng.beta(1.2, 4.5, size=n_samples) * 0.55).clip(0.0, 1.0),
        3,
    )
    env_clearance_delayed = rng.binomial(1, p=0.32, size=n_samples)
    protest_prob = (0.06 + 0.24 * comp_dispute_rate + 0.14 * (court_cases > 3)).clip(0.04, 0.72)
    protest_reported = rng.binomial(1, p=protest_prob)
    avg_stage_overrun_ratio = np.round(
        rng.normal(loc=1.12, scale=0.26, size=n_samples).clip(0.75, 2.40),
        2,
    )

    base_type_delay = np.array([PROJECT_TYPE_BASE_DELAY[pt] for pt in project_types])

    delay_days = (
        base_type_delay
        + 0.09 * land_area
        + 0.45 * private_land_pct
        + 9.5 * court_cases
        + 120.0 * comp_dispute_rate
        + 58.0 * env_clearance_delayed
        + 44.0 * protest_reported
        + 0.05 * num_owners
        + 55.0 * np.maximum(0.0, avg_stage_overrun_ratio - 1.0)
        + 2.2 * court_cases * protest_reported
        + rng.normal(0.0, 12.0, size=n_samples)
    )
    delay_days = np.round(delay_days.clip(8, 600)).astype(int)

    # Risk bands aligned with > 6 months (180 days) early-warning threshold
    delay_severity = np.where(
        delay_days >= 180,
        'High',
        np.where(delay_days >= 90, 'Medium', 'Low'),
    )

    return pd.DataFrame(
        {
            'project_type': project_types,
            'land_area': land_area,
            'private_land_percentage': private_land_pct,
            'court_cases': court_cases,
            'compensation_dispute_rate': comp_dispute_rate,
            'environmental_clearance_delayed': env_clearance_delayed,
            'protest_reported': protest_reported,
            'num_owners': num_owners,
            'avg_stage_overrun_ratio': avg_stage_overrun_ratio,
            'delay_days': delay_days,
            'delay_severity': delay_severity,
        }
    )


def main():
    output_path = Path(__file__).resolve().parent / 'dataset.csv'
    df = generate_dataset()
    df.to_csv(output_path, index=False)
    print(f'Generated {len(df)} rows at {output_path}')
    print(df['delay_severity'].value_counts().to_dict())


if __name__ == '__main__':
    main()
