from copy import deepcopy
from datetime import datetime, timezone
from email.utils import parseaddr
from typing import Any, Dict, List, Optional
from uuid import uuid4

from domains.candidate.schemas import CandidateRequest
from domains.candidate.schemas import CandidateValidationError


class Candidate:
    EDITABLE_ATTRIBUTES = frozenset(CandidateRequest.model_fields.keys())

    candidate_id: str
    name: str
    email: str
    role: str
    designation: str
    current_company: str
    previous_companies: List[Dict[str, Any]]
    account_created_at: datetime
    active_status: str
    deactivate_reason: Optional[str]

    def __init__(self, request: CandidateRequest):

        self._set_editable_attributes(**request.model_dump())
        self._assign_other_attributes()

    def _assign_other_attributes(self) -> None:
        self.candidate_id = str(uuid4())
        self.account_created_at = datetime.now(timezone.utc)
        self.active_status = "active"
        self.deactivate_reason: Optional[str] = None

    def update_details(self, **attributes: Any) -> None:
        unknown_attributes = set(attributes) - self.EDITABLE_ATTRIBUTES
        if unknown_attributes:
            attribute_names = ", ".join(sorted(unknown_attributes))
            raise CandidateValidationError(f"Attributes cannot be updated: {attribute_names}")
        self._set_editable_attributes(**attributes)

    def _set_editable_attributes(self, **attributes: Any) -> None:
        for attribute, value in attributes.items():
            if attribute in {"name", "role", "designation", "current_company"}:
                if not isinstance(value, str) or not value.strip():
                    raise CandidateValidationError(f"{attribute} must be a non-empty string")
                value = value.strip()
            elif attribute == "email":
                normalized_email = value.strip().lower() if isinstance(value, str) else ""
                _, parsed_email = parseaddr(normalized_email)
                if (
                    parsed_email != normalized_email
                    or "@" not in parsed_email
                    or parsed_email.startswith("@")
                    or parsed_email.endswith("@")
                ):
                    raise CandidateValidationError("email must be valid")
                value = normalized_email
            elif attribute == "previous_companies":
                if not isinstance(value, list) or not all(isinstance(company, dict) for company in value):
                    raise CandidateValidationError("previous_companies must be a list of objects")
                value = deepcopy(value)
            setattr(self, attribute, value)

    def activate(self) -> None:
        self.active_status = "active"
        self.deactivate_reason = None

    def deactivate(self, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise CandidateValidationError("deactivation reason must be a non-empty string")
        self.active_status = "not-active"
        self.deactivate_reason = reason.strip()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "designation": self.designation,
            "current_company": self.current_company,
            "previous_companies": deepcopy(self.previous_companies),
            "account_created_at": self.account_created_at,
            "active_status": self.active_status,
            "deactivate_reason": self.deactivate_reason,
        }
