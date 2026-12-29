from __future__ import annotations

import time

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.explorer import explore_what_ifs, preview_what_if
from app.models import (
    DefaultsResponse,
    ExploreRequest,
    ExploreResponse,
    PreviewRequest,
    PreviewResponse,
)
from app.scenarios import (
    DEFAULT_NUM_SCENARIOS,
    DEFAULT_SEED,
    default_plan,
    default_what_if_options,
    generate_return_paths,
)

app = FastAPI(
    title="Retirement What-If Explorer API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/defaults", response_model=DefaultsResponse)
def get_defaults(
    horizon_years: int = Query(20, ge=2, le=50),
) -> DefaultsResponse:
    plan = default_plan().model_copy(update={"horizon_years": horizon_years})
    return DefaultsResponse(
        plan=plan,
        options=default_what_if_options(plan.horizon_years),
        num_scenarios=DEFAULT_NUM_SCENARIOS,
        seed=DEFAULT_SEED,
    )


@app.post("/api/explore", response_model=ExploreResponse)
def post_explore(request: ExploreRequest) -> ExploreResponse:
    started = time.perf_counter()
    options = (
        request.options
        if request.options is not None
        else default_what_if_options(request.plan.horizon_years)
    )
    return_paths = generate_return_paths(
        num_scenarios=request.num_scenarios,
        horizon_years=request.plan.horizon_years,
        seed=request.seed,
    )
    return explore_what_ifs(request.plan, options, return_paths, started_at=started)


@app.post("/api/preview", response_model=PreviewResponse)
def post_preview(request: PreviewRequest) -> PreviewResponse:
    started = time.perf_counter()
    return_paths = generate_return_paths(
        num_scenarios=request.num_scenarios,
        horizon_years=request.plan.horizon_years,
        seed=request.seed,
    )
    return preview_what_if(request.plan, request.option, return_paths, started_at=started)
