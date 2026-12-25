"""Whisper voice track: tts.py MODEL_DIR OUT.wav [VOICE] [SPEED]

Prints the start and end of every line. If you change the script, copy those
times into S and E at the top of render.py and rewrite CAP to match.
"""
import sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

LINES = [
    "Shhh... come closer. Want to hear how to catch a missile... in space?",
    "I'm Erie, your cruiser girl. Tonight's bedtime story is missile defense.",
    "In nineteen forty-four, Project Nike began, to stop fast new jets.",
    "By the seventies, the Spartan interceptor carried a five megaton nuclear warhead.",
    "Then came a quieter idea. No explosion needed. Just... bump.",
    "My radar finds the target. My S M three climbs to space, and a little kill vehicle steers right into it.",
    "In January two thousand two, a cruiser did it from the sea, for the very first time.",
    "By April two thousand seven: eight hits in ten tries. Not perfect, but pretty good, hm?",
    "Sleep tight, Captain. I'll keep watch.",
]
GAP = 0.25  # seconds of silence after each line

model, out = sys.argv[1:3]
voice = sys.argv[3] if len(sys.argv) > 3 else "af_nicole"
speed = float(sys.argv[4]) if len(sys.argv) > 4 else 1.2

k = Kokoro(model + "/kokoro-v1.0.onnx", model + "/voices-v1.0.bin")
parts, t = [], 0
for i, line in enumerate(LINES):
    a, sr = k.create(line, voice=voice, speed=speed, lang="en-us")
    print(f"line {i + 1}: {t:5.1f} to {t + len(a) / sr:5.1f} s")
    gap = np.zeros(int(sr * GAP), a.dtype)
    parts += [a, gap]
    t += (len(a) + len(gap)) / sr
x = np.concatenate(parts)
sf.write(out, x / abs(x).max() * 0.8, sr)
