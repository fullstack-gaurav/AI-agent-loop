from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class SkillRequest(BaseModel):
    name: str
    category: str
    proficiency: str
    years_of_experience: float = Field(ge=0)
    evidence: str | None = None


class WorkExperienceRequest(BaseModel):
    company: str
    title: str
    start_date: date
    end_date: date | None = None
    responsibilities: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class ProjectRequest(BaseModel):
    name: str
    description: str
    role: str
    technologies: list[str] = Field(default_factory=list)
    outcomes: list[str] = Field(default_factory=list)


class ProfileRequest(BaseModel):
    candidate_id: str
    summary: str | None = None
    skills: list[SkillRequest] = Field(default_factory=list)
    experience_years: float | None = Field(default=None, ge=0)
    education: list[dict[str, Any]] = Field(default_factory=list)
    work_history: list[WorkExperienceRequest] = Field(default_factory=list)
    projects: list[ProjectRequest] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    resume_file_reference: str | None = None


class ProfileUpdateRequest(BaseModel):
    summary: str | None = None
    skills: list[SkillRequest] | None = None
    experience_years: float | None = Field(default=None, ge=0)
    education: list[dict[str, Any]] | None = None
    work_history: list[WorkExperienceRequest] | None = None
    projects: list[ProjectRequest] | None = None
    certifications: list[str] | None = None
    resume_file_reference: str | None = None


class ProfileNotFoundError(Exception):
    pass


class ProfileValidationError(ValueError):
    pass
