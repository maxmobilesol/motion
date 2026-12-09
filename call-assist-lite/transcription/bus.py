"""
In-memory transcript bus.  No audio or text is written to disk.
Session data is cleared on Stop via bus.clear().
"""
import queue
import threading
from dataclasses import dataclass


@dataclass
class TranscriptSegment:
    speaker: str       # "CALLER" | "REP"
    text: str
    timestamp: float


class TranscriptBus:
    def __init__(self) -> None:
        self._queue: queue.Queue[TranscriptSegment] = queue.Queue()
        self._listeners: list = []
        self._lock = threading.Lock()

    def put(self, segment: TranscriptSegment) -> None:
        self._queue.put(segment)
        with self._lock:
            for cb in list(self._listeners):
                try:
                    cb(segment)
                except Exception:
                    pass

    def add_listener(self, callback) -> None:
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def remove_listener(self, callback) -> None:
        with self._lock:
            self._listeners = [l for l in self._listeners if l is not callback]

    def clear(self) -> None:
        """Call on Stop — wipes all in-memory session data."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        with self._lock:
            self._listeners.clear()
