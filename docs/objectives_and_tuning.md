# Optimization Objectives and Solver Tuning

## 1. Lateness Minimization

Minimizes the total amount of time by which tasks exceed
their deadlines.

Task lateness:

    L = max(0, completion_time - deadline)

Objective:

    Minimize sum(L)

Suitable for deadline-sensitive environments.

## 2. Weighted Lateness Minimization

Assigns greater penalties to delays in high-priority tasks.

Objective:

    Minimize sum(priority * lateness)

This is the objective currently implemented by the
CP-SAT scheduling engine.

The greedy scheduler also considers projected weighted
lateness when selecting available resource slots.

## 3. Makespan Minimization

Minimizes the elapsed duration of the complete schedule.

    Makespan = latest_finish - earliest_start

An alternative objective minimizes the latest completion
time relative to a fixed scheduling horizon.

Suitable for manufacturing and batch processing.

Status: Proposed objective extension.

## 4. Hybrid Optimization

Combines weighted lateness and makespan.

    Objective = alpha * weighted_lateness
              + beta * makespan

Alpha and beta determine the relative importance of
deadline compliance and overall schedule duration.

Integer-scaled weights can be used with CP-SAT.

Status: Proposed objective extension.

## Solver Tuning

### Solver Timeout

Controls the maximum duration of solver execution.

The existing CP-SAT engine supports a configurable timeout
through the backend API and frontend dashboard.

The default timeout is 10 seconds.

A longer timeout can allow additional optimization,
but does not guarantee a better solution.

### Priority Weights

Higher-priority tasks receive larger lateness penalties.

The existing task schema includes a priority field,
which is used by the weighted lateness objective.

### Objective Weights

Control the relative importance of different objectives
in a future hybrid optimization model.

Weights should be calibrated against realistic workloads.

### Warm Start

A feasible schedule from the greedy engine could be supplied
to CP-SAT using solution hints.

This may improve search efficiency but does not guarantee
faster execution or an optimal solution.

Status: Proposed extension.

### Search Workers

Multiple workers may improve solver performance on larger
problems but can increase resource consumption.

The current implementation uses one search worker.

### Random Seed

A fixed random seed helps improve reproducibility.

The current CP-SAT implementation uses seed 42.

## Recommended Scheduling Configuration

- Small workloads: Greedy scheduling for fast decisions.
- Deadline-sensitive workloads: CP-SAT weighted lateness.
- Large workloads: Configurable solver timeout.
- Hybrid business objectives: Future weighted objective support.
- Frequent schedule updates: Future greedy warm-start support.

## Conclusion

Different scheduling objectives are appropriate for different
business requirements. Configurable optimization objectives
and solver settings can improve the flexibility and scalability
of the scheduling system.
