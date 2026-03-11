from typing import List, Literal

from pydantic import BaseModel, Field

class ContextRequest(BaseModel):
    user_id: int
    session_id: str    
    prompt: str

class SkillResponse(BaseModel):
    route: str    
    skills: List[str]
    reason: str
    required_inputs: List[str]
    missing_information: List[str]    
    confidence: float


class RouteDecision(BaseModel):
    """Orchestrator chooses skill path, agent path, or a direct answer."""

    mode: Literal["skill", "agent", "direct"]
    skills: List[str] = Field(default_factory=list)
    agents: List[str] = Field(default_factory=list)
    reason: str = ""
    confidence: float = 0.0
