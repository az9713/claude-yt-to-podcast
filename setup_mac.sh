#!/bin/bash
# One-time setup on a Mac with an Apple chip. Safe to run again: it skips what is already there.
# Usage: bash setup_mac.sh
set -e
cd "$(dirname "$0")"
[ "$(uname -s)" = Darwin ] || { echo "This script is for macOS. For Windows, see README.md."; exit 1; }
[ "$(uname -m)" = arm64 ] || { echo "This needs an Apple chip (M1 or later): the voice software no longer supports Intel Macs."; exit 1; }
command -v brew >/dev/null || { echo "Install Homebrew first (https://brew.sh), then run this again."; exit 1; }

for p in ffmpeg uv gh git; do command -v $p >/dev/null || brew install $p; done
[ -d "/Applications/Google Chrome.app" ] || brew install --cask google-chrome

# one Python environment for everything: voice, audio check, transcript, publishing
V=~/.venvs/podcast; PY=$V/bin/python
[ -x $PY ] || uv venv $V --python 3.12
# torch 2.16 removed torch.jit.script, which the voice software still uses
uv pip install --python $PY 'torch<2.16' kokoro soundfile numpy faster-whisper pip playwright yt-dlp

# the site that receives the episodes (blob:none leaves out the old audio in its history)
[ -d repo/.git ] || git clone -c core.autocrlf=false --filter=blob:none https://github.com/az9713/daily-summaries repo

echo "--- Test: voice and audio check (the first run downloads the models)"
T=episodes/_setup_test; rm -rf $T; mkdir -p $T
printf 'This is a short test of the voice on this computer.\n\nIf you can read this sentence in the check, the audio works.\n' > $T/script.txt
$PY -X utf8 render_low.py _setup_test
rm -rf $T

if gh auth status >/dev/null 2>&1; then
  gh auth setup-git; echo "GitHub: signed in"
else
  echo "GitHub: NOT signed in. Run: gh auth login   and then run this script again."
fi
echo "Setup finished."
