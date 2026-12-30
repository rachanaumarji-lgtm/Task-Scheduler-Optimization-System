from collections import defaultdict

from task_scheduler.data_loader import load_inputs
from task_scheduler.greedy import greedy_schedule
from task_scheduler.cp_sat import cp_sat_schedule


def calculate_kpis(plan, resources):
    """Calculate scheduling performance indicators."""

    assignments = plan["assignments"]

    unscheduled_tasks = plan["unscheduled_tasks"]

    total_tasks = (
        len(assignments)
        + len(unscheduled_tasks)
    )

    resource_map = {
        resource.resource_id: resource
        for resource in resources
    }

    grouped_assignments = defaultdict(list)

    seen_tasks = set()

    on_time_tasks = 0
    late_tasks = 0

    total_lateness = 0
    weighted_lateness = 0

    for assignment in assignments:

        task_id = assignment["task_id"]

        resource_id = assignment["resource_id"]

        if task_id in seen_tasks:

            raise ValueError(
                f"Duplicate assignment for {task_id}"
            )

        seen_tasks.add(task_id)

        if resource_id not in resource_map:

            raise ValueError(
                f"Unknown resource: {resource_id}"
            )

        resource = resource_map[resource_id]

        start = assignment["start_min"]
        end = assignment["end_min"]

        if not (
            resource.shift_start_min
            <= start < end
            <= resource.shift_end_min
        ):

            raise ValueError(
                f"Invalid shift interval for {task_id}"
            )

        if end - start != assignment["duration_min"]:

            raise ValueError(
                f"Duration mismatch for {task_id}"
            )

        lateness = max(
            0,
            end - assignment["deadline_min"]
        )

        total_lateness += lateness

        weighted_lateness += (
            lateness * assignment["priority"]
        )

        if lateness == 0:
            on_time_tasks += 1

        else:
            late_tasks += 1

        grouped_assignments[resource_id].append(
            assignment
        )

    utilization_details = []

    total_busy_minutes = 0
    total_available_minutes = 0

    for resource in resources:

        assigned = sorted(
            grouped_assignments[resource.resource_id],
            key=lambda item: item["start_min"]
        )

        for first, second in zip(
            assigned,
            assigned[1:]
        ):

            if first["end_min"] > second["start_min"]:

                raise ValueError(
                    f"Overlapping assignments for "
                    f"{resource.resource_id}"
                )

        busy_minutes = sum(
            item["end_min"] - item["start_min"]
            for item in assigned
        )

        available_minutes = (
            resource.available_minutes
        )

        idle_minutes = (
            available_minutes - busy_minutes
        )

        utilization = (
            100 * busy_minutes / available_minutes
            if available_minutes > 0
            else 0.0
        )

        utilization_details.append({
            "resource_id": resource.resource_id,
            "resource_name": resource.name,
            "assigned_tasks": len(assigned),
            "busy_minutes": busy_minutes,
            "available_minutes": available_minutes,
            "idle_minutes": idle_minutes,
            "utilization_pct": round(utilization, 2)
        })

        total_busy_minutes += busy_minutes

        total_available_minutes += available_minutes

    on_time_percentage = (
        100 * on_time_tasks / total_tasks
        if total_tasks > 0
        else 0.0
    )

    overall_utilization = (
        100 * total_busy_minutes
        / total_available_minutes
        if total_available_minutes > 0
        else 0.0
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
        "plan_status": plan["status"],

        "total_tasks": total_tasks,

        "scheduled_tasks": len(assignments),

        "unscheduled_count": len(
            unscheduled_tasks
        ),

        "on_time_tasks": on_time_tasks,

        "late_tasks": late_tasks,

        "on_time_pct": round(
            on_time_percentage,
            2
        ),

        "total_lateness_min": total_lateness,

        "total_lateness_hours": round(
            total_lateness / 60,
            2
        ),

        "weighted_lateness_min": weighted_lateness,

        "makespan_hours": round(
            makespan / 60,
            2
        ),

        "total_busy_minutes": total_busy_minutes,

        "total_available_minutes": total_available_minutes,

        "resource_utilization_pct": round(
            overall_utilization,
            2
        ),

        "resource_utilization": utilization_details
    }


def print_kpis(engine, kpis):

    print("=" * 65)

    print(
        "SCHEDULING KPIs -",
        engine.upper()
    )

    print("=" * 65)

    print("Plan status:", kpis["plan_status"])

    print("Total tasks:", kpis["total_tasks"])

    print("Scheduled tasks:", kpis["scheduled_tasks"])

    print("Unscheduled tasks:", kpis["unscheduled_count"])

    print(
        "On-time percentage:",
        f'{kpis["on_time_pct"]:.2f}%'
    )

    print(
        "Total lateness:",
        f'{kpis["total_lateness_hours"]:.2f} hours'
    )

    print(
        "Weighted lateness:",
        kpis["weighted_lateness_min"]
    )

    print(
        "Makespan:",
        f'{kpis["makespan_hours"]:.2f} hours'
    )

    print(
        "Overall resource utilization:",
        f'{kpis["resource_utilization_pct"]:.2f}%'
    )

    print("\nRESOURCE UTILIZATION:")

    for resource in kpis["resource_utilization"]:

        print(
            resource["resource_id"],
            "|", resource["resource_name"],
            "| Tasks:", resource["assigned_tasks"],
            "| Busy:", resource["busy_minutes"], "min",
            "| Utilization:",
            f'{resource["utilization_pct"]:.2f}%'
        )

    if kpis["unscheduled_count"]:

        print(
            "\nNote: Lateness is calculated only "
            "for scheduled tasks."
        )

    print("=" * 65)


if __name__ == "__main__":

    import json

    from pathlib import Path

    tasks, resources = load_inputs()

    greedy_plan = greedy_schedule(
        tasks,
        resources
    )

    cp_sat_plan = cp_sat_schedule(
        tasks,
        resources
    )

    greedy_kpis = calculate_kpis(
        greedy_plan,
        resources
    )

    cp_sat_kpis = calculate_kpis(
        cp_sat_plan,
        resources
    )

    print_kpis(
        "greedy",
        greedy_kpis
    )

    print_kpis(
        "cp_sat",
        cp_sat_kpis
    )

    report = {
        "greedy": greedy_kpis,
        "cp_sat": cp_sat_kpis
    }

    directory = Path("artifacts")

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = directory / "kpi_comparison.json"

    output_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nKPI report saved to:", output_path)
