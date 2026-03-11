import pytest

from domains.candidate.repository import CandidateRepository
from domains.candidate.schemas import (
    CandidateNotFoundError,
    CandidateRequest,
    CandidateValidationError,
)
from domains.candidate.service import CandidateService


def candidate_request() -> CandidateRequest:
    return CandidateRequest(
        name="Ada Lovelace",
        email="ADA@EXAMPLE.COM",
        role="Engineering",
        designation="Software Engineer",
        current_company="Analytical Engines",
        previous_companies=[{"name": "Mathematical Society"}],
    )


def test_candidate_creation_and_update_are_validated() -> None:
    service = CandidateService(CandidateRepository())
    candidate = service.create_candidate(candidate_request())

    details = service.update_details(candidate.candidate_id, name=" Ada ", email="ada@example.com")

    assert details["name"] == "Ada"
    assert details["email"] == "ada@example.com"
    assert details["candidate_id"] == candidate.candidate_id

    with pytest.raises(CandidateValidationError, match="cannot be updated"):
        service.update_details(candidate.candidate_id, active_status="active")


def test_candidate_status_transitions_and_not_found_errors() -> None:
    service = CandidateService(CandidateRepository())
    candidate = service.create_candidate(candidate_request())

    service.deactivate(candidate.candidate_id, "Candidate withdrew")
    assert service.get_candidate_detail(candidate.candidate_id)["active_status"] == "not-active"
    service.activate(candidate.candidate_id)
    details = service.get_candidate_detail(candidate.candidate_id)
    assert details["active_status"] == "active"
    assert details["deactivate_reason"] is None

    with pytest.raises(CandidateNotFoundError):
        service.get_candidate_detail("missing-candidate")
