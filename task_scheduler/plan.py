from task_scheduler.models import format_time


def make_assignment(task, resource, start_min):

    end_min = (
        start_min + task.duration_min
    )

    lateness = max(
        0,
        end_min - task.deadline_min
    )

    return {
        "task_id": task.task_id,
        "task_name": task.name,
        "resource_id": resource.resource_id,
        "resource_name": resource.name,
        "required_skill": task.required_skill,
        "dependencies": list(task.dependencies),

        "start_min": start_min,
        "end_min": end_min,

        "start_time": format_time(start_min),
        "end_time": format_time(end_min),

        "duration_min": task.duration_min,
        "deadline_min": task.deadline_min,
        "priority": task.priority,
        "lateness_min": lateness,

        "weighted_lateness": (
            lateness * task.priority
        ),

        "on_time": lateness == 0
    }


def make_unscheduled(task, reason):

    return {
        "task_id": task.task_id,
        "task_name": task.name,
        "reason": reason
    }


def build_plan(
    engine,
    status,
    assignments,
    unscheduled_tasks
):

    assignments = sorted(
        assignments,
        key=lambda item: (
            item["resource_id"],
            item["start_min"],
            item["task_id"]
        )
    )

    unscheduled_tasks = sorted(
        unscheduled_tasks,
        key=lambda item: item["task_id"]
    )

    if assignments:

        makespan = (
            max(
                item["end_min"]
                for item in assignments
            )
            - min(
                item["start_min"]
                for item in assignments
            )
        )

    else:
        makespan = 0

    return {
        "engine": engine,
        "status": status,

        "total_tasks": (
            len(assignments)
            + len(unscheduled_tasks)
        ),

        "scheduled_tasks": len(assignments),

        "unscheduled_count": len(
            unscheduled_tasks
        ),

        "weighted_lateness_min": sum(
            item["weighted_lateness"]
            for item in assignments
        ),

        "makespan_min": makespan,

        "assignments": assignments,

        "unscheduled_tasks": unscheduled_tasks
    }


def print_plan(plan):

    print("=" * 75)
    print("TASK SCHEDULING REPORT")
    print("=" * 75)

    print("\nEngine:", plan["engine"])
    print("Status:", plan["status"])
    print("Total tasks:", plan["total_tasks"])
    print("Scheduled tasks:", plan["scheduled_tasks"])

    print(
        "Unscheduled tasks:",
        plan["unscheduled_count"]
    )

    print(
        "Weighted lateness:",
        plan["weighted_lateness_min"]
    )

    print(
        "Makespan:",
        plan["makespan_min"],
        "minutes"
    )

    print("\nTASK ASSIGNMENTS:")

    for item in plan["assignments"]:

        status = (
            "ON TIME"
            if item["on_time"]
            else f'LATE BY {item["lateness_min"]} MIN'
        )

        print(
            item["task_id"],
            "|", item["task_name"],
            "|", item["resource_id"],
            "|", item["start_time"],
            "-", item["end_time"],
            "|", status
        )

    if plan["unscheduled_tasks"]:

        print("\nUNSCHEDULED TASKS:")

        for item in plan["unscheduled_tasks"]:

            print(
                item["task_id"],
                "|",
                item["reason"]
            )

    print("=" * 75)
