"""
WASAPI loopback capture via PyAudioWPatch.
Captures speaker output (caller audio) at the device's native rate,
converts stereo→mono, resamples to 16 kHz, and delivers float32 chunks
to on_chunk.  Device 10 = "Speakers (Realtek(R) Audio) [Loopback]"
confirmed on target hardware.
"""
import time
from math import gcd

import numpy as np
import pyaudiowpatch as pyaudio
from scipy.signal import resample_poly

import config
from audio.adapter import AudioCaptureAdapter


class LoopbackAdapter(AudioCaptureAdapter):
    SPEAKER = "CALLER"

    def __init__(self, device_id: int = config.LOOPBACK_DEVICE_ID) -> None:
        super().__init__()
        self._device_id = device_id
        self._pa: pyaudio.PyAudio | None = None
        self._stream = None
        self._running = False
        self._native_rate: int = 48000
        self._native_channels: int = 2

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._pa = pyaudio.PyAudio()
        info = self._pa.get_device_info_by_index(self._device_id)
        self._native_rate = int(info["defaultSampleRate"])
        in_ch = int(info["maxInputChannels"])
        out_ch = int(info["maxOutputChannels"])
        # Loopback devices are output devices — maxInputChannels is 0;
        # use maxOutputChannels (typically 2 for stereo speakers).
        self._native_channels = in_ch if in_ch > 0 else max(2, out_ch)
        frames = int(self._native_rate * config.CHUNK_DURATION_MS / 1000)
        self._running = True
        self._stream = self._pa.open(
            format=pyaudio.paFloat32,
            channels=self._native_channels,
            rate=self._native_rate,
            input=True,
            input_device_index=self._device_id,
            frames_per_buffer=frames,
            stream_callback=self._callback,
        )
        self._stream.start_stream()

    def _callback(self, in_data, frame_count, time_info, status):
        raw = np.frombuffer(in_data, dtype=np.float32).copy()
        if self._native_channels > 1:
            raw = raw.reshape(-1, self._native_channels).mean(axis=1)
        if self._native_rate != config.SAMPLE_RATE:
            g = gcd(config.SAMPLE_RATE, self._native_rate)
            raw = resample_poly(raw, config.SAMPLE_RATE // g, self._native_rate // g)
        raw = raw.astype(np.float32)
        if self.on_chunk:
            self.on_chunk(raw, self.SPEAKER, time.time())
        return (None, pyaudio.paContinue)

    def stop(self) -> None:
        self._running = False
        if self._stream:
            self._stream.stop_stream()
            self._stream.close()
            self._stream = None
        if self._pa:
            self._pa.terminate()
            self._pa = None
