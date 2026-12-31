# claude_yt_to_podcast

Give Claude Code a YouTube link, or a screenshot of a video on your phone. It writes a summary and a short narrated podcast, and publishes both to a GitHub Pages site.

- **Hear and read the results:** [daily-summaries](https://az9713.github.io/daily-summaries/) ([repo](https://github.com/az9713/daily-summaries))
- **Read the design document:** [Seven ways to start a podcast episode](https://az9713.github.io/claude_yt_to_podcast/ways-to-run.html)

## Why it exists

`daily-summaries` is a library of written summaries and short podcasts. This project adds episodes to it with Claude Code and free local tools. It uses the format that the site already has, and it does not change the site's setup. Its episodes end with "Made by Claude".

There is no charge beyond a Claude plan. The voice, the audio check, and the transcript step all run on your own computer.

## Example

| Source video | Published episode |
|---|---|
| Greg Isenberg, "The 4 Best AI Startup Ideas to Make $2,740/day in 2027" (56 min) | [Summary and 6:42 podcast](https://az9713.github.io/daily-summaries/2026-12/2026-12-30.html#gregisenberg-4-best-ai-startup-ideas-2027) |
| Forward Future, "Google DeepMind: AGI, Self-Improving AI, Gemini, AI Agents, and More!" (35 min) | [Summary and 6:00 podcast](https://az9713.github.io/daily-summaries/2026-12/2026-12-30.html#forwardfuture-google-deepmind-agi-self-improving-ai) |

The text for all eight episodes made so far is in [`episodes/`](episodes).

## How it works

1. **Find the video** from the link or from the title in the screenshot.
2. **Read the transcript** that YouTube shows on the public video page (`fetch_panel.py`, `panel.js`, `clean_panel.py`).
3. **Write** the summary and the podcast script. Claude does this, and checks names and news facts with a web search.
4. **Make the audio** with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), a free local voice model (`render_low.py`).
5. **Check the audio.** faster-whisper transcribes it, and the result is compared with the script.
6. **Publish** the card to the site and wait until it is live (`publish.py`, `check_live.sh`).

Claude does the reading and the writing, and the scripts do the rest. The full instructions that Claude follows are in [WORKFLOW.md](WORKFLOW.md).

## Setup on a Mac

You need a Mac with an Apple chip (M1 or later), [Homebrew](https://brew.sh), and [Claude Code](https://claude.com/claude-code).

```bash
git clone https://github.com/az9713/claude_yt_to_podcast
cd claude_yt_to_podcast
brew install gh
gh auth login          # sign in to the GitHub account that owns the site
bash setup_mac.sh      # installs the rest, copies the site, and tests the voice
```

On December 30, 2026, the setup, transcript, audio, and local publishing steps passed on a clean GitHub-hosted Mac with an Apple chip. The final push to GitHub was not part of that test.

To keep it ready for requests from your phone, connect the Mac to power, leave the lid open, and start Claude with `caffeinate`, which stops the Mac from going to sleep:

```bash
caffeinate -is claude
```

In that session, type `/remote-control`, then send links and screenshots to it from the Claude app. Type `/clear` after an episode or two, because a long session uses more of your plan. After a restart, start it again.

## Setup on Windows

It was built on Windows 11 with Git Bash. You need [Claude Code](https://claude.com/claude-code), Git, Google Chrome, [uv](https://docs.astral.sh/uv/), and Python 3.12 or later.

```bash
git clone https://github.com/az9713/claude_yt_to_podcast
cd claude_yt_to_podcast

winget install Gyan.FFmpeg
pip install playwright yt-dlp

# Kokoro needs Python 3.10 to 3.12, so the voice has its own environment
uv venv ~/.venvs/podcast --python 3.12
uv pip install --python ~/.venvs/podcast/Scripts/python.exe "torch<2.16" kokoro soundfile numpy faster-whisper pip

# the site that receives the episodes
git clone -c core.autocrlf=false https://github.com/az9713/daily-summaries repo
```

**To publish to your own site**, use your own copy of `daily-summaries`. Then change the site address, the audio address, and the Git name and email in `publish.py`, and the two addresses in `check_live.sh`. The site repo moves its MP3 files to Cloudflare R2 with its own workflow, which needs your own R2 bucket.

## Make an episode

Start Claude Code in this folder and paste a YouTube link or a screenshot. `CLAUDE.md` tells Claude what to do with it.

Publish from one computer at a time. If two computers publish at the same moment, GitHub rejects the second one.

## Limits

- **Time.** On December 30, 2026, one episode took about 13 minutes on an idle laptop. Two together took about 1 hour 50 minutes when the laptop was short of memory and went to sleep.
- **Accuracy.** Claude can misread a source. Each page has a source note that says what was not verified.
- **Transcripts.** The transcript panel worked for 10 of 10 videos. If YouTube changes its page, `panel.js` must be repaired. Videos without a transcript do not work.
- **Free storage.** Cloudflare R2 gives 10 GB free.

## What is not in this repo

The audio files (they are on the site), the full YouTube transcripts and a saved article (they belong to their authors), and local logs and notes.
