from datetime import datetime
from typing import Literal, TypeAlias, List, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field
from agent.skills.skill_loader import Skill

class AuthRequest(BaseModel):
    user_id: int
    cretead_at: datetime


class UserLoginRequest(BaseModel):
    user_id: int
    role: Literal["admin", "interviewer", "candidate"]


class UserLoginResponse(BaseModel):
    user_id: int
    message: str
    status: int


class UserLoginError(Exception):
    pass


class ChatRequest(BaseModel):
    user_id: int    
    message: str
    message_id: str = Field(min_length=1, max_length=32)
    attachment_flag: bool
    url: Optional[str] = None
    mode_type: Literal['plan', 'agent', 'auto']


class RequestContext(ChatRequest):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    session_id: str  
    run_id: str  
    created_at: datetime
    started_at: datetime
    completed_at: datetime | None = None
    model: frozenset[str] = Field(default_factory=frozenset)
    user_role : frozenset[str] = Field(default_factory=frozenset)
    tools : frozenset[List[str]] = Field(default_factory=frozenset)
    skills : frozenset[Skill] = Field(default_factory=frozenset)



class Telemetry(BaseModel):
    model: str | None = None
    latency_ms: float | None = Field(default=None, ge=0)
    tokens: int | None = None

class ChatResponse(BaseModel):
    user_id: int    
    message_id: str
    created_at: datetime
    status: Literal['queued', 'failed', 'completed' ,'cancelled']
    response: Optional[str] = None
    citations: Optional[List[Dict[str, str]]] =  None
    suggested_actions: Optional[List[Dict[str, str]]] =  None
    telemetry: Optional[Telemetry] = None



SessionType: TypeAlias = Literal["active", "closed", "deleted"]
ConversationType: TypeAlias = Literal["question", "answer"]
UserRole: TypeAlias = Literal["user", "admin", "assistant"]
MessageStatus: TypeAlias = Literal["queued", "running", "completed", "failed"]

class SessionDatabase(BaseModel):
    user_id: int
    session_id: str
    request_type: SessionType
    metadata: str | None = None    
    created_at: datetime

class MessageDatabase(BaseModel):
    user_id: int
    session_id: str
    message_id: str = Field(min_length=1, max_length=32)
    run_id: str = Field(min_length=1, max_length=32)
    user_role: UserRole
    request_type: ConversationType    
    metadata: str | dict | None = None
    status: MessageStatus    
    created_at: datetime
    started_at: datetime
    completed_at: datetime | None = None

class AgentError(Exception):
    pass
