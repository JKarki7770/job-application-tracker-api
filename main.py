from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="Job Application Tracker API", lifespan=lifespan)


@app.get("/health")
def health_check():
    return {"status": "ok"}
