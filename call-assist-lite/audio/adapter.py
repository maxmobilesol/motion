from abc import ABC, abstractmethod
from typing import Callable, Optional
import numpy as np

# (chunk: float32 mono 16kHz, speaker: "CALLER"|"REP", timestamp: float)
AudioChunkCallback = Callable[[np.ndarray, str, float], None]


class AudioCaptureAdapter(ABC):
    """
    Swap point for audio source.
    LoopbackAdapter (Phase 0) → RingCentralAPIAdapter (Phase 2)
    without touching the transcription or server layers.
    """

    def __init__(self) -> None:
        self.on_chunk: Optional[AudioChunkCallback] = None

    @abstractmethod
    def start(self) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...

    @property
    @abstractmethod
    def is_running(self) -> bool: ...
