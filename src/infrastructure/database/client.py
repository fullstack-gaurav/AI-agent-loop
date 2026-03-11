from datetime import datetime
from zoneinfo import ZoneInfo

import psycopg
from apps.api.schemas import SessionDatabase, MessageDatabase
from config.config import DATABASE_URL
from sqlalchemy import DateTime, String, create_engine, text, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column
from sqlalchemy.orm.decl_api import DeclarativeBase



def db_connect():
    return psycopg.connect(DATABASE_URL, options="-c timezone=Asia/Kolkata")


def _sqlalchemy_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


engine = create_engine(
    _sqlalchemy_url(DATABASE_URL),
    connect_args={"options": "-c timezone=Asia/Kolkata"},
)


""" ------------------------------------ Session ------------------------------------"""
class Base(DeclarativeBase):
    pass


class AgentSession(Base):
    __tablename__ = "agent_session"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    session_id: Mapped[str] = mapped_column(String(32))
    request_type: Mapped[str]    
    details: Mapped[dict] = mapped_column("metadata", JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
Base.metadata.create_all(engine)

def save_session(record: SessionDatabase) -> bool:
    row = AgentSession(
        user_id=record.user_id,
        session_id=str(record.session_id),
        request_type=record.request_type,
        details=_as_metadata('metadata',record.metadata),
        created_at=record.created_at,
    )
    with Session(engine) as session:
        session.add(row)
        session.commit()
        session.refresh(row)
    return True

def fetch_session(user_id: int):
    with Session(engine) as session:
        statement = text("SELECT * " \
                        "FROM agent_session " \
                        "WHERE user_id = :user_id "
                        "and created_at >= NOW() - INTERVAL '60 minutes' " \
                        "order by id desc " \
                        "limit 1")
        results = session.execute(statement, {"user_id": user_id}).fetchone()
        return results

# print(fetch_session(user_id = 0))

""" ------------------------------------ Message ------------------------------------"""
class AgentMessage(Base):
    __tablename__ = "agent_message"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    session_id: Mapped[str] = mapped_column(String(32))
    message_id: Mapped[str] = mapped_column(String(32))
    run_id: Mapped[str] = mapped_column(String(32))
    user_role: Mapped[str] = mapped_column(String(32))
    request_type: Mapped[str]    
    details: Mapped[dict] = mapped_column("metadata", JSONB)
    status: Mapped[str] = mapped_column(String(32))    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))    

Base.metadata.create_all(engine)

def save_message(record: MessageDatabase) -> bool:
    row = AgentMessage(
        user_id=record.user_id,
        session_id=str(record.session_id),
        message_id = str(record.message_id),
        run_id = str(record.run_id),
        user_role = str(record.user_role),        
        request_type = record.request_type,
        details=_as_metadata('metadata',record.metadata),
        status=record.status,
        created_at=record.created_at,        
        started_at=record.started_at,
        completed_at=record.completed_at,
    )
    with Session(engine) as session:
        session.add(row)
        session.commit()
        session.refresh(row)
    return True


def fetch_message(message_id: str) -> dict | None:
    with Session(engine) as session:
        statement = text(
            "SELECT user_id, session_id, message_id, status, created_at "
            "FROM agent_message "
            "WHERE message_id = :message_id"
        )
        row = session.execute(statement, {"message_id": message_id}).mappings().first()
        return dict(row) if row else None


def fetch_conversation_by_sessionid(user_id: int, session_id: str):
    with Session(engine) as session:
        statement = text("SELECT * " \
                        "FROM agent_conversation " \
                        "WHERE user_id = :user_id " \
                        "and session_id = :session_id "
                        "and created_at >= NOW() - INTERVAL '100000 minutes' " \
                        "order by id desc " \
                        "limit 10")
        results = session.execute(statement, {"user_id": user_id, "session_id": session_id}).mappings().all()
        return [dict(row) for row in results]


# Utils
def _as_metadata(key: str, value: str | dict | None) -> dict:
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    return {key: value}


# print(" ==================")
# print(fetch_conversation_by_sessionid(0, '3e32aed9-d5c5-4a55-b81'))