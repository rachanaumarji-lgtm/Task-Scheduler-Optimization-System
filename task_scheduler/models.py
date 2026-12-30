from dataclasses import dataclass


@dataclass(frozen=True)
class Task:

    task_id: str
    name: str
    duration_min: int
    deadline_min: int
    priority: int
    required_skill: str
    dependencies: tuple[str, ...] = ()


@dataclass(frozen=True)
class Resource:

    resource_id: str
    name: str
    skills: frozenset[str]
    shift_start_min: int
    shift_end_min: int

    @property
    def available_minutes(self):

        return (
            self.shift_end_min
            - self.shift_start_min
        )

    def supports(self, task):

        return task.required_skill in self.skills


def format_time(minutes):
    """Convert integer minutes into HH:MM format."""

    hours, remaining_minutes = divmod(
        minutes,
        60
    )

    return f"{hours:02d}:{remaining_minutes:02d}"
