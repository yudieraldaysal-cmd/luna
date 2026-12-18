"""Voice routes: blocking full turn + WebSocket streaming with partial transcripts."""

import asyncio
import base64
import json
import uuid

import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from luna.service import LunaService

router = APIRouter(prefix="/api", tags=["voice"])

STREAM_SAMPLE_RATE = 16000


def get_service() -> LunaService:
    from fastapi import Request
    raise NotImplementedError


class TTSRequest(BaseModel):
    text: str


class VoiceTurnResponse(BaseModel):
    transcript: str
    response: str
    intent: str
    backend: str
    audio_base64: str


@router.post("/voice/turn", response_model=VoiceTurnResponse)
async def voice_turn(
    audio: UploadFile = File(...),
    service: LunaService = Depends(get_service),
) -> VoiceTurnResponse:
    """Blocking full turn: upload WAV -> transcript -> reply -> spoken reply."""
    payload = await audio.read()
    if not payload:
        raise HTTPException(status_code=400, detail="empty audio payload")
    try:
        result = await asyncio.to_thread(service.handle_audio_wav, payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"voice turn failed: {exc}")
    return VoiceTurnResponse(
        transcript=result.transcript,
        response=result.response_text,
        intent=result.intent,
        backend=result.backend.value,
        audio_base64=base64.b64encode(result.audio_wav).decode("ascii"),
    )


@router.post("/tts")
async def synthesize(
    request: TTSRequest,
    service: LunaService = Depends(get_service),
) -> Response:
    """Synthesize speech for arbitrary text and return a WAV file."""
    try:
        wav_bytes = await asyncio.to_thread(service.synthesize_wav, request.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"tts failed: {exc}")
    return Response(content=wav_bytes, media_type="audio/wav")


def _pcm16_to_float32(payload: bytes) -> np.ndarray:
    if len(payload) % 2:
        payload = payload[:-1]
    samples = np.frombuffer(payload, dtype=np.int16)
    return (samples.astype(np.float32) / 32768.0).copy()


@router.websocket("/ws/audio")
async def websocket_audio(websocket: WebSocket, service: LunaService = Depends(get_service)) -> None:
    """Streaming voice session.

    Client sends Int16LE mono 16 kHz PCM chunks as binary frames and control
    messages as JSON text frames (`start`, `partial`, `stop`). The server keeps
    the accumulated buffer and answers with partial transcripts, a final JSON
    payload and, finally, a binary WAV frame with the spoken reply.
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())[:8]
    buffer = bytearray()
    finalized = False

    await websocket.send_json({"type": "ready", "session_id": session_id})

    try:
        while True:
            message = await websocket.receive()

            if message.get("type") == "websocket.disconnect":
                break

            data_bytes = message.get("bytes")
            if data_bytes:
                buffer.extend(data_bytes)
                continue

            text_payload = message.get("text")
            if not text_payload:
                continue

            try:
                control = json.loads(text_payload)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "error": "invalid control message"})
                continue

            action = control.get("type")

            if action == "start":
                buffer.clear()
                finalized = False
                await websocket.send_json({"type": "state", "state": "listening"})
                continue

            if action == "partial":
                if len(buffer) < STREAM_SAMPLE_RATE * 2 * 0.4:
                    continue
                await websocket.send_json({"type": "state", "state": "transcribing"})
                try:
                    audio = _pcm16_to_float32(bytes(buffer))
                    stt = await asyncio.to_thread(service.ensure_stt)
                    transcription = await asyncio.to_thread(stt.transcribe, audio)
                    await websocket.send_json(
                        {"type": "partial", "text": transcription.text, "partial": True}
                    )
                except Exception as exc:
                    await websocket.send_json({"type": "error", "error": f"partial failed: {exc}"})
                await websocket.send_json({"type": "state", "state": "listening"})
                continue

            if action == "stop":
                if finalized:
                    await websocket.send_json({"type": "error", "error": "session already finalized"})
                    continue
                finalized = True
                wake_gate = bool(control.get("wake_gate"))
                await websocket.send_json({"type": "state", "state": "thinking"})
                try:
                    audio = _pcm16_to_float32(bytes(buffer))
                    if wake_gate:
                        detected, spoken = await asyncio.to_thread(service.check_wake, audio)
                        if not detected:
                            finalized = False
                            await websocket.send_json({"type": "no_wake", "text": spoken})
                            await websocket.send_json({"type": "state", "state": "listening"})
                            continue
                        transcript_text = spoken
                    else:
                        stt = await asyncio.to_thread(service.ensure_stt)
                        transcription = await asyncio.to_thread(stt.transcribe, audio)
                        transcript_text = transcription.text
                    result = await asyncio.to_thread(service.handle_text, transcript_text, "", "voice")
                    reply_text = result.text or "Entendido."
                    wav_out = await asyncio.to_thread(service.synthesize_wav, reply_text)
                    await websocket.send_json(
                        {
                            "type": "final",
                            "transcript": transcript_text,
                            "response": reply_text,
                            "intent": result.intent,
                            "backend": result.backend.value,
                            "voice_mode": result.voice_mode,
                            "conversational_mode": result.conversational_mode,
                        }
                    )
                    if wav_out:
                        await websocket.send_json({"type": "state", "state": "speaking"})
                        await websocket.send_bytes(wav_out)
                    await websocket.send_json({"type": "state", "state": "idle"})
                except Exception as exc:
                    await websocket.send_json({"type": "error", "error": f"finalize failed: {exc}"})
                continue

            await websocket.send_json({"type": "error", "error": f"unknown action: {action}"})

    except WebSocketDisconnect:
        pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.post("/voice/start")
async def start_voice_session() -> dict:
    return {"session_id": str(uuid.uuid4())[:8]}


@router.post("/voice/stop")
async def stop_voice_session(session_id: str) -> dict:
    return {"stopped": True, "session_id": session_id}
