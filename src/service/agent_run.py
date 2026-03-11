from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import anyio
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from agent.hooks.model import HookDenied
from factory.agent import get_hook_runner, get_orchestrator
from apps.api.schemas import ChatRequest, ChatResponse, MessageDatabase, RequestContext, SessionDatabase
from evals.tasks import enqueue_evaluate_turn
from infrastructure.database.client import fetch_message, fetch_session, save_message, save_session
from utils.utils import create_uuid
from common.logging import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)

IST = ZoneInfo("Asia/Kolkata")


class AgentRunService:

    def __init__(self, request: ChatRequest):
        self.request = request
        # self.dependencies = dependencies

    def __call__(self) -> ChatResponse:
        return self.run()

    def run(self) -> ChatResponse:
        existing = fetch_message(self.request.message_id)
        if existing:
            return self._already_saved(existing)

        session_id, session_exists = create_session(self.request.user_id)
        created_at = datetime.now(IST)        
        run_id = create_uuid()
        user_role = get_user_role()

        request_context = self.create_run_context(session_id, run_id,
                                                  user_role,
                                                  created_at, created_at)

        # Checked before anything is stored, so a blocked message is never saved.
        decision = get_hook_runner().on_request_received(request_context, request_context.message)
        if decision.denied:
            return ChatResponse(
                user_id=self.request.user_id,
                message_id=self.request.message_id,
                created_at=created_at,
                status="failed",
                response=decision.reason,
            )
        request_context = request_context.model_copy(update={"message": decision.value})

        logger.info("saving data to session database")
        if not session_exists:
            save_session(SessionDatabase(
                user_id=self.request.user_id,
                session_id=session_id,
                request_type="active",
                metadata=request_context.message,
                created_at=created_at,
            ))

        message_record = MessageDatabase(
            user_id=self.request.user_id,
            session_id=session_id,
            message_id=self.request.message_id,
            run_id=run_id,
            request_type="question",
            user_role=user_role,
            status="queued",
            metadata={
                "message": request_context.message,
                "mode_type": self.request.mode_type,
                "attachment_flag": self.request.attachment_flag,
                "url": self.request.url,
            },
            created_at=created_at,
            started_at=created_at,
            completed_at=None,
        )
        try:            
            save_message(message_record)
        except IntegrityError:
            existing = fetch_message(self.request.message_id)
            if existing:
                return self._already_saved(existing)
            raise
        logger.info("request saved session_id=%s message_id=%s", session_id, self.request.message_id)
    
        final_status = "completed"
        try:
            answer = anyio.run(get_orchestrator().run, request_context)
        except HookDenied as exc:
            answer = f"Request blocked: {exc.reason}"
            final_status = "failed"
        except Exception:
            logger.exception("agent run failed run_id=%s", run_id)
            answer = "No response"
            final_status = "failed"

        logger.info(f"answer: {answer}")

        completed_at = datetime.now(IST)
        save_message(MessageDatabase(
            user_id=self.request.user_id,
            session_id=session_id,
            message_id=create_uuid(),
            run_id=run_id,
            request_type="answer",
            user_role="assistant",
            status=final_status,
            metadata={"message": answer},
            created_at=created_at,
            started_at=request_context.started_at,
            completed_at=completed_at,
        ))
        _enqueue_eval(
            prompt=request_context.message,
            response=answer,
            run_id=run_id,
            message_id=self.request.message_id,
        )
        return ChatResponse(
            user_id=self.request.user_id,
            message_id=self.request.message_id,
            created_at=created_at,
            status=final_status,
            response=answer,
        )

    def create_run_context(self, session_id, run_id, user_role,
                           created_at, started_at) -> RequestContext:
        return RequestContext(**self.request.model_dump(),
                              session_id=session_id,
                              run_id=run_id,
                              created_at = created_at,
                              started_at = started_at,
                              user_role=frozenset({user_role}))    
    
    def _already_saved(self, existing: dict) -> ChatResponse:
        if existing["user_id"] != self.request.user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="message_id already belongs to another user",
            )
        logger.info("request already saved message_id=%s", self.request.message_id)
        return _queued_response(self.request.user_id, self.request.message_id, existing["created_at"])


def create_session(user_id: int):
    result = fetch_session(user_id)
    if not result:
        return create_uuid(), False
    return result._mapping["session_id"], True


def _queued_response(user_id: int, message_id: str, created_at: datetime) -> ChatResponse:
    return ChatResponse(
        user_id=user_id,
        message_id=message_id,
        created_at=created_at,
        status="queued",
    )


def get_user_role():
    return "user"


def _enqueue_eval(*, prompt: str, response: str, run_id: str, message_id: str) -> None:
    try:
        enqueue_evaluate_turn(prompt, response, run_id, message_id)
    except Exception:
        logger.exception("failed to enqueue eval run_id=%s", run_id)


if __name__ == "__main__":
    request = ChatRequest(user_id=1, message="sss", message_id=create_uuid(), attachment_flag=False, url=None, mode_type='plan')

    runner = AgentRunService(request)
    runner.run()