# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["kokoro-onnx", "soundfile", "numpy", "pillow", "opencv-python-headless", "imageio-ffmpeg"]
# ///
"""Build erie-short.mp4 from scratch: uv run build.py

First run downloads the Kokoro voice model (about 340 MB) into model/.
Delete voice.wav to record the voice again after editing tts.py.
"""
import os, subprocess, sys, urllib.request
from pathlib import Path
import imageio_ffmpeg

H = Path(__file__).resolve().parent
MODEL, TMP, VOICE, OUT = H / "model", H / "build", H / "voice.wav", H / "erie-short.mp4"
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
PARTS = max(1, min(6, (os.cpu_count() or 2) // 2))  # each part also runs its own encoder


def py(*args):
    return [sys.executable, *map(str, args)]


MODEL.mkdir(exist_ok=True)
TMP.mkdir(exist_ok=True)

if not VOICE.exists():
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (MODEL / name).exists():
            print("downloading", name, flush=True)
            part = MODEL / (name + ".part")
            urllib.request.urlretrieve(URL + name, part)
            part.rename(MODEL / name)
    subprocess.run(py(H / "tts.py", MODEL, VOICE), check=True)

render = H / "render.py"
n = int(subprocess.run(py(render, "n"), check=True, capture_output=True, text=True).stdout)
step = -(-n // PARTS)
print(f"rendering {n} frames in {PARTS} parts", flush=True)
jobs = [subprocess.Popen(py(render, "part", k * step, (k + 1) * step, TMP / f"p{k}.mp4")) for k in range(PARTS)]
jobs.append(subprocess.Popen(py(render, "audio", TMP / "a.wav")))
if any([j.wait() for j in jobs]):
    sys.exit("a render part failed, see the error above")

(TMP / "list.txt").write_text("".join(f"file p{k}.mp4\n" for k in range(PARTS)))
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                "-f", "concat", "-i", str(TMP / "list.txt"), "-i", str(TMP / "a.wav"),
                "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(OUT)], check=True)
print("wrote", OUT)
