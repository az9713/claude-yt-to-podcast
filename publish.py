#!/usr/bin/env python3
"""Add one card to a clone of az9713/daily-summaries, in the format the site already uses.

  python publish.py episodes/ID/card.json episodes/ID/raw.mp3          edit + commit locally
  python publish.py episodes/ID/card.json episodes/ID/raw.mp3 --push   same, then push

card.json: slug title channel guest source_type link_text watch_text date source_url topic body_html
The repo's R2 workflow does the rest (moves the MP3, rewrites ../podcasts/ links).
"""
import datetime as dt, json, os, re, shutil, subprocess, sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE / "repo"
SITE = "https://az9713.github.io/daily-summaries"
R2 = "https://pub-1840f0208a47452d84fb4970a9a11850.r2.dev"
FFBIN = next(Path(os.environ.get("LOCALAPPDATA", "")).glob(
    "Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin"), Path())  # installed, but not on PATH


def sub1(pattern, repl, text):
    """Replace exactly one match, or stop: a changed page layout must not be guessed at."""
    out, n = re.subn(pattern, lambda m: repl(m) if callable(repl) else repl, text, flags=re.S)
    if n != 1:
        sys.exit(f"expected 1 match, found {n}: {pattern[:80]}")
    return out


def day_long(d):
    return f"{d:%B} {d.day}, {d.year}"


def day_page(text, c, dur):
    """Append the card. `text` is the current page of that day."""
    d = dt.date.fromisoformat(c["date"])
    s, title, page = c["slug"], escape(c["title"]), f"{c['date']}.html"
    n = text.count('<a class="card" ') + 1
    byline = escape(c["channel"]) + (f" · {escape(c['guest'])}" if c.get("guest") else "")
    card = (f'        <a class="card" href="#{s}"><span class="num">{n:02d}</span><span><span class="card-title">{title}</span>'
            f'<span class="card-byline">{byline}</span></span><span class="card-dur">{dur}</span>'
            f'<span class="listen-state" data-slug="{s}"></span></a>\n')
    text = sub1(r'<h1>\d+ summar(y|ies), distilled\.</h1>',
                f'<h1>{n} {"summary" if n == 1 else "summaries"}, distilled.</h1>', text)
    text = sub1(r'(?=        </div>\n      </nav>\n    </section>\n)', card, text)
    prev = re.findall(r'<section class="article-view" id="([^"]+)"', text)
    if prev:
        prev_chan = re.findall(r'<dt>Channel</dt><dd>(.*?)</dd>|<dt>(?:Site|Source|Publication)</dt><dd>(.*?)</dd>', text)[-1]
        nav_prev = f'<a class="prev" href="#{prev[-1]}" data-route="article">&larr; {(prev_chan[0] or prev_chan[1]).split(" · ")[0]}</a>'
        # the old last article now points forward to this one
        text = sub1(r'        <span class="spacer"></span>\n      </nav>\n    </section>\n    <footer>',
                    f'        <a class="next" href="#{s}" data-route="article">{escape(c["channel"])} &middot; {title} &rarr;</a>\n'
                    '      </nav>\n    </section>\n    <footer>', text)
    else:
        nav_prev = '<span class="spacer"></span>'
    rate = "".join(f'<button type="button" class="rate-btn rate-{v}" data-value="{v}" aria-label="Rate this episode {v}" '
                   f'aria-pressed="false">&#{e};</button>' for v, e in (("up", 128077), ("down", 128078)))
    channel = escape(c["channel"])
    if c["source_type"] != "Video" and c.get("guest"):  # articles carry an author row
        channel = f'{byline}</dd></div>\n        <div><dt>Author</dt><dd>{escape(c["guest"])}'
    lead = "    " if prev else "\n                        "  # the first article of a day has this indent
    article = f'''{lead}<section class="article-view" id="{s}" hidden>
      <div class="article-bar"><a class="back" href="{page}" data-route="index">&larr; {day_long(d)}</a></div>
      <div class="episode player-top">
        <p class="episode-title">{title} &mdash; {day_long(d)} <span class="dur">&middot; {dur}</span></p>
        <audio controls preload="none" src="../podcasts/{s}.mp3">
          Your browser does not support the audio element.
          <a href="../podcasts/{s}.mp3">Download the episode</a>.
        </audio>
        <div class="rating" data-slug="{s}" role="group" aria-label="Rate this episode"><span class="rating-label">Rate this episode</span>{rate}</div>
        <div class="listen-state listen-state-article" data-slug="{s}"></div>
        <div class="episode-download"><a href="../podcasts/{s}.mp3" download>Download {s}.mp3</a></div>
      </div>
      <dl class="meta">
        <div><dt>Channel</dt><dd>{channel}</dd></div>
        <div><dt>Published</dt><dd>{day_long(d)}</dd></div>
        <a class="watch" href="{escape(c["source_url"])}" target="_blank" rel="noopener noreferrer">{c["watch_text"]}</a>
      </dl>
      <article>
        <p class="topic">{escape(c["topic"], quote=False)}</p>
        <h2>{title}</h2>
        <div>
{c["body_html"].strip()}
        </div>
      </article>
      <nav class="article-nav" aria-label="More summaries">
        {nav_prev}
        <a class="to-index" href="{page}" data-route="index">All summaries</a>
        <span class="spacer"></span>
      </nav>
    </section>
'''
    text = sub1(r'(?=    <footer>)', article, text)
    entry = f'      {json.dumps(s)}: {json.dumps(c["title"], ensure_ascii=False)}'
    return sub1(r'(const TITLES = \{\n)(.*?)(\n?    \};)',
                lambda m: m[1] + (m[2] + ",\n" if m[2].strip() else "") + entry + "\n" + m[3].lstrip("\n"), text)


def empty_day(latest, d):
    """A page with no cards for day d, made from the newest existing day page."""
    t = sub1(r'<title>.*?</title>', f'<title>Summaries - {day_long(d)}</title>', latest)
    t = sub1(r'<p class="date">.*?</p>', f'<p class="date">{d:%A} &middot; {day_long(d)}</p>', t)
    t = re.sub(r'        <a class="card" .*?</a>\n', '', t)
    t = sub1(r'(      </nav>\n    </section>\n)\s*<section class="article-view".*?(?=    <footer>)', lambda m: m[1], t)
    t = sub1(r'Summaries dated [^<]*', f'Summaries dated {day_long(d)}', t)
    return sub1(r'(const TITLES = \{\n).*?(    \};)', lambda m: m[1] + m[2], t)


def index_page(text, c, dur):
    d = dt.date.fromisoformat(c["date"])
    long, title = day_long(d), escape(c["title"])
    url = f'{SITE}/{c["date"][:7]}/{c["date"]}.html#{c["slug"]}'
    guest = f' &middot; {escape(c["guest"])}' if c.get("guest_in_index") else ""
    li = (f'          <li class="entry"><div class="entry-title">{title}</div><div class="entry-meta"><span class="source-type">'
          f'{c["source_type"]}</span> &middot; {escape(c["channel"])}{guest} &middot; {long}</div><div class="entry-links">'
          f'<a class="link" href="{url}">Summary</a> <a class="link" href="{escape(c["source_url"])}" target="_blank" '
          f'rel="noopener noreferrer">{c["link_text"]}</a> <a class="link" href="{url}" title="{title} — {long}">Podcast</a> '
          f'<span class="dur">{dur}</span></div></li>\n')
    first = text.index('<section class="day">')
    end = text.index('</section>', first)
    head = f'<h2 class="day-label">{long} <span class="day-count">'
    if head in text[first:end]:
        block = sub1(r'(day-count">)(\d+)', lambda m: f"{m[1]}{int(m[2]) + 1}", text[first:end])
        block = sub1(r'(?=        </ul>)', li, block)
        return text[:first] + block + text[end:]
    if head in text:
        sys.exit(f"{long} is not the newest day in index.html")
    new = f'<section class="day">\n        {head}1</span></h2>\n        <ul>\n{li}        </ul>\n      </section>\n'
    return text[:first] + new + text[first:]


def episodes(text, c, dur):
    data = json.loads(text)
    eps = data["episodes"]
    for e in eps:
        if e["slug"] == c["slug"] or e["source_url"] == c["source_url"]:
            sys.exit(f"already published: {e['summary_url']}")
    at = sum(1 for e in eps if e["date"] >= c["date"])  # newest day first, cards in order inside a day
    eps.insert(at, {
        "slug": c["slug"], "title": c["title"], "channel": c["channel"], "date": c["date"], "duration": dur,
        "duration_s": None, "hasAudio": True, "audio_url": f"{R2}/{c['slug']}.mp3",
        "summary_url": f'{SITE}/{c["date"][:7]}/{c["date"]}.html#{c["slug"]}', "source_url": c["source_url"]})
    data["total"] += 1
    data["playable"] += 1
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def run(*a, **k):
    return subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, encoding="utf-8", **k)


def git(*a):
    return run("git", "-C", REPO, *a).stdout.strip()


def read(p):
    return p.read_bytes().decode("utf-8")


def main():
    c = json.loads(read(Path(sys.argv[1])))
    raw = Path(sys.argv[2])
    if git("status", "--porcelain"):
        sys.exit("repo clone is not clean; look at it before you continue")
    git("fetch", "-q", "origin", "main")
    if git("rev-list", "origin/main..HEAD"):
        sys.exit("repo clone has commits that are not pushed; look at them before you continue")
    git("merge", "-q", "--ff-only", "origin/main")
    git("config", "user.name", "az9713")
    git("config", "user.email", "565379+az9713@users.noreply.github.com")

    ep_path, ix_path = REPO / "episodes.json", REPO / "index.html"
    day_path = REPO / c["date"][:7] / f'{c["date"]}.html'
    mp3 = REPO / "podcasts" / f'{c["slug"]}.mp3'
    tmp = raw.with_name("episode.mp3")
    # same format as the site's other episodes: 24 kHz mono 128k, about -19.5 LUFS
    run(FFBIN / "ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-19.5:TP=-0.8:LRA=11",
        "-ar", "24000", "-ac", "1", "-b:a", "128k", tmp)
    secs = float(run(FFBIN / "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", tmp).stdout)
    dur = f"{int(secs) // 60}:{int(secs) % 60:02d}"

    # build everything first, write only if all of it worked
    new_ep = episodes(read(ep_path), c, dur)
    new_ix = index_page(read(ix_path), c, dur)
    if day_path.exists():
        page = read(day_path)
    else:
        page = empty_day(read(max(REPO.glob("20??-??/????-??-??.html"), key=lambda p: p.name)),
                         dt.date.fromisoformat(c["date"]))
    new_day = day_page(page, c, dur)

    d = dt.date.fromisoformat(c["date"])
    tag = f"{d:%b} {d.day} card {new_day.count('<a class=\"card\" ')}"
    mp3.parent.mkdir(exist_ok=True)
    day_path.parent.mkdir(exist_ok=True)
    trailer = "\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
    for path, data, msg in (
        (mp3, tmp.read_bytes(), f"Add {tag} audio: {mp3.name}"),
        (day_path, new_day.encode(), f"Add {tag} to {day_path.name}"),
        (ix_path, new_ix.encode(), f"Add {tag} to index"),
        (ep_path, new_ep.encode(), f"Update episodes.json for {tag}")):
        path.write_bytes(data)
        git("add", "--", path)
        git("commit", "-q", "-m", msg + trailer)
    print(f"committed {tag}, {dur}")
    if "--push" in sys.argv:
        git("push", "-q", "origin", "HEAD:main")  # rejected if main moved: reset the clone and run again
        print(f'pushed: {SITE}/{c["date"][:7]}/{c["date"]}.html#{c["slug"]}')


if __name__ == "__main__":
    main()
