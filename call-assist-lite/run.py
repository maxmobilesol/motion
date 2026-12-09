"""
MMS Live Call Assist Lite — Phase 0 entry point.

Usage (from call-assist-lite/):
    python run.py

Requires (.venv activated):
    pip install -r requirements.txt
    # First run downloads the Whisper small model (~244 MB to ~/.cache/huggingface/).

Controls:
    F9  = Start / Stop
    F10 = Pause / Resume
    Ctrl-C in this terminal = shut down
"""
import sys
import webbrowser
import threading

import config


def _open_browser():
    import time
    time.sleep(2)          # give uvicorn time to bind
    webbrowser.open(f"http://{config.SERVER_HOST}:{config.SERVER_PORT}")


def main() -> None:
    print("=" * 56)
    print("  MMS Live Call Assist Lite  —  Phase 0")
    print("=" * 56)
    print(f"  Server  : http://{config.SERVER_HOST}:{config.SERVER_PORT}")
    print(f"  Loopback: device {config.LOOPBACK_DEVICE_ID} (Realtek WASAPI loopback)")
    print(f"  Model   : Whisper {config.WHISPER_MODEL} {config.WHISPER_COMPUTE_TYPE}")
    print()
    print("  SECURITY: audio is processed locally only.")
    print("  No audio, transcripts or credentials leave this machine.")
    print()
    print("  Opening browser in 2 seconds…")
    print("  Press Ctrl-C to shut down.")
    print("=" * 56)
    print()

    threading.Thread(target=_open_browser, daemon=True).start()

    from server.app import serve
    serve()


if __name__ == "__main__":
    main()
