from dataclasses import replace

import pytest

from task_scheduler.models import (
    Task,
    format_time
)

from task_scheduler.data_loader import (
    load_inputs,
    load_tasks,
    validate_inputs,
    input_summary
)


@pytest.fixture
def inputs():

    return load_inputs()


def test_sample_dataset(inputs):

    tasks, resources = inputs

    assert len(tasks) == 10
    assert len(resources) == 4

    assert validate_inputs(
        tasks,
        resources
    ) is True


def test_task_values(inputs):

    tasks, _ = inputs

    task = tasks[0]

    assert task.task_id == "T001"
    assert task.duration_min == 90
    assert task.deadline_min == 660
    assert task.priority == 5


def test_resource_skill_matching(inputs):

    tasks, resources = inputs

    assert resources[0].supports(tasks[0])

    assert not resources[1].supports(tasks[0])


def test_time_format():

    assert format_time(540) == "09:00"
    assert format_time(720) == "12:00"
    assert format_time(1020) == "17:00"


def test_invalid_duration(inputs):

    tasks, resources = inputs

    tasks[0] = replace(
        tasks[0],
        duration_min=0
    )

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_invalid_deadline(inputs):

    tasks, resources = inputs

    tasks[0] = replace(
        tasks[0],
        deadline_min=1500
    )

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_invalid_priority(inputs):

    tasks, resources = inputs

    tasks[0] = replace(
        tasks[0],
        priority=0
    )

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_invalid_shift(inputs):

    tasks, resources = inputs

    resources[0] = replace(
        resources[0],
        shift_end_min=500
    )

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_duplicate_task_ids(inputs):

    tasks, resources = inputs

    tasks.append(tasks[0])

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_duplicate_resource_ids(inputs):

    tasks, resources = inputs

    resources.append(resources[0])

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_unknown_dependency(inputs):

    tasks, resources = inputs

    tasks[0] = replace(
        tasks[0],
        dependencies=("UNKNOWN",)
    )

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_dependency_cycle(inputs):

    tasks, resources = inputs

    tasks[0] = replace(
        tasks[0],
        dependencies=("T004",)
    )

    with pytest.raises(ValueError):

        validate_inputs(tasks, resources)


def test_missing_csv_columns(tmp_path):

    path = tmp_path / "invalid_tasks.csv"

    path.write_text(
        "task_id,name\nT001,Example\n",
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        load_tasks(path)


def test_unmatched_skill_reporting(inputs):

    tasks, resources = inputs

    tasks.append(
        Task(
            task_id="T011",
            name="Data Science Task",
            duration_min=60,
            deadline_min=1000,
            priority=3,
            required_skill="data_science"
        )
    )

    assert validate_inputs(tasks, resources)

    summary = input_summary(
        tasks,
        resources
    )

    assert summary[
        "tasks_without_qualified_resources"
    ] == ["T011"]
