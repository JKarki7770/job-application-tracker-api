import sqlite3
from contextlib import closing
from pathlib import Path

from schemas import ApplicationCreate

PROJECT_DIR = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_DIR / "applications.db"
SCHEMA_PATH = PROJECT_DIR / "schema.sql"


def initialize_database():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.executescript(schema)


def create_application(application: ApplicationCreate):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row

        with connection:
            row = connection.execute(
                """
                INSERT INTO applications (
                    company, job_id, job_title, work_arrangement
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT (company, job_id) DO NOTHING
                RETURNING id, company, job_id, job_title, work_arrangement, status
                """,
                (
                    application.company,
                    application.job_id,
                    application.job_title,
                    application.work_arrangement,
                ),
            ).fetchone()

        if row is None:
            return None

        return dict(row)


def list_applications(work_arrangement: str | None = None):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT id, company, job_id, job_title, work_arrangement, status
            FROM applications
            WHERE (? IS NULL OR work_arrangement = ?)
            ORDER BY id
            """,
            (work_arrangement, work_arrangement),
        ).fetchall()

        return [dict(row) for row in rows]
