"""
Unit tests for the AudioCaptureAdapter interface contract.
No real audio hardware is opened.
"""
import numpy as np
import pytest

from audio.adapter import AudioCaptureAdapter


class _ConcreteAdapter(AudioCaptureAdapter):
    def __init__(self):
        super().__init__()
        self._running = False

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running


def test_lifecycle():
    a = _ConcreteAdapter()
    assert not a.is_running
    a.start()
    assert a.is_running
    a.stop()
    assert not a.is_running


def test_on_chunk_callback():
    a = _ConcreteAdapter()
    received = []
    a.on_chunk = lambda chunk, speaker, ts: received.append((speaker, len(chunk)))
    a.start()
    a.on_chunk(np.zeros(8000, dtype=np.float32), "CALLER", 1_700_000_000.0)
    assert received == [("CALLER", 8000)]


def test_on_chunk_defaults_to_none():
    a = _ConcreteAdapter()
    assert a.on_chunk is None


def test_abstract_cannot_instantiate():
    with pytest.raises(TypeError):
        AudioCaptureAdapter()
