import pytest

from task_scheduler.models import Task, Resource
from task_scheduler.data_loader import load_inputs
from task_scheduler.greedy import greedy_schedule
from task_scheduler.cp_sat import cp_sat_schedule


@pytest.fixture(
    params=[greedy_schedule, cp_sat_schedule],
    ids=["greedy", "cp_sat"],
)
def scheduler(request):
    return request.param


def assert_feasible_plan(plan, tasks, resources):
    assignments = plan["assignments"]

    task_map = {task.task_id: task for task in tasks}
    resource_map = {
        resource.resource_id: resource
        for resource in resources
    }

    assignment_map = {
        assignment["task_id"]: assignment
        for assignment in assignments
    }

    # Every task must be scheduled exactly once.
    assert len(assignments) == len(tasks)
    assert len(assignment_map) == len(tasks)
    assert set(assignment_map) == set(task_map)
    assert plan["unscheduled_count"] == 0

    bookings = {}

    for assignment in assignments:
        task = task_map[assignment["task_id"]]
        resource = resource_map[assignment["resource_id"]]

        start = assignment["start_min"]
        end = assignment["end_min"]

        # Skill matching.
        assert task.required_skill in resource.skills

        # Correct task duration.
        assert end - start == task.duration_min

        # Shift-window feasibility.
        assert start >= resource.shift_start_min
        assert end <= resource.shift_end_min

        # Dependency order.
        for dependency in task.dependencies:
            predecessor = assignment_map[dependency]
            assert predecessor["end_min"] <= start

        # Lateness calculation.
        expected_lateness = max(0, end - task.deadline_min)

        assert assignment["lateness_min"] == expected_lateness

        assert assignment["weighted_lateness"] == (
            expected_lateness * task.priority
        )

        bookings.setdefault(
            resource.resource_id, []
        ).append((start, end))

    # No overlapping tasks on the same resource.
    for intervals in bookings.values():
        intervals.sort()

        for previous, current in zip(
            intervals, intervals[1:]
        ):
            assert previous[1] <= current[0]


def test_baseline_feasibility(scheduler):
    tasks, resources = load_inputs()

    plan = scheduler(tasks, resources)

    assert_feasible_plan(plan, tasks, resources)


def test_dependency_order(scheduler):
    tasks = [
        Task("T1", "Design", 60, 600, 5, "design"),
        Task(
            "T2", "Development", 60, 660,
            5, "backend", ("T1",)
        ),
    ]

    resources = [
        Resource(
            "R1", "Designer",
            frozenset({"design"}), 540, 600
        ),
        Resource(
            "R2", "Developer",
            frozenset({"backend"}), 600, 660
        ),
    ]

    plan = scheduler(tasks, resources)

    assert_feasible_plan(plan, tasks, resources)

    assignments = {
        a["task_id"]: a for a in plan["assignments"]
    }

    assert assignments["T1"]["end_min"] <= (
        assignments["T2"]["start_min"]
    )


def test_skill_matching(scheduler):
    tasks = [
        Task("T1", "API Development", 60, 720, 5, "backend")
    ]

    resources = [
        Resource(
            "R1", "Designer",
            frozenset({"design"}), 480, 900
        ),
        Resource(
            "R2", "Developer",
            frozenset({"backend"}), 540, 900
        ),
    ]

    plan = scheduler(tasks, resources)

    assert_feasible_plan(plan, tasks, resources)

    assert plan["assignments"][0]["resource_id"] == "R2"


def test_shift_boundary(scheduler):
    tasks = [
        Task("T1", "Testing", 60, 600, 4, "testing")
    ]

    resources = [
        Resource(
            "R1", "Tester",
            frozenset({"testing"}), 540, 600
        )
    ]

    plan = scheduler(tasks, resources)

    assert_feasible_plan(plan, tasks, resources)

    assignment = plan["assignments"][0]

    assert assignment["start_min"] == 540
    assert assignment["end_min"] == 600


def test_no_resource_overlap(scheduler):
    tasks = [
        Task("T1", "Task One", 60, 660, 5, "backend"),
        Task("T2", "Task Two", 60, 660, 3, "backend"),
    ]

    resources = [
        Resource(
            "R1", "Developer",
            frozenset({"backend"}), 540, 660
        )
    ]

    plan = scheduler(tasks, resources)

    assert_feasible_plan(plan, tasks, resources)


def test_soft_deadline(scheduler):
    tasks = [
        Task("T1", "Development", 90, 600, 5, "backend")
    ]

    resources = [
        Resource(
            "R1", "Developer",
            frozenset({"backend"}), 540, 720
        )
    ]

    plan = scheduler(tasks, resources)

    assert_feasible_plan(plan, tasks, resources)

    assert plan["assignments"][0]["lateness_min"] >= 30


def test_missing_skill_and_blocked_dependency(scheduler):
    tasks = [
        Task("T1", "Design", 60, 720, 5, "design"),
        Task(
            "T2", "Development", 60, 840,
            4, "backend", ("T1",)
        ),
    ]

    resources = [
        Resource(
            "R1", "Developer",
            frozenset({"backend"}), 540, 900
        )
    ]

    plan = scheduler(tasks, resources)

    assert len(plan["assignments"]) == 0
    assert plan["unscheduled_count"] == 2

    assert plan["status"] in {"partial", "infeasible"}


def test_insufficient_shift_duration(scheduler):
    tasks = [
        Task("T1", "Development", 120, 840, 5, "backend")
    ]

    resources = [
        Resource(
            "R1", "Developer",
            frozenset({"backend"}), 540, 600
        )
    ]

    plan = scheduler(tasks, resources)

    assert len(plan["assignments"]) == 0
    assert plan["unscheduled_count"] == 1

    assert plan["status"] in {"partial", "infeasible"}
