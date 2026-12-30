import csv

from collections import defaultdict, deque
from pathlib import Path

from task_scheduler.models import (
    Task,
    Resource,
    format_time
)


TASK_COLUMNS = {
    "task_id",
    "name",
    "duration_min",
    "deadline_min",
    "priority",
    "required_skill",
    "dependencies"
}


RESOURCE_COLUMNS = {
    "resource_id",
    "name",
    "skills",
    "shift_start_min",
    "shift_end_min"
}


def split_values(value):
    """Split pipe-separated CSV values."""

    return tuple(
        item.strip()
        for item in value.split("|")
        if item.strip()
    )


def read_csv(path, required_columns):

    with open(
        path,
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        missing = required_columns - set(
            reader.fieldnames or []
        )

        if missing:

            raise ValueError(
                f"Missing CSV columns in {path}: "
                f"{sorted(missing)}"
            )

        rows = list(reader)

        for row in rows:

            if any(
                row.get(column) is None
                for column in required_columns
            ):

                raise ValueError(
                    f"Incomplete CSV row in {path}"
                )

        return rows


def load_tasks(path):

    rows = read_csv(
        path,
        TASK_COLUMNS
    )

    tasks = []

    for row in rows:

        tasks.append(
            Task(
                task_id=row["task_id"].strip(),
                name=row["name"].strip(),
                duration_min=int(row["duration_min"]),
                deadline_min=int(row["deadline_min"]),
                priority=int(row["priority"]),
                required_skill=(
                    row["required_skill"].strip().lower()
                ),
                dependencies=split_values(
                    row["dependencies"]
                )
            )
        )

    return tasks


def load_resources(path):

    rows = read_csv(
        path,
        RESOURCE_COLUMNS
    )

    resources = []

    for row in rows:

        resources.append(
            Resource(
                resource_id=row["resource_id"].strip(),
                name=row["name"].strip(),
                skills=frozenset(
                    skill.lower()
                    for skill in split_values(
                        row["skills"]
                    )
                ),
                shift_start_min=int(
                    row["shift_start_min"]
                ),
                shift_end_min=int(
                    row["shift_end_min"]
                )
            )
        )

    return resources


def validate_dependencies(tasks):

    task_ids = {
        task.task_id
        for task in tasks
    }

    in_degree = {
        task.task_id: 0
        for task in tasks
    }

    outgoing = defaultdict(list)

    for task in tasks:

        for dependency in task.dependencies:

            if dependency not in task_ids:

                raise ValueError(
                    f"Unknown dependency {dependency} "
                    f"for task {task.task_id}"
                )

            outgoing[dependency].append(
                task.task_id
            )

            in_degree[task.task_id] += 1

    queue = deque(
        task_id
        for task_id, count in in_degree.items()
        if count == 0
    )

    processed = 0

    while queue:

        current = queue.popleft()

        processed += 1

        for dependent in outgoing[current]:

            in_degree[dependent] -= 1

            if in_degree[dependent] == 0:
                queue.append(dependent)

    if processed != len(tasks):

        raise ValueError(
            "Task dependency graph contains a cycle."
        )


def validate_inputs(tasks, resources):

    task_ids = [
        task.task_id
        for task in tasks
    ]

    resource_ids = [
        resource.resource_id
        for resource in resources
    ]

    if len(task_ids) != len(set(task_ids)):
        raise ValueError("Duplicate task IDs.")

    if len(resource_ids) != len(set(resource_ids)):
        raise ValueError("Duplicate resource IDs.")

    if not resources:
        raise ValueError("At least one resource is required.")

    for task in tasks:

        if not task.task_id or not task.name:

            raise ValueError(
                "Task ID and name cannot be empty."
            )

        if task.duration_min <= 0:

            raise ValueError(
                f"Invalid duration for {task.task_id}"
            )

        if not 0 <= task.deadline_min <= 1440:

            raise ValueError(
                f"Invalid deadline for {task.task_id}"
            )

        if task.priority <= 0:

            raise ValueError(
                f"Invalid priority for {task.task_id}"
            )

        if not task.required_skill:

            raise ValueError(
                f"Missing required skill for {task.task_id}"
            )

        if len(task.dependencies) != len(
            set(task.dependencies)
        ):

            raise ValueError(
                f"Duplicate dependencies for {task.task_id}"
            )

    for resource in resources:

        if not resource.resource_id or not resource.name:

            raise ValueError(
                "Resource ID and name cannot be empty."
            )

        if not resource.skills:

            raise ValueError(
                f"No skills for {resource.resource_id}"
            )

        if not (
            0 <= resource.shift_start_min
            < resource.shift_end_min <= 1440
        ):

            raise ValueError(
                f"Invalid shift for {resource.resource_id}"
            )

    validate_dependencies(tasks)

    return True


def load_inputs(data_dir="data"):

    directory = Path(data_dir)

    tasks = load_tasks(
        directory / "tasks.csv"
    )

    resources = load_resources(
        directory / "resources.csv"
    )

    validate_inputs(
        tasks,
        resources
    )

    return tasks, resources


def input_summary(tasks, resources):

    return {
        "total_tasks": len(tasks),

        "total_resources": len(resources),

        "total_workload_minutes": sum(
            task.duration_min
            for task in tasks
        ),

        "total_available_minutes": sum(
            resource.available_minutes
            for resource in resources
        ),

        "dependency_count": sum(
            len(task.dependencies)
            for task in tasks
        ),

        "tasks_without_qualified_resources": [
            task.task_id
            for task in tasks
            if not any(
                resource.supports(task)
                for resource in resources
            )
        ]
    }


if __name__ == "__main__":

    tasks, resources = load_inputs()

    print("=" * 65)
    print("TASK SCHEDULER - INPUT DATA REPORT")
    print("=" * 65)

    print("\nTASKS:")

    for task in tasks:

        print(
            task.task_id,
            "|", task.name,
            "| Duration:", task.duration_min, "min",
            "| Deadline:", format_time(task.deadline_min),
            "| Priority:", task.priority,
            "| Skill:", task.required_skill,
            "| Dependencies:",
            ", ".join(task.dependencies) or "None"
        )

    print("\nRESOURCES:")

    for resource in resources:

        print(
            resource.resource_id,
            "|", resource.name,
            "| Skills:", ", ".join(sorted(resource.skills)),
            "| Shift:", format_time(resource.shift_start_min),
            "-", format_time(resource.shift_end_min)
        )

    print("\nINPUT SUMMARY:")

    for key, value in input_summary(
        tasks,
        resources
    ).items():

        print(f"{key}: {value}")

    print("\nInput validation successful.")

    print("=" * 65)
