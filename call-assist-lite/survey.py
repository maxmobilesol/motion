"""
MMS Live Call Assist Lite — Hardware & Environment Survey
Run this on your LOCAL machine (Windows/Mac/Linux) before building the prototype.
No audio is recorded. No data is sent anywhere.

Usage:
    python survey.py
    python survey.py --benchmark   # adds a 10-second Whisper speed test
"""

import sys
import os
import time
import platform
import argparse
import subprocess
import json

REQUIRED_PYTHON = (3, 10)

def header(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print('=' * 60)

def check(label, value, ok=True):
    icon = "✓" if ok else "✗"
    print(f"  {icon}  {label}: {value}")

# ── OS & hardware ────────────────────────────────────────────
def survey_system():
    header("OS & Hardware")
    check("OS", platform.system() + " " + platform.release())
    check("Architecture", platform.machine())
    check("Python", sys.version.split()[0],
          ok=sys.version_info >= REQUIRED_PYTHON)

    # CPU
    try:
        import psutil
        cpu_count = psutil.cpu_count(logical=True)
        cpu_phys  = psutil.cpu_count(logical=False)
        cpu_freq  = psutil.cpu_freq()
        freq_str  = f"{cpu_freq.current:.0f} MHz (max {cpu_freq.max:.0f} MHz)" if cpu_freq else "unknown"
        check("CPU cores", f"{cpu_phys} physical / {cpu_count} logical")
        check("CPU frequency", freq_str)
    except ImportError:
        import os
        cpu_count = os.cpu_count() or 0
        check("CPU cores (logical)", cpu_count, ok=cpu_count >= 4)
        check("CPU frequency", "install psutil for details")

    # RAM
    try:
        import psutil
        ram_gb = psutil.virtual_memory().total / 1e9
        check("RAM", f"{ram_gb:.1f} GB", ok=ram_gb >= 8)
        if ram_gb < 8:
            print("    ⚠  8 GB minimum recommended for Whisper small model.")
    except ImportError:
        check("RAM", "install psutil: pip install psutil")

    # Disk
    try:
        import psutil
        disk = psutil.disk_usage(os.path.expanduser("~"))
        free_gb = disk.free / 1e9
        check("Disk free", f"{free_gb:.1f} GB", ok=free_gb >= 2)
        if free_gb < 2:
            print("    ⚠  Need ~1.5 GB for Whisper small model files.")
    except ImportError:
        pass


# ── GPU ─────────────────────────────────────────────────────
def survey_gpu():
    header("GPU (optional — speeds up transcription ~10×)")
    found_cuda = False

    # NVIDIA
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                check("NVIDIA GPU", line.strip())
            found_cuda = True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        check("NVIDIA GPU", "not found")

    # CTranslate2 CUDA support
    if found_cuda:
        try:
            import ctranslate2
            cuda_ok = ctranslate2.get_supported_compute_types("cuda") != []
            check("CTranslate2 CUDA", "available" if cuda_ok else "not available", ok=cuda_ok)
        except ImportError:
            check("CTranslate2 CUDA", "ctranslate2 not installed yet")
    else:
        print("  ℹ  CPU-only mode will be used. Whisper 'small' achieves 1–2 s latency on a modern 4-core CPU.")


# ── Audio devices ───────────────────────────────────────────
def survey_audio():
    header("Audio Devices")
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        print(f"\n  {'ID':>3}  {'Kind':8}  {'Ch':>3}  Name")
        print(f"  {'--':>3}  {'----':8}  {'--':>3}  ----")
        for i, d in enumerate(devices):
            kind = []
            if d['max_input_channels'] > 0:  kind.append("IN")
            if d['max_output_channels'] > 0: kind.append("OUT")
            ch = d['max_input_channels'] or d['max_output_channels']
            print(f"  {i:>3}  {'/'.join(kind):8}  {ch:>3}  {d['name']}")

        default_in  = sd.query_devices(kind='input')
        default_out = sd.query_devices(kind='output')
        print(f"\n  Default input : {default_in['name']}")
        print(f"  Default output: {default_out['name']}")

        # Look for loopback / virtual devices
        loopback_keywords = ["stereo mix", "loopback", "vb-cable", "blackhole",
                             "soundflower", "virtual", "what u hear", "wave out",
                             "wasapi", "monitor"]
        found_loopback = []
        for d in devices:
            name_lower = d['name'].lower()
            if any(k in name_lower for k in loopback_keywords):
                found_loopback.append(d['name'])

        print()
        if found_loopback:
            print("  ✓  Loopback / virtual audio devices found:")
            for name in found_loopback:
                print(f"       • {name}")
        else:
            print("  ✗  No loopback device detected.")
            if platform.system() == "Windows":
                print("     → Enable 'Stereo Mix' in Sound Settings (right-click volume icon → Sounds → Recording → show disabled), or")
                print("       install VB-Cable (free, no admin required for use): https://vb-audio.com/Cable/")
            elif platform.system() == "Darwin":
                print("     → Install BlackHole (free, no admin for use): https://github.com/ExistentialAudio/BlackHole")
            else:
                print("     → Use PulseAudio/PipeWire monitor source (usually available by default)")

    except ImportError:
        print("  sounddevice not installed. Run: pip install sounddevice")
    except Exception as e:
        print(f"  Audio survey failed: {e}")


# ── Python packages ─────────────────────────────────────────
def survey_packages():
    header("Python Packages")
    packages = {
        "faster-whisper": ("faster_whisper", "1.0.0"),
        "sounddevice":    ("sounddevice",    "0.4.0"),
        "numpy":          ("numpy",          "1.24.0"),
        "fastapi":        ("fastapi",        "0.100.0"),
        "uvicorn":        ("uvicorn",        "0.20.0"),
        "websockets":     ("websockets",     "11.0"),
        "psutil":         ("psutil",         "5.9.0"),
        "webrtcvad":      ("webrtcvad",      "2.0.10"),
    }
    missing = []
    for display, (mod, min_ver) in packages.items():
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", getattr(m, "version", "?"))
            check(display, f"installed ({ver})")
        except ImportError:
            check(display, "NOT installed — will be installed by setup", ok=False)
            missing.append(display)

    if missing:
        print(f"\n  ℹ  Run: pip install {' '.join(missing)}")


# ── Whisper benchmark ────────────────────────────────────────
def benchmark_whisper():
    header("Whisper Speed Benchmark (small model, 10-second clip)")
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        print("  faster-whisper not installed. Run: pip install faster-whisper")
        return

    print("  Downloading 'small' model if not cached (~244 MB on first run)…")
    try:
        model = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception as e:
        print(f"  Model load failed: {e}")
        return

    # Synthetic 10-second audio (440 Hz sine wave — no real audio captured)
    sample_rate = 16000
    duration    = 10.0
    t = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)
    audio = (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

    print("  Running transcription on synthetic 10 s audio…")
    t0 = time.perf_counter()
    segments, info = model.transcribe(audio, language="en", beam_size=1, vad_filter=True)
    _ = list(segments)  # consume generator
    elapsed = time.perf_counter() - t0

    rtf = elapsed / duration  # real-time factor
    ok  = rtf < 0.5           # < 0.5 RTF means 1-chunk latency ≤ 250 ms
    check("Whisper small int8 on CPU", f"{elapsed:.2f}s for 10s audio  (RTF {rtf:.3f})", ok=ok)

    if rtf < 0.3:
        print("    → Excellent: 1–2 s latency target easily achievable.")
    elif rtf < 0.5:
        print("    → Good: 1–2 s latency achievable with 500 ms audio chunks.")
    elif rtf < 0.8:
        print("    → Marginal: use 'base' model for better latency.")
    else:
        print("    → Slow: recommend GPU or switching to 'base' model.")
        print("       RTF > 0.8 means a 500 ms chunk takes >400 ms to transcribe.")

    # Also try base model for comparison
    print("  Also testing 'base' model for comparison…")
    try:
        base_model = WhisperModel("base", device="cpu", compute_type="int8")
        t1 = time.perf_counter()
        segs, _ = base_model.transcribe(audio, language="en", beam_size=1, vad_filter=True)
        _ = list(segs)
        base_elapsed = time.perf_counter() - t1
        base_rtf = base_elapsed / duration
        check("Whisper base int8 on CPU", f"{base_elapsed:.2f}s for 10s audio  (RTF {base_rtf:.3f})")
    except Exception as e:
        print(f"  base model test failed: {e}")


# ── Summary ──────────────────────────────────────────────────
def summary():
    header("Summary — copy and paste this into the design chat")
    info = {
        "os":           platform.system() + " " + platform.release(),
        "arch":         platform.machine(),
        "python":       sys.version.split()[0],
        "cpu_cores":    os.cpu_count(),
    }
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / 1e9, 1)
    except ImportError:
        info["ram_gb"] = "unknown"

    print(json.dumps(info, indent=2))


# ── Entry point ──────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MMS Live Call Assist Lite — hardware survey")
    parser.add_argument("--benchmark", action="store_true",
                        help="Run Whisper speed benchmark (downloads model on first run)")
    args = parser.parse_args()

    print("\nMMS Live Call Assist Lite — Hardware Survey")
    print("No audio is recorded. No data is sent anywhere.")

    survey_system()
    survey_gpu()
    survey_audio()
    survey_packages()

    if args.benchmark:
        benchmark_whisper()

    summary()
    print()
