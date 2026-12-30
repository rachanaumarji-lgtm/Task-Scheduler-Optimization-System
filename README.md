# Task Scheduler Optimization System

## Overview

A constraint-based task scheduling application that
optimizes task assignments according to resource skills,
task dependencies, priorities, deadlines and working
shift availability.

The application compares a greedy heuristic scheduler
with a CP-SAT optimization engine.

## Project Status

**Completed**

The core scheduling system, optimization engines, REST API, interactive dashboard, automated tests, and technical documentation are complete.

## Objectives

- Generate feasible task schedules.
- Respect task dependencies and resource skills.
- Prevent overlapping resource assignments.
- Minimize weighted task lateness.
- Compare greedy and CP-SAT scheduling approaches.
- Evaluate scheduling performance using KPIs.
- Visualize schedules through an interactive Gantt chart.
- Support what-if scheduling scenarios.

## Architecture

The system consists of CSV input processing, scheduling
engines, KPI calculation, SQLite run logging, a FastAPI
backend and a React dashboard.

See [System Architecture](docs/architecture.md) for
the complete system design.

## Algorithms and Techniques

- Greedy scheduling
- Dependency-aware task ordering
- Constraint programming
- CP-SAT optimization
- Skill-based resource matching
- Time interval scheduling
- Weighted objective optimization

## Technology Stack

### Backend

- Python
- Google OR-Tools
- FastAPI
- Uvicorn
- SQLite
- Pytest

### Frontend

- React
- Vite
- JavaScript
- CSS

## Scheduling Assumptions

The project initially models non-preemptive tasks
within a single-day scheduling horizon.

Deadlines are soft constraints, while dependencies,
resource compatibility and shift availability are
hard constraints.

## Input Dataset

The application uses two CSV datasets:

- data/tasks.csv
- data/resources.csv

### Task Schema

| Field | Description |
|---|---|
| task_id | Unique task identifier |
| name | Task name |
| duration_min | Task duration in minutes |
| deadline_min | Deadline in minutes from midnight |
| priority | Positive integer priority |
| required_skill | Required resource skill |
| dependencies | Pipe-separated prerequisite task IDs |

### Resource Schema

| Field | Description |
|---|---|
| resource_id | Unique resource identifier |
| name | Resource name |
| skills | Pipe-separated available skills |
| shift_start_min | Shift starting time |
| shift_end_min | Shift ending time |

The initial synthetic dataset contains 10 tasks and
4 resources with different skills and working shifts.

Input validation checks duplicate identifiers,
invalid durations, invalid shift windows, missing
dependencies and cyclic dependency graphs.

Tasks without qualified resources are reported
rather than silently discarded.

### Run Input Demonstration

```bash
python -m task_scheduler.data_loader
```

### Run Tests

```bash
python -m pytest -v
```

## Greedy Scheduling Engine

The greedy scheduler generates task assignments using
dependency-aware heuristic scheduling.

### Scheduling Features

- Task prerequisite validation
- Skill-compatible resource selection
- Available interval searching
- Resource shift enforcement
- Non-overlapping task assignments
- Deadline slack-based task prioritization
- Priority-based tie-breaking
- Estimated weighted lateness minimization
- Unscheduled task reporting
- Blocked dependency handling

### Plan Output

Each assignment contains:

- Task and resource identifiers
- Start and finish times
- Duration and deadline
- Task priority
- Lateness and weighted lateness
- On-time completion status

The scheduler returns a complete feasible plan when
all tasks are assigned. Otherwise, it returns a partial
plan with reasons for unassigned tasks.

The heuristic does not guarantee global optimality
or prove that an incomplete schedule is infeasible.

### Run the Greedy Scheduler

```bash
python -m task_scheduler.greedy
```

The generated schedule is saved to:

artifacts/greedy_plan.json

## CP-SAT Optimization Engine

The constraint-based scheduling engine uses Google
OR-Tools CP-SAT to minimize total weighted lateness.

### Optimization Features

- Integer task start and finish variables
- Boolean resource assignment variables
- Optional scheduling intervals
- Exactly one resource assignment per task
- Skill-compatible resource selection
- Resource shift restrictions
- Resource no-overlap constraints
- Task dependency precedence constraints

### Objective Function

Minimize the sum of task priority multiplied by
positive deadline lateness across all tasks.

### Solver Configuration

- Default timeout: 10 seconds
- Single search worker
- Reproducible random seed
- Optimality status reporting
- Objective value and best bound reporting

The solver distinguishes between optimal, feasible,
infeasible and unknown outcomes.

Unlike the greedy engine, CP-SAT requires a complete
feasible assignment for all tasks. If no solution is
returned, the scheduling plan reports this explicitly.

### Run the CP-SAT Scheduler

```bash
python -m task_scheduler.cp_sat
```

The generated scheduling plan is saved to:

artifacts/cp_sat_plan.json

The objective minimizes weighted lateness rather than
makespan. A different optimal schedule may therefore
have a different completion span.

## Scheduling Performance Metrics

The KPI module evaluates scheduling performance using
the generated task assignments.

### Primary KPIs

- On-time task percentage
- Total lateness hours
- Overall resource utilization

### Additional Metrics

- Scheduled and unscheduled task counts
- On-time and late task counts
- Weighted lateness
- Makespan
- Individual resource utilization
- Available, busy and idle working minutes

### Metric Definitions

On-time percentage is calculated across all requested
tasks, including unscheduled tasks in the denominator.

Total lateness is the sum of positive delays for
scheduled tasks.

Overall resource utilization is calculated by dividing
total busy minutes by total available shift minutes.

Unscheduled tasks and solver status are reported
separately to prevent misleading interpretations of
incomplete or infeasible schedules.

The KPI module also validates resource intervals,
task durations and overlapping assignments.

### Run KPI Comparison

```bash
python -m task_scheduler.kpis
```

The comparison report is generated at:

artifacts/kpi_comparison.json

## FastAPI Backend

The scheduler exposes REST API endpoints for generating
schedules and evaluating modified scheduling scenarios.

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Backend health and run count |
| GET | /inputs | Original tasks and resources |
| POST | /solve | Greedy or CP-SAT scheduling |
| POST | /whatif | Temporary task or shift modifications |
| GET | /runs | Scheduling run history |

### What-If Analysis

The API supports:

- Adding a new task with duration, deadline, priority,
  required skill and dependencies.
- Changing the starting and ending times of a resource
  shift.

The original CSV datasets are not modified.

### SQLite Run History

Scheduling runs are stored in a local SQLite database:

artifacts/scheduler_runs.db

Each run records its timestamp, engine, scenario,
solver status, request, scheduling plan and KPIs.

The database is created automatically and persists
between application restarts.

### Start the Backend

```bash
python -m uvicorn task_scheduler.api:app --reload --port 8000
```

Interactive API documentation:

http://127.0.0.1:8000/docs

The API is intended for local demonstration and does
not currently include authentication or multi-user
access controls.

## React Scheduling Dashboard

The interactive frontend uses React, Vite and CSS.

### Features

- Greedy and CP-SAT engine selection
- Configurable CP-SAT solver timeout
- Baseline scheduling
- Preset urgent-task what-if scenario
- Preset resource shift modification
- Scheduling status and KPI cards
- Gantt chart grouped by resource
- On-time and late task visualization
- Individual resource utilization
- Task assignment table
- Unassigned task reporting
- Backend connection status

The Gantt chart uses absolute CSS positioning.
Task bar positions are calculated from task starting
times, and bar widths represent task durations.

### Start the Frontend

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Frontend: http://127.0.0.1:5173

Backend: http://127.0.0.1:8000

Custom what-if scenarios can also be submitted through
the FastAPI interactive documentation.

## Automated Testing

The system uses pytest to validate input processing, scheduling algorithms, performance metrics, and API endpoints.

Both the Greedy Heuristic and CP-SAT Optimizer are tested for:

- Task dependency ordering
- Resource skill compatibility
- Shift-window feasibility
- Resource non-overlap
- Task duration accuracy
- Weighted lateness calculation
- Missing resource skills
- Infeasible scheduling scenarios

### Run the Test Suite

    python -m pytest -q

### Generate a Test Report

    python -m pytest --junitxml=artifacts/test-results.xml -q


## Optimization Objectives and Solver Tuning

The CP-SAT scheduling engine minimizes weighted task lateness
while respecting dependencies, resource skills, shift windows,
and resource availability.

### Implemented Features

- Weighted lateness minimization
- Configurable solver timeout
- Priority-based lateness penalties
- Greedy scheduling heuristic
- Fixed solver random seed

### Proposed Optimization Enhancements

- Makespan minimization
- Hybrid multi-objective optimization
- Configurable objective weights
- Greedy-based warm starting
- Parallel solver search

Detailed documentation is available in
[Optimization Objectives and Tuning](docs/objectives_and_tuning.md).


## Future Enhancements

- Multi-day calendars and employee leave management
- Multi-skill and multi-resource task scheduling
- Sequence-dependent setup and changeover times
- Location-based travel-time constraints
- Time-dependent lateness penalties
- Rolling horizon schedule re-optimization

See [Real-World Scheduling Extensions](docs/advanced_extensions.md)
for detailed descriptions and applications.

## Conclusion

The Task Scheduler Optimization System demonstrates the
application of greedy algorithms, constraint satisfaction,
and combinatorial optimization to real-world scheduling.

The system integrates Python scheduling engines, Google
OR-Tools CP-SAT, FastAPI, SQLite, and an interactive React
Gantt dashboard.

It supports feasibility validation, performance analysis,
what-if simulations, and persistent scheduling history.
The modular architecture provides a foundation for future
workforce and resource optimization applications.

