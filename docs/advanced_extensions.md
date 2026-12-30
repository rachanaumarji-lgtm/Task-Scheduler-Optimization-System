# Real-World Scheduling Extensions

## 1. Calendars and Paid Time Off (PTO)

Extend resource availability to support multiple working
days, holidays, planned leave, breaks, and calendar exceptions.

The scheduler would exclude unavailable calendar intervals
when assigning tasks.

Applications:
- Employee workforce planning
- Hospital staff scheduling
- Corporate project management

## 2. Multi-Skill Tasks

Extend tasks to require multiple skills or multiple resources.

Some tasks may require several qualified employees to work
simultaneously.

The scheduling engine would enforce skill coverage and
synchronized resource availability.

Applications:
- Construction projects
- Healthcare teams
- Software development

## 3. Setup Times

Introduce preparation and changeover times between tasks.

Setup duration may depend on the previous task, machine,
equipment, or product category.

The scheduler would include these additional intervals
when determining resource availability.

Applications:
- Manufacturing
- Assembly lines
- Laboratory equipment scheduling

## 4. Travel Time

Account for transportation time between task locations.

Travel-time matrices or graph-based shortest path algorithms
could estimate movement costs between locations.

The scheduler would ensure sufficient travel time between
consecutive assignments.

Applications:
- Field service management
- Delivery operations
- Mobile maintenance teams

## 5. Time-Dependent Penalties

Replace fixed lateness penalties with penalties that change
according to completion time.

For example, a task completed after a critical cutoff may
receive a substantially higher penalty.

Piecewise penalty functions could represent these changing
business costs.

Applications:
- Delivery deadlines
- Service-level agreements
- Time-sensitive production

## 6. Rolling Horizon Re-Optimization

Continuously update the schedule as new tasks arrive,
resources become unavailable, or delays occur.

Completed and active tasks would remain fixed while
future assignments are optimized again.

Schedule-change penalties could reduce unnecessary changes
to previously communicated assignments.

Applications:
- Dynamic logistics
- Emergency maintenance
- Real-time workforce scheduling

## Future Development

These extensions represent proposed improvements to the
existing scheduling architecture.

The current system demonstrates greedy scheduling, CP-SAT
optimization, KPI analysis, what-if scenarios, persistent
run logging, and interactive schedule visualization.
