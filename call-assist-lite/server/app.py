"""
FastAPI server — binds to 127.0.0.1 only.
No audio is written to disk.  No external connections are made.
"""
import asyncio
import json
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn

import config
import kb_engine
import ai_fallback
from audio.loopback import LoopbackAdapter
from audio.microphone import MicrophoneAdapter
from transcription.bus import TranscriptBus, TranscriptSegment
from transcription.worker import TranscriptionWorker

# ---------------------------------------------------------------------------
# Session state — module-level singletons
# ---------------------------------------------------------------------------
bus = TranscriptBus()
_clients: set[WebSocket] = set()
_loop: asyncio.AbstractEventLoop | None = None
_status: str = "ready"
_whisper_model = None     # shared WhisperModel instance; set in lifespan

# Per-card coaching cooldown — prevents same card firing repeatedly
_shown_cards: dict[str, float] = {}
_CARD_COOLDOWN = 90.0  # seconds before the same card can fire again

# Active adapters and workers; rebuilt each Start
_loopback: LoopbackAdapter | None = None
_microphone: MicrophoneAdapter | None = None
_caller_worker: TranscriptionWorker | None = None
_rep_worker: TranscriptionWorker | None = None

# ---------------------------------------------------------------------------
# Startup / shutdown
# ---------------------------------------------------------------------------

def _load_whisper():
    global _whisper_model
    from faster_whisper import WhisperModel
    _whisper_model = WhisperModel(
        config.WHISPER_MODEL,
        device="cpu",
        compute_type=config.WHISPER_COMPUTE_TYPE,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _loop
    _loop = asyncio.get_running_loop()
    n = kb_engine.load()
    print(f"KB loaded: {n} coaching cards", flush=True)
    print("Loading Whisper model (small int8)…", flush=True)
    await _loop.run_in_executor(None, _load_whisper)
    print(f"Ready.  Open  http://{config.SERVER_HOST}:{config.SERVER_PORT}", flush=True)
    yield
    _tear_down()


def _tear_down():
    if _loopback:
        _loopback.stop()
    if _microphone:
        _microphone.stop()
    if _caller_worker:
        _caller_worker.stop()
    if _rep_worker:
        _rep_worker.stop()


app = FastAPI(lifespan=lifespan)

# ---------------------------------------------------------------------------
# WebSocket helpers
# ---------------------------------------------------------------------------

async def _broadcast(msg: dict) -> None:
    dead: set[WebSocket] = set()
    for ws in list(_clients):
        try:
            await ws.send_text(json.dumps(msg))
        except Exception:
            dead.add(ws)
    _clients.difference_update(dead)


async def _maybe_ai_fallback(text: str) -> None:
    suggestion = await ai_fallback.query(text)
    if suggestion:
        await _broadcast({
            "type": "coaching",
            "source": "ai",
            "cards": [{"id": "ai-suggestion", "say": suggestion, "escalation": False}],
        })


def _on_segment(segment: TranscriptSegment) -> None:
    if _loop is None:
        return
    asyncio.run_coroutine_threadsafe(
        _broadcast({
            "type": "transcript",
            "speaker": segment.speaker,
            "text": segment.text,
            "ts": segment.timestamp,
        }),
        _loop,
    )
    cards = kb_engine.match(segment.text)
    now = time.monotonic()
    # Only surface cards that haven't been shown recently
    fresh = [c for c in cards if (now - _shown_cards.get(c.id, 0.0)) >= _CARD_COOLDOWN]
    if fresh:
        for c in fresh:
            _shown_cards[c.id] = now
        asyncio.run_coroutine_threadsafe(
            _broadcast({
                "type": "coaching",
                "source": "kb",
                "cards": [
                    {"id": c.id, "say": c.say, "escalation": c.is_escalation}
                    for c in fresh
                ],
            }),
            _loop,
        )
    else:
        # No fresh KB match — use AI fallback (also fires when card is on cooldown,
        # producing a naturally varied response instead of repeating the same script)
        asyncio.run_coroutine_threadsafe(
            _maybe_ai_fallback(segment.text),
            _loop,
        )

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    html = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    _clients.add(ws)
    ready = _whisper_model is not None
    await ws.send_text(json.dumps({
        "type": "status",
        "state": _status,
        "ready": ready,
    }))
    try:
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=20.0)
            except asyncio.TimeoutError:
                await ws.send_text(json.dumps({"type": "ping"}))
    except (WebSocketDisconnect, Exception):
        _clients.discard(ws)


@app.post("/control/{action}")
async def control(action: str) -> dict:
    global _loopback, _microphone, _caller_worker, _rep_worker, _status

    if action == "start":
        if _whisper_model is None:
            return {"ok": False, "error": "Model still loading — wait a moment"}

        try:
            # Fresh instances so Start can be called multiple times per session
            _caller_worker = TranscriptionWorker("CALLER", bus)
            _rep_worker = TranscriptionWorker("REP", bus)
            _caller_worker.share_model(_whisper_model)
            _rep_worker.share_model(_whisper_model)

            _loopback = LoopbackAdapter()
            _microphone = MicrophoneAdapter()

            bus.add_listener(_on_segment)
            _loopback.on_chunk = _caller_worker.enqueue
            _microphone.on_chunk = _rep_worker.enqueue

            _caller_worker.start()
            _rep_worker.start()
            _loopback.start()
            _microphone.start()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            return {"ok": False, "error": str(exc)}

        _status = "recording"
        await _broadcast({"type": "status", "state": "recording"})

    elif action == "pause":
        if _loopback:
            _loopback.on_chunk = None
        if _microphone:
            _microphone.on_chunk = None
        _status = "paused"
        await _broadcast({"type": "status", "state": "paused"})

    elif action == "resume":
        if _loopback and _caller_worker:
            _loopback.on_chunk = _caller_worker.enqueue
        if _microphone and _rep_worker:
            _microphone.on_chunk = _rep_worker.enqueue
        _status = "recording"
        await _broadcast({"type": "status", "state": "recording"})

    elif action == "stop":
        if _loopback:
            _loopback.on_chunk = None
            _loopback.stop()
        if _microphone:
            _microphone.on_chunk = None
            _microphone.stop()
        if _caller_worker:
            _caller_worker.stop()
        if _rep_worker:
            _rep_worker.stop()
        bus.clear()
        _shown_cards.clear()
        _status = "stopped"
        await _broadcast({"type": "status", "state": "stopped"})

    return {"ok": True}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def serve() -> None:
    uvicorn.run(
        app,
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        log_level=config.LOG_LEVEL,
    )
