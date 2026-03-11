from threading import RLock

from domains.candidate.models import Candidate
from domains.candidate.schemas import CandidateNotFoundError, CandidateValidationError


class CandidateRepository:
    """Thread-safe in-memory repository for local development and tests."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._candidates: dict[str, Candidate] = {}

    def create(self, candidate: Candidate) -> Candidate:
        with self._lock:
            if candidate.candidate_id in self._candidates:
                raise CandidateValidationError(f"Candidate {candidate.candidate_id} already exists")
            self._candidates[candidate.candidate_id] = candidate
            return candidate

    def get(self, candidate_id: str) -> Candidate:
        with self._lock:
            try:
                return self._candidates[candidate_id]
            except KeyError as error:
                raise CandidateNotFoundError(f"Candidate {candidate_id} was not found") from error

    def update(self, candidate: Candidate) -> Candidate:
        with self._lock:
            if candidate.candidate_id not in self._candidates:
                raise CandidateNotFoundError(f"Candidate {candidate.candidate_id} was not found")
            self._candidates[candidate.candidate_id] = candidate
            return candidate
