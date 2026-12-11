"""
Transcription worker: faster-whisper small int8 on CPU.
Expected RTF ~0.05–0.08 on 12-core hardware → 25–40 ms per 500 ms chunk.
One worker instance per speaker stream so both sides process concurrently.
"""
import threading
import time

import numpy as np
from faster_whisper import WhisperModel

import config
from transcription.bus import TranscriptBus, TranscriptSegment


class TranscriptionWorker:
    def __init__(self, speaker: str, bus: TranscriptBus) -> None:
        self._speaker = speaker
        self._bus = bus
        self._model: WhisperModel | None = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._buffer: list[np.ndarray] = []
        self._buffer_lock = threading.Lock()
        self._buffer_event = threading.Event()

    # --- model lifecycle ---

    def load_model(self) -> None:
        self._model = WhisperModel(
            config.WHISPER_MODEL,
            device="cpu",
            compute_type=config.WHISPER_COMPUTE_TYPE,
        )

    def share_model(self, model: WhisperModel) -> None:
        """Accept a model loaded by another worker to avoid double memory."""
        self._model = model

    # --- streaming control ---

    def enqueue(self, chunk: np.ndarray, speaker: str, timestamp: float) -> None:
        with self._buffer_lock:
            self._buffer.append(chunk)
        self._buffer_event.set()

    def start(self) -> None:
        if self._model is None:
            self.load_model()
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True, name=f"worker-{self._speaker}")
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        self._buffer_event.set()
        if self._thread:
            self._thread.join(timeout=5.0)
        with self._buffer_lock:
            self._buffer.clear()

    # --- inference loop ---

    # Minimum audio to accumulate before calling Whisper (reduces fragments).
    _MIN_BUFFER_S = 0.8
    # RMS below this is treated as silence — suppresses Whisper hallucination.
    _ENERGY_GATE = 0.005

    def _run(self) -> None:
        pending: list[np.ndarray] = []

        while self._running:
            # Wait up to 1 s for new audio; timeout forces a flush of any pending audio.
            fired = self._buffer_event.wait(timeout=1.0)
            self._buffer_event.clear()

            with self._buffer_lock:
                if self._buffer:
                    pending.extend(self._buffer)
                    self._buffer.clear()

            if not pending:
                continue

            total_s = sum(a.shape[0] for a in pending) / config.SAMPLE_RATE

            # Keep accumulating if a chunk just arrived and we don't have enough yet.
            if fired and total_s < self._MIN_BUFFER_S:
                continue

            audio = np.concatenate(pending)
            pending.clear()

            # Energy gate: skip near-silence to suppress Whisper hallucination.
            if float(np.sqrt(np.mean(audio ** 2))) < self._ENERGY_GATE:
                continue

            segments, _ = self._model.transcribe(
                audio,
                language=config.WHISPER_LANGUAGE,
                beam_size=1,
                condition_on_previous_text=False,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 200},
            )
            for seg in segments:
                text = seg.text.strip()
                if text:
                    self._bus.put(TranscriptSegment(
                        speaker=self._speaker,
                        text=text,
                        timestamp=time.time(),
                    ))
