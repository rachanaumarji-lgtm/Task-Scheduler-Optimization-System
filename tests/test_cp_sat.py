import pytest

from task_scheduler.models import (
    Task,
    Resource
)

from task_scheduler.data_loader import load_inputs

from task_scheduler.greedy import greedy_schedule

from task_scheduler.cp_sat import cp_sat_schedule


@pytest.fixture
def sample_inputs():

    return load_inputs()


@pytest.fixture
def sample_plan(sample_inputs):

    tasks, resources = sample_inputs

    return cp_sat_schedule(
        tasks,
        resources
    )


def make_resource():

    return Resource(
        "R001",
        "Developer",
        frozenset({"backend"}),
        540,
        720
    )


def test_complete_schedule(sample_plan):

    assert sample_plan["status"] in (
        "optimal",
        "feasible"
    )

    assert sample_plan["scheduled_tasks"] == 10

    assert sample_plan["unscheduled_count"] == 0


def test_skill_matching(sample_inputs, sample_plan):

    _, resources = sample_inputs

    resource_map = {
        resource.resource_id: resource
        for resource in resources
    }

    for assignment in sample_plan["assignments"]:

        resource = resource_map[
            assignment["resource_id"]
        ]

        assert (
            assignment["required_skill"]
            in resource.skills
        )


def test_shift_constraints(sample_inputs, sample_plan):

    _, resources = sample_inputs

    resource_map = {
        resource.resource_id: resource
        for resource in resources
    }

    for assignment in sample_plan["assignments"]:

        resource = resource_map[
            assignment["resource_id"]
        ]

        assert (
            assignment["start_min"]
            >= resource.shift_start_min
        )

        assert (
            assignment["end_min"]
            <= resource.shift_end_min
        )


def test_dependency_constraints(sample_inputs, sample_plan):

    tasks, _ = sample_inputs

    assignments = {
        item["task_id"]: item
        for item in sample_plan["assignments"]
    }

    for task in tasks:

        for dependency in task.dependencies:

            assert (
                assignments[dependency]["end_min"]
                <= assignments[task.task_id]["start_min"]
            )


def test_no_resource_overlap(sample_inputs, sample_plan):

    _, resources = sample_inputs

    for resource in resources:

        assigned = sorted(
            [
                item
                for item in sample_plan["assignments"]
                if item["resource_id"] == resource.resource_id
            ],
            key=lambda item: item["start_min"]
        )

        for first, second in zip(
            assigned,
            assigned[1:]
        ):

            assert (
                first["end_min"]
                <= second["start_min"]
            )


def test_optimal_weighted_lateness():

    resource = make_resource()

    tasks = [
        Task(
            "LOW",
            "Low priority",
            60,
            600,
            1,
            "backend"
        ),
        Task(
            "HIGH",
            "High priority",
            60,
            600,
            5,
            "backend"
        )
    ]

    plan = cp_sat_schedule(
        tasks,
        [resource]
    )

    assert plan["status"] == "optimal"

    assert plan["weighted_lateness_min"] == 60

    assert plan["assignments"][0]["task_id"] == "HIGH"


def test_missing_skill_infeasible():

    tasks = [
        Task(
            "T001",
            "Design Task",
            60,
            720,
            3,
            "design"
        )
    ]

    plan = cp_sat_schedule(
        tasks,
        [make_resource()]
    )

    assert plan["status"] == "infeasible"

    assert plan["scheduled_tasks"] == 0


def test_impossible_task_duration():

    tasks = [
        Task(
            "T001",
            "Long Task",
            300,
            900,
            3,
            "backend"
        )
    ]

    plan = cp_sat_schedule(
        tasks,
        [make_resource()]
    )

    assert plan["status"] == "infeasible"


def test_infeasible_dependency_chain():

    tasks = [
        Task(
            "T001",
            "First Task",
            120,
            720,
            3,
            "backend"
        ),
        Task(
            "T002",
            "Second Task",
            120,
            720,
            3,
            "backend",
            ("T001",)
        )
    ]

    plan = cp_sat_schedule(
        tasks,
        [make_resource()]
    )

    assert plan["status"] == "infeasible"


def test_empty_tasks():

    plan = cp_sat_schedule(
        [],
        [make_resource()]
    )

    assert plan["status"] == "optimal"

    assert plan["scheduled_tasks"] == 0


def test_invalid_timeout(sample_inputs):

    tasks, resources = sample_inputs

    with pytest.raises(ValueError):

        cp_sat_schedule(
            tasks,
            resources,
            time_limit_seconds=0
        )


def test_greedy_objective_comparison(sample_inputs, sample_plan):

    tasks, resources = sample_inputs

    greedy = greedy_schedule(
        tasks,
        resources
    )

    if sample_plan["proven_optimal"]:

        assert (
            sample_plan["weighted_lateness_min"]
            <= greedy["weighted_lateness_min"]
        )

    assert sample_plan["objective_value"] == pytest.approx(
        sample_plan["weighted_lateness_min"]
    )
