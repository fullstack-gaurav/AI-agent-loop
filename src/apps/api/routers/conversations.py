from datetime import datetime
import pytz
import anyio
from apps.api.dependencies import ApplicationDependenciesDep
from apps.api.schemas import ChatRequest, ChatResponse
from common.security import token_validation
from fastapi import APIRouter, Depends, HTTPException, status
from common.logging import get_logger
from service.agent_run import AgentRunService

logger = get_logger(__name__)

conversation_router = APIRouter(prefix="/v1", tags=["Conversation"])

@conversation_router.post("/conversations", response_model=ChatResponse)
def conversations(
    request: ChatRequest,
    dependencies: ApplicationDependenciesDep,
    _: None = Depends(token_validation),
) -> ChatResponse:
    
    runner = AgentRunService(request)    
    return runner()

 