"""What the server remembers.

interviews   one row per practice session
turns        one row per question; answer is empty until the candidate submits
reports      one row, written only when the interview ends
"""

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from infrastructure.database.orm_models import InterviewError

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "interviews.db"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path: Path = DB_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._write = threading.Lock()
        self._guard = threading.Lock()
        self._interview_locks: dict[str, threading.Lock] = {}
        self._init()

    def _init(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS interviews (
                id TEXT PRIMARY KEY,
                candidate_name TEXT NOT NULL,
                role TEXT NOT NULL,
                focus TEXT NOT NULL,
                status TEXT NOT NULL,
                engine TEXT NOT NULL,
                question_total INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interview_id TEXT NOT NULL,
                position INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT,
                score INTEGER,
                note TEXT,
                UNIQUE (interview_id, position),
                FOREIGN KEY (interview_id) REFERENCES interviews(id)
            );
            CREATE TABLE IF NOT EXISTS reports (
                interview_id TEXT PRIMARY KEY,
                overall_score INTEGER NOT NULL,
                summary TEXT NOT NULL,
                strengths TEXT NOT NULL,
                improvements TEXT NOT NULL,
                FOREIGN KEY (interview_id) REFERENCES interviews(id)
            );
            """
        )
        self._conn.commit()

    def lock_for(self, interview_id: str) -> threading.Lock:
        with self._guard:
            lock = self._interview_locks.get(interview_id)
            if lock is None:
                lock = threading.Lock()
                self._interview_locks[interview_id] = lock
            return lock

    def create_interview(
        self,
        *,
        name: str,
        role: str,
        focus: str,
        engine: str,
        question_total: int,
        first_question: str,
    ) -> str:
        interview_id = uuid.uuid4().hex[:12]
        with self._write:
            with self._conn:
                self._conn.execute(
                    """
                    INSERT INTO interviews (
                        id, candidate_name, role, focus, status, engine,
                        question_total, created_at
                    ) VALUES (?, ?, ?, ?, 'in_progress', ?, ?, ?)
                    """,
                    (interview_id, name, role, focus, engine, question_total, _now()),
                )
                self._conn.execute(
                    """
                    INSERT INTO turns (interview_id, position, question)
                    VALUES (?, 1, ?)
                    """,
                    (interview_id, first_question),
                )
        return interview_id

    def apply_result(self, interview_id: str, position: int, answer: str, result: dict) -> None:
        with self._write:
            with self._conn:
                updated = self._conn.execute(
                    """
                    UPDATE turns SET answer = ?
                    WHERE interview_id = ? AND position = ? AND answer IS NULL
                    """,
                    (answer, interview_id, position),
                )
                if updated.rowcount != 1:
                    raise InterviewError(409, "That question was already answered.")
                if result["kind"] == "question":
                    self._conn.execute(
                        """
                        INSERT INTO turns (interview_id, position, question)
                        VALUES (?, ?, ?)
                        """,
                        (interview_id, position + 1, result["question"]),
                    )
                    return
                for turn in result["turns"]:
                    self._conn.execute(
                        """
                        UPDATE turns SET score = ?, note = ?
                        WHERE interview_id = ? AND position = ?
                        """,
                        (turn["score"], turn["note"], interview_id, turn["position"]),
                    )
                report = result["report"]
                self._conn.execute(
                    """
                    INSERT INTO reports (
                        interview_id, overall_score, summary, strengths, improvements
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        interview_id,
                        report["overall_score"],
                        report["summary"],
                        json.dumps(report["strengths"]),
                        json.dumps(report["improvements"]),
                    ),
                )
                self._conn.execute(
                    "UPDATE interviews SET status = 'completed' WHERE id = ?",
                    (interview_id,),
                )

    def get_interview(self, interview_id: str) -> dict | None:
        with self._write:
            row = self._conn.execute(
                "SELECT * FROM interviews WHERE id = ?",
                (interview_id,),
            ).fetchone()
            if row is None:
                return None
            turns = self._conn.execute(
                "SELECT * FROM turns WHERE interview_id = ? ORDER BY position",
                (interview_id,),
            ).fetchall()
            report_row = self._conn.execute(
                "SELECT * FROM reports WHERE interview_id = ?",
                (interview_id,),
            ).fetchone()
        return _assemble(row, turns, report_row)


def _assemble(row: sqlite3.Row, turns: list[sqlite3.Row], report_row: sqlite3.Row | None) -> dict:
    transcript = []
    current_question = None
    question_number = row["question_total"]
    for turn in turns:
        if turn["answer"] is None:
            current_question = turn["question"]
            question_number = turn["position"]
            continue
        transcript.append(
            {
                "position": turn["position"],
                "question": turn["question"],
                "answer": turn["answer"],
                "score": turn["score"],
                "note": turn["note"],
            }
        )
    report = None
    if report_row is not None:
        report = {
            "overall_score": report_row["overall_score"],
            "summary": report_row["summary"],
            "strengths": json.loads(report_row["strengths"]),
            "improvements": json.loads(report_row["improvements"]),
        }
    return {
        "interview": {
            "id": row["id"],
            "candidate_name": row["candidate_name"],
            "role": row["role"],
            "focus": row["focus"],
            "status": row["status"],
            "engine": row["engine"],
            "question_total": row["question_total"],
            "question_number": question_number,
        },
        "transcript": transcript,
        "current_question": current_question,
        "report": report,
    }
