from domains.candidate.models import Candidate
from domains.candidate.repository import CandidateRepository
from domains.candidate.schemas import CandidateRequest


class CandidateService:
    def __init__(self, repository: CandidateRepository) -> None:
        self.repository = repository

    def create_candidate(self, request: CandidateRequest) -> Candidate:
        candidate = Candidate(request)
        return self.repository.create(candidate)

    def get_candidate_detail(self, candidate_id: str) -> dict:
        return self.repository.get(candidate_id).to_dict()

    def update_details(self, candidate_id: str, **attributes) -> dict:
        candidate = self.repository.get(candidate_id)
        candidate.update_details(**attributes)
        return self.repository.update(candidate).to_dict()

    def activate(self, candidate_id: str) -> Candidate:
        candidate = self.repository.get(candidate_id)
        candidate.activate()
        return self.repository.update(candidate)

    def deactivate(self, candidate_id: str, reason: str) -> Candidate:
        candidate = self.repository.get(candidate_id)
        candidate.deactivate(reason)
        return self.repository.update(candidate)
