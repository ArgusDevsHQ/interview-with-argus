from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

WhatIfCategory = Literal["spending_step", "allocation_step", "glidepath"]

MAX_DOLLAR_AMOUNT = 1e12
MAX_SEED = 2**32 - 1


class HouseholdPlan(BaseModel):
    """Baseline retirement portfolio and spending parameters."""

    model_config = ConfigDict(allow_inf_nan=False)

    initial_cash: float = Field(120_000.0, ge=0.0, le=MAX_DOLLAR_AMOUNT)
    initial_bonds: float = Field(580_000.0, ge=0.0, le=MAX_DOLLAR_AMOUNT)
    initial_equities: float = Field(800_000.0, ge=0.0, le=MAX_DOLLAR_AMOUNT)
    annual_spending: float = Field(72_000.0, gt=0.0, le=MAX_DOLLAR_AMOUNT)
    inflation_rate: float = Field(0.025, ge=0.0, le=0.20)
    target_cash_share: float = Field(0.08, ge=0.0, le=1.0)
    target_bond_share: float = Field(0.37, ge=0.0, le=1.0)
    target_equity_share: float = Field(0.55, ge=0.0, le=1.0)
    rebalance_band: float = Field(0.02, ge=0.0, le=1.0)
    expense_ratio: float = Field(0.0015, ge=0.0, le=0.05)
    horizon_years: int = Field(20, ge=2, le=50)
    success_threshold: float = Field(0.90, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_weights(self) -> HouseholdPlan:
        total = self.target_cash_share + self.target_bond_share + self.target_equity_share
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Target asset shares must sum to 1.0 (got {total:.6f})")
        return self


class WhatIfOption(BaseModel):
    """A candidate adjustment to evaluate against the household's base plan.

    Semantics of ``year`` depend on ``category``:
    - ``spending_step``: adds ``spending_delta`` (in year-0 real dollars) starting at
      year ``year`` (0-indexed) through the end of the horizon.
    - ``allocation_step``: shifts target equity weight to ``target_equity`` starting at
      year ``year`` (0-indexed), keeping target cash share fixed and adjusting bonds.
    - ``glidepath``: linearly interpolates target equity weight from the base plan's
      equity share in year 0 to ``target_equity`` in year ``year``, then holds
      ``target_equity`` through the end of the horizon.
    """

    model_config = ConfigDict(allow_inf_nan=False)

    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    category: WhatIfCategory
    year: int = Field(ge=0)
    spending_delta: float | None = Field(default=None, ge=-MAX_DOLLAR_AMOUNT, le=MAX_DOLLAR_AMOUNT)
    target_equity: float | None = Field(default=None, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_category_fields(self) -> WhatIfOption:
        if self.category == "spending_step" and self.spending_delta is None:
            raise ValueError("spending_step requires spending_delta")
        if self.category in ("allocation_step", "glidepath") and self.target_equity is None:
            raise ValueError(f"{self.category} requires target_equity")
        return self


@dataclass(frozen=True, slots=True)
class YearRule:
    real_spending: float
    target_cash: float
    target_bond: float
    target_equity: float


class PlanMetrics(BaseModel):
    success_rate: float
    meets_target: bool
    median_ending_balance: float
    p10_ending_balance: float
    mean_shortfall: float


class ComparisonDelta(BaseModel):
    success_rate: float
    median_ending_balance: float
    p10_ending_balance: float
    mean_shortfall: float


class WhatIfResult(BaseModel):
    option: WhatIfOption
    metrics: PlanMetrics
    delta_vs_base: ComparisonDelta


class DefaultsResponse(BaseModel):
    plan: HouseholdPlan
    options: list[WhatIfOption]
    num_scenarios: int
    seed: int


class ExploreRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    plan: HouseholdPlan
    options: list[WhatIfOption] | None = None
    num_scenarios: int = Field(2000, ge=1, le=50_000)
    seed: int = Field(42, ge=0, le=MAX_SEED)

    @model_validator(mode="after")
    def validate_unique_option_ids(self) -> ExploreRequest:
        if self.options is not None:
            seen: set[str] = set()
            for opt in self.options:
                if opt.id in seen:
                    raise ValueError(f"Duplicate option id: {opt.id}")
                seen.add(opt.id)
        return self


class ExploreResponse(BaseModel):
    base_metrics: PlanMetrics
    results: list[WhatIfResult]
    top_recommendation_id: str | None
    num_scenarios: int
    elapsed_ms: float


class PreviewRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    plan: HouseholdPlan
    option: WhatIfOption
    num_scenarios: int = Field(2000, ge=1, le=50_000)
    seed: int = Field(42, ge=0, le=MAX_SEED)


class PreviewResponse(BaseModel):
    base_metrics: PlanMetrics
    result: WhatIfResult
    num_scenarios: int
    elapsed_ms: float
