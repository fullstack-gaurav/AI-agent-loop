from domains.profiles.models import CandidateProfile
from domains.profiles.schemas import ProfileValidationError


class ProfileValidator:
    def validate(self, profile: CandidateProfile) -> None:
        if not profile.candidate_id.strip():
            raise ProfileValidationError("candidate_id is required")
        if profile.experience_years is not None and profile.experience_years < 0:
            raise ProfileValidationError("experience_years cannot be negative")
        for work_experience in profile.work_history:
            if work_experience.end_date and work_experience.end_date < work_experience.start_date:
                raise ProfileValidationError("work history end_date cannot be before start_date")
