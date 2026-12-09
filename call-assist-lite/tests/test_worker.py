"""
Unit tests for TranscriptionWorker and TranscriptBus.
Uses voiced-noise audio (not real speech) to exercise the pipeline
without requiring a microphone or the Whisper model to produce text.
"""
import time
import threading

import numpy as np
import pytest

from transcription.bus import TranscriptBus, TranscriptSegment
from transcription.worker import TranscriptionWorker


def _voiced_noise(duration_s: float = 1.0, sr: int = 16000) -> np.ndarray:
    """
    Amplitude-modulated harmonic stack approximating voiced speech
    formants.  Exercises the VAD + Whisper pipeline; transcript text
    is not asserted because this is not real speech.
    """
    t = np.linspace(0, duration_s, int(sr * duration_s), dtype=np.float32)
    sig = sum(a * np.sin(2 * np.pi * f * t)
              for f, a in [(150, .3), (300, .2), (600, .15), (1200, .08)])
    env = np.clip(0.5 + 0.5 * np.sin(2 * np.pi * 4.0 * t), 0.0, 1.0)
    return (sig * env).astype(np.float32)


# ---------------------------------------------------------------------------

def test_bus_listener_called():
    bus = TranscriptBus()
    got = []
    bus.add_listener(got.append)
    seg = TranscriptSegment(speaker="REP", text="hello", timestamp=1.0)
    bus.put(seg)
    assert got == [seg]


def test_bus_clear_removes_listeners():
    bus = TranscriptBus()
    got = []
    bus.add_listener(got.append)
    bus.put(TranscriptSegment("REP", "before", 1.0))
    assert len(got) == 1

    bus.clear()
    bus.put(TranscriptSegment("REP", "after", 2.0))
    assert len(got) == 1   # listener removed by clear()


def test_bus_add_listener_idempotent():
    bus = TranscriptBus()
    got = []
    cb = got.append
    bus.add_listener(cb)
    bus.add_listener(cb)   # second add should be a no-op
    bus.put(TranscriptSegment("CALLER", "hi", 1.0))
    assert len(got) == 1   # called exactly once


def test_worker_loads_model():
    bus = TranscriptBus()
    w = TranscriptionWorker("REP", bus)
    w.load_model()
    assert w._model is not None
    # keep model for speed; don't stop (daemon thread exits with process)


def test_worker_enqueue_and_stop():
    bus = TranscriptBus()
    w = TranscriptionWorker("CALLER", bus)
    w.load_model()
    w.start()
    audio = _voiced_noise(0.5)
    w.enqueue(audio, "CALLER", time.time())
    time.sleep(2.5)        # allow inference to complete
    w.stop()
    # No assertion on transcript text; voiced noise may not trigger VAD


def test_worker_start_stop_cycle():
    """Worker can be started and stopped without error."""
    bus = TranscriptBus()
    w = TranscriptionWorker("REP", bus)
    w.load_model()
    w.start()
    assert w._running is True
    w.stop()
    assert w._running is False
