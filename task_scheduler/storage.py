import json
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class RunStore:

    def __init__(
        self,
        db_path="artifacts/scheduler_runs.db"
    ):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    def connect(self):

        connection = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize(self):

        with closing(self.connect()) as connection:

            with connection:

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS scheduling_runs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        created_at TEXT NOT NULL,
                        engine TEXT NOT NULL,
                        scenario TEXT NOT NULL,
                        status TEXT NOT NULL,
                        request_json TEXT NOT NULL,
                        plan_json TEXT NOT NULL,
                        kpis_json TEXT NOT NULL
                    )
                """)

    def save_run(
        self,
        engine,
        scenario,
        plan,
        kpis,
        request_data=None
    ):

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

        with closing(self.connect()) as connection:

            with connection:

                cursor = connection.execute(
                    """
                    INSERT INTO scheduling_runs (
                        created_at,
                        engine,
                        scenario,
                        status,
                        request_json,
                        plan_json,
                        kpis_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        timestamp,
                        engine,
                        scenario,
                        plan["status"],
                        json.dumps(request_data or {}),
                        json.dumps(plan),
                        json.dumps(kpis)
                    )
                )

                return cursor.lastrowid

    def recent_runs(self, limit=10):

        if not isinstance(limit, int) or limit < 1:

            raise ValueError(
                "Limit must be a positive integer."
            )

        with closing(self.connect()) as connection:

            rows = connection.execute(
                """
                SELECT *
                FROM scheduling_runs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [
            {
                "run_id": row["id"],
                "created_at": row["created_at"],
                "engine": row["engine"],
                "scenario": row["scenario"],
                "status": row["status"],

                "request": json.loads(
                    row["request_json"]
                ),

                "plan": json.loads(
                    row["plan_json"]
                ),

                "kpis": json.loads(
                    row["kpis_json"]
                )
            }
            for row in rows
        ]

    def count_runs(self):

        with closing(self.connect()) as connection:

            row = connection.execute(
                """
                SELECT COUNT(*) AS count
                FROM scheduling_runs
                """
            ).fetchone()

        return row["count"]


if __name__ == "__main__":

    store = RunStore()

    print("SQLite database initialized.")

    print("Database:", store.db_path)

    print("Stored runs:", store.count_runs())
