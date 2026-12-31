#!/usr/bin/env python3
"""Round-trip check: transcribe episode.mp3 with local faster-whisper, diff against script.txt.

Prints the match ratio and every differing span. Read the spans: a spoken
mistake ("poteto" -> "Patito") shows here; digits vs words ("2,000" vs "two thousand")
and ASR slips are noise.
"""
import argparse, difflib, re, sys
from pathlib import Path


def words(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9' ]+", " ", text.lower().replace("-", " ")).split()


def diff(script_words: list[str], heard: list[str]):
    sm = difflib.SequenceMatcher(None, script_words, heard, autojunk=False)
    spans = [(op, " ".join(script_words[i1:i2]), " ".join(heard[j1:j2]))
             for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
    return sm.ratio(), spans


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("script")
    p.add_argument("audio")
    p.add_argument("--model", default="base")
    a = p.parse_args()

    import subprocess
    import numpy as np
    from faster_whisper import WhisperModel  # CPU int8: avoids CUDA library setup

    # ffmpeg decode: faster-whisper's own file loader fails with some PyAV builds
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", a.audio, "-f", "f32le",
                          "-ac", "1", "-ar", "16000", "-"], check=True, capture_output=True).stdout
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32), language="en", beam_size=5)
    heard = words(" ".join(s.text for s in segs))
    ratio, spans = diff(words(Path(a.script).read_text(encoding="utf-8")), heard)
    print(f"match ratio {ratio:.3f}, {len(spans)} differing spans")
    for op, want, got in spans:
        print(f"  {op:8} script: {want or '-'!r:40} heard: {got or '-'!r}")
    return 0


def demo() -> None:  # ponytail: no model needed
    r, spans = diff(words("Poteto posts a prompt."), words("Patito posts a prompt"))
    assert spans == [("replace", "poteto", "patito")] and r > 0.7
    assert diff(words("same text"), words("Same, text!"))[1] == []


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        demo(); print("ok")
    else:
        raise SystemExit(main())
