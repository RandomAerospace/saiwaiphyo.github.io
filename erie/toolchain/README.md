# Erie short toolchain

Turns a short script into a vertical (1080 x 1920) video of Erie, an original ship-girl, whispering it. Voice and animation run on your own PC.

## Build it

Install [uv](https://docs.astral.sh/uv/), then:

```
git clone https://github.com/RandomAerospace/saiwaiphyo.github.io
cd saiwaiphyo.github.io/erie/toolchain
uv run build.py
```

The first run downloads the voice model (about 340 MB). The video is saved as `erie-short.mp4`.

## Files

| File | What it does |
|---|---|
| `build.py` | Runs everything: voice, frames in parallel, sound mix, final MP4 |
| `tts.py` | The spoken script, read by Kokoro (voice `af_nicole`, speed 1.2) |
| `render.py` | Draws every frame and mixes the sound: lip-sync, blinks, sway, diagram cards, captions |
| `art/` | Erie with her mouth closed, half open and open, plus the caption font |

## Change it

- **Script:** edit `LINES` in `tts.py`, delete `voice.wav`, and build. Copy the printed times into `S` and `E` in `render.py`, and rewrite the captions in `CAP`.
- **Diagrams:** each scene is one branch of `card()` in `render.py`. Some look up a caption by its words, so change those `cue(...)` calls when you change the captions.
- **Character:** replace the three images in `art/`. They must line up exactly, and the eye and mouth positions in `render.py` are set by hand for this face.
- **Preview:** after one build, `uv run --with opencv-python-headless --with pillow --with numpy --with soundfile render.py still 8,21,42 preview.png` draws single frames.

## Credits

- Facts: Solo Hermelin, *Anti-Ballistic Missiles I*
- Voice: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) through [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx)
- Character art: generated with Canva
- Font: [Fredoka](https://github.com/google/fonts/tree/main/ofl/fredoka), SIL Open Font License (`art/Fredoka-OFL.txt`)
- Code: written with Claude
