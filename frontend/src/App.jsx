import { useCallback, useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

const ENGINE_NAMES = {
  greedy: "Greedy Heuristic",
  cp_sat: "CP-SAT Optimizer",
};

const SCENARIO_NAMES = {
  baseline: "Baseline schedule",
  add_task: "Add urgent task",
  change_shift: "Shorten QA shift",
};

function formatTime(minutes) {
  const hours = Math.floor(minutes / 60);
  const remaining = minutes % 60;

  return `${String(hours).padStart(2, "0")}:${String(
    remaining
  ).padStart(2, "0")}`;
}

async function apiRequest(endpoint, options = {}) {
  const response = await fetch(
    `${API}${endpoint}`,
    options
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : data?.detail
        ? JSON.stringify(data.detail)
        : `Request failed: ${response.status}`
    );
  }

  if (!data) {
    throw new Error("Invalid backend response.");
  }

  return data;
}

function Metric({ label, value, description }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{description}</small>
    </div>
  );
}

function GanttChart({ resources, assignments }) {
  if (!resources.length) {
    return <p>No resources available.</p>;
  }

  const start = Math.floor(
    Math.min(
      ...resources.map((r) => r.shift_start_min)
    ) / 60
  ) * 60;

  const end = Math.ceil(
    Math.max(
      ...resources.map((r) => r.shift_end_min)
    ) / 60
  ) * 60;

  const span = Math.max(60, end - start);

  const ticks = [];

  for (let minute = start; minute <= end; minute += 60) {
    ticks.push(minute);
  }

  function position(minutes) {
    return ((minutes - start) / span) * 100;
  }

  function width(minutes) {
    return (minutes / span) * 100;
  }

  return (
    <div className="gantt-scroll">
      <div className="gantt">
        <div className="gantt-row axis-row">
          <div className="resource-label">
            Resource
          </div>

          <div className="axis">
            {ticks.map((minute, index) => (
              <span
                key={minute}
                className={
                  index === 0
                    ? "axis-label first"
                    : index === ticks.length - 1
                    ? "axis-label last"
                    : "axis-label"
                }
                style={{
                  left: `${position(minute)}%`,
                }}
              >
                {formatTime(minute)}
              </span>
            ))}
          </div>
        </div>

        {resources.map((resource) => {
          const tasks = assignments.filter(
            (item) =>
              item.resource_id === resource.resource_id
          );

          return (
            <div
              className="gantt-row"
              key={resource.resource_id}
            >
              <div className="resource-label">
                <strong>{resource.name}</strong>

                <small>
                  {resource.resource_id}
                  {" · "}
                  {formatTime(resource.shift_start_min)}
                  {"–"}
                  {formatTime(resource.shift_end_min)}
                </small>
              </div>

              <div className="timeline-track">
                <div
                  className="shift-window"
                  style={{
                    left: `${position(
                      resource.shift_start_min
                    )}%`,

                    width: `${width(
                      resource.shift_end_min
                      - resource.shift_start_min
                    )}%`,
                  }}
                />

                {ticks.map((minute) => (
                  <div
                    key={minute}
                    className="time-line"
                    style={{
                      left: `${position(minute)}%`,
                    }}
                  />
                ))}

                {tasks.map((task) => (
                  <div
                    key={task.task_id}
                    className={
                      `task-bar ${
                        task.on_time ? "on-time" : "late"
                      }`
                    }
                    style={{
                      left: `${position(task.start_min)}%`,
                      width: `${width(task.duration_min)}%`,
                    }}
                    title={
                      `${task.task_id}: ${task.task_name}\n` +
                      `${task.start_time} - ${task.end_time}\n` +
                      `Lateness: ${task.lateness_min} min`
                    }
                  >
                    <strong>{task.task_id}</strong>

                    <span>{task.task_name}</span>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      <div className="legend">
        <span><i className="legend-on-time" /> On time</span>
        <span><i className="legend-late" /> Late task</span>
        <span><i className="legend-shift" /> Available shift</span>
      </div>
    </div>
  );
}

function App() {
  const [inputs, setInputs] = useState(null);

  const [engine, setEngine] = useState("greedy");
  const [scenario, setScenario] = useState("baseline");
  const [timeout, setTimeoutValue] = useState(10);

  const [report, setReport] = useState(null);
  const [connection, setConnection] = useState("checking");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadInputs = useCallback(async (signal) => {
    try {
      const data = await apiRequest(
        "/inputs",
        { signal }
      );

      if (
        !Array.isArray(data.tasks)
        || !Array.isArray(data.resources)
      ) {
        throw new Error("Unexpected backend response.");
      }

      setInputs(data);
      setConnection("online");

    } catch (err) {
      if (err.name !== "AbortError") {
        setConnection("offline");
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    loadInputs(controller.signal);

    return () => controller.abort();

  }, [loadInputs]);

  function update(setter) {
    return (event) => {
      setter(event.target.value);
      setReport(null);
      setError("");
    };
  }

  async function generateSchedule(event) {
    event.preventDefault();

    setLoading(true);
    setError("");
    setReport(null);

    const body = {
      engine,
      time_limit_seconds:
        engine === "cp_sat" ? Number(timeout) : 10,
    };

    let endpoint = "/solve";

    if (scenario === "add_task") {
      endpoint = "/whatif";

      body.scenario = "add_task";

      body.new_task = {
        task_id: "T011",
        name: "Urgent Bug Fix",
        duration_min: 60,
        deadline_min: 780,
        priority: 5,
        required_skill: "backend",
        dependencies: ["T002"],
      };
    }

    if (scenario === "change_shift") {
      endpoint = "/whatif";

      body.scenario = "change_shift";

      body.shift_change = {
        resource_id: "R004",
        shift_start_min: 540,
        shift_end_min: 990,
      };
    }

    try {
      const result = await apiRequest(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(body),
      });

      setReport(result);
      setConnection("online");

    } catch (err) {
      setError(err.message);

      if (err.name === "TypeError") {
        setConnection("offline");
      }

    } finally {
      setLoading(false);
    }
  }

  const plan = report?.plan;
  const kpis = report?.kpis;

  const resources =
    report?.resources ?? inputs?.resources ?? [];

  const tasks =
    report?.tasks ?? inputs?.tasks ?? [];

  const hasAssignments =
    Boolean(plan?.assignments.length);

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <div className="brand-icon">
            <svg
              width="28"
              height="28"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
            >
              <rect x="3" y="4" width="18" height="17" rx="2" />
              <path d="M7 2v4M17 2v4M3 9h18M7 13h5M7 17h3M15 13h2" />
            </svg>
          </div>

          <div>
            <h1>Task Scheduler</h1>
            <p>Resource and deadline optimization</p>
          </div>
        </div>

        <div className={`connection ${connection}`}>
          <span className="status-dot" />

          {connection === "online"
            ? "API Connected"
            : connection === "checking"
            ? "Connecting..."
            : "API Unavailable"}
        </div>
      </header>

      <main className="main">
        {connection === "offline" && (
          <div className="warning">
            <span>
              Unable to connect to FastAPI on port 8000.
            </span>

            <button
              type="button"
              onClick={() => loadInputs()}
            >
              Retry connection
            </button>
          </div>
        )}

        <section className="panel">
          <div className="section-heading">
            <h2>Scheduling configuration</h2>

            <span className="muted">
              {tasks.length} tasks · {resources.length} resources
            </span>
          </div>

          <form
            className="configuration"
            onSubmit={generateSchedule}
          >
            <div>
              <label htmlFor="engine">
                Scheduling engine
              </label>

              <select
                id="engine"
                value={engine}
                disabled={loading}
                onChange={update(setEngine)}
              >
                <option value="greedy">
                  Greedy Heuristic
                </option>

                <option value="cp_sat">
                  CP-SAT Optimizer
                </option>
              </select>
            </div>

            <div>
              <label htmlFor="scenario">
                Scenario
              </label>

              <select
                id="scenario"
                value={scenario}
                disabled={loading}
                onChange={update(setScenario)}
              >
                {Object.entries(SCENARIO_NAMES).map(
                  ([value, name]) => (
                    <option key={value} value={value}>
                      {name}
                    </option>
                  )
                )}
              </select>
            </div>

            <div>
              <label htmlFor="timeout">
                Solver timeout (seconds)
              </label>

              <input
                id="timeout"
                type="number"
                min="1"
                max="60"
                required
                value={timeout}
                disabled={loading || engine === "greedy"}
                onChange={update(setTimeoutValue)}
              />
            </div>

            <button
              type="submit"
              className="primary"
              disabled={loading || !inputs}
            >
              {loading
                ? "Generating schedule..."
                : "Generate schedule"}
            </button>
          </form>

          {scenario === "add_task" && (
            <p className="scenario-note">
              Adds a 60-minute high-priority backend task
              with a 13:00 deadline.
            </p>
          )}

          {scenario === "change_shift" && (
            <p className="scenario-note">
              Changes the QA engineer's shift to 09:00–16:30.
            </p>
          )}

          {error && (
            <div className="error" role="alert">
              {error}
            </div>
          )}
        </section>

        <div className="metrics-grid">
          <Metric
            label="On-time tasks"
            value={
              hasAssignments
                ? `${kpis.on_time_pct.toFixed(2)}%`
                : "—"
            }
            description={
              kpis
                ? `${kpis.on_time_tasks} of ${kpis.total_tasks} tasks`
                : "Completed by deadline"
            }
          />

          <Metric
            label="Total lateness"
            value={
              hasAssignments
                ? `${kpis.total_lateness_hours.toFixed(2)} hrs`
                : "—"
            }
            description="Delay of scheduled tasks"
          />

          <Metric
            label="Resource utilization"
            value={
              hasAssignments
                ? `${kpis.resource_utilization_pct.toFixed(2)}%`
                : "—"
            }
            description="Used working time"
          />

          <Metric
            label="Scheduled tasks"
            value={
              kpis
                ? `${kpis.scheduled_tasks}/${kpis.total_tasks}`
                : "—"
            }
            description={
              kpis
                ? `${kpis.unscheduled_count} unassigned`
                : "Successfully assigned"
            }
          />
        </div>

        <section className="panel">
          <div className="section-heading">
            <div>
              <h2>Resource Gantt chart</h2>

              {report && (
                <p className="muted">
                  Run #{report.run_id}
                  {" · "}
                  {ENGINE_NAMES[plan.engine]}
                  {" · "}
                  {SCENARIO_NAMES[report.scenario]}
                </p>
              )}
            </div>

            {plan && (
              <span className={`plan-status ${plan.status}`}>
                {plan.status.replaceAll("_", " ")}
              </span>
            )}
          </div>

          {!report ? (
            <div className="empty-state">
              <strong>No schedule generated</strong>
              <p>
                Select an engine and generate a schedule.
              </p>
            </div>
          ) : (
            <>
              {plan.status !== "optimal"
                && plan.status !== "feasible" && (
                <div className="warning">
                  The solver did not return a complete
                  feasible schedule. Review the unassigned tasks.
                </div>
              )}

              <GanttChart
                resources={resources}
                assignments={plan.assignments}
              />

              <div className="schedule-summary">
                <span>
                  Weighted lateness:{" "}
                  <strong>
                    {hasAssignments
                      ? plan.weighted_lateness_min
                      : "—"}
                  </strong>
                </span>

                <span>
                  Makespan:{" "}
                  <strong>
                    {hasAssignments
                      ? `${kpis.makespan_hours} hrs`
                      : "—"}
                  </strong>
                </span>

                {plan.engine === "cp_sat" && (
                  <span>
                    Solve time:{" "}
                    <strong>
                      {plan.solve_time_seconds.toFixed(3)} s
                    </strong>
                  </span>
                )}
              </div>
            </>
          )}
        </section>

        {report && (
          <section className="panel">
            <h2>Resource utilization</h2>

            <div className="utilization-grid">
              {kpis.resource_utilization.map((resource) => (
                <div
                  className="utilization-card"
                  key={resource.resource_id}
                >
                  <div className="utilization-heading">
                    <strong>{resource.resource_name}</strong>

                    <b>{resource.utilization_pct}%</b>
                  </div>

                  <div className="progress-track">
                    <div
                      style={{
                        width: `${resource.utilization_pct}%`,
                      }}
                    />
                  </div>

                  <p>
                    {resource.busy_minutes} /{" "}
                    {resource.available_minutes} minutes
                  </p>

                  <p>
                    {resource.assigned_tasks} assigned tasks
                  </p>
                </div>
              ))}
            </div>
          </section>
        )}

        {report && (
          <section className="panel">
            <div className="section-heading">
              <h2>Task assignments</h2>

              <span className="muted">
                {plan.scheduled_tasks} scheduled
              </span>
            </div>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Task ID</th>
                    <th>Task name</th>
                    <th>Resource</th>
                    <th>Start</th>
                    <th>Finish</th>
                    <th>Deadline</th>
                    <th>Priority</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  {plan.assignments.map((task) => (
                    <tr key={task.task_id}>
                      <td>{task.task_id}</td>
                      <td>{task.task_name}</td>
                      <td>{task.resource_id}</td>
                      <td>{task.start_time}</td>
                      <td>{task.end_time}</td>
                      <td>
                        {formatTime(task.deadline_min)}
                      </td>
                      <td>{task.priority}</td>
                      <td>
                        <span
                          className={
                            `task-status ${
                              task.on_time
                                ? "task-success"
                                : "task-warning"
                            }`
                          }
                        >
                          {task.on_time
                            ? "On time"
                            : `${task.lateness_min} min late`}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!plan.assignments.length && (
                <p className="muted">
                  No task assignments were returned.
                </p>
              )}
            </div>

            {plan.unscheduled_tasks.length > 0 && (
              <div className="unassigned">
                <h3>Unassigned tasks</h3>

                {plan.unscheduled_tasks.map((task) => (
                  <p key={task.task_id}>
                    <strong>{task.task_id}:</strong>{" "}
                    {task.task_name} — {task.reason}
                  </p>
                ))}
              </div>
            )}
          </section>
        )}

        <footer>
          Greedy scheduling · CP-SAT optimization ·
          FastAPI · SQLite
        </footer>
      </main>
    </div>
  );
}

export default App;
