from __future__ import annotations

import numpy as np

from app.models import HouseholdPlan, PlanMetrics, WhatIfOption, YearRule
from app.scenarios import ReturnPath


def build_schedule(plan: HouseholdPlan, option: WhatIfOption | None = None) -> list[YearRule]:
    """Expand a household plan and optional what-if adjustment into yearly rules."""
    rules: list[YearRule] = []
    base_cash = plan.target_cash_share
    base_bond = plan.target_bond_share
    base_equity = plan.target_equity_share

    for year in range(plan.horizon_years):
        real_spending = plan.annual_spending
        target_cash = base_cash
        target_bond = base_bond
        target_equity = base_equity

        if option is not None:
            if option.category == "spending_step":
                if option.spending_delta is None:
                    raise ValueError(f"Option {option.id} missing spending_delta")
                if year >= option.year:
                    real_spending = max(0.0, plan.annual_spending + option.spending_delta)

            elif option.category == "allocation_step":
                if option.target_equity is None:
                    raise ValueError(f"Option {option.id} missing target_equity")
                if year >= option.year:
                    target_equity = min(option.target_equity, 1.0 - base_cash)
                    target_bond = max(0.0, 1.0 - base_cash - target_equity)

            elif option.category == "glidepath":
                if option.target_equity is None:
                    raise ValueError(f"Option {option.id} missing target_equity")
                end_equity = min(option.target_equity, 1.0 - base_cash)
                if option.year <= 0 or year >= option.year:
                    progress = 1.0
                else:
                    progress = year / option.year
                target_equity = base_equity + progress * (end_equity - base_equity)
                target_bond = max(0.0, 1.0 - base_cash - target_equity)

        rules.append(
            YearRule(
                real_spending=real_spending,
                target_cash=target_cash,
                target_bond=target_bond,
                target_equity=target_equity,
            )
        )

    return rules


def simulate_path(
    plan: HouseholdPlan,
    schedule: list[YearRule],
    path: ReturnPath,
) -> tuple[float, float, bool]:
    """Simulate one return path over the full horizon.

    Returns ``(ending_balance, total_shortfall, survived)``.
    """
    cash = plan.initial_cash
    bonds = plan.initial_bonds
    equities = plan.initial_equities
    total_shortfall = 0.0
    survived = True

    for year, rule in enumerate(schedule):
        # 1. Compute inflation-adjusted spending for this year.
        spending = rule.real_spending * ((1.0 + plan.inflation_rate) ** year)

        # 2. Fund spending in waterfall order: cash -> bonds -> equities.
        from_cash = min(cash, spending)
        cash -= from_cash
        remaining = spending - from_cash

        from_bonds = min(bonds, remaining)
        bonds -= from_bonds
        remaining -= from_bonds

        from_equities = min(equities, remaining)
        equities -= from_equities
        remaining -= from_equities

        if remaining > 1e-9:
            total_shortfall += remaining
            survived = False
            cash = 0.0
            bonds = 0.0
            equities = 0.0

        # 3. Rebalance to target weights if solvent and drift exceeds band.
        total = cash + bonds + equities
        if total > 0.0:
            cash_drift = abs((cash / total) - rule.target_cash)
            bond_drift = abs((bonds / total) - rule.target_bond)
            equity_drift = abs((equities / total) - rule.target_equity)
            if max(cash_drift, bond_drift, equity_drift) > plan.rebalance_band:
                cash = total * rule.target_cash
                bonds = total * rule.target_bond
                equities = total * rule.target_equity

        # 4. Apply annual market returns and fund expense ratio.
        r_cash, r_bond, r_equity = path[year]
        cash = max(0.0, cash * (1.0 + r_cash))
        bonds = max(0.0, bonds * (1.0 + r_bond - plan.expense_ratio))
        equities = max(0.0, equities * (1.0 + r_equity - plan.expense_ratio))

    ending_balance = cash + bonds + equities
    return ending_balance, total_shortfall, survived


def evaluate_plan(
    plan: HouseholdPlan,
    return_paths: list[ReturnPath],
    option: WhatIfOption | None = None,
) -> PlanMetrics:
    """Evaluate a household plan (with an optional what-if adjustment) across all return paths."""
    if not return_paths:
        raise ValueError("return_paths must not be empty")
    schedule = build_schedule(plan, option)
    ending_balances: list[float] = []
    shortfalls: list[float] = []
    survived_count = 0

    for path in return_paths:
        ending, shortfall, survived = simulate_path(plan, schedule, path)
        ending_balances.append(ending)
        shortfalls.append(shortfall)
        if survived:
            survived_count += 1

    num_scenarios = len(return_paths)
    success_rate = survived_count / num_scenarios
    balances_arr = np.asarray(ending_balances, dtype=np.float64)

    return PlanMetrics(
        success_rate=success_rate,
        meets_target=success_rate >= plan.success_threshold,
        median_ending_balance=float(np.percentile(balances_arr, 50)),
        p10_ending_balance=float(np.percentile(balances_arr, 10)),
        mean_shortfall=float(sum(shortfalls) / num_scenarios),
    )
