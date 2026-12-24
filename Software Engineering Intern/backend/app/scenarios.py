from __future__ import annotations

import numpy as np

from app.models import HouseholdPlan, WhatIfOption

DEFAULT_NUM_SCENARIOS = 2000
DEFAULT_SEED = 42

# Annualized mean returns and covariance matrix for (cash, bonds, equities).
ASSET_MEANS = np.array([0.025, 0.042, 0.078], dtype=np.float64)
ASSET_STDS = np.array([0.010, 0.060, 0.165], dtype=np.float64)
ASSET_CORR = np.array(
    [
        [1.00, 0.25, 0.05],
        [0.25, 1.00, 0.20],
        [0.05, 0.20, 1.00],
    ],
    dtype=np.float64,
)
ASSET_COV = np.outer(ASSET_STDS, ASSET_STDS) * ASSET_CORR

ReturnPath = list[tuple[float, float, float]]


def default_plan() -> HouseholdPlan:
    return HouseholdPlan()


def generate_return_paths(
    num_scenarios: int = DEFAULT_NUM_SCENARIOS,
    horizon_years: int = 20,
    seed: int = DEFAULT_SEED,
) -> list[ReturnPath]:
    """Generate deterministic annual market return paths for (cash, bonds, equities)."""
    rng = np.random.default_rng(seed)
    draws = rng.multivariate_normal(
        mean=ASSET_MEANS,
        cov=ASSET_COV,
        size=(num_scenarios, horizon_years),
    )
    # Prevent unphysical returns below -95% in a single calendar year.
    draws = np.clip(draws, -0.95, None)
    return [
        [(float(r[0]), float(r[1]), float(r[2])) for r in scenario]
        for scenario in draws
    ]


def default_what_if_options(horizon_years: int = 20) -> list[WhatIfOption]:
    """Build the standard catalog of retirement what-if adjustments for a horizon.

    For the default 20-year horizon this produces 120 options:
    54 spending steps, 45 allocation shifts, and 21 equity glidepaths.
    """
    options: list[WhatIfOption] = []

    step_years = [y for y in range(2, horizon_years, 2)]
    if not step_years and horizon_years >= 2:
        step_years = [1]

    # 1. Spending step changes (default 20y: 9 years * 6 deltas = 54 options)
    for year in step_years:
        for delta in (-10_000, -6_000, -3_000, 3_000, 6_000, 10_000):
            sign = "+" if delta > 0 else "-"
            amount_k = abs(delta) // 1000
            options.append(
                WhatIfOption(
                    id=f"spend_{sign}{amount_k}k_y{year}",
                    label=f"Spending {sign}${amount_k}k/yr starting year {year}",
                    category="spending_step",
                    year=year,
                    spending_delta=float(delta),
                )
            )

    # 2. Allocation step shifts (default 20y: 9 years * 5 target equity levels = 45 options)
    for year in step_years:
        for target_eq in (0.30, 0.40, 0.50, 0.65, 0.75):
            pct = round(target_eq * 100)
            options.append(
                WhatIfOption(
                    id=f"alloc_{pct}eq_y{year}",
                    label=f"Shift to {pct}% equities starting year {year}",
                    category="allocation_step",
                    year=year,
                    target_equity=target_eq,
                )
            )

    # 3. Smooth equity glidepaths from year 0 to target year (default 20y: 7 * 3 = 21 options)
    glide_years = [y for y in range(6, horizon_years, 2)]
    if not glide_years and horizon_years >= 2:
        glide_years = [horizon_years - 1]
    for target_year in glide_years:
        for target_eq in (0.25, 0.35, 0.45):
            pct = round(target_eq * 100)
            options.append(
                WhatIfOption(
                    id=f"glide_{pct}eq_by_y{target_year}",
                    label=f"Glide to {pct}% equities by year {target_year}",
                    category="glidepath",
                    year=target_year,
                    target_equity=target_eq,
                )
            )

    return options
