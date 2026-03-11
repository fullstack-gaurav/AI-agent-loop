from datetime import datetime

from pydantic import BaseModel, Field


class SalaryRangeRequest(BaseModel):
    minimum: int = Field(ge=0)
    maximum: int = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)


class JobRequest(BaseModel):
    title: str
    department: str
    salary_range: SalaryRangeRequest
    skill_requirement: list[str] = Field(default_factory=list)
    description: str
    experience_required: float = Field(ge=0)
    created_by: str
    location: str
    employment_type: str
    application_deadline: datetime | None = None


class JobUpdateRequest(BaseModel):
    title: str | None = None
    department: str | None = None
    salary_range: SalaryRangeRequest | None = None
    skill_requirement: list[str] | None = None
    description: str | None = None
    experience_required: float | None = Field(default=None, ge=0)
    location: str | None = None
    employment_type: str | None = None
    application_deadline: datetime | None = None


class JobNotFoundError(Exception):
    pass


class JobValidationError(ValueError):
    pass
