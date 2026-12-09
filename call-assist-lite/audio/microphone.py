"""
Microphone capture via sounddevice.
Captures rep audio at 16 kHz mono (Intel Smart Sound Array default).
sounddevice handles OS-level resampling when the device supports it.
"""
import time

import numpy as np
import sounddevice as sd

import config
from audio.adapter import AudioCaptureAdapter


class MicrophoneAdapter(AudioCaptureAdapter):
    SPEAKER = "REP"

    def __init__(self, device_id=config.MICROPHONE_DEVICE_ID) -> None:
        super().__init__()
        self._device_id = device_id
        self._stream: sd.InputStream | None = None
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._running = True
        self._stream = sd.InputStream(
            samplerate=config.SAMPLE_RATE,
            channels=config.CHANNELS,
            dtype="float32",
            device=self._device_id,
            blocksize=int(config.SAMPLE_RATE * config.CHUNK_DURATION_MS / 1000),
            callback=self._callback,
        )
        self._stream.start()

    def _callback(self, indata, frames, time_info, status) -> None:
        chunk = indata[:, 0].copy()
        if self.on_chunk:
            self.on_chunk(chunk, self.SPEAKER, time.time())

    def stop(self) -> None:
        self._running = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
