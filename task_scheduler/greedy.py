from task_scheduler.data_loader import (
    load_inputs,
    validate_inputs
)

from task_scheduler.plan import (
    make_assignment,
    make_unscheduled,
    build_plan,
    print_plan
)


def earliest_available_slot(
    resource,
    duration_min,
    ready_time,
    bookings
):
    """Find the earliest feasible gap in a resource shift."""

    start = max(
        resource.shift_start_min,
        ready_time
    )

    for booked_start, booked_end in sorted(bookings):

        if booked_end <= start:
            continue

        if start + duration_min <= booked_start:
            break

        start = booked_end

    end = start + duration_min

    if end > resource.shift_end_min:
        return None

    return start


def choose_best_slot(
    task,
    resources,
    ready_time,
    bookings
):
    """Choose the best feasible resource for a task."""

    candidates = []

    for resource in resources:

        if not resource.supports(task):
            continue

        start = earliest_available_slot(
            resource,
            task.duration_min,
            ready_time,
            bookings[resource.resource_id]
        )

        if start is None:
            continue

        end = start + task.duration_min

        lateness = max(
            0,
            end - task.deadline_min
        )

        weighted_lateness = (
            lateness * task.priority
        )

        candidates.append({
            "resource": resource,
            "start_min": start,
            "end_min": end,
            "lateness_min": lateness,
            "weighted_lateness": weighted_lateness
        })

    if not candidates:
        return None

    return min(
        candidates,
        key=lambda item: (
            item["weighted_lateness"],
            item["end_min"],
            item["start_min"],
            item["resource"].resource_id
        )
    )


def greedy_schedule(tasks, resources):

    validate_inputs(
        tasks,
        resources
    )

    remaining = {
        task.task_id: task
        for task in tasks
    }

    scheduled = {}

    unscheduled = {}

    bookings = {
        resource.resource_id: []
        for resource in resources
    }

    while remaining:

        # Remove tasks blocked by unassigned prerequisites.
        blocked = []

        for task in remaining.values():

            if any(
                dependency in unscheduled
                for dependency in task.dependencies
            ):

                blocked.append(task)

        for task in blocked:

            unscheduled[task.task_id] = (
                make_unscheduled(
                    task,
                    "A prerequisite task could not be scheduled."
                )
            )

            del remaining[task.task_id]

        if not remaining:
            break

        ready_tasks = [
            task
            for task in remaining.values()
            if all(
                dependency in scheduled
                for dependency in task.dependencies
            )
        ]

        if not ready_tasks:

            if blocked:
                continue

            raise ValueError(
                "No ready tasks found."
            )

        options = []

        for task in ready_tasks:

            ready_time = max(
                (
                    scheduled[dependency]["end_min"]
                    for dependency in task.dependencies
                ),
                default=0
            )

            compatible_resources = [
                resource
                for resource in resources
                if resource.supports(task)
            ]

            if not compatible_resources:

                unscheduled[task.task_id] = (
                    make_unscheduled(
                        task,
                        "No resource has the required skill."
                    )
                )

                del remaining[task.task_id]

                continue

            best_slot = choose_best_slot(
                task,
                compatible_resources,
                ready_time,
                bookings
            )

            if best_slot is None:

                unscheduled[task.task_id] = (
                    make_unscheduled(
                        task,
                        "No feasible slot within resource shifts."
                    )
                )

                del remaining[task.task_id]

                continue

            slack = (
                task.deadline_min
                - best_slot["end_min"]
            )

            options.append((
                slack,
                -task.priority,
                task.deadline_min,
                best_slot["end_min"],
                task.task_id,
                task,
                best_slot
            ))

        if not options:
            continue

        # Prefer smaller slack and higher priority.
        selected = min(
            options,
            key=lambda item: item[:5]
        )

        task = selected[5]
        slot = selected[6]

        resource = slot["resource"]

        assignment = make_assignment(
            task,
            resource,
            slot["start_min"]
        )

        scheduled[task.task_id] = assignment

        bookings[resource.resource_id].append((
            assignment["start_min"],
            assignment["end_min"]
        ))

        bookings[resource.resource_id].sort()

        del remaining[task.task_id]

    status = (
        "feasible"
        if not unscheduled
        else "partial"
    )

    return build_plan(
        engine="greedy",
        status=status,
        assignments=list(scheduled.values()),
        unscheduled_tasks=list(unscheduled.values())
    )


if __name__ == "__main__":

    import json

    from pathlib import Path

    tasks, resources = load_inputs()

    plan = greedy_schedule(
        tasks,
        resources
    )

    print_plan(plan)

    output_directory = Path("artifacts")

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        output_directory / "greedy_plan.json"
    )

    output_path.write_text(
        json.dumps(plan, indent=4),
        encoding="utf-8"
    )

    print("\nPlan saved to:", output_path)
