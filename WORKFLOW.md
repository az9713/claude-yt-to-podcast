# Workflow: from a URL or a screenshot to a published episode

These are the instructions that Claude Code follows. Start it in this folder and write: "Read WORKFLOW.md, then make this episode: URL" (or attach a screenshot).

## Steps
1. **Find the video.** From a screenshot, read the title and channel, then run `yt-dlp --flat-playlist --print "%(id)s | %(title)s | %(channel)s" "ytsearch5:TITLE CHANNEL"`. For a new video, list the channel's `/videos` page instead. Get the exact title from YouTube oEmbed.
2. **Get the transcript.** `python -X utf8 fetch_panel.py ID` opens the public video page in a temporary Chrome, runs `panel.js`, and saves the "Show transcript" panel as `episodes/ID/panel.json`. Then run `python -X utf8 clean_panel.py episodes/ID`. Check that the last segment is near the end of the video. If the panel fails, stop and tell the user. Do not switch to another method without telling them.
3. **Check names and news facts** with a web search. Correct names that the automatic captions got wrong.
4. **Write** `episodes/ID/make_card.py` (copy an existing one; it makes `card.json`) and `episodes/ID/script.txt`. Compare the claims with the transcript.
5. **Make the audio.** `PODCAST_VENV/python -X utf8 render_low.py ID`. It saves each paragraph, joins them, and transcribes the result to compare it with the script (`check.log`). If memory is short it stops; run it again to continue. To change one paragraph, delete its WAV in `parts/` and run it again.
6. **Publish.** `python -X utf8 publish.py episodes/ID/card.json episodes/ID/raw.mp3` commits to the local clone in `repo/`. Look at the diff, then `git -C repo push origin HEAD:main`. `bash check_live.sh SLUG YYYY-MM-DD` waits until the audio and the pages are live.

## Writing rules
- **Summary:** full prose, no bullets. The first paragraph names the channel, the speaker, and the exact title. The length follows the source. Then three open questions, a source note, and the credit line.
- **Source note:** how the transcript was obtained, segment and word counts, corrected names, what was confirmed elsewhere, and what was not verified. Report claims as the speaker's claims.
- **Podcast script:** one narrator, present tense, not a copy of the summary. Numbers as words, no URLs, a blank line between paragraphs.
- The transcript has no speaker labels. Attribute statements from the order of the conversation and the names used in it, and say so in the source note.
- If the video discusses Anthropic, state that Claude is made by Anthropic, and keep criticism as strong as the speaker made it.
- **Slug:** channel handle first, then a short title, lowercase with dashes.
- **Article instead of a video:** set `source_type` to "Article / blog", `link_text` and `watch_text` to "Read the piece", `guest` to the author, and `guest_in_index` to true.

## Rules
- No paid services.
- Never force-push. Never change the setup of the site repo (workflows, player, CSS, README).
- If somebody else pushes first, the push is rejected. Reset the clone to `origin/main` and run step 6 again.

## Notes
- Difficult names go in `pronounce.txt` next to `script.txt`, one `Written => Spoken` per line. Kokoro accepts sounds, for example `Vercel => [Vercel](/vəɹsˈɛl/)`.
- Two renders can run at the same time when about 8 GB of memory is free.
- Keep the computer awake during a render.
- Clone the site with `core.autocrlf false`, or the line endings will change.
