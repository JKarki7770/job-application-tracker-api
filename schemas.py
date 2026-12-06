from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    job_title: str = Field(min_length=1)
    work_arrangement: Literal["remote", "hybrid", "on-site"]

ApplicationStatus = Literal[
    "draft", "submitted", "interview", "offered", "accepted", "declined", "rejected"
]

STATUS_TRANSITIONS = {
    "draft": ("submitted",),
    "submitted": ("interview", "offered", "rejected"),
    "interview": ("offered", "rejected"),
    "offered": ("accepted", "declined"),
    "accepted": (),
    "declined": (),
    "rejected": (),
}


class ApplicationStatusUpdate(BaseModel):
    status: Literal["submitted", "interview", "offered", "accepted", "declined", "rejected"]
    confirmation_date: date | None = None

    @model_validator(mode="after")
    def require_submission_date(self):
        if self.status == "submitted" and self.confirmation_date is None:
            raise ValueError("A confirmation date is required to mark an application as submitted.")
        return self
