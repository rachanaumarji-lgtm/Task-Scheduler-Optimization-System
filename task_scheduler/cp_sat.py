import math

from ortools.sat.python import cp_model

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


HORIZON = 1440


def cp_sat_schedule(
    tasks,
    resources,
    time_limit_seconds=10.0
):

    validate_inputs(
        tasks,
        resources
    )

    time_limit_seconds = float(
        time_limit_seconds
    )

    if (
        not math.isfinite(time_limit_seconds)
        or time_limit_seconds <= 0
    ):

        raise ValueError(
            "Solver time limit must be positive and finite."
        )

    model = cp_model.CpModel()

    starts = {}
    ends = {}
    lateness_variables = {}

    assignments = {}

    eligible_resources = {}

    resource_intervals = {
        resource.resource_id: []
        for resource in resources
    }

    # Create scheduling variables for each task.
    for task in tasks:

        task_id = task.task_id

        start = model.NewIntVar(
            0,
            HORIZON,
            f"start_{task_id}"
        )

        end = model.NewIntVar(
            0,
            HORIZON,
            f"end_{task_id}"
        )

        starts[task_id] = start
        ends[task_id] = end

        model.Add(
            end == start + task.duration_min
        )

        possible_assignments = []

        eligible_resources[task_id] = []

        for resource in resources:

            # Only create variables for qualified resources.
            if not resource.supports(task):
                continue

            if task.duration_min > resource.available_minutes:
                continue

            resource_id = resource.resource_id

            assigned = model.NewBoolVar(
                f"assign_{task_id}_{resource_id}"
            )

            assignments[
                (task_id, resource_id)
            ] = assigned

            eligible_resources[task_id].append(
                resource
            )

            interval = model.NewOptionalIntervalVar(
                start,
                task.duration_min,
                end,
                assigned,
                f"interval_{task_id}_{resource_id}"
            )

            possible_assignments.append(
                assigned
            )

            resource_intervals[resource_id].append(
                interval
            )

            # Apply shift constraints only if this
            # resource is selected.
            model.Add(
                start >= resource.shift_start_min
            ).OnlyEnforceIf(assigned)

            model.Add(
                end <= resource.shift_end_min
            ).OnlyEnforceIf(assigned)

        # Every task must have exactly one active assignment.
        if possible_assignments:

            model.AddExactlyOne(
                possible_assignments
            )

        else:

            # An empty disjunction makes the model
            # infeasible if no resource can perform a task.
            model.AddBoolOr([])

        lateness = model.NewIntVar(
            0,
            HORIZON,
            f"lateness_{task_id}"
        )

        model.AddMaxEquality(
            lateness,
            [
                end - task.deadline_min,
                0
            ]
        )

        lateness_variables[task_id] = lateness

    # Enforce resource no-overlap constraints.
    for intervals in resource_intervals.values():

        if intervals:

            model.AddNoOverlap(
                intervals
            )

    # Enforce dependency precedence constraints.
    for task in tasks:

        for dependency in task.dependencies:

            model.Add(
                starts[task.task_id]
                >= ends[dependency]
            )

    # Minimize total weighted lateness.
    model.Minimize(
        sum(
            task.priority
            * lateness_variables[task.task_id]
            for task in tasks
        )
    )

    solver = cp_model.CpSolver()

    solver.parameters.max_time_in_seconds = (
        time_limit_seconds
    )

    # A single worker keeps this small demonstration
    # more reproducible.
    solver.parameters.num_search_workers = 1

    solver.parameters.random_seed = 42

    status = solver.Solve(model)

    solver_status = solver.StatusName(
        status
    )

    status_mapping = {
        cp_model.OPTIMAL: "optimal",
        cp_model.FEASIBLE: "feasible",
        cp_model.INFEASIBLE: "infeasible",
        cp_model.MODEL_INVALID: "model_invalid",
        cp_model.UNKNOWN: "unknown"
    }

    status_name = status_mapping.get(
        status,
        "unknown"
    )

    output_assignments = []
    unscheduled_tasks = []

    has_solution = status in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE
    )

    if has_solution:

        for task in tasks:

            task_id = task.task_id

            for resource in eligible_resources[task_id]:

                variable = assignments[
                    (task_id, resource.resource_id)
                ]

                if solver.Value(variable):

                    assignment = make_assignment(
                        task,
                        resource,
                        solver.Value(
                            starts[task_id]
                        )
                    )

                    output_assignments.append(
                        assignment
                    )

                    break

    else:

        for task in tasks:

            if not eligible_resources[task.task_id]:

                reason = (
                    "No qualified resource has a "
                    "shift long enough for this task."
                )

            elif status == cp_model.INFEASIBLE:

                reason = (
                    "No complete feasible schedule "
                    "exists under the current constraints."
                )

            else:

                reason = (
                    "The solver did not return "
                    "a feasible schedule."
                )

            unscheduled_tasks.append(
                make_unscheduled(
                    task,
                    reason
                )
            )

    plan = build_plan(
        engine="cp_sat",
        status=status_name,
        assignments=output_assignments,
        unscheduled_tasks=unscheduled_tasks
    )

    plan.update({
        "solver_status": solver_status,

        "objective_value": (
            solver.ObjectiveValue()
            if has_solution
            else None
        ),

        "best_objective_bound": (
            solver.BestObjectiveBound()
            if has_solution
            else None
        ),

        "solve_time_seconds": solver.WallTime(),

        "time_limit_seconds": time_limit_seconds,

        "proven_optimal": (
            status == cp_model.OPTIMAL
        )
    })

    return plan


if __name__ == "__main__":

    import json

    from pathlib import Path

    tasks, resources = load_inputs()

    plan = cp_sat_schedule(
        tasks,
        resources,
        time_limit_seconds=10
    )

    print_plan(plan)

    print("\nSolver status:", plan["solver_status"])

    print(
        "Objective value:",
        plan["objective_value"]
    )

    print(
        "Best objective bound:",
        plan["best_objective_bound"]
    )

    print(
        "Solve time:",
        round(
            plan["solve_time_seconds"],
            4
        ),
        "seconds"
    )

    print(
        "Proven optimal:",
        plan["proven_optimal"]
    )

    directory = Path("artifacts")

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        directory / "cp_sat_plan.json"
    )

    output_path.write_text(
        json.dumps(plan, indent=4),
        encoding="utf-8"
    )

    print("\nPlan saved to:", output_path)
