from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from infrastructure.database.repositories.db import Store
from speech.recording import receive_recording
import logging

streaming_router = APIRouter()
store = Store()


@streaming_router.websocket("/api/interviews/{interview_id}/stream")
async def interview_stream(websocket: WebSocket, interview_id: str):
    if store.get_interview(interview_id) is None:
        await websocket.close(code=4404)
        return
    await websocket.accept()
    logging.getLogger("orator").info("%s stream opened", interview_id)
    try:
        await receive_recording(websocket, interview_id)
    except WebSocketDisconnect:
        logging.getLogger("orator").info("%s stream closed", interview_id)

