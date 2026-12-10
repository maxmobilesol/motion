"""Run from call-assist-lite\ with the venv active to inspect audio devices."""
import pyaudiowpatch as pyaudio

pa = pyaudio.PyAudio()
print(f"\n{'='*70}")
print(f"{'IDX':>4}  {'NAME':<45} {'InCh':>4} {'OutCh':>5} {'Rate':>7} {'Loop':>5}")
print(f"{'='*70}")
for i in range(pa.get_device_count()):
    info = pa.get_device_info_by_index(i)
    is_loop = info.get("isLoopbackDevice", False)
    print(
        f"{i:>4}  {info['name']:<45} {int(info['maxInputChannels']):>4} "
        f"{int(info['maxOutputChannels']):>5} {int(info['defaultSampleRate']):>7} "
        f"{'YES' if is_loop else '':>5}"
    )

print(f"{'='*70}")
print(f"\nFull info for device 10:")
info10 = pa.get_device_info_by_index(10)
for k, v in info10.items():
    print(f"  {k}: {v}")
pa.terminate()
