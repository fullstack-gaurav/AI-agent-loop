from pydantic import BaseModel
from typing import List, Dict, Any

class CandidateRequest(BaseModel):
    name: str 
    email: str
    role: str
    designation: str
    current_company: str
    previous_companies: List[Dict[str, Any]]


class CandidateNotFoundError(Exception):
    pass


class CandidateValidationError(ValueError):
    pass
