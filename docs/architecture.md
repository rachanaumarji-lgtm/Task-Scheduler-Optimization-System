# System Architecture

## Task Scheduler Optimization System

## 1. Objective

Develop a task scheduling application that assigns
tasks to qualified resources while respecting task
dependencies, resource availability and working shifts.

The system compares a greedy scheduling engine with
a CP-SAT constraint optimization engine.

## 2. Architecture

```mermaid
flowchart TD
    A[Tasks CSV] --> C[Input Loading and Validation]
    B[Resources CSV] --> C
    C --> D[Greedy Scheduler]
    C --> E[CP-SAT Scheduler]
    D --> F[Scheduling Plan]
    E --> F
    F --> G[KPI Calculation]
    F --> H[SQLite Run Logging]
    G --> I[FastAPI Backend]
    H --> I
    I --> J[React Gantt Dashboard]
    J --> I
```

## 3. Input Data

### Tasks

Each task contains:

- Unique task identifier
- Task name
- Duration in minutes
- Deadline in minutes
- Positive integer priority
- Required skill
- Prerequisite task identifiers

### Resources

Each resource contains:

- Unique resource identifier
- Resource name
- Available skills
- Shift starting time
- Shift ending time

All times are represented as integer minutes from
midnight.

Each task is non-preemptive and must be assigned
to one qualified resource in a complete feasible plan.

## 4. Scheduling Engines

### Greedy Scheduler

The greedy engine performs heuristic scheduling using:

- Dependency-aware task selection
- Skill-based resource filtering
- Earliest feasible time-slot allocation
- Estimated lateness minimization
- Priority-based tie-breaking

If tasks cannot be scheduled, the engine reports
unassigned tasks and blocked dependencies.

The greedy engine does not guarantee global optimality.

### CP-SAT Scheduler

The optimization engine uses Google OR-Tools CP-SAT.

The constraint model includes:

- Task start and end variables
- Resource assignment variables
- Optional scheduling intervals
- Exactly one assignment per task
- Resource no-overlap constraints
- Task precedence constraints
- Resource skill compatibility
- Shift-window restrictions

The objective minimizes the total weighted tardiness.

Tardiness = max(0, finish_time - deadline)

Weighted tardiness = priority * tardiness

The solver reports its actual solution status,
including feasible, optimal or infeasible outcomes.

## 5. KPI Calculation

### On-Time Percentage

Percentage of all requested tasks that are scheduled
and completed before or at their deadlines.

Unscheduled tasks are not counted as on-time tasks.

### Total Lateness Hours

Sum of positive deadline delays for scheduled tasks,
converted from minutes into hours.

Unscheduled tasks are reported separately.

### Resource Utilization

Scheduled workload divided by available shift time,
expressed as a percentage.

Individual and overall utilization values are calculated.

## 6. Backend API

### POST /solve

Solves the scheduling problem using the requested
greedy or CP-SAT engine.

Returns:

- Solver status
- Task assignments
- Unscheduled tasks
- Start and finish times
- Scheduling KPIs

### POST /whatif

Evaluates modified scheduling scenarios.

Supported scenarios:

- Add a new task
- Change a resource shift

The original CSV inputs remain unchanged.

### GET /health

Returns backend availability.

## 7. SQLite Run Logging

Scheduling runs are recorded in a local SQLite database.

Stored information includes:

- Run identifier
- Execution timestamp
- Scheduling engine
- Scenario type
- Solver status
- Scheduling plan
- KPI results

## 8. Frontend

The React dashboard includes:

- Scheduling engine selection
- Generate schedule action
- On-time percentage
- Total lateness hours
- Resource utilization
- Task assignment table
- Gantt chart grouped by resource

The Gantt chart uses absolutely positioned task bars
based on task starting times and durations.

## 9. Data Structures

- Lists and dictionaries
- Dependency graphs
- Sets for skill compatibility
- Time intervals
- Scheduling constraint variables

## 10. Evaluation

Automated tests verify:

- Task dependency order
- Resource skill compatibility
- Shift-window feasibility
- Non-overlapping resource assignments
- KPI calculations

The system is designed as a local scheduling
optimization demonstration rather than a complete
enterprise workforce management platform.
