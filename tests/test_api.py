import pytest

from fastapi.testclient import TestClient

from task_scheduler.api import create_app
from task_scheduler.storage import RunStore


@pytest.fixture
def client(tmp_path):

    app = create_app(
        data_dir="data",
        db_path=tmp_path / "test_runs.db"
    )

    with TestClient(app) as test_client:

        yield test_client


def urgent_task():

    return {
        "task_id": "T011",
        "name": "Urgent Bug Fix",
        "duration_min": 60,
        "deadline_min": 780,
        "priority": 5,
        "required_skill": "backend",
        "dependencies": ["T002"]
    }


def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"

    assert response.json()["total_tasks"] == 10


def test_inputs(client):

    response = client.get("/inputs")

    assert response.status_code == 200

    assert len(response.json()["tasks"]) == 10

    assert len(response.json()["resources"]) == 4


def test_greedy_solve(client):

    response = client.post("/solve", json={
        "engine": "greedy"
    })

    assert response.status_code == 200

    data = response.json()

    assert data["plan"]["engine"] == "greedy"

    assert data["plan"]["scheduled_tasks"] == 10

    assert data["kpis"]["resource_utilization_pct"] == 46.97


def test_cp_sat_solve(client):

    response = client.post("/solve", json={
        "engine": "cp_sat"
    })

    assert response.status_code == 200

    assert response.json()["plan"]["status"] in (
        "optimal",
        "feasible"
    )


def test_add_task_scenario(client):

    response = client.post("/whatif", json={
        "engine": "greedy",
        "scenario": "add_task",
        "new_task": urgent_task()
    })

    assert response.status_code == 200

    assert response.json()["plan"]["total_tasks"] == 11

    assert client.get(
        "/health"
    ).json()["total_tasks"] == 10


def test_shift_change_scenario(client):

    response = client.post("/whatif", json={
        "engine": "greedy",
        "scenario": "change_shift",
        "shift_change": {
            "resource_id": "R004",
            "shift_start_min": 540,
            "shift_end_min": 990
        }
    })

    assert response.status_code == 200

    resources = response.json()["resources"]

    modified = next(
        resource
        for resource in resources
        if resource["resource_id"] == "R004"
    )

    assert modified["shift_end_min"] == 990

    baseline = client.get("/inputs").json()["resources"]

    original = next(
        resource
        for resource in baseline
        if resource["resource_id"] == "R004"
    )

    assert original["shift_end_min"] == 1080


def test_missing_scenario_data(client):

    response = client.post("/whatif", json={
        "scenario": "add_task"
    })

    assert response.status_code == 422


def test_duplicate_task(client):

    task = urgent_task()

    task["task_id"] = "T001"

    response = client.post("/whatif", json={
        "scenario": "add_task",
        "new_task": task
    })

    assert response.status_code == 422


def test_unknown_resource(client):

    response = client.post("/whatif", json={
        "scenario": "change_shift",
        "shift_change": {
            "resource_id": "UNKNOWN",
            "shift_start_min": 540,
            "shift_end_min": 900
        }
    })

    assert response.status_code == 404


def test_invalid_shift(client):

    response = client.post("/whatif", json={
        "scenario": "change_shift",
        "shift_change": {
            "resource_id": "R004",
            "shift_start_min": 700,
            "shift_end_min": 600
        }
    })

    assert response.status_code == 422


def test_run_logging(client):

    first = client.post("/solve", json={
        "engine": "greedy"
    })

    second = client.post("/solve", json={
        "engine": "greedy"
    })

    assert first.status_code == 200

    assert second.status_code == 200

    response = client.get("/runs")

    runs = response.json()["runs"]

    assert len(runs) == 2

    assert runs[0]["run_id"] > runs[1]["run_id"]

    assert "plan" in runs[0]

    assert "kpis" in runs[0]


def test_invalid_engine(client):

    response = client.post("/solve", json={
        "engine": "unknown"
    })

    assert response.status_code == 422


def test_infeasible_scenario(client):

    response = client.post("/whatif", json={
        "engine": "cp_sat",
        "scenario": "change_shift",
        "shift_change": {
            "resource_id": "R004",
            "shift_start_min": 540,
            "shift_end_min": 550
        }
    })

    assert response.status_code == 200

    assert response.json()["plan"]["status"] == (
        "infeasible"
    )

    assert response.json()["kpis"]["scheduled_tasks"] == 0


def test_sqlite_persistence(tmp_path):

    path = tmp_path / "persistent_runs.db"

    store = RunStore(path)

    run_id = store.save_run(
        "greedy",
        "baseline",
        {"status": "feasible"},
        {"on_time_pct": 100}
    )

    reopened = RunStore(path)

    runs = reopened.recent_runs()

    assert reopened.count_runs() == 1

    assert runs[0]["run_id"] == run_id

    assert runs[0]["kpis"]["on_time_pct"] == 100
