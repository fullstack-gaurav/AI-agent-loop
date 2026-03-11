from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from domains.profiles.schemas import (
    ProfileRequest,
    ProfileUpdateRequest,
    ProjectRequest,
    SkillRequest,
    WorkExperienceRequest,
)


class ProfileStatus(StrEnum):
    DRAFT = "draft"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    proficiency: str
    years_of_experience: float
    evidence: str | None = None

    @classmethod
    def from_request(cls, request: SkillRequest) -> Skill:
        return cls(**request.model_dump())


@dataclass(frozen=True)
class WorkExperience:
    company: str
    title: str
    start_date: date
    end_date: date | None
    responsibilities: list[str]
    technologies: list[str]
    achievements: list[str]

    @classmethod
    def from_request(cls, request: WorkExperienceRequest) -> WorkExperience:
        return cls(**request.model_dump())


@dataclass(frozen=True)
class Project:
    name: str
    description: str
    role: str
    technologies: list[str]
    outcomes: list[str]

    @classmethod
    def from_request(cls, request: ProjectRequest) -> Project:
        return cls(**request.model_dump())


class CandidateProfile:
    profile_id: str
    candidate_id: str
    summary: str | None
    skills: list[Skill]
    experience_years: float | None
    education: list[dict[str, Any]]
    work_history: list[WorkExperience]
    projects: list[Project]
    certifications: list[str]
    resume_file_reference: str | None
    status: ProfileStatus
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime

    def __init__(self, request: ProfileRequest) -> None:
        self.profile_id = str(uuid4())
        self.candidate_id = request.candidate_id
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = self.created_at
        self.status = ProfileStatus.DRAFT
        self.failure_reason: str | None = None
        self._apply_request(request)

    def update(self, request: ProfileUpdateRequest) -> None:
        for field_name, value in request.model_dump(exclude_unset=True).items():
            self._set_field(field_name, value)
        self.updated_at = datetime.now(timezone.utc)

    def mark_processing(self) -> None:
        self.status = ProfileStatus.PROCESSING
        self.failure_reason = None
        self.updated_at = datetime.now(timezone.utc)

    def mark_ready(self) -> None:
        self.status = ProfileStatus.READY
        self.failure_reason = None
        self.updated_at = datetime.now(timezone.utc)

    def mark_failed(self, reason: str) -> None:
        if not reason.strip():
            reason = "Profile extraction failed"
        self.status = ProfileStatus.FAILED
        self.failure_reason = reason.strip()
        self.updated_at = datetime.now(timezone.utc)

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "candidate_id": self.candidate_id,
            "summary": self.summary,
            "skills": [asdict(skill) for skill in self.skills],
            "experience_years": self.experience_years,
            "education": deepcopy(self.education),
            "work_history": [asdict(experience) for experience in self.work_history],
            "projects": [asdict(project) for project in self.projects],
            "certifications": list(self.certifications),
            "resume_file_reference": self.resume_file_reference,
            "status": self.status.value,
            "failure_reason": self.failure_reason,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def _apply_request(self, request: ProfileRequest) -> None:
        for field_name, value in request.model_dump(exclude={"candidate_id"}).items():
            self._set_field(field_name, value)

    def _set_field(self, field_name: str, value: Any) -> None:
        if field_name == "skills" and value is not None:
            value = [Skill.from_request(skill) if isinstance(skill, SkillRequest) else Skill(**skill) for skill in value]
        elif field_name == "work_history" and value is not None:
            value = [WorkExperience.from_request(item) if isinstance(item, WorkExperienceRequest) else WorkExperience(**item) for item in value]
        elif field_name == "projects" and value is not None:
            value = [Project.from_request(item) if isinstance(item, ProjectRequest) else Project(**item) for item in value]
        elif field_name == "education" and value is not None:
            value = deepcopy(value)
        elif field_name == "certifications" and value is not None:
            value = list(value)
        setattr(self, field_name, value)
