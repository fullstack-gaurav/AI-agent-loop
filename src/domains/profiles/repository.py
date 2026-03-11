from threading import RLock

from domains.profiles.models import CandidateProfile
from domains.profiles.schemas import ProfileNotFoundError, ProfileValidationError


class ProfileRepository:
    """Thread-safe in-memory repository for local development and tests."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._profiles: dict[str, CandidateProfile] = {}
        self._profile_ids_by_candidate: dict[str, str] = {}

    def create(self, profile: CandidateProfile) -> CandidateProfile:
        with self._lock:
            if profile.candidate_id in self._profile_ids_by_candidate:
                raise ProfileValidationError("A profile already exists for this candidate")
            self._profiles[profile.profile_id] = profile
            self._profile_ids_by_candidate[profile.candidate_id] = profile.profile_id
            return profile

    def get(self, profile_id: str) -> CandidateProfile:
        with self._lock:
            try:
                return self._profiles[profile_id]
            except KeyError as error:
                raise ProfileNotFoundError(f"Profile {profile_id} was not found") from error

    def get_by_candidate_id(self, candidate_id: str) -> CandidateProfile:
        with self._lock:
            try:
                return self._profiles[self._profile_ids_by_candidate[candidate_id]]
            except KeyError as error:
                raise ProfileNotFoundError(f"Profile for candidate {candidate_id} was not found") from error

    def update(self, profile: CandidateProfile) -> CandidateProfile:
        with self._lock:
            if profile.profile_id not in self._profiles:
                raise ProfileNotFoundError(f"Profile {profile.profile_id} was not found")
            self._profiles[profile.profile_id] = profile
            return profile
