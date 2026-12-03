from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, status

from database import (
    InvalidStatusTransition,
    create_application,
    initialize_database,
    list_applications,
    list_application_history,
    mark_application_submitted,
)
from schemas import ApplicationCreate, ApplicationStatusUpdate

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="Job Application Tracker API", lifespan=lifespan)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/applications", status_code=status.HTTP_201_CREATED)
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
    status: Literal["draft", "submitted"] | None = None,
):
    return list_applications(
        work_arrangement=work_arrangement,
        application_status=status,
    )

@app.patch("/applications/{application_id}/status")
def update_application_status(
    application_id: int,
    update: ApplicationStatusUpdate,
):
    try:
        updated_application = mark_application_submitted(
            application_id, update.confirmation_date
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
