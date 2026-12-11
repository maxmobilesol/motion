# Hardware-confirmed 2026-12-09:
# CPU: 12-core AMD64, Windows 11, 16.9 GB RAM
# Loopback: "Speakers (Realtek(R) Audio) [Loopback]" → device 13 (InCh=2, 44100 Hz)
# Microphone: Intel Smart Sound Technology Array → system default

LOOPBACK_DEVICE_ID: int = 13
MICROPHONE_DEVICE_ID = None  # None = system default

WHISPER_MODEL: str = "tiny.en"       # 4x faster than small; en-only matches our use case
WHISPER_COMPUTE_TYPE: str = "int8"   # CPU-only; no GPU detected
WHISPER_LANGUAGE: str = "en"

CHUNK_DURATION_MS: int = 500         # audio window fed to Whisper
SAMPLE_RATE: int = 16000             # Whisper input rate
CHANNELS: int = 1                    # mono

SERVER_HOST: str = "127.0.0.1"
SERVER_PORT: int = 8765
LOG_LEVEL: str = "warning"           # suppress uvicorn per-request noise
