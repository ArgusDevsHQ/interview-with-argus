export type WhatIfCategory = "spending_step" | "allocation_step" | "glidepath";

export interface HouseholdPlan {
  initial_cash: number;
  initial_bonds: number;
  initial_equities: number;
  annual_spending: number;
  inflation_rate: number;
  target_cash_share: number;
  target_bond_share: number;
  target_equity_share: number;
  rebalance_band: number;
  expense_ratio: number;
  horizon_years: number;
  success_threshold: number;
}

interface WhatIfOptionBase {
  id: string;
  label: string;
  year: number;
}

export interface SpendingStepOption extends WhatIfOptionBase {
  category: "spending_step";
  spending_delta: number;
  target_equity?: null;
}

export interface AllocationStepOption extends WhatIfOptionBase {
  category: "allocation_step";
  target_equity: number;
  spending_delta?: null;
}

export interface GlidepathOption extends WhatIfOptionBase {
  category: "glidepath";
  target_equity: number;
  spending_delta?: null;
}

export type WhatIfOption = SpendingStepOption | AllocationStepOption | GlidepathOption;

export interface PlanMetrics {
  success_rate: number;
  meets_target: boolean;
  median_ending_balance: number;
  p10_ending_balance: number;
  mean_shortfall: number;
}

export interface ComparisonDelta {
  success_rate: number;
  median_ending_balance: number;
  p10_ending_balance: number;
  mean_shortfall: number;
}

export interface WhatIfResult {
  option: WhatIfOption;
  metrics: PlanMetrics;
  delta_vs_base: ComparisonDelta;
}

export interface DefaultsResponse {
  plan: HouseholdPlan;
  options: WhatIfOption[];
  num_scenarios: number;
  seed: number;
}

export interface ExploreRequest {
  plan: HouseholdPlan;
  /** Omit to evaluate the default catalog matched to `plan.horizon_years`. */
  options?: WhatIfOption[];
  num_scenarios?: number;
  seed?: number;
}

export interface ExploreResponse {
  base_metrics: PlanMetrics;
  results: WhatIfResult[];
  top_recommendation_id: string | null;
  num_scenarios: number;
  elapsed_ms: number;
}

export interface PreviewRequest {
  plan: HouseholdPlan;
  option: WhatIfOption;
  num_scenarios?: number;
  seed?: number;
}

export interface PreviewResponse {
  base_metrics: PlanMetrics;
  result: WhatIfResult;
  num_scenarios: number;
  elapsed_ms: number;
}
