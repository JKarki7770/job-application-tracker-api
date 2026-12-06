from contextlib import asynccontextmanager
from os import getenv
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import database

from database import (
    InvalidStatusTransition,
    create_application,
    initialize_database,
    list_applications,
    list_application_history,
    change_application_status,
)
from demo import seed_demo
from reporting import build_workbook, dashboard_data
from schemas import ApplicationCreate, ApplicationStatus, ApplicationStatusUpdate

DASHBOARD_DIR = Path(__file__).resolve().parent / "dashboard"

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.demo = getenv("TRACKER_DEMO") == "1"
    if not app.state.demo:
        initialize_database()
        yield
        return

    with TemporaryDirectory(prefix="job-tracker-demo-") as directory:
        original_path = database.DATABASE_PATH
        database.DATABASE_PATH = Path(directory) / "demo.db"
        try:
            initialize_database()
            seed_demo()
            yield
        finally:
            database.DATABASE_PATH = original_path


app = FastAPI(title="Job Application Tracker API", lifespan=lifespan)

app.mount("/assets", StaticFiles(directory=DASHBOARD_DIR), name="dashboard-assets")


def require_writable_tracker():
    if app.state.demo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "The public demo uses read-only sample records.")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(DASHBOARD_DIR / "index.html")


@app.get("/dashboard/data")
def get_dashboard_data():
    return {**dashboard_data(), "demo": app.state.demo}


@app.get("/applications/export.xlsx")
def export_applications():
    return Response(
        build_workbook(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="job-applications.xlsx"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post(
    "/applications",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_writable_tracker)],
)
def add_application(application: ApplicationCreate):
    saved_application = create_application(application)

    if saved_application is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An application for this company and job ID already exists.",
        )

    return saved_application

@app.get("/applications")
def get_applications(
    work_arrangement: Literal["remote", "hybrid", "on-site"] | None = None,
    status: ApplicationStatus | None = None,
):
    return list_applications(
        work_arrangement=work_arrangement,
        application_status=status,
    )

@app.patch(
    "/applications/{application_id}/status",
    dependencies=[Depends(require_writable_tracker)],
)
def update_application_status(
    application_id: int,
    update: ApplicationStatusUpdate,
):
    try:
        updated_application = change_application_status(
            application_id, update.status, update.confirmation_date
        )
    except InvalidStatusTransition as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if updated_application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found.",
        )

    return updated_application


@app.get("/applications/{application_id}/history")
def get_application_history(application_id: int):
    history = list_application_history(application_id)

    if history is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found.",
        )

    return history
