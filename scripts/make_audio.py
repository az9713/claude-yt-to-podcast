#!/usr/bin/env python3
"""script.txt -> episode.mp3 with local Kokoro-82M. Paragraphs split on blank lines.

Optional pronounce.txt next to the script: one "Written => Spoken" per line.
It changes the audio text only; script.txt stays as written.
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 24000  # Kokoro output rate


def load_pronounce(path: Path) -> list[tuple[str, str]]:
    if not path.exists():
        return []
    pairs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=>" in line:
            a, b = line.split("=>", 1)
            pairs.append((a.strip(), b.strip()))
    return pairs


def apply_pronounce(text: str, pairs: list[tuple[str, str]]) -> str:
    for a, b in pairs:
        text = text.replace(a, b)
    return text


def join(chunks: list[np.ndarray], pause_s: float) -> np.ndarray:
    gap = np.zeros(int(SR * pause_s), dtype=np.float32)
    out = []
    for c in chunks:
        out += [c, gap]
    return np.concatenate(out[:-1]) if out else np.zeros(0, dtype=np.float32)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("script")
    p.add_argument("-o", "--output", default="episode.mp3")
    p.add_argument("--voice", default="af_heart")
    p.add_argument("--speed", type=float, default=0.9)
    p.add_argument("--pause", type=float, default=0.8, help="seconds between paragraphs")
    p.add_argument("--lang", default="a", help="Kokoro lang_code; a = American English")
    a = p.parse_args()

    script = Path(a.script)
    pairs = load_pronounce(script.with_name("pronounce.txt"))
    paras = [x.strip() for x in script.read_text(encoding="utf-8").split("\n\n") if x.strip()]
    if not paras:
        sys.exit("script is empty")

    from kokoro import KPipeline  # imported late: slow, and not needed for --help

    pipe = KPipeline(lang_code=a.lang)
    chunks = []
    for i, para in enumerate(paras, 1):
        parts = [np.asarray(audio, dtype=np.float32)
                 for _, _, audio in pipe(apply_pronounce(para, pairs), voice=a.voice, speed=a.speed)]
        chunks.append(np.concatenate(parts))
        print(f"paragraph {i}/{len(paras)} done", flush=True)

    audio = join(chunks, a.pause)
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "episode.wav"
        sf.write(wav, audio, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                        "-ac", "1", "-b:a", "128k", a.output], check=True)
    m, s = divmod(len(audio) / SR, 60)
    words = sum(len(x.split()) for x in paras)
    print(f"wrote {a.output}: {int(m)}:{s:04.1f}, {words} words")
    return 0


def demo() -> None:  # ponytail: self-check of the pure parts, no model needed
    assert apply_pronounce("Effect UI", [("Effect UI", "Effect U I")]) == "Effect U I"
    z = np.ones(SR, dtype=np.float32)
    assert len(join([z, z], 0.5)) == 2 * SR + SR // 2  # no trailing gap
    assert len(join([], 0.5)) == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        demo(); print("ok")
    else:
        raise SystemExit(main())
