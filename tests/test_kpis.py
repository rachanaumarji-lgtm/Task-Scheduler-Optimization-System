import pytest

from task_scheduler.models import (
    Task,
    Resource
)

from task_scheduler.plan import (
    make_assignment,
    make_unscheduled,
    build_plan
)

from task_scheduler.data_loader import load_inputs

from task_scheduler.greedy import greedy_schedule

from task_scheduler.cp_sat import cp_sat_schedule

from task_scheduler.kpis import calculate_kpis


@pytest.fixture
def example():

    resource = Resource(
        "R001",
        "Developer",
        frozenset({"backend"}),
        540,
        720
    )

    first = Task(
        "T001",
        "First Task",
        60,
        600,
        3,
        "backend"
    )

    second = Task(
        "T002",
        "Second Task",
        60,
        630,
        4,
        "backend"
    )

    assignments = [
        make_assignment(
            first,
            resource,
            540
        ),
        make_assignment(
            second,
            resource,
            600
        )
    ]

    plan = build_plan(
        "greedy",
        "feasible",
        assignments,
        []
    )

    return first, second, resource, plan


def test_on_time_percentage(example):

    _, _, resource, plan = example

    result = calculate_kpis(
        plan,
        [resource]
    )

    assert result["on_time_tasks"] == 1

    assert result["late_tasks"] == 1

    assert result["on_time_pct"] == 50.0


def test_total_lateness(example):

    _, _, resource, plan = example

    result = calculate_kpis(
        plan,
        [resource]
    )

    assert result["total_lateness_min"] == 30

    assert result["total_lateness_hours"] == 0.5

    assert result["weighted_lateness_min"] == 120


def test_resource_utilization(example):

    _, _, resource, plan = example

    result = calculate_kpis(
        plan,
        [resource]
    )

    assert result["resource_utilization_pct"] == 66.67

    detail = result["resource_utilization"][0]

    assert detail["busy_minutes"] == 120

    assert detail["idle_minutes"] == 60


def test_overall_utilization(example):

    _, _, resource, plan = example

    second_resource = Resource(
        "R002",
        "Tester",
        frozenset({"testing"}),
        540,
        600
    )

    result = calculate_kpis(
        plan,
        [resource, second_resource]
    )

    assert result["resource_utilization_pct"] == 50.0

    assert (
        result["resource_utilization"][1]["utilization_pct"]
        == 0.0
    )


def test_partial_schedule(example):

    first, second, resource, _ = example

    plan = build_plan(
        "greedy",
        "partial",
        [
            make_assignment(
                first,
                resource,
                540
            )
        ],
        [
            make_unscheduled(
                second,
                "Unavailable resource"
            )
        ]
    )

    result = calculate_kpis(
        plan,
        [resource]
    )

    assert result["total_tasks"] == 2

    assert result["unscheduled_count"] == 1

    assert result["on_time_pct"] == 50.0


def test_empty_schedule(example):

    _, _, resource, _ = example

    plan = build_plan(
        "greedy",
        "feasible",
        [],
        []
    )

    result = calculate_kpis(
        plan,
        [resource]
    )

    assert result["on_time_pct"] == 0.0

    assert result["total_lateness_hours"] == 0.0

    assert result["resource_utilization_pct"] == 0.0


def test_infeasible_schedule(example):

    first, _, resource, _ = example

    plan = build_plan(
        "cp_sat",
        "infeasible",
        [],
        [
            make_unscheduled(
                first,
                "No feasible solution"
            )
        ]
    )

    result = calculate_kpis(
        plan,
        [resource]
    )

    assert result["plan_status"] == "infeasible"

    assert result["scheduled_tasks"] == 0

    assert result["unscheduled_count"] == 1

    assert result["on_time_pct"] == 0.0


def test_unknown_resource(example):

    first, _, resource, _ = example

    assignment = make_assignment(
        first,
        resource,
        540
    )

    assignment["resource_id"] = "UNKNOWN"

    plan = build_plan(
        "greedy",
        "feasible",
        [assignment],
        []
    )

    with pytest.raises(ValueError):

        calculate_kpis(
            plan,
            [resource]
        )


def test_overlapping_assignments(example):

    first, second, resource, _ = example

    plan = build_plan(
        "greedy",
        "feasible",
        [
            make_assignment(first, resource, 540),
            make_assignment(second, resource, 570)
        ],
        []
    )

    with pytest.raises(ValueError):

        calculate_kpis(
            plan,
            [resource]
        )


def test_outside_shift(example):

    first, _, resource, _ = example

    plan = build_plan(
        "greedy",
        "feasible",
        [
            make_assignment(
                first,
                resource,
                700
            )
        ],
        []
    )

    with pytest.raises(ValueError):

        calculate_kpis(
            plan,
            [resource]
        )


def test_sample_greedy_kpis():

    tasks, resources = load_inputs()

    plan = greedy_schedule(
        tasks,
        resources
    )

    result = calculate_kpis(
        plan,
        resources
    )

    assert result["scheduled_tasks"] == 10

    assert 0 <= result["on_time_pct"] <= 100

    assert result["resource_utilization_pct"] == 46.97


def test_sample_cp_sat_kpis():

    tasks, resources = load_inputs()

    plan = cp_sat_schedule(
        tasks,
        resources
    )

    result = calculate_kpis(
        plan,
        resources
    )

    assert result["scheduled_tasks"] == 10

    assert result["resource_utilization_pct"] == 46.97

    assert result["weighted_lateness_min"] == (
        plan["weighted_lateness_min"]
    )
