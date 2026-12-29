from fastapi.testclient import TestClient

from app.explorer import compare_what_if
from app.main import app
from app.scenarios import default_plan, default_what_if_options, generate_return_paths
from app.simulator import evaluate_plan


def test_evaluate_plan_smoke() -> None:
    plan = default_plan()
    paths = generate_return_paths(num_scenarios=5, horizon_years=plan.horizon_years, seed=42)
    metrics = evaluate_plan(plan, paths)

    assert 0.0 <= metrics.success_rate <= 1.0
    assert metrics.median_ending_balance >= 0.0
    assert metrics.p10_ending_balance >= 0.0
    assert metrics.mean_shortfall >= 0.0


def test_compare_what_if_smoke() -> None:
    plan = default_plan()
    option = default_what_if_options(plan.horizon_years)[0]
    paths = generate_return_paths(num_scenarios=5, horizon_years=plan.horizon_years, seed=42)

    base_metrics, result = compare_what_if(plan, option, paths)
    assert result.option.id == option.id
    assert result.metrics.success_rate >= base_metrics.success_rate


def test_api_smoke() -> None:
    client = TestClient(app)

    defaults_resp = client.get("/api/defaults")
    assert defaults_resp.status_code == 200
    defaults = defaults_resp.json()
    assert len(defaults["options"]) == 120

    preview_resp = client.post(
        "/api/preview",
        json={
            "plan": defaults["plan"],
            "option": defaults["options"][0],
            "num_scenarios": 5,
            "seed": 42,
        },
    )
    assert preview_resp.status_code == 200
    body = preview_resp.json()
    assert body["num_scenarios"] == 5
    assert body["result"]["option"]["id"] == defaults["options"][0]["id"]

    explore_resp = client.post(
        "/api/explore",
        json={
            "plan": defaults["plan"],
            "options": defaults["options"][:2],
            "num_scenarios": 5,
            "seed": 42,
        },
    )
    assert explore_resp.status_code == 200
    explore_body = explore_resp.json()
    assert len(explore_body["results"]) == 2
    assert explore_body["top_recommendation_id"] in {
        defaults["options"][0]["id"],
        defaults["options"][1]["id"],
    }


def test_api_validation_errors_return_422() -> None:
    client = TestClient(app)
    defaults = client.get("/api/defaults").json()

    missing_delta = client.post(
        "/api/preview",
        json={
            "plan": defaults["plan"],
            "option": {
                "id": "bad_spend",
                "label": "Missing delta",
                "category": "spending_step",
                "year": 4,
            },
            "num_scenarios": 5,
        },
    )
    assert missing_delta.status_code == 422

    negative_seed = client.post(
        "/api/preview",
        json={
            "plan": defaults["plan"],
            "option": defaults["options"][0],
            "num_scenarios": 5,
            "seed": -1,
        },
    )
    assert negative_seed.status_code == 422
