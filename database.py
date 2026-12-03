from datetime import date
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


def list_applications(
    work_arrangement: str | None = None,
    application_status: str | None = None,
):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT id, company, job_id, job_title, work_arrangement, status
            FROM applications
            WHERE (? IS NULL OR work_arrangement = ?)
              AND (? IS NULL OR status = ?)
            ORDER BY id
            """,
            (
                work_arrangement,
                work_arrangement,
                application_status,
                application_status,
            ),
        ).fetchall()

        return [dict(row) for row in rows]

class InvalidStatusTransition(Exception):
    """Raised when an application cannot move to submitted."""


def mark_application_submitted(application_id: int, confirmation_date: date):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            row = connection.execute(
                """
                UPDATE applications
                SET status = 'submitted'
                WHERE id = ? AND status = 'draft'
                RETURNING id, company, job_id, job_title, work_arrangement, status
                """,
                (application_id,),
            ).fetchone()

            if row is None:
                existing = connection.execute(
                    "SELECT id FROM applications WHERE id = ?",
                    (application_id,),
                ).fetchone()
                if existing is None:
                    return None
                raise InvalidStatusTransition("Only draft applications can be submitted.")

            connection.execute(
                """
                INSERT INTO application_status_history (
                    application_id, previous_status, new_status, confirmation_date
                )
                VALUES (?, 'draft', 'submitted', ?)
                """,
                (application_id, confirmation_date.isoformat()),
            )

        return dict(row)


def list_application_history(application_id: int):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row

        application = connection.execute(
            "SELECT id FROM applications WHERE id = ?",
            (application_id,),
        ).fetchone()

        if application is None:
            return None

        rows = connection.execute(
            """
            SELECT previous_status, new_status, confirmation_date, changed_at
            FROM application_status_history
            WHERE application_id = ?
            ORDER BY id
            """,
            (application_id,),
        ).fetchall()

        return [dict(row) for row in rows]
