from __future__ import annotations

import time

from app.models import (
    ComparisonDelta,
    ExploreResponse,
    HouseholdPlan,
    PlanMetrics,
    PreviewResponse,
    WhatIfOption,
    WhatIfResult,
)
from app.scenarios import ReturnPath
from app.simulator import evaluate_plan


def _compute_delta(candidate: PlanMetrics, base: PlanMetrics) -> ComparisonDelta:
    return ComparisonDelta(
        success_rate=candidate.success_rate - base.success_rate,
        median_ending_balance=candidate.median_ending_balance - base.median_ending_balance,
        p10_ending_balance=candidate.p10_ending_balance - base.p10_ending_balance,
        mean_shortfall=candidate.mean_shortfall - base.mean_shortfall,
    )


def compare_what_if(
    base_plan: HouseholdPlan,
    option: WhatIfOption,
    return_paths: list[ReturnPath],
) -> tuple[PlanMetrics, WhatIfResult]:
    """Evaluate a single what-if option relative to the household's base plan."""
    base_metrics = evaluate_plan(base_plan, return_paths)
    candidate_metrics = evaluate_plan(base_plan, return_paths, option=option)
    result = WhatIfResult(
        option=option,
        metrics=candidate_metrics,
        delta_vs_base=_compute_delta(candidate_metrics, base_metrics),
    )
    return base_metrics, result


def rank_results(results: list[WhatIfResult]) -> list[WhatIfResult]:
    """Rank options: meet target first, then preserve/increase spending, then median wealth."""
    return sorted(
        results,
        key=lambda item: (
            not item.metrics.meets_target,
            -(item.option.spending_delta or 0.0),
            -round(item.metrics.median_ending_balance, 2),
            -round(item.metrics.success_rate, 6),
            item.option.id,
        ),
    )


def explore_what_ifs(
    base_plan: HouseholdPlan,
    options: list[WhatIfOption],
    return_paths: list[ReturnPath],
    started_at: float | None = None,
) -> ExploreResponse:
    """Evaluate and rank a catalog of what-if adjustments against the base plan."""
    started = started_at if started_at is not None else time.perf_counter()
    results: list[WhatIfResult] = []
    base_metrics: PlanMetrics | None = None
    for option in options:
        base_metrics, result = compare_what_if(base_plan, option, return_paths)
        results.append(result)

    if base_metrics is None:
        base_metrics = evaluate_plan(base_plan, return_paths)

    ranked = rank_results(results)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    return ExploreResponse(
        base_metrics=base_metrics,
        results=ranked,
        top_recommendation_id=ranked[0].option.id if ranked else None,
        num_scenarios=len(return_paths),
        elapsed_ms=elapsed_ms,
    )


def preview_what_if(
    base_plan: HouseholdPlan,
    option: WhatIfOption,
    return_paths: list[ReturnPath],
    started_at: float | None = None,
) -> PreviewResponse:
    """Evaluate one what-if option against the base plan."""
    started = started_at if started_at is not None else time.perf_counter()
    base_metrics, result = compare_what_if(base_plan, option, return_paths)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    return PreviewResponse(
        base_metrics=base_metrics,
        result=result,
        num_scenarios=len(return_paths),
        elapsed_ms=elapsed_ms,
    )
