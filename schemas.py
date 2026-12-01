from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    job_title: str = Field(min_length=1)
    work_arrangement: Literal["remote", "hybrid", "on-site"]

class ApplicationStatusUpdate(BaseModel):
    status: Literal["submitted"]
    confirmation_date: date
