from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field

from task_scheduler.models import Task

from task_scheduler.data_loader import (
    load_inputs,
    validate_inputs
)

from task_scheduler.greedy import greedy_schedule
from task_scheduler.cp_sat import cp_sat_schedule
from task_scheduler.kpis import calculate_kpis
from task_scheduler.storage import RunStore


class SolveRequest(BaseModel):

    engine: Literal[
        "greedy",
        "cp_sat"
    ] = "greedy"

    time_limit_seconds: float = Field(
        default=10,
        gt=0,
        le=60,
        allow_inf_nan=False
    )


class TaskInput(BaseModel):

    task_id: str = Field(
        min_length=1,
        max_length=80
    )

    name: str = Field(
        min_length=1,
        max_length=150
    )

    duration_min: int = Field(
        ge=1,
        le=1440
    )

    deadline_min: int = Field(
        ge=0,
        le=1440
    )

    priority: int = Field(
        ge=1,
        le=1000
    )

    required_skill: str = Field(
        min_length=1,
        max_length=80
    )

    dependencies: list[str] = Field(
        default_factory=list
    )


class ShiftChange(BaseModel):

    resource_id: str

    shift_start_min: int = Field(
        ge=0,
        le=1440
    )

    shift_end_min: int = Field(
        ge=0,
        le=1440
    )


class WhatIfRequest(SolveRequest):

    scenario: Literal[
        "add_task",
        "change_shift"
    ]

    new_task: TaskInput | None = None

    shift_change: ShiftChange | None = None


def serialize_inputs(tasks, resources):

    return {
        "tasks": [
            {
                **asdict(task),
                "dependencies": list(task.dependencies)
            }
            for task in tasks
        ],

        "resources": [
            {
                **asdict(resource),
                "skills": sorted(resource.skills),
                "available_minutes": resource.available_minutes
            }
            for resource in resources
        ]
    }


def create_app(
    data_dir="data",
    db_path="artifacts/scheduler_runs.db"
):

    @asynccontextmanager
    async def lifespan(app):

        tasks, resources = load_inputs(
            data_dir
        )

        app.state.tasks = tasks
        app.state.resources = resources

        app.state.store = RunStore(
            db_path
        )

        yield

    app = FastAPI(
        title="Task Scheduler Optimization System",
        description=(
            "Greedy and CP-SAT scheduling, "
            "KPI calculation and what-if scenarios."
        ),
        version="1.0.0",
        lifespan=lifespan
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173"
        ],
        allow_methods=["GET", "POST"],
        allow_headers=["*"]
    )

    def execute_schedule(
        tasks,
        resources,
        request,
        scenario
    ):

        try:

            validate_inputs(
                tasks,
                resources
            )

            if request.engine == "greedy":

                plan = greedy_schedule(
                    tasks,
                    resources
                )

            else:

                plan = cp_sat_schedule(
                    tasks,
                    resources,
                    time_limit_seconds=(
                        request.time_limit_seconds
                    )
                )

            kpis = calculate_kpis(
                plan,
                resources
            )

        except ValueError as error:

            raise HTTPException(
                status_code=422,
                detail=str(error)
            ) from error

        run_id = app.state.store.save_run(
            engine=request.engine,
            scenario=scenario,
            plan=plan,
            kpis=kpis,
            request_data=request.model_dump()
        )

        return {
            "run_id": run_id,
            "scenario": scenario,
            "plan": plan,
            "kpis": kpis,

            **serialize_inputs(
                tasks,
                resources
            )
        }

    @app.get("/")
    def home():

        return {
            "application": "Task Scheduler",
            "status": "running",
            "documentation": "/docs"
        }

    @app.get("/health")
    def health():

        return {
            "status": "healthy",

            "total_tasks": len(
                app.state.tasks
            ),

            "total_resources": len(
                app.state.resources
            ),

            "stored_runs": app.state.store.count_runs(),

            "available_engines": [
                "greedy",
                "cp_sat"
            ]
        }

    @app.get("/inputs")
    def inputs():

        return serialize_inputs(
            app.state.tasks,
            app.state.resources
        )

    @app.post("/solve")
    def solve(request: SolveRequest):

        return execute_schedule(
            list(app.state.tasks),
            list(app.state.resources),
            request,
            scenario="baseline"
        )

    @app.post("/whatif")
    def whatif(request: WhatIfRequest):

        tasks = list(app.state.tasks)

        resources = list(app.state.resources)

        if request.scenario == "add_task":

            if (
                request.new_task is None
                or request.shift_change is not None
            ):

                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Provide new_task only "
                        "for the add_task scenario."
                    )
                )

            item = request.new_task

            new_task = Task(
                task_id=item.task_id.strip(),
                name=item.name.strip(),
                duration_min=item.duration_min,
                deadline_min=item.deadline_min,
                priority=item.priority,

                required_skill=(
                    item.required_skill.strip().lower()
                ),

                dependencies=tuple(
                    dependency.strip()
                    for dependency in item.dependencies
                )
            )

            tasks.append(new_task)

        elif request.scenario == "change_shift":

            if (
                request.shift_change is None
                or request.new_task is not None
            ):

                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Provide shift_change only "
                        "for the change_shift scenario."
                    )
                )

            change = request.shift_change

            found = False

            for index, resource in enumerate(resources):

                if (
                    resource.resource_id
                    == change.resource_id.strip()
                ):

                    resources[index] = replace(
                        resource,

                        shift_start_min=(
                            change.shift_start_min
                        ),

                        shift_end_min=(
                            change.shift_end_min
                        )
                    )

                    found = True

                    break

            if not found:

                raise HTTPException(
                    status_code=404,
                    detail="Resource not found."
                )

        return execute_schedule(
            tasks,
            resources,
            request,
            scenario=request.scenario
        )

    @app.get("/runs")
    def runs(
        limit: int = Query(
            default=10,
            ge=1,
            le=50
        )
    ):

        return {
            "runs": app.state.store.recent_runs(
                limit
            )
        }

    return app


app = create_app()
