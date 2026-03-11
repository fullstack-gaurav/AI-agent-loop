from datetime import date

import pytest

from domains.profiles.repository import ProfileRepository
from domains.profiles.schemas import (
    ProfileRequest,
    ProfileUpdateRequest,
    ProfileValidationError,
    SkillRequest,
    WorkExperienceRequest,
)
from domains.profiles.service import ProfileService


def profile_request() -> ProfileRequest:
    return ProfileRequest(
        candidate_id="candidate-1",
        summary="Backend engineer",
        skills=[
            SkillRequest(
                name="Python",
                category="technical",
                proficiency="advanced",
                years_of_experience=5,
            )
        ],
        work_history=[
            WorkExperienceRequest(
                company="Acme",
                title="Engineer",
                start_date=date(2020, 1, 1),
                end_date=date(2024, 1, 1),
            )
        ],
        resume_file_reference="object://resumes/candidate-1.pdf",
    )


def test_profile_creation_and_update() -> None:
    service = ProfileService(ProfileRepository())
    profile = service.create_profile(profile_request())

    updated = service.update_profile(
        profile.profile_id,
        ProfileUpdateRequest(experience_years=5, certifications=["AWS Certified"]),
    )

    assert updated["candidate_id"] == "candidate-1"
    assert updated["skills"][0]["name"] == "Python"
    assert updated["certifications"] == ["AWS Certified"]
    assert service.get_profile_by_candidate("candidate-1")["profile_id"] == profile.profile_id


def test_profile_rejects_duplicate_candidate_and_invalid_history() -> None:
    service = ProfileService(ProfileRepository())
    service.create_profile(profile_request())
    with pytest.raises(ProfileValidationError, match="already exists"):
        service.create_profile(profile_request())

    profile = service.create_profile(ProfileRequest(candidate_id="candidate-2"))
    with pytest.raises(ProfileValidationError, match="end_date"):
        service.update_profile(
            profile.profile_id,
            ProfileUpdateRequest(
                work_history=[
                    WorkExperienceRequest(
                        company="Acme",
                        title="Engineer",
                        start_date=date(2024, 1, 1),
                        end_date=date(2020, 1, 1),
                    )
                ]
            ),
        )
