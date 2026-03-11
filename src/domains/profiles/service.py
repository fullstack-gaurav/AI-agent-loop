from domains.profiles.extractor import ProfileExtractor
from domains.profiles.models import CandidateProfile
from domains.profiles.repository import ProfileRepository
from domains.profiles.schemas import ProfileRequest, ProfileUpdateRequest
from domains.profiles.validator import ProfileValidator


class ProfileService:
    def __init__(
        self,
        repository: ProfileRepository | None = None,
        validator: ProfileValidator | None = None,
    ) -> None:
        self.repository = repository or ProfileRepository()
        self.validator = validator or ProfileValidator()

    def create_profile(self, request: ProfileRequest) -> CandidateProfile:
        profile = CandidateProfile(request)
        self.validator.validate(profile)
        return self.repository.create(profile)

    def get_profile(self, profile_id: str) -> dict:
        return self.repository.get(profile_id).to_dict()

    def get_profile_by_candidate(self, candidate_id: str) -> dict:
        return self.repository.get_by_candidate_id(candidate_id).to_dict()

    def update_profile(self, profile_id: str, request: ProfileUpdateRequest) -> dict:
        profile = self.repository.get(profile_id)
        profile.update(request)
        self.validator.validate(profile)
        return self.repository.update(profile).to_dict()

    def extract_from_resume(self, profile_id: str, extractor: ProfileExtractor) -> dict:
        profile = self.repository.get(profile_id)
        if not profile.resume_file_reference:
            raise ValueError("resume_file_reference is required for extraction")
        profile.mark_processing()
        self.repository.update(profile)
        try:
            profile.update(extractor.extract(profile.resume_file_reference))
            self.validator.validate(profile)
            profile.mark_ready()
            return self.repository.update(profile).to_dict()
        except Exception as error:
            profile.mark_failed(str(error))
            self.repository.update(profile)
            raise
