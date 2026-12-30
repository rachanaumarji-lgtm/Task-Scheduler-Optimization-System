import pytest

from task_scheduler.models import (
    Task,
    Resource
)

from task_scheduler.data_loader import load_inputs

from task_scheduler.greedy import (
    earliest_available_slot,
    greedy_schedule
)


@pytest.fixture
def sample_inputs():

    return load_inputs()


def make_resource():

    return Resource(
        resource_id="R001",
        name="Developer",
        skills=frozenset({"backend"}),
        shift_start_min=540,
        shift_end_min=720
    )


def test_slot_before_booking():

    resource = make_resource()

    start = earliest_available_slot(
        resource,
        duration_min=30,
        ready_time=540,
        bookings=[(600, 660)]
    )

    assert start == 540


def test_slot_between_bookings():

    resource = make_resource()

    start = earliest_available_slot(
        resource,
        duration_min=30,
        ready_time=540,
        bookings=[
            (540, 570),
            (630, 660)
        ]
    )

    assert start == 570


def test_slot_exceeds_shift():

    resource = make_resource()

    assert earliest_available_slot(
        resource,
        duration_min=90,
        ready_time=660,
        bookings=[]
    ) is None


def test_complete_sample_schedule(sample_inputs):

    tasks, resources = sample_inputs

    plan = greedy_schedule(
        tasks,
        resources
    )

    assert plan["status"] == "feasible"

    assert plan["scheduled_tasks"] == 10

    assert plan["unscheduled_count"] == 0


def test_skill_compatibility(sample_inputs):

    tasks, resources = sample_inputs

    plan = greedy_schedule(
        tasks,
        resources
    )

    resource_map = {
        resource.resource_id: resource
        for resource in resources
    }

    for assignment in plan["assignments"]:

        resource = resource_map[
            assignment["resource_id"]
        ]

        assert (
            assignment["required_skill"]
            in resource.skills
        )


def test_dependency_order(sample_inputs):

    tasks, resources = sample_inputs

    plan = greedy_schedule(
        tasks,
        resources
    )

    assignments = {
        item["task_id"]: item
        for item in plan["assignments"]
    }

    for task in tasks:

        for dependency in task.dependencies:

            assert (
                assignments[dependency]["end_min"]
                <= assignments[task.task_id]["start_min"]
            )


def test_no_resource_overlap(sample_inputs):

    tasks, resources = sample_inputs

    plan = greedy_schedule(
        tasks,
        resources
    )

    for resource in resources:

        assignments = sorted(
            [
                item
                for item in plan["assignments"]
                if item["resource_id"] == resource.resource_id
            ],
            key=lambda item: item["start_min"]
        )

        for first, second in zip(
            assignments,
            assignments[1:]
        ):

            assert (
                first["end_min"]
                <= second["start_min"]
            )


def test_priority_tie_breaking():

    resource = make_resource()

    tasks = [
        Task(
            "LOW",
            "Low priority",
            60,
            720,
            1,
            "backend"
        ),
        Task(
            "HIGH",
            "High priority",
            60,
            720,
            5,
            "backend"
        )
    ]

    plan = greedy_schedule(
        tasks,
        [resource]
    )

    assert (
        plan["assignments"][0]["task_id"]
        == "HIGH"
    )


def test_missing_skill():

    resource = make_resource()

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

    plan = greedy_schedule(
        tasks,
        [resource]
    )

    assert plan["status"] == "partial"

    assert plan["scheduled_tasks"] == 0

    assert plan["unscheduled_count"] == 1


def test_impossible_shift():

    resource = make_resource()

    tasks = [
        Task(
            "T001",
            "Long Task",
            240,
            900,
            3,
            "backend"
        )
    ]

    plan = greedy_schedule(
        tasks,
        [resource]
    )

    assert plan["unscheduled_count"] == 1


def test_blocked_dependency():

    resource = make_resource()

    tasks = [
        Task(
            "T001",
            "Design",
            60,
            720,
            3,
            "design"
        ),
        Task(
            "T002",
            "Development",
            60,
            720,
            3,
            "backend",
            ("T001",)
        )
    ]

    plan = greedy_schedule(
        tasks,
        [resource]
    )

    assert plan["scheduled_tasks"] == 0

    assert plan["unscheduled_count"] == 2

    assert "prerequisite" in (
        plan["unscheduled_tasks"][1]["reason"]
    )


def test_weighted_lateness():

    resource = make_resource()

    tasks = [
        Task(
            "T001",
            "Backend Task",
            90,
            600,
            4,
            "backend"
        )
    ]

    plan = greedy_schedule(
        tasks,
        [resource]
    )

    assignment = plan["assignments"][0]

    assert assignment["end_min"] == 630

    assert assignment["lateness_min"] == 30

    assert assignment["weighted_lateness"] == 120

    assert plan["weighted_lateness_min"] == 120
