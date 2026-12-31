"""panel.json (YouTube transcript panel) -> transcript_timed.txt. Usage: python clean_panel.py episodes/ID"""
import json, re, sys
from pathlib import Path
f = Path(sys.argv[1])
d = json.loads((f / "panel.json").read_text(encoding="utf-8"))
print(d["title"], "\n", d.get("desc", "")[:3500], "\n---")
if not d.get("segs"):
    sys.exit(f"NO TRANSCRIPT PANEL (button found: {d.get('button')})")
rows = []
for s in d["segs"]:
    p = [x.strip() for x in s.split("\n") if x.strip()]
    rows.append((p[0], " ".join(x for x in p[1:] if not re.fullmatch(r"(\d+ (hours?|minutes?|seconds?),? ?)+", x))))
(f / "transcript_timed.txt").write_text("\n".join(f"[{t}] {b}" for t, b in rows), encoding="utf-8")
print(len(rows), "segments,", sum(len(b.split()) for _, b in rows), "words, last at", rows[-1][0])
