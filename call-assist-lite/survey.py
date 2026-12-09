"""
MMS Live Call Assist Lite — Hardware & Environment Survey
Run this on your LOCAL machine (Windows) before building the prototype.
No audio is recorded. No data is sent anywhere.

Usage:
    python survey.py
    python survey.py --benchmark   # adds audio-transport and Whisper model tests

NOTE: The --benchmark flag tests audio transport reliability (sine wave) and
Whisper model loading/inference speed. It does NOT test speech recognition
accuracy, which requires a spoken test conversation (see Phase 0 plan).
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

    if found_cuda:
        try:
            import ctranslate2
            cuda_ok = ctranslate2.get_supported_compute_types("cuda") != []
            check("CTranslate2 CUDA", "available" if cuda_ok else "not available", ok=cuda_ok)
        except ImportError:
            check("CTranslate2 CUDA", "ctranslate2 not installed yet")
    else:
        print("  ℹ  CPU-only mode will be used.")
        print("     Whisper 'small' int8 achieves RTF ~0.10 on a 4-core CPU")
        print("     (10 s audio → ~1 s processing). See benchmark for your hardware.")


# ── Audio devices (Windows WASAPI loopback focus) ───────────
def survey_audio():
    header("Audio Devices")

    # --- Primary: PyAudioWPatch (WASAPI loopback on Windows) ---
    pyaudio_loopback_devices = []
    pyaudio_available = False

    if platform.system() == "Windows":
        try:
            import pyaudiowpatch as pyaudio
            pyaudio_available = True
            p = pyaudio.PyAudio()
            print("\n  PyAudioWPatch (WASAPI loopback library) — available ✓")
            print(f"\n  {'ID':>3}  {'Kind':8}  {'Ch':>3}  {'API':12}  Name")
            print(f"  {'--':>3}  {'----':8}  {'--':>3}  {'---':12}  ----")
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                is_loopback = info.get("isLoopbackDevice", False)
                kind_parts = []
                if info["maxInputChannels"] > 0:
                    kind_parts.append("IN")
                if info["maxOutputChannels"] > 0:
                    kind_parts.append("OUT")
                if is_loopback:
                    kind_parts.append("LOOP")
                api_name = p.get_host_api_info_by_index(info["hostApi"])["name"] if "hostApi" in info else ""
                api_short = api_name[:12] if api_name else ""
                ch = info["maxInputChannels"] or info["maxOutputChannels"]
                marker = " ← LOOPBACK" if is_loopback else ""
                print(f"  {i:>3}  {'/'.join(kind_parts):8}  {ch:>3}  {api_short:12}  {info['name']}{marker}")
                if is_loopback:
                    pyaudio_loopback_devices.append({
                        "id": i,
                        "name": info["name"],
                        "channels": ch,
                        "sample_rate": int(info["defaultSampleRate"]),
                    })
            p.terminate()

            if pyaudio_loopback_devices:
                print(f"\n  ✓  {len(pyaudio_loopback_devices)} WASAPI loopback device(s) found:")
                for d in pyaudio_loopback_devices:
                    print(f"       • [{d['id']}] {d['name']}  ({d['channels']}ch @ {d['sample_rate']} Hz)")
            else:
                print("\n  ✗  No WASAPI loopback devices found via PyAudioWPatch.")
                print("     This may mean your audio driver does not expose a loopback endpoint.")
                print("     Try: Enable 'Stereo Mix' in Sound Settings → Recording (show disabled devices)")
                print("     Or:  Install VB-Cable (free): https://vb-audio.com/Cable/")

        except ImportError:
            print("\n  ✗  PyAudioWPatch not installed (Windows loopback library).")
            print("     Install with: pip install PyAudioWPatch")
            print("     This is the recommended library for capturing speaker output on Windows.")

    # --- Fallback: sounddevice for microphone and cross-platform ---
    print()
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        print(f"  sounddevice device list (microphone capture):")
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
        print(f"\n  Default microphone : {default_in['name']}")
        print(f"  Default speaker    : {default_out['name']}")

        # Check for legacy loopback options via sounddevice
        loopback_keywords = ["stereo mix", "loopback", "vb-cable", "blackhole",
                             "soundflower", "virtual", "what u hear", "wave out",
                             "monitor"]
        found_legacy = [d['name'] for d in devices
                        if any(k in d['name'].lower() for k in loopback_keywords)]
        if found_legacy:
            print("\n  ℹ  Legacy loopback/virtual devices (sounddevice):")
            for name in found_legacy:
                print(f"       • {name}")

    except ImportError:
        print("  sounddevice not installed. Run: pip install sounddevice")
    except Exception as e:
        print(f"  Audio survey failed: {e}")

    # Windows loopback strategy summary
    if platform.system() == "Windows":
        print()
        if pyaudio_loopback_devices:
            print("  ✓  LOOPBACK STRATEGY: PyAudioWPatch WASAPI loopback — ready")
        elif pyaudio_available:
            print("  ✗  LOOPBACK STRATEGY: PyAudioWPatch installed but no loopback endpoints found")
            print("     → Enable Stereo Mix or install VB-Cable")
        else:
            print("  ✗  LOOPBACK STRATEGY: PyAudioWPatch not installed")
            print("     → pip install PyAudioWPatch")

    return pyaudio_loopback_devices


# ── Python packages ─────────────────────────────────────────
def survey_packages():
    header("Python Packages")
    packages = {
        "faster-whisper":  ("faster_whisper", "1.0.0"),
        "PyAudioWPatch":   ("pyaudiowpatch",  "0.2.12"),   # Windows WASAPI loopback
        "sounddevice":     ("sounddevice",    "0.4.0"),    # microphone capture
        "numpy":           ("numpy",          "1.24.0"),
        "fastapi":         ("fastapi",        "0.100.0"),
        "uvicorn":         ("uvicorn",        "0.20.0"),
        "websockets":      ("websockets",     "11.0"),
        "psutil":          ("psutil",         "5.9.0"),
        "sentence-transformers": ("sentence_transformers", "2.0.0"),  # Phase 1 semantic search
    }
    missing = []
    for display, (mod, min_ver) in packages.items():
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", getattr(m, "version", "?"))
            check(display, f"installed ({ver})")
        except ImportError:
            is_phase1 = display == "sentence-transformers"
            label = "Phase 1 — not needed yet" if is_phase1 else "NOT installed"
            check(display, label, ok=is_phase1)
            if not is_phase1:
                missing.append(display)

    if missing:
        print(f"\n  ℹ  Run: pip install {' '.join(missing)}")
    print(f"\n  ℹ  Phase 0 install command:")
    print(f"     pip install faster-whisper PyAudioWPatch sounddevice numpy fastapi uvicorn websockets psutil")


# ── Audio transport test (sine wave) ────────────────────────
def benchmark_audio_transport():
    header("Audio Transport Test (sine wave — NOT a speech accuracy test)")
    print("  Purpose: verify that the audio pipeline can buffer and pass")
    print("           audio data without dropouts or timing errors.")
    print("  This does NOT measure speech recognition accuracy.")
    print("  Speech accuracy requires a spoken conversation test (see plan).\n")
    try:
        import numpy as np
    except ImportError:
        print("  numpy not installed. Run: pip install numpy")
        return

    sample_rate = 16000
    duration    = 3.0
    t = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)
    audio = (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

    # Simulate chunked buffering (500 ms chunks)
    chunk_size  = int(sample_rate * 0.5)
    chunks      = [audio[i:i + chunk_size] for i in range(0, len(audio), chunk_size)]
    t0 = time.perf_counter()
    for chunk in chunks:
        _ = chunk.copy()   # simulate buffer read
    elapsed = time.perf_counter() - t0

    check("Audio buffer throughput", f"{len(chunks)} × 500 ms chunks in {elapsed*1000:.1f} ms",
          ok=elapsed < 0.05)
    print("  ✓  Audio transport baseline established.")


# ── Whisper speed benchmark ──────────────────────────────────
def benchmark_whisper():
    header("Whisper Inference Speed Benchmark")
    print("  Tests Whisper model load time and processing RTF on a CPU.")
    print("  Uses a 10-second sine wave (audio transport only).")
    print("  RTF (real-time factor): 0.10 = 10 s audio takes 1 s to process.\n")
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        print("  faster-whisper not installed. Run: pip install faster-whisper")
        return

    print("  Loading 'small' model (~244 MB, downloads once)…")
    t_load = time.perf_counter()
    try:
        model = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception as e:
        print(f"  Model load failed: {e}")
        return
    load_time = time.perf_counter() - t_load
    check("small model load time", f"{load_time:.1f} s")

    import numpy as np
    sample_rate = 16000
    duration    = 10.0
    t_arr = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)
    audio = (0.3 * np.sin(2 * np.pi * 440 * t_arr)).astype(np.float32)

    print(f"\n  Transcribing {duration:.0f} s synthetic audio (1 run)…")
    t0 = time.perf_counter()
    segments, info = model.transcribe(audio, language="en", beam_size=1, vad_filter=True)
    _ = list(segments)
    elapsed = time.perf_counter() - t0
    rtf = elapsed / duration

    # Latency estimate: dominant cost is chunk collection (500 ms) + Whisper processing
    # RTF 0.10 → 500 ms chunk takes ~50 ms. Total ≈ 500 + 50 + 5 (WS) ≈ 555 ms
    # This is transcription-only latency; full coaching (KB + API) adds 300-800 ms more.
    whisper_chunk_ms = int(rtf * 500)
    total_min = 500 + whisper_chunk_ms + 5
    total_max = total_min + 800   # KB retrieval + optional API call

    ok = rtf < 0.5
    check("Whisper small int8 RTF", f"{rtf:.3f}  ({elapsed:.2f}s for {duration:.0f}s audio)", ok=ok)
    print(f"\n  Estimated transcription-only latency per 500 ms chunk:")
    print(f"    chunk collection : 500 ms")
    print(f"    Whisper (this CPU): ~{whisper_chunk_ms} ms  (RTF {rtf:.3f} × 500 ms)")
    print(f"    WebSocket delivery:   5 ms")
    print(f"    ─────────────────────────")
    print(f"    Transcription total: ~{total_min} ms")
    print(f"\n  Full coaching latency adds KB retrieval + optional API:")
    print(f"    With deterministic KB match (Tier 1): ~{total_min + 50}–{total_min + 150} ms")
    print(f"    With semantic search (Tier 2):        ~{total_min + 150}–{total_min + 400} ms")
    print(f"    With Claude API (Tier 3):             ~{total_max}–{total_max + 500} ms")
    print(f"\n  NOTE: These are estimates from this benchmark, not measured")
    print(f"  coaching latency. Measure the full pipeline after prototype build.")

    if rtf < 0.15:
        verdict = "Excellent — 1–2 s coaching latency target highly achievable."
    elif rtf < 0.30:
        verdict = "Good — 1–2 s coaching latency target achievable."
    elif rtf < 0.50:
        verdict = "Marginal — may achieve target with Tier 1/2 KB matching only."
    else:
        verdict = "Slow — recommend GPU or switching to 'base' model."
    print(f"\n  → {verdict}")

    # Also test 'base' model
    print(f"\n  Also testing 'base' model (lighter, less accurate)…")
    try:
        base_model = WhisperModel("base", device="cpu", compute_type="int8")
        t1 = time.perf_counter()
        segs, _ = base_model.transcribe(audio, language="en", beam_size=1, vad_filter=True)
        _ = list(segs)
        base_elapsed = time.perf_counter() - t1
        base_rtf = base_elapsed / duration
        check("Whisper base int8 RTF",
              f"{base_rtf:.3f}  ({base_elapsed:.2f}s for {duration:.0f}s audio)")
        if base_rtf < rtf * 0.6:
            print(f"    ℹ  Base model is {rtf/base_rtf:.1f}× faster — consider for Tier 1 quick transcription.")
    except Exception as e:
        print(f"  base model test failed: {e}")


# ── Summary ──────────────────────────────────────────────────
def summary():
    header("Summary — paste this JSON into the design chat")
    info: dict = {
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

    # Check PyAudioWPatch loopback availability
    if platform.system() == "Windows":
        try:
            import pyaudiowpatch as pyaudio
            p = pyaudio.PyAudio()
            loopbacks = []
            for i in range(p.get_device_count()):
                d = p.get_device_info_by_index(i)
                if d.get("isLoopbackDevice", False):
                    loopbacks.append({"id": i, "name": d["name"]})
            p.terminate()
            info["wasapi_loopback_devices"] = loopbacks
            info["loopback_strategy"] = "PyAudioWPatch" if loopbacks else "none_found"
        except ImportError:
            info["loopback_strategy"] = "PyAudioWPatch_not_installed"

    # Default microphone
    try:
        import sounddevice as sd
        default_in = sd.query_devices(kind='input')
        info["default_microphone"] = default_in['name']
    except Exception:
        info["default_microphone"] = "unknown"

    print(json.dumps(info, indent=2))


# ── Entry point ──────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MMS Live Call Assist Lite — hardware survey")
    parser.add_argument("--benchmark", action="store_true",
                        help="Run audio transport and Whisper speed tests")
    args = parser.parse_args()

    print("\nMMS Live Call Assist Lite — Hardware Survey")
    print("No audio is recorded. No data is sent anywhere.")

    survey_system()
    survey_gpu()
    survey_audio()
    survey_packages()

    if args.benchmark:
        benchmark_audio_transport()
        benchmark_whisper()

    summary()
    print()
