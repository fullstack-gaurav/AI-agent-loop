from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from domains.job.schemas import JobRequest, JobUpdateRequest, SalaryRangeRequest


class HiringStatus(StrEnum):
    DRAFT = "draft"
    OPEN = "open"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    CLOSED = "closed"


@dataclass(frozen=True)
class SalaryRange:
    minimum: int
    maximum: int
    currency: str

    @classmethod
    def from_request(cls, request: SalaryRangeRequest) -> SalaryRange:
        if request.minimum > request.maximum:
            raise ValueError("salary_range minimum cannot exceed maximum")
        return cls(**request.model_dump())


class JobDetails:
    job_id: str
    title: str
    department: str
    salary_range: SalaryRange
    skill_requirement: list[str]
    posted_date: datetime | None
    candidate_applied: list[str]
    description: str
    experience_required: float
    hiring_status: HiringStatus
    created_by: str
    location: str
    employment_type: str
    application_deadline: datetime | None
    cancel_reason: str | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    EDITABLE_FIELDS = frozenset(JobUpdateRequest.model_fields.keys())

    def __init__(self, request: JobRequest) -> None:
        self.job_id = str(uuid4())
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = self.created_at
        self.posted_date = None
        self.candidate_applied = []
        self.hiring_status = HiringStatus.DRAFT
        self.cancel_reason = None
        self.closed_at = None
        self.created_by = self._non_empty(request.created_by, "created_by")
        self._apply(request.model_dump())

    def update_details(self, request: JobUpdateRequest) -> None:
        for field_name, value in request.model_dump(exclude_unset=True).items():
            self._set_field(field_name, value)
        self.updated_at = datetime.now(timezone.utc)

    def publish(self) -> None:
        if self.hiring_status not in {HiringStatus.DRAFT, HiringStatus.PAUSED}:
            raise ValueError(f"Job cannot be published from {self.hiring_status}")
        self.hiring_status = HiringStatus.OPEN
        self.posted_date = self.posted_date or datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)

    def pause(self) -> None:
        if self.hiring_status != HiringStatus.OPEN:
            raise ValueError("Only an open job can be paused")
        self.hiring_status = HiringStatus.PAUSED
        self.updated_at = datetime.now(timezone.utc)

    def close(self) -> None:
        if self.hiring_status not in {HiringStatus.OPEN, HiringStatus.PAUSED}:
            raise ValueError("Only an open or paused job can be closed")
        self.hiring_status = HiringStatus.CLOSED
        self.closed_at = datetime.now(timezone.utc)
        self.updated_at = self.closed_at

    def cancel(self, reason: str) -> None:
        if self.hiring_status in {HiringStatus.CANCELLED, HiringStatus.CLOSED}:
            raise ValueError(f"Job cannot be cancelled from {self.hiring_status}")
        self.hiring_status = HiringStatus.CANCELLED
        self.cancel_reason = self._non_empty(reason, "reason")
        self.updated_at = datetime.now(timezone.utc)

    def add_candidate_application(self, candidate_id: str) -> None:
        if self.hiring_status != HiringStatus.OPEN:
            raise ValueError("Candidates can only apply to an open job")
        candidate_id = self._non_empty(candidate_id, "candidate_id")
        if candidate_id in self.candidate_applied:
            raise ValueError("Candidate has already applied to this job")
        self.candidate_applied.append(candidate_id)
        self.updated_at = datetime.now(timezone.utc)

    def remove_candidate_application(self, candidate_id: str) -> None:
        try:
            self.candidate_applied.remove(candidate_id)
        except ValueError as error:
            raise ValueError("Candidate has not applied to this job") from error
        self.updated_at = datetime.now(timezone.utc)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "title": self.title,
            "department": self.department,
            "salary_range": asdict(self.salary_range),
            "skill_requirement": list(self.skill_requirement),
            "posted_date": self.posted_date,
            "candidate_applied": list(self.candidate_applied),
            "description": self.description,
            "experience_required": self.experience_required,
            "hiring_status": self.hiring_status.value,
            "created_by": self.created_by,
            "location": self.location,
            "employment_type": self.employment_type,
            "application_deadline": self.application_deadline,
            "cancel_reason": self.cancel_reason,
            "closed_at": self.closed_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def _apply(self, attributes: dict[str, Any]) -> None:
        for field_name, value in attributes.items():
            self._set_field(field_name, value)

    def _set_field(self, field_name: str, value: Any) -> None:
        if field_name in {"title", "department", "description", "location", "employment_type"}:
            value = self._non_empty(value, field_name)
        elif field_name == "salary_range":
            value = SalaryRange.from_request(value) if isinstance(value, SalaryRangeRequest) else SalaryRange(**value)
            if value.minimum > value.maximum:
                raise ValueError("salary_range minimum cannot exceed maximum")
        elif field_name == "skill_requirement":
            if not isinstance(value, list) or not all(isinstance(skill, str) and skill.strip() for skill in value):
                raise ValueError("skill_requirement must contain non-empty strings")
            value = [skill.strip() for skill in value]
        elif field_name == "experience_required":
            if not isinstance(value, (int, float)) or value < 0:
                raise ValueError("experience_required must be zero or greater")
        elif field_name == "application_deadline" and value is not None:
            if value.tzinfo is None:
                raise ValueError("application_deadline must include a timezone")
        setattr(self, field_name, value)

    @staticmethod
    def _non_empty(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")
        return value.strip()
