"""Transcript panel without chrome-devtools: python -X utf8 fetch_panel.py VIDEO_ID  (own temporary Chrome profile, runs panel.js)"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
here = Path(__file__).parent
vid = sys.argv[1]
out = here / "episodes" / vid
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless="--show" not in sys.argv)
    pg = b.new_page(viewport={"width": 1400, "height": 900}, locale="en-US")
    pg.goto(f"https://www.youtube.com/watch?v={vid}", wait_until="domcontentloaded")
    pg.wait_for_selector("#description-inline-expander", timeout=30000)
    d = pg.evaluate((here / "panel.js").read_text(encoding="utf-8"))
    b.close()
(out / "panel.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
print(vid, "button:", d.get("button"), "segments:", len(d.get("segs") or []))
