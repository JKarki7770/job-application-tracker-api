from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, status

from database import create_application, initialize_database, list_applications
from schemas import ApplicationCreate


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
):
    return list_applications(work_arrangement)
