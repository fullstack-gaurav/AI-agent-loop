import asyncio
import logging
import os
import shutil
import tempfile
import threading
from pathlib import Path

from speech.stt import Transcript, extend_transcript, load_mono_16k

RECORDINGS = Path(__file__).resolve().parent.parent / "data" / "recordings"
log = logging.getLogger("orator")

_guard = threading.Lock()
_locks: dict[str, threading.Lock] = {}


def recording_path(interview_id: str) -> Path:
    return RECORDINGS / f"{interview_id}.webm"


def _lock_for(interview_id: str) -> threading.Lock:
    with _guard:
        lock = _locks.get(interview_id)
        if lock is None:
            lock = threading.Lock()
            _locks[interview_id] = lock
        return lock


async def receive_recording(websocket, interview_id: str) -> int:
    path = recording_path(interview_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    received = 0
    chunks = 0
    transcript = Transcript()
    lock = _lock_for(interview_id)
    send_lock = asyncio.Lock()
    counts = {"received": 0, "chunks": 0}

    async def publish() -> None:
        async with send_lock:
            await websocket.send_json(
                {
                    "received_bytes": counts["received"],
                    "chunks": counts["chunks"],
                    "transcript": transcript.read(),
                }
            )

    with lock:
        handle = path.open("wb")
    worker = asyncio.create_task(_transcribe_loop(interview_id, path, lock, transcript, publish))
    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            data = message.get("bytes")
            if not data:
                continue
            with lock:
                handle.write(data)
                handle.flush()
            received += len(data)
            chunks += 1
            counts["received"] = received
            counts["chunks"] = chunks
            if chunks == 1 or chunks % 5 == 0:
                log.info("%s stream %s KB in %s pieces", interview_id, received // 1024, chunks)
            try:
                await publish()
            except RuntimeError:
                break
    finally:
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
        handle.close()
        log.info("%s stream saved %s bytes", interview_id, received)
    return received


async def _transcribe_loop(
    interview_id: str,
    path: Path,
    lock: threading.Lock,
    transcript: Transcript,
    publish,
) -> None:
    previous = ""
    while True:
        await asyncio.sleep(4)
        try:
            text = await asyncio.to_thread(_transcribe_snapshot, path, lock, transcript)
        except Exception:
            log.exception("%s speech recognition failed", interview_id)
            continue
        if text == previous:
            continue
        fresh = text[len(previous):].strip() if text.startswith(previous) else text
        previous = text
        if fresh:
            print(f"STT: {fresh}", flush=True)
        try:
            await publish()
        except RuntimeError:
            return


def _transcribe_snapshot(path: Path, lock: threading.Lock, transcript: Transcript) -> str:
    if not path.exists() or path.stat().st_size < 1000:
        return transcript.read()
    fd, name = tempfile.mkstemp(suffix=".webm")
    os.close(fd)
    try:
        with lock:
            shutil.copyfile(path, name)
        audio = load_mono_16k(Path(name))
    finally:
        Path(name).unlink(missing_ok=True)
    return extend_transcript(transcript, audio)
